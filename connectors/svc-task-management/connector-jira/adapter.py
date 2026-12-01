"""Jira Cloud connector adapter — pure business logic, no gRPC/proto.

Jira Cloud Platform REST API v3.

Authentication: two supported credential shapes.

1. **OAuth 2.0 (3LO)** — bearer token + cloud id.
   credentials = {"access_token": "...", "cloud_id": "..."}
   Base URL becomes ``https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3``.

2. **API token + email** — HTTP Basic against the customer's site.
   credentials = {"email": "...", "api_token": "...", "site": "acme"}
   Base URL becomes ``https://{site}.atlassian.net/rest/api/3``.

Rich-text inputs (descriptions, comment bodies) accept plain strings; the
adapter wraps them as a minimal Atlassian Document Format (ADF) doc with a
single paragraph. Callers that already pass a structured ADF object (a dict
with ``type=="doc"``) pass straight through unchanged.

Docs: https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/
"""

import base64
import binascii
from typing import Any, Optional
from urllib.parse import parse_qs, quote, urlparse

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

_PLATFORM_API = "/rest/api/3"
_AGILE_API = "/rest/agile/1.0"
_SOFTWARE_API = "/rest/software/1.0"

_MAX_ATTACHMENT_BYTES = 2 * 1024 * 1024

# Jira's five named priority levels map onto the canonical labels used across
# all task connectors. The mapping is case-insensitive; unknown values return
# ``None`` so we don't fabricate a label for a custom priority scheme.
_JIRA_PRIORITY_MAP = {
    "highest": "urgent",
    "high": "high",
    "medium": "normal",
    "low": "low",
    "lowest": "none",
}


def _label_priority(native_value) -> Optional[str]:
    """Map Jira's priority name (string) to a canonical label."""
    if isinstance(native_value, dict):
        native_value = native_value.get("name")
    if not isinstance(native_value, str):
        return None
    return _JIRA_PRIORITY_MAP.get(native_value.strip().lower())


def _annotate_priority(issue: dict) -> dict:
    """Attach `priority_label` to a Jira issue when a recognised priority is set.

    Jira nests priority under `fields.priority` (an object with `name`). When
    a non-default priority scheme is configured and the name doesn't match the
    standard five labels, we leave `priority_label` off."""
    if not isinstance(issue, dict):
        return issue
    fields = issue.get("fields")
    if not isinstance(fields, dict):
        return issue
    label = _label_priority(fields.get("priority"))
    if label:
        issue["priority_label"] = label
    return issue


class JiraAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "jira.get_myself": self._get_myself,
            "jira.list_accessible_resources": self._list_accessible_resources,
            "jira.list_projects": self._list_projects,
            "jira.get_project": self._get_project,
            "jira.list_project_components": self._list_project_components,
            "jira.list_project_versions": self._list_project_versions,
            "jira.search_issues": self._search_issues,
            "jira.get_issue": self._get_issue,
            "jira.create_issue": self._create_issue,
            "jira.update_issue": self._update_issue,
            "jira.delete_issue": self._delete_issue,
            "jira.assign_issue": self._assign_issue,
            "jira.transition_issue": self._transition_issue,
            "jira.list_transitions": self._list_transitions,
            "jira.list_issue_types": self._list_issue_types,
            "jira.list_priorities": self._list_priorities,
            "jira.list_statuses": self._list_statuses,
            "jira.list_issue_link_types": self._list_issue_link_types,
            "jira.list_fields": self._list_fields,
            "jira.list_labels": self._list_labels,
            "jira.search_users": self._search_users,
            "jira.list_comments": self._list_comments,
            "jira.get_comment": self._get_comment,
            "jira.add_comment": self._add_comment,
            "jira.update_comment": self._update_comment,
            "jira.delete_comment": self._delete_comment,
            "jira.list_worklogs": self._list_worklogs,
            "jira.create_worklog": self._create_worklog,
            "jira.update_worklog": self._update_worklog,
            "jira.delete_worklog": self._delete_worklog,
            "jira.list_watchers": self._list_watchers,
            "jira.add_watcher": self._add_watcher,
            "jira.remove_watcher": self._remove_watcher,
            "jira.list_attachments": self._list_attachments,
            "jira.add_attachment": self._add_attachment,
            "jira.delete_attachment": self._delete_attachment,
            "jira.create_issue_link": self._create_issue_link,
            "jira.delete_issue_link": self._delete_issue_link,
            "jira.get_attachment": self._get_attachment,
            "jira.get_attachment_content": self._get_attachment_content,
            "jira.get_attachment_thumbnail": self._get_attachment_thumbnail,
            "jira.get_attachment_settings": self._get_attachment_settings,
            "jira.list_attachment_archive_entries": self._list_attachment_archive_entries,
            "jira.get_create_issue_types": self._get_create_issue_types,
            "jira.get_create_fields": self._get_create_fields,
            "jira.get_edit_meta": self._get_edit_meta,
            "jira.list_changelogs": self._list_changelogs,
            "jira.bulk_fetch_issues": self._bulk_fetch_issues,
            "jira.count_issues": self._count_issues,
            "jira.get_issue_picker_suggestions": self._get_issue_picker_suggestions,
            "jira.match_issues_jql": self._match_issues_jql,
            "jira.bulk_create_issues": self._bulk_create_issues,
            "jira.notify_issue": self._notify_issue,
            "jira.archive_issues": self._archive_issues,
            "jira.unarchive_issues": self._unarchive_issues,
            "jira.get_votes": self._get_votes,
            "jira.add_vote": self._add_vote,
            "jira.remove_vote": self._remove_vote,
            "jira.list_remote_links": self._list_remote_links,
            "jira.get_remote_link": self._get_remote_link,
            "jira.create_remote_link": self._create_remote_link,
            "jira.update_remote_link": self._update_remote_link,
            "jira.delete_remote_link": self._delete_remote_link,
            "jira.get_issue_link": self._get_issue_link,
            "jira.get_issue_link_type": self._get_issue_link_type,
            "jira.list_issue_property_keys": self._list_issue_property_keys,
            "jira.get_issue_property": self._get_issue_property,
            "jira.set_issue_property": self._set_issue_property,
            "jira.delete_issue_property": self._delete_issue_property,
            "jira.get_comments_by_ids": self._get_comments_by_ids,
            "jira.get_worklog": self._get_worklog,
            "jira.list_updated_worklogs": self._list_updated_worklogs,
            "jira.list_deleted_worklogs": self._list_deleted_worklogs,
            "jira.get_worklogs_by_ids": self._get_worklogs_by_ids,
            "jira.get_bulk_transitions": self._get_bulk_transitions,
            "jira.get_bulk_editable_fields": self._get_bulk_editable_fields,
            "jira.bulk_transition_issues": self._bulk_transition_issues,
            "jira.bulk_watch_issues": self._bulk_watch_issues,
            "jira.bulk_unwatch_issues": self._bulk_unwatch_issues,
            "jira.bulk_delete_issues": self._bulk_delete_issues,
            "jira.get_bulk_operation_progress": self._get_bulk_operation_progress,
            "jira.get_task": self._get_task,
            "jira.cancel_task": self._cancel_task,
            "jira.list_changelogs_by_ids": self._list_changelogs_by_ids,
            "jira.bulk_fetch_changelogs": self._bulk_fetch_changelogs,
            "jira.get_watching_status": self._get_watching_status,
            "jira.bulk_edit_issues": self._bulk_edit_issues,
            "jira.list_comment_property_keys": self._list_comment_property_keys,
            "jira.get_comment_property": self._get_comment_property,
            "jira.set_comment_property": self._set_comment_property,
            "jira.delete_comment_property": self._delete_comment_property,
            "jira.list_worklog_property_keys": self._list_worklog_property_keys,
            "jira.get_worklog_property": self._get_worklog_property,
            "jira.set_worklog_property": self._set_worklog_property,
            "jira.delete_worklog_property": self._delete_worklog_property,
            "jira.create_issue_link_type": self._create_issue_link_type,
            "jira.update_issue_link_type": self._update_issue_link_type,
            "jira.delete_issue_link_type": self._delete_issue_link_type,
            "jira.get_jql_autocomplete_data": self._get_jql_autocomplete_data,
            "jira.get_jql_field_suggestions": self._get_jql_field_suggestions,
            "jira.parse_jql": self._parse_jql,
            "jira.evaluate_jira_expression": self._evaluate_jira_expression,
            "jira.analyse_jira_expressions": self._analyse_jira_expressions,
            "jira.get_my_permissions": self._get_my_permissions,
            "jira.list_permitted_projects": self._list_permitted_projects,
            "jira.check_permissions": self._check_permissions,
            "jira.get_server_info": self._get_server_info,
            "jira.get_jira_configuration": self._get_jira_configuration,
            "jira.get_time_tracking_settings": self._get_time_tracking_settings,
            "jira.list_webhooks": self._list_webhooks,
            "jira.register_webhooks": self._register_webhooks,
            "jira.delete_webhooks": self._delete_webhooks,
            "jira.refresh_webhooks": self._refresh_webhooks,
            "jira.list_failed_webhooks": self._list_failed_webhooks,
            "jira.create_project": self._create_project,
            "jira.update_project": self._update_project,
            "jira.delete_project": self._delete_project,
            "jira.archive_project": self._archive_project,
            "jira.restore_project": self._restore_project,
            "jira.list_recent_projects": self._list_recent_projects,
            "jira.get_project_hierarchy": self._get_project_hierarchy,
            "jira.list_project_features": self._list_project_features,
            "jira.set_project_feature": self._set_project_feature,
            "jira.list_project_property_keys": self._list_project_property_keys,
            "jira.get_project_property": self._get_project_property,
            "jira.set_project_property": self._set_project_property,
            "jira.delete_project_property": self._delete_project_property,
            "jira.list_project_avatars": self._list_project_avatars,
            "jira.validate_project_key": self._validate_project_key,
            "jira.get_valid_project_key": self._get_valid_project_key,
            "jira.get_valid_project_name": self._get_valid_project_name,
            "jira.list_project_categories": self._list_project_categories,
            "jira.get_project_category": self._get_project_category,
            "jira.create_project_category": self._create_project_category,
            "jira.update_project_category": self._update_project_category,
            "jira.delete_project_category": self._delete_project_category,
            "jira.list_project_types": self._list_project_types,
            "jira.get_project_type": self._get_project_type,
            "jira.list_project_roles": self._list_project_roles,
            "jira.get_project_role": self._get_project_role,
            "jira.add_project_role_actors": self._add_project_role_actors,
            "jira.remove_project_role_actor": self._remove_project_role_actor,
            "jira.search_project_components": self._search_project_components,
            "jira.get_component": self._get_component,
            "jira.create_component": self._create_component,
            "jira.update_component": self._update_component,
            "jira.delete_component": self._delete_component,
            "jira.get_component_issue_count": self._get_component_issue_count,
            "jira.search_project_versions": self._search_project_versions,
            "jira.get_version": self._get_version,
            "jira.create_version": self._create_version,
            "jira.update_version": self._update_version,
            "jira.delete_version": self._delete_version,
            "jira.merge_versions": self._merge_versions,
            "jira.move_version": self._move_version,
            "jira.get_version_issue_counts": self._get_version_issue_counts,
            "jira.list_version_related_work": self._list_version_related_work,
            "jira.create_version_related_work": self._create_version_related_work,
            "jira.update_version_related_work": self._update_version_related_work,
            "jira.delete_version_related_work": self._delete_version_related_work,
            "jira.list_all_issue_types": self._list_all_issue_types,
            "jira.get_issue_type": self._get_issue_type,
            "jira.list_alternative_issue_types": self._list_alternative_issue_types,
            "jira.get_priority": self._get_priority,
            "jira.search_priorities": self._search_priorities,
            "jira.search_resolutions": self._search_resolutions,
            "jira.get_resolution": self._get_resolution,
            "jira.get_status": self._get_status,
            "jira.search_statuses": self._search_statuses,
            "jira.list_status_categories": self._list_status_categories,
            "jira.get_status_category": self._get_status_category,
            "jira.search_fields": self._search_fields,
            "jira.get_user": self._get_user,
            "jira.bulk_get_users": self._bulk_get_users,
            "jira.list_users": self._list_users,
            "jira.find_assignable_users": self._find_assignable_users,
            "jira.find_bulk_assignable_users": self._find_bulk_assignable_users,
            "jira.find_users_for_picker": self._find_users_for_picker,
            "jira.find_users_by_query": self._find_users_by_query,
            "jira.find_users_with_permissions": self._find_users_with_permissions,
            "jira.find_users_and_groups": self._find_users_and_groups,
            "jira.list_user_groups": self._list_user_groups,
            "jira.get_user_default_columns": self._get_user_default_columns,
            "jira.list_user_property_keys": self._list_user_property_keys,
            "jira.get_user_property": self._get_user_property,
            "jira.set_user_property": self._set_user_property,
            "jira.delete_user_property": self._delete_user_property,
            "jira.find_groups": self._find_groups,
            "jira.bulk_get_groups": self._bulk_get_groups,
            "jira.list_group_members": self._list_group_members,
            "jira.create_group": self._create_group,
            "jira.delete_group": self._delete_group,
            "jira.add_user_to_group": self._add_user_to_group,
            "jira.remove_user_from_group": self._remove_user_from_group,
            "jira.get_my_preference": self._get_my_preference,
            "jira.set_my_preference": self._set_my_preference,
            "jira.delete_my_preference": self._delete_my_preference,
            "jira.get_my_locale": self._get_my_locale,
            "jira.list_audit_records": self._list_audit_records,
            "jira.list_application_roles": self._list_application_roles,
            "jira.get_application_role": self._get_application_role,
            "jira.search_filters": self._search_filters,
            "jira.get_filter": self._get_filter,
            "jira.list_favourite_filters": self._list_favourite_filters,
            "jira.list_my_filters": self._list_my_filters,
            "jira.create_filter": self._create_filter,
            "jira.update_filter": self._update_filter,
            "jira.delete_filter": self._delete_filter,
            "jira.add_filter_favourite": self._add_filter_favourite,
            "jira.remove_filter_favourite": self._remove_filter_favourite,
            "jira.get_filter_columns": self._get_filter_columns,
            "jira.set_filter_columns": self._set_filter_columns,
            "jira.reset_filter_columns": self._reset_filter_columns,
            "jira.change_filter_owner": self._change_filter_owner,
            "jira.list_filter_share_permissions": self._list_filter_share_permissions,
            "jira.get_filter_share_permission": self._get_filter_share_permission,
            "jira.add_filter_share_permission": self._add_filter_share_permission,
            "jira.delete_filter_share_permission": self._delete_filter_share_permission,
            "jira.get_default_share_scope": self._get_default_share_scope,
            "jira.set_default_share_scope": self._set_default_share_scope,
            "jira.list_dashboards": self._list_dashboards,
            "jira.search_dashboards": self._search_dashboards,
            "jira.get_dashboard": self._get_dashboard,
            "jira.create_dashboard": self._create_dashboard,
            "jira.update_dashboard": self._update_dashboard,
            "jira.copy_dashboard": self._copy_dashboard,
            "jira.delete_dashboard": self._delete_dashboard,
            "jira.list_available_gadgets": self._list_available_gadgets,
            "jira.list_dashboard_gadgets": self._list_dashboard_gadgets,
            "jira.add_dashboard_gadget": self._add_dashboard_gadget,
            "jira.update_dashboard_gadget": self._update_dashboard_gadget,
            "jira.remove_dashboard_gadget": self._remove_dashboard_gadget,
            "jira.get_dashboard_item_property": self._get_dashboard_item_property,
            "jira.set_dashboard_item_property": self._set_dashboard_item_property,
            "jira.delete_dashboard_item_property": self._delete_dashboard_item_property,
            "jira.list_boards": self._list_boards,
            "jira.get_board": self._get_board,
            "jira.create_board": self._create_board,
            "jira.delete_board": self._delete_board,
            "jira.get_board_by_filter": self._get_board_by_filter,
            "jira.get_board_configuration": self._get_board_configuration,
            "jira.list_board_issues": self._list_board_issues,
            "jira.list_backlog_issues": self._list_backlog_issues,
            "jira.count_board_issues": self._count_board_issues,
            "jira.move_issues_to_board": self._move_issues_to_board,
            "jira.move_issues_to_backlog": self._move_issues_to_backlog,
            "jira.list_board_epics": self._list_board_epics,
            "jira.list_board_issues_without_epic": self._list_board_issues_without_epic,
            "jira.list_board_epic_issues": self._list_board_epic_issues,
            "jira.list_board_sprints": self._list_board_sprints,
            "jira.list_board_sprint_issues": self._list_board_sprint_issues,
            "jira.list_board_versions": self._list_board_versions,
            "jira.list_board_projects": self._list_board_projects,
            "jira.list_board_features": self._list_board_features,
            "jira.toggle_board_feature": self._toggle_board_feature,
            "jira.list_board_quick_filters": self._list_board_quick_filters,
            "jira.get_board_quick_filter": self._get_board_quick_filter,
            "jira.list_board_reports": self._list_board_reports,
            "jira.list_board_property_keys": self._list_board_property_keys,
            "jira.get_board_property": self._get_board_property,
            "jira.set_board_property": self._set_board_property,
            "jira.delete_board_property": self._delete_board_property,
            "jira.get_sprint": self._get_sprint,
            "jira.create_sprint": self._create_sprint,
            "jira.update_sprint": self._update_sprint,
            "jira.delete_sprint": self._delete_sprint,
            "jira.list_sprint_issues": self._list_sprint_issues,
            "jira.move_issues_to_sprint": self._move_issues_to_sprint,
            "jira.swap_sprint": self._swap_sprint,
            "jira.list_sprint_property_keys": self._list_sprint_property_keys,
            "jira.get_sprint_property": self._get_sprint_property,
            "jira.set_sprint_property": self._set_sprint_property,
            "jira.delete_sprint_property": self._delete_sprint_property,
            "jira.get_epic": self._get_epic,
            "jira.update_epic": self._update_epic,
            "jira.list_epic_issues": self._list_epic_issues,
            "jira.list_issues_without_epic": self._list_issues_without_epic,
            "jira.move_issues_to_epic": self._move_issues_to_epic,
            "jira.remove_issues_from_epic": self._remove_issues_from_epic,
            "jira.rank_epic": self._rank_epic,
            "jira.rank_issues": self._rank_issues,
            "jira.get_agile_issue": self._get_agile_issue,
            "jira.get_issue_estimation": self._get_issue_estimation,
            "jira.set_issue_estimation": self._set_issue_estimation,
            "jira.get_project_notification_scheme": self._get_project_notification_scheme,
            "jira.find_users_with_browse_permission": self._find_users_with_browse_permission,
            "jira.list_dashboard_item_property_keys": self._list_dashboard_item_property_keys,
            "jira.create_custom_field": self._create_custom_field,
            "jira.update_custom_field": self._update_custom_field,
            "jira.delete_custom_field": self._delete_custom_field,
            "jira.trash_custom_field": self._trash_custom_field,
            "jira.restore_custom_field": self._restore_custom_field,
            "jira.list_field_project_associations": self._list_field_project_associations,
            "jira.list_project_fields": self._list_project_fields,
            "jira.create_field_associations": self._create_field_associations,
            "jira.remove_field_associations": self._remove_field_associations,
            "jira.list_custom_field_contexts": self._list_custom_field_contexts,
            "jira.create_custom_field_context": self._create_custom_field_context,
            "jira.update_custom_field_context": self._update_custom_field_context,
            "jira.delete_custom_field_context": self._delete_custom_field_context,
            "jira.list_custom_field_context_defaults": self._list_custom_field_context_defaults,
            "jira.set_custom_field_context_defaults": self._set_custom_field_context_defaults,
            "jira.list_custom_field_context_issue_types": self._list_custom_field_context_issue_types,
            "jira.list_custom_field_context_projects": self._list_custom_field_context_projects,
            "jira.find_custom_field_contexts_for_projects": self._find_custom_field_contexts_for_projects,
            "jira.add_custom_field_context_issue_types": self._add_custom_field_context_issue_types,
            "jira.remove_custom_field_context_issue_types": self._remove_custom_field_context_issue_types,
            "jira.assign_custom_field_context_projects": self._assign_custom_field_context_projects,
            "jira.remove_custom_field_context_projects": self._remove_custom_field_context_projects,
            "jira.get_custom_field_option": self._get_custom_field_option,
            "jira.list_custom_field_options": self._list_custom_field_options,
            "jira.create_custom_field_options": self._create_custom_field_options,
            "jira.update_custom_field_options": self._update_custom_field_options,
            "jira.reorder_custom_field_options": self._reorder_custom_field_options,
            "jira.delete_custom_field_option": self._delete_custom_field_option,
            "jira.replace_custom_field_option": self._replace_custom_field_option,
            "jira.list_field_schemes": self._list_field_schemes,
            "jira.create_field_scheme": self._create_field_scheme,
            "jira.get_field_scheme": self._get_field_scheme,
            "jira.update_field_scheme": self._update_field_scheme,
            "jira.delete_field_scheme": self._delete_field_scheme,
            "jira.clone_field_scheme": self._clone_field_scheme,
            "jira.list_field_scheme_fields": self._list_field_scheme_fields,
            "jira.get_field_scheme_field_parameters": self._get_field_scheme_field_parameters,
            "jira.list_field_scheme_projects": self._list_field_scheme_projects,
            "jira.list_projects_with_field_schemes": self._list_projects_with_field_schemes,
            "jira.update_field_scheme_fields": self._update_field_scheme_fields,
            "jira.remove_field_scheme_fields": self._remove_field_scheme_fields,
            "jira.update_field_scheme_field_parameters": self._update_field_scheme_field_parameters,
            "jira.remove_field_scheme_field_parameters": self._remove_field_scheme_field_parameters,
            "jira.assign_field_scheme_projects": self._assign_field_scheme_projects,
            "jira.get_issue_navigator_default_columns": self._get_issue_navigator_default_columns,
            "jira.set_issue_navigator_default_columns": self._set_issue_navigator_default_columns,
            "jira.list_screens": self._list_screens,
            "jira.create_screen": self._create_screen,
            "jira.update_screen": self._update_screen,
            "jira.delete_screen": self._delete_screen,
            "jira.list_screens_for_field": self._list_screens_for_field,
            "jira.add_field_to_default_screen": self._add_field_to_default_screen,
            "jira.list_screen_available_fields": self._list_screen_available_fields,
            "jira.list_screen_tabs": self._list_screen_tabs,
            "jira.bulk_list_screen_tabs": self._bulk_list_screen_tabs,
            "jira.create_screen_tab": self._create_screen_tab,
            "jira.rename_screen_tab": self._rename_screen_tab,
            "jira.delete_screen_tab": self._delete_screen_tab,
            "jira.move_screen_tab": self._move_screen_tab,
            "jira.list_screen_tab_fields": self._list_screen_tab_fields,
            "jira.add_screen_tab_field": self._add_screen_tab_field,
            "jira.remove_screen_tab_field": self._remove_screen_tab_field,
            "jira.move_screen_tab_field": self._move_screen_tab_field,
            "jira.list_screen_schemes": self._list_screen_schemes,
            "jira.create_screen_scheme": self._create_screen_scheme,
            "jira.update_screen_scheme": self._update_screen_scheme,
            "jira.delete_screen_scheme": self._delete_screen_scheme,
            "jira.list_permission_schemes": self._list_permission_schemes,
            "jira.get_permission_scheme": self._get_permission_scheme,
            "jira.create_permission_scheme": self._create_permission_scheme,
            "jira.update_permission_scheme": self._update_permission_scheme,
            "jira.delete_permission_scheme": self._delete_permission_scheme,
            "jira.list_permission_scheme_grants": self._list_permission_scheme_grants,
            "jira.get_permission_scheme_grant": self._get_permission_scheme_grant,
            "jira.create_permission_scheme_grant": self._create_permission_scheme_grant,
            "jira.delete_permission_scheme_grant": self._delete_permission_scheme_grant,
            "jira.get_project_permission_scheme": self._get_project_permission_scheme,
            "jira.assign_project_permission_scheme": self._assign_project_permission_scheme,
            "jira.get_project_issue_security_scheme": self._get_project_issue_security_scheme,
            "jira.list_project_security_levels": self._list_project_security_levels,
            "jira.list_notification_schemes": self._list_notification_schemes,
            "jira.get_notification_scheme": self._get_notification_scheme,
            "jira.create_notification_scheme": self._create_notification_scheme,
            "jira.update_notification_scheme": self._update_notification_scheme,
            "jira.add_notification_scheme_notifications": self._add_notification_scheme_notifications,
            "jira.delete_notification_scheme": self._delete_notification_scheme,
            "jira.remove_notification_scheme_notification": self._remove_notification_scheme_notification,
            "jira.list_notification_scheme_projects": self._list_notification_scheme_projects,
            "jira.list_issue_security_schemes": self._list_issue_security_schemes,
            "jira.search_issue_security_schemes": self._search_issue_security_schemes,
            "jira.get_issue_security_scheme": self._get_issue_security_scheme,
            "jira.create_issue_security_scheme": self._create_issue_security_scheme,
            "jira.update_issue_security_scheme": self._update_issue_security_scheme,
            "jira.delete_issue_security_scheme": self._delete_issue_security_scheme,
            "jira.list_issue_security_levels": self._list_issue_security_levels,
            "jira.get_issue_security_level": self._get_issue_security_level,
            "jira.add_issue_security_levels": self._add_issue_security_levels,
            "jira.update_issue_security_level": self._update_issue_security_level,
            "jira.remove_issue_security_level": self._remove_issue_security_level,
            "jira.set_default_issue_security_levels": self._set_default_issue_security_levels,
            "jira.list_issue_security_level_members": self._list_issue_security_level_members,
            "jira.list_issue_security_scheme_members": self._list_issue_security_scheme_members,
            "jira.add_issue_security_level_members": self._add_issue_security_level_members,
            "jira.remove_issue_security_level_member": self._remove_issue_security_level_member,
            "jira.list_issue_security_scheme_projects": self._list_issue_security_scheme_projects,
            "jira.assign_issue_security_scheme_to_project": self._assign_issue_security_scheme_to_project,
            "jira.list_priority_schemes": self._list_priority_schemes,
            "jira.create_priority_scheme": self._create_priority_scheme,
            "jira.update_priority_scheme": self._update_priority_scheme,
            "jira.delete_priority_scheme": self._delete_priority_scheme,
            "jira.list_priority_scheme_priorities": self._list_priority_scheme_priorities,
            "jira.list_priority_scheme_projects": self._list_priority_scheme_projects,
            "jira.list_available_priorities_for_scheme": self._list_available_priorities_for_scheme,
            "jira.suggest_priority_scheme_mappings": self._suggest_priority_scheme_mappings,
            "jira.list_issue_type_schemes": self._list_issue_type_schemes,
            "jira.create_issue_type_scheme": self._create_issue_type_scheme,
            "jira.list_issue_type_scheme_items": self._list_issue_type_scheme_items,
            "jira.list_issue_type_schemes_for_projects": self._list_issue_type_schemes_for_projects,
            "jira.assign_issue_type_scheme_to_project": self._assign_issue_type_scheme_to_project,
            "jira.update_issue_type_scheme": self._update_issue_type_scheme,
            "jira.delete_issue_type_scheme": self._delete_issue_type_scheme,
            "jira.add_issue_types_to_issue_type_scheme": self._add_issue_types_to_issue_type_scheme,
            "jira.reorder_issue_type_scheme_issue_types": self._reorder_issue_type_scheme_issue_types,
            "jira.remove_issue_type_from_issue_type_scheme": self._remove_issue_type_from_issue_type_scheme,
            "jira.list_issue_type_screen_schemes": self._list_issue_type_screen_schemes,
            "jira.create_issue_type_screen_scheme": self._create_issue_type_screen_scheme,
            "jira.list_issue_type_screen_scheme_items": self._list_issue_type_screen_scheme_items,
            "jira.list_issue_type_screen_schemes_for_projects": self._list_issue_type_screen_schemes_for_projects,
            "jira.assign_issue_type_screen_scheme_to_project": self._assign_issue_type_screen_scheme_to_project,
            "jira.update_issue_type_screen_scheme": self._update_issue_type_screen_scheme,
            "jira.delete_issue_type_screen_scheme": self._delete_issue_type_screen_scheme,
            "jira.append_issue_type_screen_scheme_mappings": self._append_issue_type_screen_scheme_mappings,
            "jira.set_issue_type_screen_scheme_default": self._set_issue_type_screen_scheme_default,
            "jira.remove_issue_type_screen_scheme_mappings": self._remove_issue_type_screen_scheme_mappings,
            "jira.list_issue_type_screen_scheme_projects": self._list_issue_type_screen_scheme_projects,
            "jira.search_workflows": self._search_workflows,
            "jira.bulk_get_workflows": self._bulk_get_workflows,
            "jira.preview_workflows": self._preview_workflows,
            "jira.get_workflow_capabilities": self._get_workflow_capabilities,
            "jira.create_workflows": self._create_workflows,
            "jira.validate_create_workflows": self._validate_create_workflows,
            "jira.update_workflows": self._update_workflows,
            "jira.validate_update_workflows": self._validate_update_workflows,
            "jira.copy_workflow": self._copy_workflow,
            "jira.delete_inactive_workflow": self._delete_inactive_workflow,
            "jira.get_default_workflow_editor": self._get_default_workflow_editor,
            "jira.list_workflow_history": self._list_workflow_history,
            "jira.get_workflow_history_version": self._get_workflow_history_version,
            "jira.list_workflow_project_usages": self._list_workflow_project_usages,
            "jira.list_workflow_scheme_usages": self._list_workflow_scheme_usages,
            "jira.list_workflow_issue_type_usages": self._list_workflow_issue_type_usages,
            "jira.list_workflow_transition_rules": self._list_workflow_transition_rules,
            "jira.update_workflow_transition_rules": self._update_workflow_transition_rules,
            "jira.list_workflow_schemes": self._list_workflow_schemes,
            "jira.get_workflow_scheme": self._get_workflow_scheme,
            "jira.create_workflow_scheme": self._create_workflow_scheme,
            "jira.update_workflow_scheme": self._update_workflow_scheme,
            "jira.delete_workflow_scheme": self._delete_workflow_scheme,
            "jira.bulk_get_workflow_schemes": self._bulk_get_workflow_schemes,
            "jira.update_workflow_scheme_mappings": self._update_workflow_scheme_mappings,
            "jira.get_required_workflow_scheme_mappings": self._get_required_workflow_scheme_mappings,
            "jira.switch_project_workflow_scheme": self._switch_project_workflow_scheme,
            "jira.list_workflow_scheme_project_usages": self._list_workflow_scheme_project_usages,
            "jira.get_workflow_scheme_default_workflow": self._get_workflow_scheme_default_workflow,
            "jira.set_workflow_scheme_default_workflow": self._set_workflow_scheme_default_workflow,
            "jira.reset_workflow_scheme_default_workflow": self._reset_workflow_scheme_default_workflow,
            "jira.get_workflow_scheme_issue_type": self._get_workflow_scheme_issue_type,
            "jira.set_workflow_scheme_issue_type": self._set_workflow_scheme_issue_type,
            "jira.delete_workflow_scheme_issue_type": self._delete_workflow_scheme_issue_type,
            "jira.get_workflow_scheme_workflow": self._get_workflow_scheme_workflow,
            "jira.set_workflow_scheme_workflow": self._set_workflow_scheme_workflow,
            "jira.delete_workflow_scheme_workflow": self._delete_workflow_scheme_workflow,
            "jira.list_workflow_scheme_project_associations": self._list_workflow_scheme_project_associations,
            "jira.assign_workflow_scheme_to_project": self._assign_workflow_scheme_to_project,
            "jira.create_workflow_scheme_draft": self._create_workflow_scheme_draft,
            "jira.get_workflow_scheme_draft": self._get_workflow_scheme_draft,
            "jira.update_workflow_scheme_draft": self._update_workflow_scheme_draft,
            "jira.delete_workflow_scheme_draft": self._delete_workflow_scheme_draft,
            "jira.publish_workflow_scheme_draft": self._publish_workflow_scheme_draft,
            "jira.get_workflow_scheme_draft_default_workflow": self._get_workflow_scheme_draft_default_workflow,
            "jira.set_workflow_scheme_draft_default_workflow": self._set_workflow_scheme_draft_default_workflow,
            "jira.reset_workflow_scheme_draft_default_workflow": self._reset_workflow_scheme_draft_default_workflow,
            "jira.get_workflow_scheme_draft_issue_type": self._get_workflow_scheme_draft_issue_type,
            "jira.set_workflow_scheme_draft_issue_type": self._set_workflow_scheme_draft_issue_type,
            "jira.delete_workflow_scheme_draft_issue_type": self._delete_workflow_scheme_draft_issue_type,
            "jira.get_workflow_scheme_draft_workflow": self._get_workflow_scheme_draft_workflow,
            "jira.set_workflow_scheme_draft_workflow": self._set_workflow_scheme_draft_workflow,
            "jira.delete_workflow_scheme_draft_workflow": self._delete_workflow_scheme_draft_workflow,
            "jira.get_statuses_by_ids": self._get_statuses_by_ids,
            "jira.get_statuses_by_names": self._get_statuses_by_names,
            "jira.create_statuses": self._create_statuses,
            "jira.update_statuses": self._update_statuses,
            "jira.delete_statuses": self._delete_statuses,
            "jira.list_status_project_usages": self._list_status_project_usages,
            "jira.list_status_issue_type_usages": self._list_status_issue_type_usages,
            "jira.list_status_workflow_usages": self._list_status_workflow_usages,
            "jira.create_priority": self._create_priority,
            "jira.update_priority": self._update_priority,
            "jira.delete_priority": self._delete_priority,
            "jira.set_default_priority": self._set_default_priority,
            "jira.move_priorities": self._move_priorities,
            "jira.create_resolution": self._create_resolution,
            "jira.update_resolution": self._update_resolution,
            "jira.delete_resolution": self._delete_resolution,
            "jira.set_default_resolution": self._set_default_resolution,
            "jira.move_resolutions": self._move_resolutions,
            "jira.create_issue_type": self._create_issue_type,
            "jira.update_issue_type": self._update_issue_type,
            "jira.delete_issue_type": self._delete_issue_type,
            "jira.list_issue_types_for_project": self._list_issue_types_for_project,
            "jira.list_issue_type_property_keys": self._list_issue_type_property_keys,
            "jira.get_issue_type_property": self._get_issue_type_property,
            "jira.set_issue_type_property": self._set_issue_type_property,
            "jira.delete_issue_type_property": self._delete_issue_type_property,
            "jira.list_application_properties": self._list_application_properties,
            "jira.list_advanced_settings": self._list_advanced_settings,
            "jira.set_application_property": self._set_application_property,
            "jira.get_announcement_banner": self._get_announcement_banner,
            "jira.set_announcement_banner": self._set_announcement_banner,
            "jira.list_time_tracking_providers": self._list_time_tracking_providers,
            "jira.select_time_tracking_provider": self._select_time_tracking_provider,
            "jira.set_time_tracking_settings": self._set_time_tracking_settings,
            "jira.get_license": self._get_license,
            "jira.get_approximate_license_count": self._get_approximate_license_count,
            "jira.get_approximate_application_license_count": self._get_approximate_application_license_count,
            "jira.list_all_permissions": self._list_all_permissions,
            "jira.list_events": self._list_events,
            "jira.list_classification_levels": self._list_classification_levels,
            "jira.list_system_avatars": self._list_system_avatars,
            "jira.list_avatars": self._list_avatars,
            "jira.delete_avatar": self._delete_avatar,
            "jira.list_all_project_roles": self._list_all_project_roles,
            "jira.get_role": self._get_role,
            "jira.create_project_role": self._create_project_role,
            "jira.update_project_role": self._update_project_role,
            "jira.replace_project_role": self._replace_project_role,
            "jira.delete_project_role": self._delete_project_role,
            "jira.list_role_default_actors": self._list_role_default_actors,
            "jira.add_role_default_actors": self._add_role_default_actors,
            "jira.remove_role_default_actor": self._remove_role_default_actor,
            "jira.set_project_role_actors": self._set_project_role_actors,
            "jira.list_all_users_default": self._list_all_users_default,
            "jira.find_user_keys_by_query": self._find_user_keys_by_query,
            "jira.get_account_ids_for_users": self._get_account_ids_for_users,
            "jira.create_user": self._create_user,
            "jira.delete_user": self._delete_user,
            "jira.set_user_default_columns": self._set_user_default_columns,
            "jira.reset_user_default_columns": self._reset_user_default_columns,
            "jira.set_project_avatar": self._set_project_avatar,
            "jira.delete_project_avatar": self._delete_project_avatar,
            "jira.get_project_classification_config": self._get_project_classification_config,
            "jira.get_project_default_classification": self._get_project_default_classification,
            "jira.set_project_default_classification": self._set_project_default_classification,
            "jira.remove_project_default_classification": self._remove_project_default_classification,
            "jira.get_project_email": self._get_project_email,
            "jira.set_project_email": self._set_project_email,
            "jira.get_accessible_project_type": self._get_accessible_project_type,
            "jira.delete_project_async": self._delete_project_async,
            "jira.find_components_for_projects": self._find_components_for_projects,
            "jira.create_project_from_template": self._create_project_from_template,
            "jira.get_live_project_template": self._get_live_project_template,
            "jira.save_project_template": self._save_project_template,
            "jira.edit_project_template": self._edit_project_template,
            "jira.delete_project_template": self._delete_project_template,
            "jira.list_policies": self._list_policies,
            "jira.get_project_policy_state": self._get_project_policy_state,
            "jira.list_project_policy_rules": self._list_project_policy_rules,
            "jira.set_project_policies": self._set_project_policies,
            "jira.validate_project_policies": self._validate_project_policies,
            "jira.apply_policy_to_projects": self._apply_policy_to_projects,
            "jira.remove_policy_from_projects": self._remove_policy_from_projects,
            "jira.list_plans": self._list_plans,
            "jira.get_plan": self._get_plan,
            "jira.create_plan": self._create_plan,
            "jira.update_plan": self._update_plan,
            "jira.archive_plan": self._archive_plan,
            "jira.trash_plan": self._trash_plan,
            "jira.duplicate_plan": self._duplicate_plan,
            "jira.list_plan_teams": self._list_plan_teams,
            "jira.add_atlassian_team_to_plan": self._add_atlassian_team_to_plan,
            "jira.get_plan_atlassian_team": self._get_plan_atlassian_team,
            "jira.update_plan_atlassian_team": self._update_plan_atlassian_team,
            "jira.remove_atlassian_team_from_plan": self._remove_atlassian_team_from_plan,
            "jira.create_plan_only_team": self._create_plan_only_team,
            "jira.get_plan_only_team": self._get_plan_only_team,
            "jira.update_plan_only_team": self._update_plan_only_team,
            "jira.delete_plan_only_team": self._delete_plan_only_team,
            "jira.archive_issues_by_jql": self._archive_issues_by_jql,
            "jira.export_archived_issues": self._export_archived_issues,
            "jira.get_issue_limit_report": self._get_issue_limit_report,
            "jira.get_issue_adf_limit_report": self._get_issue_adf_limit_report,
            "jira.bulk_delete_worklogs": self._bulk_delete_worklogs,
            "jira.bulk_move_worklogs": self._bulk_move_worklogs,
            "jira.bulk_set_issues_properties": self._bulk_set_issues_properties,
            "jira.bulk_set_issue_properties_by_issue": self._bulk_set_issue_properties_by_issue,
            "jira.bulk_set_issue_property": self._bulk_set_issue_property,
            "jira.bulk_delete_issue_property": self._bulk_delete_issue_property,
            "jira.bulk_move_issues": self._bulk_move_issues,
            "jira.bulk_edit_dashboards": self._bulk_edit_dashboards,
            "jira.start_agent_sessions_batch": self._start_agent_sessions_batch,
            "jira.start_agent_sessions_uniform": self._start_agent_sessions_uniform,
            "jira.list_invalid_jql_searches": self._list_invalid_jql_searches,
            "jira.convert_jql_user_identifiers": self._convert_jql_user_identifiers,
            "jira.sanitize_jql": self._sanitize_jql,
            "jira.list_board_projects_full": self._list_board_projects_full,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "jira.get_myself", credentials)

    # -- HTTP / auth ----------------------------------------------------------

    def _http(
        self, credentials: dict, api: str = _PLATFORM_API
    ) -> tuple[HTTPClient, dict, Optional[tuple]]:
        """Return (client, headers, auth) for the configured credential shape.

        ``api`` selects the REST root: the platform API by default, or the
        Jira Software agile roots for board, sprint and epic capabilities."""
        token = credentials.get("access_token")
        if token:
            cloud_id = credentials.get("cloud_id")
            if not cloud_id:
                raise ExecutionError(
                    BAD_REQUEST,
                    "OAuth credentials require cloud_id "
                    "(resolve via /oauth/token/accessible-resources)",
                )
            base = f"https://api.atlassian.com/ex/jira/{cloud_id}{api}"
            headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
            return self._http_factory(base), headers, None

        email = credentials.get("email")
        api_token = credentials.get("api_token")
        site = credentials.get("site")
        if email and api_token and site:
            base = f"https://{site}.atlassian.net{api}"
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
            return self._http_factory(base), headers, (email, api_token)

        raise ExecutionError(
            BAD_REQUEST,
            "credentials must provide either {access_token, cloud_id} "
            "or {email, api_token, site}",
        )

    # -- Capabilities ---------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query: dict[str, str] = {
            "startAt": str(max(0, int(params.get("start_at", 0) or 0))),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100)),
        }
        if params.get("query"):
            query["query"] = str(params["query"])
        if params.get("order_by"):
            query["orderBy"] = str(params["order_by"])
        payload = http.get_json(
            "/project/search", params=query, headers=headers, auth=auth
        )
        return {
            "projects": payload.get("values", []),
            "is_last": payload.get("isLast"),
            "total": payload.get("total"),
            "next_start_at": _next_start_at(payload),
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/project/{_seg(project)}",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"project": payload}

    def _search_issues(self, params: dict, credentials: dict) -> dict:
        jql = _required(params, "jql")
        http, headers, auth = self._http(credentials)
        body: dict[str, Any] = {
            "jql": jql,
            "maxResults": _clamp(params.get("max_results", 50), 1, 100),
        }
        if params.get("next_page_token"):
            body["nextPageToken"] = str(params["next_page_token"])
        if params.get("fields"):
            body["fields"] = (
                params["fields"]
                if isinstance(params["fields"], list)
                else [str(params["fields"])]
            )
        if params.get("expand"):
            body["expand"] = _csv(params["expand"])
        payload = http.post_json("/search/jql", json=body, headers=headers, auth=auth)
        return {
            "issues": [_annotate_priority(i) for i in payload.get("issues", [])],
            "next_page_token": payload.get("nextPageToken"),
            "is_last": payload.get("isLast"),
        }

    def _get_issue(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/issue/{_seg(issue)}",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"issue": _annotate_priority(payload)}

    def _create_issue(self, params: dict, credentials: dict) -> dict:
        fields = _issue_fields(params)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issue", json={"fields": fields}, headers=headers, auth=auth
        )
        return {"issue": payload}

    def _update_issue(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)

        fields: dict[str, Any] = {}
        if params.get("summary") is not None:
            fields["summary"] = params["summary"]
        if params.get("description") is not None:
            fields["description"] = _to_adf(params["description"])
        if params.get("assignee_account_id") is not None:
            fields["assignee"] = (
                {"accountId": str(params["assignee_account_id"])}
                if params["assignee_account_id"]
                else None
            )
        if params.get("priority") is not None:
            fields["priority"] = {"name": str(params["priority"])}
        if params.get("labels") is not None:
            fields["labels"] = [str(label) for label in params["labels"]]
        if params.get("due_date") is not None:
            fields["duedate"] = params["due_date"]
        if params.get("custom_fields"):
            fields.update(params["custom_fields"])

        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "update_issue requires at least one field"
            )

        resp = http.request(
            "PUT",
            f"/issue/{_seg(issue)}",
            json={"fields": fields},
            headers=headers,
            auth=auth,
        )
        body = resp.json() if resp.content else {}
        return {"issue_id_or_key": issue, "response": body}

    def _transition_issue(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        transition_id = _required(params, "transition_id")
        http, headers, auth = self._http(credentials)
        body: dict[str, Any] = {"transition": {"id": str(transition_id)}}
        if params.get("comment"):
            body["update"] = {
                "comment": [{"add": {"body": _to_adf(params["comment"])}}]
            }
        if params.get("fields"):
            body["fields"] = params["fields"]
        resp = http.request(
            "POST",
            f"/issue/{_seg(issue)}/transitions",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {
            "issue_id_or_key": issue,
            "transition_id": str(transition_id),
            "status_code": resp.status_code,
        }

    def _list_transitions(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{_seg(issue)}/transitions", headers=headers, auth=auth
        )
        return {"transitions": payload.get("transitions", [])}

    def _list_issue_types(self, params: dict, credentials: dict) -> dict:
        project = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project)}",
            params={"expand": "issueTypes"},
            headers=headers,
            auth=auth,
        )
        return {"issue_types": payload.get("issueTypes", [])}

    def _add_comment(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        body = _required(params, "body")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/issue/{_seg(issue)}/comment",
            json={"body": _to_adf(body)},
            headers=headers,
            auth=auth,
        )
        return {"comment": payload}

    # ---- Auth / discovery --------------------------------------------------

    def _get_myself(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/myself", headers=headers, auth=auth)
        return {"user": payload}

    def _list_accessible_resources(self, params: dict, credentials: dict) -> dict:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "access_token required for accessible-resources"
            )
        client = self._http_factory("https://api.atlassian.com")
        payload = client.get_json(
            "/oauth/token/accessible-resources",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            },
        )
        return {"resources": payload if isinstance(payload, list) else []}

    # ---- Projects ----------------------------------------------------------

    def _list_project_components(self, params: dict, credentials: dict) -> dict:
        project = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project)}/components", headers=headers, auth=auth
        )
        return {"components": payload if isinstance(payload, list) else []}

    def _list_project_versions(self, params: dict, credentials: dict) -> dict:
        project = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project)}/versions", headers=headers, auth=auth
        )
        return {"versions": payload if isinstance(payload, list) else []}

    # ---- Issue mutations ---------------------------------------------------

    def _delete_issue(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        query: dict = {}
        if params.get("delete_subtasks") is not None:
            query["deleteSubtasks"] = "true" if params["delete_subtasks"] else "false"
        http.request(
            "DELETE",
            f"/issue/{_seg(issue)}",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"deleted_issue": issue}

    def _assign_issue(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        account_id = params.get("account_id", "")
        body = {"accountId": account_id if account_id else None}
        http.request(
            "PUT",
            f"/issue/{_seg(issue)}/assignee",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"issue_id_or_key": issue, "account_id": account_id}

    # ---- Metadata ----------------------------------------------------------

    def _list_priorities(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/priority", headers=headers, auth=auth)
        return {"priorities": payload if isinstance(payload, list) else []}

    def _list_statuses(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        project = params.get("project_id_or_key")
        if project:
            payload = http.get_json(
                f"/project/{_seg(project)}/statuses", headers=headers, auth=auth
            )
        else:
            payload = http.get_json("/status", headers=headers, auth=auth)
        return {"statuses": payload if isinstance(payload, list) else []}

    def _list_issue_link_types(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/issueLinkType", headers=headers, auth=auth)
        return {"issue_link_types": payload.get("issueLinkTypes", [])}

    def _list_fields(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/field", headers=headers, auth=auth)
        return {"fields": payload if isinstance(payload, list) else []}

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = {
            "startAt": str(max(0, int(params.get("start_at", 0) or 0))),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100)),
        }
        payload = http.get_json("/label", params=query, headers=headers, auth=auth)
        return {
            "labels": payload.get("values", []),
            "is_last": payload.get("isLast"),
            "total": payload.get("total"),
        }

    def _search_users(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query: dict = {
            "startAt": str(max(0, int(params.get("start_at", 0) or 0))),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100)),
        }
        for src, dst in (
            ("query", "query"),
            ("account_id", "accountId"),
            ("project", "project"),
            ("issue_key", "issueKey"),
        ):
            if params.get(src):
                query[dst] = str(params[src])
        # /user/search needs at least one of query/accountId/etc.
        if "query" not in query and "accountId" not in query:
            payload = http.get_json(
                "/users/search", params=query, headers=headers, auth=auth
            )
        else:
            payload = http.get_json(
                "/user/search", params=query, headers=headers, auth=auth
            )
        return {"users": payload if isinstance(payload, list) else []}

    # ---- Comments ----------------------------------------------------------

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        query = {
            "startAt": str(max(0, int(params.get("start_at", 0) or 0))),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100)),
        }
        if params.get("order_by"):
            query["orderBy"] = str(params["order_by"])
        payload = http.get_json(
            f"/issue/{_seg(issue)}/comment",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {
            "comments": payload.get("comments", []),
            "total": payload.get("total"),
            "is_last": payload.get("isLast"),
        }

    def _get_comment(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        comment_id = _required(params, "comment_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{_seg(issue)}/comment/{_seg(comment_id)}",
            headers=headers,
            auth=auth,
        )
        return {"comment": payload}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        comment_id = _required(params, "comment_id")
        body = _required(params, "body")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/issue/{_seg(issue)}/comment/{_seg(comment_id)}",
            json={"body": _to_adf(body)},
            headers=headers,
            auth=auth,
        )
        return {"comment": resp.json() if resp.content else {}}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        comment_id = _required(params, "comment_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issue/{_seg(issue)}/comment/{_seg(comment_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_comment_id": comment_id}

    # ---- Watchers ----------------------------------------------------------

    def _list_watchers(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{_seg(issue)}/watchers", headers=headers, auth=auth
        )
        return {"watchers": payload}

    def _add_watcher(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        http.post_json(
            f"/issue/{_seg(issue)}/watchers",
            json=str(account_id),
            headers=headers,
            auth=auth,
        )
        return {"issue_id_or_key": issue, "account_id": account_id}

    def _remove_watcher(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issue/{_seg(issue)}/watchers",
            params={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"issue_id_or_key": issue, "account_id": account_id}

    # ---- Worklogs ----------------------------------------------------------

    def _list_worklogs(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        query = {
            "startAt": str(max(0, int(params.get("start_at", 0) or 0))),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100)),
        }
        payload = http.get_json(
            f"/issue/{_seg(issue)}/worklog", params=query, headers=headers, auth=auth
        )
        return {
            "worklogs": payload.get("worklogs", []),
            "total": payload.get("total"),
        }

    def _create_worklog(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        body: dict = {}
        if params.get("time_spent_seconds") is not None:
            body["timeSpentSeconds"] = int(params["time_spent_seconds"])
        elif params.get("time_spent"):
            body["timeSpent"] = str(params["time_spent"])
        else:
            raise ExecutionError(
                BAD_REQUEST, "time_spent or time_spent_seconds is required"
            )
        if params.get("comment"):
            body["comment"] = _to_adf(params["comment"])
        if params.get("started"):
            body["started"] = params["started"]
        if params.get("visibility"):
            body["visibility"] = params["visibility"]
        payload = http.post_json(
            f"/issue/{_seg(issue)}/worklog", json=body, headers=headers, auth=auth
        )
        return {"worklog": payload}

    def _update_worklog(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        worklog_id = _required(params, "worklog_id")
        http, headers, auth = self._http(credentials)
        body: dict = {}
        if params.get("time_spent_seconds") is not None:
            body["timeSpentSeconds"] = int(params["time_spent_seconds"])
        if params.get("comment"):
            body["comment"] = _to_adf(params["comment"])
        if params.get("started"):
            body["started"] = params["started"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_worklog requires at least one field"
            )
        resp = http.request(
            "PUT",
            f"/issue/{_seg(issue)}/worklog/{_seg(worklog_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"worklog": resp.json() if resp.content else {}}

    def _delete_worklog(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        worklog_id = _required(params, "worklog_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issue/{_seg(issue)}/worklog/{_seg(worklog_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_worklog_id": worklog_id}

    # ---- Issue links -------------------------------------------------------

    def _create_issue_link(self, params: dict, credentials: dict) -> dict:
        type_name = _required(params, "type_name")
        inward = _required(params, "inward_issue_key")
        outward = _required(params, "outward_issue_key")
        http, headers, auth = self._http(credentials)
        body: dict = {
            "type": {"name": str(type_name)},
            "inwardIssue": {"key": str(inward)},
            "outwardIssue": {"key": str(outward)},
        }
        if params.get("comment"):
            body["comment"] = {"body": _to_adf(params["comment"])}
        http.post_json("/issueLink", json=body, headers=headers, auth=auth)
        return {"linked": True, "type_name": str(type_name)}

    def _delete_issue_link(self, params: dict, credentials: dict) -> dict:
        link_id = _required(params, "link_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/issueLink/{_seg(link_id)}", headers=headers, auth=auth
        )
        return {"deleted_link_id": link_id}

    # ---- Attachments -------------------------------------------------------

    def _list_attachments(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{_seg(issue)}",
            params={"fields": "attachment"},
            headers=headers,
            auth=auth,
        )
        attachments = (payload.get("fields") or {}).get("attachment", [])
        return {"attachments": attachments}

    def _add_attachment(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        content = _decode_base64(_required(params, "file"), "file")
        if len(content) > _MAX_ATTACHMENT_BYTES:
            raise ExecutionError(
                BAD_REQUEST, f"file exceeds {_MAX_ATTACHMENT_BYTES} bytes"
            )
        filename = str(params.get("filename") or "attachment")
        content_type = str(params.get("content_type") or "application/octet-stream")
        http, headers, auth = self._http(credentials)
        upload_headers = dict(headers)
        upload_headers["X-Atlassian-Token"] = "no-check"
        # requests sets multipart/form-data with its boundary when files= is passed.
        upload_headers.pop("Content-Type", None)
        resp = http.request(
            "POST",
            f"/issue/{_seg(issue)}/attachments",
            files={"file": (filename, content, content_type)},
            headers=upload_headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"attachments": payload if isinstance(payload, list) else []}

    def _delete_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = _required(params, "attachment_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/attachment/{_seg(attachment_id)}", headers=headers, auth=auth
        )
        return {"deleted_attachment_id": attachment_id}

    def _get_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = _seg(_required(params, "attachment_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/attachment/{attachment_id}", headers=headers, auth=auth
        )
        return {"attachment": payload}

    def _get_attachment_content(self, params: dict, credentials: dict) -> dict:
        attachment_id = _required(params, "attachment_id")
        http, headers, auth = self._http(credentials)
        meta = http.get_json(
            f"/attachment/{_seg(attachment_id)}", headers=headers, auth=auth
        )
        if int(meta.get("size") or 0) > _MAX_ATTACHMENT_BYTES:
            raise ExecutionError(
                BAD_REQUEST,
                f"attachment is {meta['size']} bytes; the limit is "
                f"{_MAX_ATTACHMENT_BYTES}",
            )
        resp = http.request(
            "GET",
            f"/attachment/content/{_seg(attachment_id)}",
            params={"redirect": "false"},
            headers={**headers, "Accept": "*/*"},
            auth=auth,
        )
        data = _capped_bytes(resp.content)
        return {
            "attachment_id": str(attachment_id),
            "filename": meta.get("filename"),
            "mime_type": meta.get("mimeType"),
            "size": len(data),
            "content_base64": base64.b64encode(data).decode("ascii"),
        }

    def _get_attachment_thumbnail(self, params: dict, credentials: dict) -> dict:
        attachment_id = _required(params, "attachment_id")
        query = {"redirect": "false"}
        _query_flags(
            params,
            (
                ("width", "width"),
                ("height", "height"),
                ("fallback_to_default", "fallbackToDefault"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "GET",
            f"/attachment/thumbnail/{_seg(attachment_id)}",
            params=query,
            headers={**headers, "Accept": "*/*"},
            auth=auth,
        )
        data = _capped_bytes(resp.content)
        return {
            "attachment_id": str(attachment_id),
            "mime_type": resp.headers.get("Content-Type"),
            "size": len(data),
            "content_base64": base64.b64encode(data).decode("ascii"),
        }

    def _get_attachment_settings(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/attachment/meta", headers=headers, auth=auth)
        return {"settings": payload}

    def _list_attachment_archive_entries(self, params: dict, credentials: dict) -> dict:
        attachment_id = _seg(_required(params, "attachment_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/attachment/{attachment_id}/expand/human", headers=headers, auth=auth
        )
        return {
            "entries": payload.get("entries", []),
            "total_entry_count": payload.get("totalEntryCount"),
            "name": payload.get("name"),
            "media_type": payload.get("mediaType"),
        }

    # ---- Issue metadata, history and search helpers ------------------------

    def _get_create_issue_types(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/createmeta/{project}/issuetypes",
            params=_page_query(params),
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "issue_types", "issueTypes")

    def _get_create_fields(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        issue_type_id = _seg(_required(params, "issue_type_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/createmeta/{project}/issuetypes/{issue_type_id}",
            params=_page_query(params),
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "fields", "results")

    def _get_edit_meta(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/issue/{issue}/editmeta", headers=headers, auth=auth)
        return {"fields": payload.get("fields", {})}

    def _list_changelogs(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{issue}/changelog",
            params=_page_query(params),
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "changelogs")

    def _bulk_fetch_issues(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        http, headers, auth = self._http(credentials)
        body: dict[str, Any] = {"issueIdsOrKeys": issues}
        if params.get("fields"):
            body["fields"] = _str_list(params["fields"])
        if params.get("expand"):
            body["expand"] = _str_list(params["expand"])
        if params.get("properties"):
            body["properties"] = _str_list(params["properties"])
        payload = http.post_json(
            "/issue/bulkfetch", json=body, headers=headers, auth=auth
        )
        return {
            "issues": [_annotate_priority(i) for i in payload.get("issues", [])],
            "issue_errors": payload.get("issueErrors", []),
        }

    def _count_issues(self, params: dict, credentials: dict) -> dict:
        jql = _required(params, "jql")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/search/approximate-count",
            json={"jql": str(jql)},
            headers=headers,
            auth=auth,
        )
        return {"count": payload.get("count")}

    def _get_issue_picker_suggestions(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _query_flags(
            params,
            (
                ("query", "query"),
                ("current_jql", "currentJQL"),
                ("current_issue_key", "currentIssueKey"),
                ("current_project_id", "currentProjectId"),
                ("show_subtasks", "showSubTasks"),
                ("show_subtask_parent", "showSubTaskParent"),
            ),
            {},
        )
        payload = http.get_json(
            "/issue/picker", params=query or None, headers=headers, auth=auth
        )
        return {"sections": payload.get("sections", [])}

    def _match_issues_jql(self, params: dict, credentials: dict) -> dict:
        issue_ids = [int(i) for i in _required_list(params, "issue_ids")]
        jqls = _required_list(params, "jqls")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/jql/match",
            json={"issueIds": issue_ids, "jqls": jqls},
            headers=headers,
            auth=auth,
        )
        return {"matches": payload.get("matches", [])}

    # ---- Issue mutations (extended) ----------------------------------------

    def _bulk_create_issues(self, params: dict, credentials: dict) -> dict:
        items = params.get("issues")
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: issues")
        if len(items) > 50:
            raise ExecutionError(BAD_REQUEST, "bulk_create_issues accepts 50 issues")
        updates = []
        for item in items:
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each issue must be an object")
            updates.append({"fields": _issue_fields(item)})
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issue/bulk",
            json={"issueUpdates": updates},
            headers=headers,
            auth=auth,
        )
        return {
            "issues": payload.get("issues", []),
            "errors": payload.get("errors", []),
        }

    def _notify_issue(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        to: dict[str, Any] = {}
        for src, dst in (
            ("notify_reporter", "reporter"),
            ("notify_assignee", "assignee"),
            ("notify_watchers", "watchers"),
            ("notify_voters", "voters"),
        ):
            if params.get(src) is not None:
                to[dst] = bool(params[src])
        if params.get("account_ids"):
            to["users"] = [{"accountId": a} for a in _str_list(params["account_ids"])]
        if params.get("group_ids"):
            to["groupIds"] = _str_list(params["group_ids"])
        if not to:
            raise ExecutionError(BAD_REQUEST, "notify_issue requires a recipient")
        body: dict[str, Any] = {"to": to}
        _optional(
            params,
            (
                ("subject", "subject"),
                ("text_body", "textBody"),
                ("html_body", "htmlBody"),
            ),
            body,
        )
        http.request(
            "POST",
            f"/issue/{_seg(issue)}/notify",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"issue_id_or_key": issue, "notified": True}

    def _archive_issues(self, params: dict, credentials: dict) -> dict:
        return self._set_archived(params, credentials, "/issue/archive")

    def _unarchive_issues(self, params: dict, credentials: dict) -> dict:
        return self._set_archived(params, credentials, "/issue/unarchive")

    def _set_archived(self, params: dict, credentials: dict, path: str) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            path,
            json={"issueIdsOrKeys": issues},
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {
            "updated_count": payload.get("numberOfIssuesUpdated"),
            "errors": payload.get("errors", {}),
        }

    # ---- Votes -------------------------------------------------------------

    def _get_votes(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/issue/{issue}/votes", headers=headers, auth=auth)
        return {"votes": payload}

    def _add_vote(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        http.request("POST", f"/issue/{_seg(issue)}/votes", headers=headers, auth=auth)
        return {"issue_id_or_key": issue, "voted": True}

    def _remove_vote(self, params: dict, credentials: dict) -> dict:
        issue = _required(params, "issue_id_or_key")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/issue/{_seg(issue)}/votes", headers=headers, auth=auth
        )
        return {"issue_id_or_key": issue, "voted": False}

    # ---- Remote links ------------------------------------------------------

    def _list_remote_links(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        http, headers, auth = self._http(credentials)
        query = _optional(params, (("global_id", "globalId"),))
        payload = http.get_json(
            f"/issue/{issue}/remotelink",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        if isinstance(payload, dict):
            payload = [payload]
        return {"remote_links": payload if isinstance(payload, list) else []}

    def _get_remote_link(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        link_id = _seg(_required(params, "link_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{issue}/remotelink/{link_id}", headers=headers, auth=auth
        )
        return {"remote_link": payload}

    def _create_remote_link(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        body = _remote_link_body(params)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/issue/{issue}/remotelink", json=body, headers=headers, auth=auth
        )
        return {"remote_link": payload}

    def _update_remote_link(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        link_id = _required(params, "link_id")
        body = _remote_link_body(params)
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issue/{issue}/remotelink/{_seg(link_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_link_id": link_id}

    def _delete_remote_link(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        link_id = params.get("link_id")
        global_id = params.get("global_id")
        http, headers, auth = self._http(credentials)
        if link_id:
            http.request(
                "DELETE",
                f"/issue/{issue}/remotelink/{_seg(link_id)}",
                headers=headers,
                auth=auth,
            )
            return {"deleted_link_id": link_id}
        if global_id:
            http.request(
                "DELETE",
                f"/issue/{issue}/remotelink",
                params={"globalId": str(global_id)},
                headers=headers,
                auth=auth,
            )
            return {"deleted_global_id": global_id}
        raise ExecutionError(BAD_REQUEST, "link_id or global_id is required")

    # ---- Issue links (extended) --------------------------------------------

    def _get_issue_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(_required(params, "link_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/issueLink/{link_id}", headers=headers, auth=auth)
        return {"issue_link": payload}

    def _get_issue_link_type(self, params: dict, credentials: dict) -> dict:
        type_id = _seg(_required(params, "issue_link_type_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/issueLinkType/{type_id}", headers=headers, auth=auth)
        return {"issue_link_type": payload}

    # ---- Entity properties -------------------------------------------------

    def _list_issue_property_keys(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        return self._property_keys(credentials, f"/issue/{issue}/properties")

    def _get_issue_property(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        key = _seg(_required(params, "property_key"))
        return self._property_get(credentials, f"/issue/{issue}/properties/{key}")

    def _set_issue_property(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        key = _required(params, "property_key")
        return self._property_set(
            params, credentials, f"/issue/{issue}/properties/{_seg(key)}", key
        )

    def _delete_issue_property(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"/issue/{issue}/properties/{_seg(key)}", key
        )

    def _property_keys(
        self, credentials: dict, path: str, api: str = _PLATFORM_API
    ) -> dict:
        http, headers, auth = self._http(credentials, api)
        payload = http.get_json(path, headers=headers, auth=auth)
        return {"keys": [k.get("key") for k in payload.get("keys", [])]}

    def _property_get(
        self, credentials: dict, path: str, api: str = _PLATFORM_API
    ) -> dict:
        http, headers, auth = self._http(credentials, api)
        payload = http.get_json(path, headers=headers, auth=auth)
        return {"key": payload.get("key"), "value": payload.get("value")}

    def _property_set(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        api: str = _PLATFORM_API,
    ) -> dict:
        if "value" not in params or params["value"] is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: value")
        http, headers, auth = self._http(credentials, api)
        http.request("PUT", path, json=params["value"], headers=headers, auth=auth)
        return {"key": key, "value": params["value"]}

    def _property_delete(
        self, credentials: dict, path: str, key: str, api: str = _PLATFORM_API
    ) -> dict:
        http, headers, auth = self._http(credentials, api)
        http.request("DELETE", path, headers=headers, auth=auth)
        return {"deleted_key": key}

    # ---- Comments and worklogs (extended) ----------------------------------

    def _get_comments_by_ids(self, params: dict, credentials: dict) -> dict:
        ids = [int(i) for i in _required_list(params, "comment_ids")]
        http, headers, auth = self._http(credentials)
        query = _optional(params, (("expand", "expand"),))
        if "expand" in query:
            query["expand"] = _csv(query["expand"])
        payload = http.post_json(
            "/comment/list",
            json={"ids": ids},
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "comments")

    def _get_worklog(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        worklog_id = _seg(_required(params, "worklog_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issue/{issue}/worklog/{worklog_id}", headers=headers, auth=auth
        )
        return {"worklog": payload}

    def _list_updated_worklogs(self, params: dict, credentials: dict) -> dict:
        return self._changed_worklogs(params, credentials, "/worklog/updated")

    def _list_deleted_worklogs(self, params: dict, credentials: dict) -> dict:
        return self._changed_worklogs(params, credentials, "/worklog/deleted")

    def _changed_worklogs(self, params: dict, credentials: dict, path: str) -> dict:
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("since") is not None:
            query["since"] = str(int(params["since"]))
        payload = http.get_json(path, params=query or None, headers=headers, auth=auth)
        last_page = payload.get("lastPage")
        return {
            "worklogs": payload.get("values", []),
            "since": payload.get("since"),
            "until": payload.get("until"),
            "last_page": last_page,
            "next_since": None if last_page else payload.get("until"),
        }

    def _get_worklogs_by_ids(self, params: dict, credentials: dict) -> dict:
        ids = [int(i) for i in _required_list(params, "worklog_ids")]
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/worklog/list", json={"ids": ids}, headers=headers, auth=auth
        )
        return {"worklogs": payload if isinstance(payload, list) else []}

    # ---- Bulk issue operations ---------------------------------------------

    def _get_bulk_transitions(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        http, headers, auth = self._http(credentials)
        query = {"issueIdsOrKeys": ",".join(issues)}
        _optional(
            params,
            (("starting_after", "startingAfter"), ("ending_before", "endingBefore")),
            query,
        )
        payload = http.get_json(
            "/bulk/issues/transition", params=query, headers=headers, auth=auth
        )
        return {
            "available_transitions": payload.get("availableTransitions", []),
            "starting_after": payload.get("startingAfter"),
            "ending_before": payload.get("endingBefore"),
        }

    def _get_bulk_editable_fields(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        http, headers, auth = self._http(credentials)
        query = {"issueIdsOrKeys": ",".join(issues)}
        _optional(
            params,
            (
                ("search_text", "searchText"),
                ("starting_after", "startingAfter"),
                ("ending_before", "endingBefore"),
            ),
            query,
        )
        payload = http.get_json(
            "/bulk/issues/fields", params=query, headers=headers, auth=auth
        )
        return {
            "fields": payload.get("fields", []),
            "starting_after": payload.get("startingAfter"),
            "ending_before": payload.get("endingBefore"),
        }

    def _bulk_transition_issues(self, params: dict, credentials: dict) -> dict:
        groups = params.get("transitions")
        if not isinstance(groups, list) or not groups:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: transitions")
        inputs = []
        for group in groups:
            if not isinstance(group, dict):
                raise ExecutionError(BAD_REQUEST, "each transition must be an object")
            inputs.append(
                {
                    "selectedIssueIdsOrKeys": _required_list(
                        group, "issue_ids_or_keys"
                    ),
                    "transitionId": str(_required(group, "transition_id")),
                }
            )
        body: dict[str, Any] = {"bulkTransitionInputs": inputs}
        if params.get("send_notification") is not None:
            body["sendBulkNotification"] = bool(params["send_notification"])
        return self._submit_bulk(credentials, "/bulk/issues/transition", body)

    def _bulk_watch_issues(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        return self._submit_bulk(
            credentials, "/bulk/issues/watch", {"selectedIssueIdsOrKeys": issues}
        )

    def _bulk_unwatch_issues(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        return self._submit_bulk(
            credentials, "/bulk/issues/unwatch", {"selectedIssueIdsOrKeys": issues}
        )

    def _bulk_delete_issues(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        body: dict[str, Any] = {"selectedIssueIdsOrKeys": issues}
        if params.get("send_notification") is not None:
            body["sendBulkNotification"] = bool(params["send_notification"])
        return self._submit_bulk(credentials, "/bulk/issues/delete", body)

    def _submit_bulk(self, credentials: dict, path: str, body: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.post_json(path, json=body, headers=headers, auth=auth)
        return {"task_id": (payload or {}).get("taskId")}

    def _get_bulk_operation_progress(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(_required(params, "task_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/bulk/queue/{task_id}", headers=headers, auth=auth)
        return {"progress": payload}

    def _get_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(_required(params, "task_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/task/{task_id}", headers=headers, auth=auth)
        return {"task": payload}

    def _cancel_task(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "POST", f"/task/{_seg(task_id)}/cancel", headers=headers, auth=auth
        )
        return {"cancelled_task_id": task_id}

    def _list_changelogs_by_ids(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        ids = [int(i) for i in _required_list(params, "changelog_ids")]
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/issue/{issue}/changelog/list",
            json={"changelogIds": ids},
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "changelogs", "histories")

    def _bulk_fetch_changelogs(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        body: dict[str, Any] = {
            "issueIdsOrKeys": issues,
            "maxResults": _clamp(params.get("max_results", 100), 1, 1000),
        }
        if params.get("field_ids"):
            body["fieldIds"] = _str_list(params["field_ids"])
        if params.get("next_page_token"):
            body["nextPageToken"] = str(params["next_page_token"])
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/changelog/bulkfetch", json=body, headers=headers, auth=auth
        )
        return {
            "issue_changelogs": payload.get("issueChangeLogs", []),
            "next_page_token": payload.get("nextPageToken"),
        }

    def _get_watching_status(self, params: dict, credentials: dict) -> dict:
        ids = _required_list(params, "issue_ids")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issue/watching", json={"issueIds": ids}, headers=headers, auth=auth
        )
        return {"issues_is_watching": payload.get("issuesIsWatching", {})}

    def _bulk_edit_issues(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issue_ids_or_keys")
        actions = _required_list(params, "selected_actions")
        edited = params.get("edited_fields_input")
        if not isinstance(edited, dict) or not edited:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: edited_fields_input"
            )
        body: dict[str, Any] = {
            "selectedIssueIdsOrKeys": issues,
            "selectedActions": actions,
            "editedFieldsInput": edited,
        }
        if params.get("send_notification") is not None:
            body["sendBulkNotification"] = bool(params["send_notification"])
        return self._submit_bulk(credentials, "/bulk/issues/fields", body)

    # ---- Comment and worklog properties ------------------------------------

    def _list_comment_property_keys(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(_required(params, "comment_id"))
        return self._property_keys(credentials, f"/comment/{comment_id}/properties")

    def _get_comment_property(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(_required(params, "comment_id"))
        key = _seg(_required(params, "property_key"))
        return self._property_get(
            credentials, f"/comment/{comment_id}/properties/{key}"
        )

    def _set_comment_property(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(_required(params, "comment_id"))
        key = _required(params, "property_key")
        return self._property_set(
            params, credentials, f"/comment/{comment_id}/properties/{_seg(key)}", key
        )

    def _delete_comment_property(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(_required(params, "comment_id"))
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"/comment/{comment_id}/properties/{_seg(key)}", key
        )

    def _worklog_path(self, params: dict) -> str:
        issue = _seg(_required(params, "issue_id_or_key"))
        worklog_id = _seg(_required(params, "worklog_id"))
        return f"/issue/{issue}/worklog/{worklog_id}/properties"

    def _list_worklog_property_keys(self, params: dict, credentials: dict) -> dict:
        return self._property_keys(credentials, self._worklog_path(params))

    def _get_worklog_property(self, params: dict, credentials: dict) -> dict:
        key = _seg(_required(params, "property_key"))
        return self._property_get(credentials, f"{self._worklog_path(params)}/{key}")

    def _set_worklog_property(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "property_key")
        return self._property_set(
            params, credentials, f"{self._worklog_path(params)}/{_seg(key)}", key
        )

    def _delete_worklog_property(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"{self._worklog_path(params)}/{_seg(key)}", key
        )

    # ---- Issue link types (admin) ------------------------------------------

    def _create_issue_link_type(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": str(_required(params, "name")),
            "inward": str(_required(params, "inward")),
            "outward": str(_required(params, "outward")),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issueLinkType", json=body, headers=headers, auth=auth
        )
        return {"issue_link_type": payload}

    def _update_issue_link_type(self, params: dict, credentials: dict) -> dict:
        type_id = _seg(_required(params, "issue_link_type_id"))
        body = _optional(
            params, (("name", "name"), ("inward", "inward"), ("outward", "outward"))
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_issue_link_type requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/issueLinkType/{type_id}", json=body, headers=headers, auth=auth
        )
        return {"issue_link_type": _resp_json(resp)}

    def _delete_issue_link_type(self, params: dict, credentials: dict) -> dict:
        type_id = _required(params, "issue_link_type_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/issueLinkType/{_seg(type_id)}", headers=headers, auth=auth
        )
        return {"deleted_issue_link_type_id": type_id}

    # ---- JQL and expressions -----------------------------------------------

    def _get_jql_autocomplete_data(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        body: dict[str, Any] = {}
        if params.get("project_ids"):
            body["projectIds"] = [int(p) for p in _str_list(params["project_ids"])]
        if params.get("include_collapsed_fields") is not None:
            body["includeCollapsedFields"] = bool(params["include_collapsed_fields"])
        payload = http.post_json(
            "/jql/autocompletedata", json=body, headers=headers, auth=auth
        )
        return {
            "visible_field_names": payload.get("visibleFieldNames", []),
            "visible_function_names": payload.get("visibleFunctionNames", []),
            "jql_reserved_words": payload.get("jqlReservedWords", []),
        }

    def _get_jql_field_suggestions(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _query_flags(
            params,
            (
                ("field_name", "fieldName"),
                ("field_value", "fieldValue"),
                ("predicate_name", "predicateName"),
                ("predicate_value", "predicateValue"),
            ),
            {},
        )
        payload = http.get_json(
            "/jql/autocompletedata/suggestions",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"results": payload.get("results", [])}

    def _parse_jql(self, params: dict, credentials: dict) -> dict:
        queries = _required_list(params, "queries")
        validation = str(params.get("validation") or "strict")
        if validation not in ("strict", "warn", "none"):
            raise ExecutionError(BAD_REQUEST, f"unsupported validation: {validation}")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/jql/parse",
            json={"queries": queries},
            params={"validation": validation},
            headers=headers,
            auth=auth,
        )
        return {"queries": payload.get("queries", [])}

    def _evaluate_jira_expression(self, params: dict, credentials: dict) -> dict:
        expression = _required(params, "expression")
        body: dict[str, Any] = {"expression": str(expression)}
        if params.get("context"):
            body["context"] = params["context"]
        http, headers, auth = self._http(credentials)
        query = _optional(params, (("expand", "expand"),))
        payload = http.post_json(
            "/expression/evaluate",
            json=body,
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"value": payload.get("value"), "meta": payload.get("meta")}

    def _analyse_jira_expressions(self, params: dict, credentials: dict) -> dict:
        expressions = _required_list(params, "expressions")
        check = str(params.get("check") or "syntax")
        if check not in ("syntax", "type", "complexity"):
            raise ExecutionError(BAD_REQUEST, f"unsupported check: {check}")
        body: dict[str, Any] = {"expressions": expressions}
        if params.get("context_variables"):
            body["contextVariables"] = params["context_variables"]
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/expression/analyse",
            json=body,
            params={"check": check},
            headers=headers,
            auth=auth,
        )
        return {"results": payload.get("results", [])}

    # ---- Permissions and instance info -------------------------------------

    def _get_my_permissions(self, params: dict, credentials: dict) -> dict:
        permissions = _required_list(params, "permissions")
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = {"permissions": ",".join(permissions)}
        _query_flags(
            params,
            (
                ("project_key", "projectKey"),
                ("project_id", "projectId"),
                ("issue_key", "issueKey"),
                ("issue_id", "issueId"),
            ),
            query,
        )
        payload = http.get_json(
            "/mypermissions", params=query, headers=headers, auth=auth
        )
        return {"permissions": payload.get("permissions", {})}

    def _list_permitted_projects(self, params: dict, credentials: dict) -> dict:
        permissions = _required_list(params, "permissions")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/permissions/project",
            json={"permissions": permissions},
            headers=headers,
            auth=auth,
        )
        return {"projects": payload.get("projects", [])}

    def _check_permissions(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("global_permissions"):
            body["globalPermissions"] = _str_list(params["global_permissions"])
        checks = []
        for item in params.get("project_permissions") or []:
            if not isinstance(item, dict):
                raise ExecutionError(
                    BAD_REQUEST, "project_permissions entries must be objects"
                )
            check: dict[str, Any] = {
                "permissions": _required_list(item, "permissions"),
            }
            if item.get("project_ids"):
                check["projects"] = [int(p) for p in _str_list(item["project_ids"])]
            if item.get("issue_ids"):
                check["issues"] = [int(i) for i in _str_list(item["issue_ids"])]
            checks.append(check)
        if checks:
            body["projectPermissions"] = checks
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "global_permissions or project_permissions is required"
            )
        if params.get("account_id"):
            body["accountId"] = str(params["account_id"])
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/permissions/check", json=body, headers=headers, auth=auth
        )
        return {
            "global_permissions": payload.get("globalPermissions", []),
            "project_permissions": payload.get("projectPermissions", []),
        }

    def _get_server_info(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/serverInfo", headers=headers, auth=auth)
        return {"server_info": payload}

    def _get_jira_configuration(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/configuration", headers=headers, auth=auth)
        return {"configuration": payload}

    def _get_time_tracking_settings(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        provider = http.get_json(
            "/configuration/timetracking", headers=headers, auth=auth
        )
        options = http.get_json(
            "/configuration/timetracking/options", headers=headers, auth=auth
        )
        return {"provider": provider, "options": options}

    # ---- Webhooks ----------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/webhook", params=_page_query(params), headers=headers, auth=auth
        )
        return _paged(payload, "webhooks")

    def _register_webhooks(self, params: dict, credentials: dict) -> dict:
        url = str(_required(params, "url"))
        if not url.startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "url must be an https:// URL")
        items = params.get("webhooks")
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: webhooks")
        webhooks = []
        for item in items:
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each webhook must be an object")
            hook: dict[str, Any] = {
                "events": _required_list(item, "events"),
                "jqlFilter": str(_required(item, "jql_filter")),
            }
            if item.get("field_ids_filter"):
                hook["fieldIdsFilter"] = _str_list(item["field_ids_filter"])
            if item.get("issue_property_keys_filter"):
                hook["issuePropertyKeysFilter"] = _str_list(
                    item["issue_property_keys_filter"]
                )
            webhooks.append(hook)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/webhook",
            json={"url": url, "webhooks": webhooks},
            headers=headers,
            auth=auth,
        )
        return {"results": (payload or {}).get("webhookRegistrationResult", [])}

    def _delete_webhooks(self, params: dict, credentials: dict) -> dict:
        ids = [int(i) for i in _required_list(params, "webhook_ids")]
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            "/webhook",
            json={"webhookIds": ids},
            headers=headers,
            auth=auth,
        )
        return {"deleted_webhook_ids": ids}

    def _refresh_webhooks(self, params: dict, credentials: dict) -> dict:
        ids = [int(i) for i in _required_list(params, "webhook_ids")]
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            "/webhook/refresh",
            json={"webhookIds": ids},
            headers=headers,
            auth=auth,
        )
        return {"expiration_date": _resp_json(resp).get("expirationDate")}

    def _list_failed_webhooks(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 100), 1, 100))
        }
        if params.get("after") is not None:
            query["after"] = str(int(params["after"]))
        payload = http.get_json(
            "/webhook/failed", params=query, headers=headers, auth=auth
        )
        return {
            "failed_webhooks": payload.get("values", []),
            "next_after": _query_value(payload.get("next"), "after"),
        }

    # ---- Projects (extended) -----------------------------------------------

    def _create_project(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "key": str(_required(params, "key")),
            "name": str(_required(params, "name")),
            "projectTypeKey": str(_required(params, "project_type_key")),
            "leadAccountId": str(_required(params, "lead_account_id")),
        }
        _optional(params, _PROJECT_FIELDS, body)
        if params.get("project_template_key"):
            body["projectTemplateKey"] = str(params["project_template_key"])
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/project", json=body, headers=headers, auth=auth)
        return {"project": payload}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        body = _optional(
            params,
            (("name", "name"), ("key", "key"), ("lead_account_id", "leadAccountId"))
            + _PROJECT_FIELDS,
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_project requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/project/{project}", json=body, headers=headers, auth=auth
        )
        return {"project": _resp_json(resp)}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("enable_undo") is not None:
            query["enableUndo"] = _bool_str(params["enable_undo"])
        http.request(
            "DELETE",
            f"/project/{_seg(project)}",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"deleted_project": project}

    def _archive_project(self, params: dict, credentials: dict) -> dict:
        project = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        http.request(
            "POST", f"/project/{_seg(project)}/archive", headers=headers, auth=auth
        )
        return {"archived_project": project}

    def _restore_project(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/project/{project}/restore", headers=headers, auth=auth
        )
        return {"project": payload}

    def _list_recent_projects(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            "/project/recent", params=query or None, headers=headers, auth=auth
        )
        return {"projects": payload if isinstance(payload, list) else []}

    def _get_project_hierarchy(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(_required(params, "project_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{project_id}/hierarchy", headers=headers, auth=auth
        )
        return {"hierarchy": payload.get("hierarchy", [])}

    def _list_project_features(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{project}/features", headers=headers, auth=auth
        )
        return {"features": payload.get("features", [])}

    def _set_project_feature(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        feature = _seg(_required(params, "feature_key"))
        state = str(_required(params, "state"))
        if state not in ("ENABLED", "DISABLED", "COMING_SOON"):
            raise ExecutionError(BAD_REQUEST, f"unsupported state: {state}")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/project/{project}/features/{feature}",
            json={"state": state},
            headers=headers,
            auth=auth,
        )
        return {"features": _resp_json(resp).get("features", [])}

    def _list_project_property_keys(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        return self._property_keys(credentials, f"/project/{project}/properties")

    def _get_project_property(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        key = _seg(_required(params, "property_key"))
        return self._property_get(credentials, f"/project/{project}/properties/{key}")

    def _set_project_property(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        key = _required(params, "property_key")
        return self._property_set(
            params, credentials, f"/project/{project}/properties/{_seg(key)}", key
        )

    def _delete_project_property(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"/project/{project}/properties/{_seg(key)}", key
        )

    def _list_project_avatars(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{project}/avatars", headers=headers, auth=auth
        )
        return {
            "system": payload.get("system", []),
            "custom": payload.get("custom", []),
        }

    def _get_project_notification_scheme(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/project/{project}/notificationscheme",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"notification_scheme": payload}

    def _validate_project_key(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/projectvalidate/key",
            params={"key": str(key)},
            headers=headers,
            auth=auth,
        )
        return {
            "key": key,
            "valid": not payload.get("errors") and not payload.get("errorMessages"),
            "errors": payload.get("errors", {}),
            "error_messages": payload.get("errorMessages", []),
        }

    def _get_valid_project_key(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "key")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "GET",
            "/projectvalidate/validProjectKey",
            params={"key": str(key)},
            headers=headers,
            auth=auth,
        )
        return {"key": _resp_json(resp) or None}

    def _get_valid_project_name(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "GET",
            "/projectvalidate/validProjectName",
            params={"name": str(name)},
            headers=headers,
            auth=auth,
        )
        return {"name": _resp_json(resp) or None}

    # ---- Project categories and types --------------------------------------

    def _list_project_categories(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/projectCategory", headers=headers, auth=auth)
        return {"categories": payload if isinstance(payload, list) else []}

    def _get_project_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(_required(params, "category_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/projectCategory/{category_id}", headers=headers, auth=auth
        )
        return {"category": payload}

    def _create_project_category(self, params: dict, credentials: dict) -> dict:
        body = {"name": str(_required(params, "name"))}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/projectCategory", json=body, headers=headers, auth=auth
        )
        return {"category": payload}

    def _update_project_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(_required(params, "category_id"))
        body = _optional(params, (("name", "name"), ("description", "description")))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_project_category requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/projectCategory/{category_id}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"category": _resp_json(resp)}

    def _delete_project_category(self, params: dict, credentials: dict) -> dict:
        category_id = _required(params, "category_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/projectCategory/{_seg(category_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_category_id": category_id}

    def _list_project_types(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        path = (
            "/project/type/accessible"
            if params.get("accessible_only")
            else ("/project/type")
        )
        payload = http.get_json(path, headers=headers, auth=auth)
        return {"project_types": payload if isinstance(payload, list) else []}

    def _get_project_type(self, params: dict, credentials: dict) -> dict:
        key = _seg(_required(params, "project_type_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/project/type/{key}", headers=headers, auth=auth)
        return {"project_type": payload}

    # ---- Project roles -----------------------------------------------------

    def _list_project_roles(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("current_member") is not None:
            query["currentMember"] = _bool_str(params["current_member"])
        payload = http.get_json(
            f"/project/{project}/roledetails",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"roles": payload if isinstance(payload, list) else []}

    def _get_project_role(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        role_id = _seg(_required(params, "role_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{project}/role/{role_id}", headers=headers, auth=auth
        )
        return {"role": payload}

    def _add_project_role_actors(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        role_id = _seg(_required(params, "role_id"))
        body: dict[str, Any] = {}
        if params.get("account_ids"):
            body["user"] = _str_list(params["account_ids"])
        if params.get("group_ids"):
            body["groupId"] = _str_list(params["group_ids"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "account_ids or group_ids is required")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/project/{project}/role/{role_id}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"role": payload}

    def _remove_project_role_actor(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        role_id = _seg(_required(params, "role_id"))
        query = _optional(params, (("account_id", "user"), ("group_id", "groupId")))
        if len(query) != 1:
            raise ExecutionError(
                BAD_REQUEST, "provide exactly one of account_id or group_id"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/project/{project}/role/{role_id}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"removed": query}

    # ---- Components --------------------------------------------------------

    def _search_project_components(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _optional(params, (("query", "query"), ("order_by", "orderBy")), query)
        payload = http.get_json(
            f"/project/{project}/component", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "components")

    def _get_component(self, params: dict, credentials: dict) -> dict:
        component_id = _seg(_required(params, "component_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/component/{component_id}", headers=headers, auth=auth
        )
        return {"component": payload}

    def _create_component(self, params: dict, credentials: dict) -> dict:
        body = {
            "project": str(_required(params, "project_key")),
            "name": str(_required(params, "name")),
        }
        _optional(params, _COMPONENT_FIELDS, body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/component", json=body, headers=headers, auth=auth)
        return {"component": payload}

    def _update_component(self, params: dict, credentials: dict) -> dict:
        component_id = _seg(_required(params, "component_id"))
        body = _optional(params, (("name", "name"),) + _COMPONENT_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_component requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/component/{component_id}", json=body, headers=headers, auth=auth
        )
        return {"component": _resp_json(resp)}

    def _delete_component(self, params: dict, credentials: dict) -> dict:
        component_id = _required(params, "component_id")
        http, headers, auth = self._http(credentials)
        query = _optional(params, (("move_issues_to", "moveIssuesTo"),))
        http.request(
            "DELETE",
            f"/component/{_seg(component_id)}",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"deleted_component_id": component_id}

    def _get_component_issue_count(self, params: dict, credentials: dict) -> dict:
        component_id = _seg(_required(params, "component_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/component/{component_id}/relatedIssueCounts",
            headers=headers,
            auth=auth,
        )
        return {"issue_count": payload.get("issueCount")}

    # ---- Versions ----------------------------------------------------------

    def _search_project_versions(self, params: dict, credentials: dict) -> dict:
        project = _seg(_required(params, "project_id_or_key"))
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _optional(
            params,
            (("query", "query"), ("status", "status"), ("order_by", "orderBy")),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/project/{project}/version", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "versions")

    def _get_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/version/{version_id}",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"version": payload}

    def _create_version(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "projectId": int(_required(params, "project_id")),
            "name": str(_required(params, "name")),
        }
        _optional(params, _VERSION_FIELDS, body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/version", json=body, headers=headers, auth=auth)
        return {"version": payload}

    def _update_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        body = _optional(params, (("name", "name"),) + _VERSION_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_version requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/version/{version_id}", json=body, headers=headers, auth=auth
        )
        return {"version": _resp_json(resp)}

    def _delete_version(self, params: dict, credentials: dict) -> dict:
        version_id = _required(params, "version_id")
        body: dict[str, Any] = {}
        if params.get("move_fix_issues_to"):
            body["moveFixIssuesTo"] = int(params["move_fix_issues_to"])
        if params.get("move_affected_issues_to"):
            body["moveAffectedIssuesTo"] = int(params["move_affected_issues_to"])
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/version/{_seg(version_id)}/removeAndSwap",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"deleted_version_id": version_id}

    def _merge_versions(self, params: dict, credentials: dict) -> dict:
        version_id = _required(params, "version_id")
        target = _required(params, "move_issues_to")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/version/{_seg(version_id)}/mergeto/{_seg(target)}",
            headers=headers,
            auth=auth,
        )
        return {"merged_version_id": version_id, "into_version_id": target}

    def _move_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        position = str(_required(params, "position"))
        if position not in ("Earlier", "Later", "First", "Last"):
            raise ExecutionError(BAD_REQUEST, f"unsupported position: {position}")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/version/{version_id}/move",
            json={"position": position},
            headers=headers,
            auth=auth,
        )
        return {"version": payload}

    def _get_version_issue_counts(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        http, headers, auth = self._http(credentials)
        counts = http.get_json(
            f"/version/{version_id}/relatedIssueCounts", headers=headers, auth=auth
        )
        unresolved = http.get_json(
            f"/version/{version_id}/unresolvedIssueCount", headers=headers, auth=auth
        )
        return {
            "issues_fixed_count": counts.get("issuesFixedCount"),
            "issues_affected_count": counts.get("issuesAffectedCount"),
            "issue_count_with_custom_fields_showing_version": counts.get(
                "issueCountWithCustomFieldsShowingVersion"
            ),
            "custom_field_usage": counts.get("customFieldUsage", []),
            "issues_count": unresolved.get("issuesCount"),
            "issues_unresolved_count": unresolved.get("issuesUnresolvedCount"),
        }

    def _list_version_related_work(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/version/{version_id}/relatedwork", headers=headers, auth=auth
        )
        return {"related_work": payload if isinstance(payload, list) else []}

    def _create_version_related_work(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        body = {"category": str(_required(params, "category"))}
        _optional(params, (("title", "title"), ("url", "url")), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/version/{version_id}/relatedwork",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"related_work": payload}

    def _update_version_related_work(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        body = {
            "relatedWorkId": str(_required(params, "related_work_id")),
            "category": str(_required(params, "category")),
        }
        _optional(params, (("title", "title"), ("url", "url")), body)
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/version/{version_id}/relatedwork",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"related_work": _resp_json(resp)}

    def _delete_version_related_work(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(_required(params, "version_id"))
        work_id = _required(params, "related_work_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/version/{version_id}/relatedwork/{_seg(work_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_related_work_id": work_id}

    # ---- Metadata (extended) -----------------------------------------------

    def _list_all_issue_types(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/issuetype", headers=headers, auth=auth)
        return {"issue_types": payload if isinstance(payload, list) else []}

    def _get_issue_type(self, params: dict, credentials: dict) -> dict:
        type_id = _seg(_required(params, "issue_type_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/issuetype/{type_id}", headers=headers, auth=auth)
        return {"issue_type": payload}

    def _list_alternative_issue_types(self, params: dict, credentials: dict) -> dict:
        type_id = _seg(_required(params, "issue_type_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issuetype/{type_id}/alternatives", headers=headers, auth=auth
        )
        return {"issue_types": payload if isinstance(payload, list) else []}

    def _get_priority(self, params: dict, credentials: dict) -> dict:
        priority_id = _seg(_required(params, "priority_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/priority/{priority_id}", headers=headers, auth=auth)
        return {"priority": payload}

    def _search_priorities(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("project_ids", "projectId"),
                ("priority_name", "priorityName"),
                ("only_default", "onlyDefault"),
            ),
            query,
        )
        payload = http.get_json(
            "/priority/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "priorities")

    def _search_resolutions(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(params, (("ids", "id"), ("only_default", "onlyDefault")), query)
        payload = http.get_json(
            "/resolution/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "resolutions")

    def _get_resolution(self, params: dict, credentials: dict) -> dict:
        resolution_id = _seg(_required(params, "resolution_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/resolution/{resolution_id}", headers=headers, auth=auth
        )
        return {"resolution": payload}

    def _get_status(self, params: dict, credentials: dict) -> dict:
        status = _seg(_required(params, "status_id_or_name"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/status/{status}", headers=headers, auth=auth)
        return {"status": payload}

    def _search_statuses(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params, 50, 200)
        _query_flags(
            params,
            (
                ("project_id", "projectId"),
                ("search_string", "searchString"),
                ("status_category", "statusCategory"),
                ("include_global_statuses", "includeGlobalStatuses"),
            ),
            query,
        )
        payload = http.get_json(
            "/statuses/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "statuses")

    def _list_status_categories(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/statuscategory", headers=headers, auth=auth)
        return {"status_categories": payload if isinstance(payload, list) else []}

    def _get_status_category(self, params: dict, credentials: dict) -> dict:
        category = _seg(_required(params, "status_category_id_or_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/statuscategory/{category}", headers=headers, auth=auth
        )
        return {"status_category": payload}

    def _search_fields(self, params: dict, credentials: dict) -> dict:
        if params.get("trashed") and (params.get("types") or params.get("project_ids")):
            raise ExecutionError(
                BAD_REQUEST, "types and project_ids are not supported with trashed"
            )
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("types", "type"),
                ("ids", "id"),
                ("query", "query"),
                ("order_by", "orderBy"),
                ("project_ids", "projectIds"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        path = "/field/search/trashed" if params.get("trashed") else "/field/search"
        payload = http.get_json(path, params=query, headers=headers, auth=auth)
        return _paged(payload, "fields")

    # ---- Users -------------------------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        query = {"accountId": str(account_id)}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json("/user", params=query, headers=headers, auth=auth)
        return {"user": payload}

    def _bulk_get_users(self, params: dict, credentials: dict) -> dict:
        ids = _required_list(params, "account_ids")
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = _page_query(params, 10, 50)
        query["accountId"] = ids
        payload = http.get_json("/user/bulk", params=query, headers=headers, auth=auth)
        return _paged(payload, "users")

    def _list_users(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params, 50, 1000)
        payload = http.get_json(
            "/users/search", params=query, headers=headers, auth=auth
        )
        return {"users": payload if isinstance(payload, list) else []}

    def _find_assignable_users(self, params: dict, credentials: dict) -> dict:
        if not params.get("project") and not params.get("issue_key"):
            raise ExecutionError(BAD_REQUEST, "project or issue_key is required")
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("query", "query"),
                ("account_id", "accountId"),
                ("project", "project"),
                ("issue_key", "issueKey"),
                ("action_descriptor_id", "actionDescriptorId"),
            ),
            query,
        )
        payload = http.get_json(
            "/user/assignable/search", params=query, headers=headers, auth=auth
        )
        return {"users": payload if isinstance(payload, list) else []}

    def _find_bulk_assignable_users(self, params: dict, credentials: dict) -> dict:
        projects = _required_list(params, "project_keys")
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        query["projectKeys"] = ",".join(projects)
        _query_flags(params, (("query", "query"), ("account_id", "accountId")), query)
        payload = http.get_json(
            "/user/assignable/multiProjectSearch",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"users": payload if isinstance(payload, list) else []}

    def _find_users_for_picker(self, params: dict, credentials: dict) -> dict:
        query_text = _required(params, "query")
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = {
            "query": str(query_text),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 1000)),
        }
        _query_flags(
            params,
            (
                ("show_avatar", "showAvatar"),
                ("exclude_account_ids", "excludeAccountIds"),
            ),
            query,
        )
        payload = http.get_json(
            "/user/picker", params=query, headers=headers, auth=auth
        )
        return {
            "users": payload.get("users", []),
            "total": payload.get("total"),
            "header": payload.get("header"),
        }

    def _find_users_by_query(self, params: dict, credentials: dict) -> dict:
        query_text = _required(params, "query")
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        query["query"] = str(query_text)
        payload = http.get_json(
            "/user/search/query", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "users")

    def _find_users_with_permissions(self, params: dict, credentials: dict) -> dict:
        permissions = _required_list(params, "permissions")
        if not params.get("project_key") and not params.get("issue_key"):
            raise ExecutionError(BAD_REQUEST, "project_key or issue_key is required")
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        query["permissions"] = ",".join(permissions)
        _query_flags(
            params,
            (
                ("query", "query"),
                ("account_id", "accountId"),
                ("project_key", "projectKey"),
                ("issue_key", "issueKey"),
            ),
            query,
        )
        payload = http.get_json(
            "/user/permission/search", params=query, headers=headers, auth=auth
        )
        return {"users": payload if isinstance(payload, list) else []}

    def _find_users_with_browse_permission(
        self, params: dict, credentials: dict
    ) -> dict:
        if not params.get("project_key") and not params.get("issue_key"):
            raise ExecutionError(BAD_REQUEST, "project_key or issue_key is required")
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("query", "query"),
                ("account_id", "accountId"),
                ("project_key", "projectKey"),
                ("issue_key", "issueKey"),
            ),
            query,
        )
        payload = http.get_json(
            "/user/viewissue/search", params=query, headers=headers, auth=auth
        )
        return {"users": payload if isinstance(payload, list) else []}

    def _find_users_and_groups(self, params: dict, credentials: dict) -> dict:
        query_text = _required(params, "query")
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = {
            "query": str(query_text),
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 1000)),
        }
        _query_flags(
            params,
            (
                ("show_avatar", "showAvatar"),
                ("field_id", "fieldId"),
                ("project_ids", "projectId"),
                ("issue_type_ids", "issueTypeId"),
            ),
            query,
        )
        payload = http.get_json(
            "/groupuserpicker", params=query, headers=headers, auth=auth
        )
        return {
            "users": (payload.get("users") or {}).get("users", []),
            "groups": (payload.get("groups") or {}).get("groups", []),
        }

    def _list_user_groups(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/user/groups",
            params={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"groups": payload if isinstance(payload, list) else []}

    def _get_user_default_columns(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _optional(params, (("account_id", "accountId"),))
        payload = http.get_json(
            "/user/columns", params=query or None, headers=headers, auth=auth
        )
        return {"columns": payload if isinstance(payload, list) else []}

    def _list_user_property_keys(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/user/properties",
            params={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"keys": [k.get("key") for k in payload.get("keys", [])]}

    def _get_user_property(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        key = _seg(_required(params, "property_key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/user/properties/{key}",
            params={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"key": payload.get("key"), "value": payload.get("value")}

    def _set_user_property(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        key = _required(params, "property_key")
        if "value" not in params or params["value"] is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: value")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/user/properties/{_seg(key)}",
            params={"accountId": str(account_id)},
            json=params["value"],
            headers=headers,
            auth=auth,
        )
        return {"key": key, "value": params["value"]}

    def _delete_user_property(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        key = _required(params, "property_key")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/user/properties/{_seg(key)}",
            params={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"deleted_key": key}

    # ---- Groups ------------------------------------------------------------

    def _find_groups(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 1000))
        }
        _query_flags(
            params,
            (
                ("query", "query"),
                ("account_id", "accountId"),
                ("exclude", "exclude"),
                ("exclude_ids", "excludeId"),
                ("case_insensitive", "caseInsensitive"),
            ),
            query,
        )
        payload = http.get_json(
            "/groups/picker", params=query, headers=headers, auth=auth
        )
        return {
            "groups": payload.get("groups", []),
            "total": payload.get("total"),
            "header": payload.get("header"),
        }

    def _bulk_get_groups(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("group_ids", "groupId"),
                ("group_names", "groupName"),
                ("access_type", "accessType"),
                ("application_key", "applicationKey"),
            ),
            query,
        )
        payload = http.get_json("/group/bulk", params=query, headers=headers, auth=auth)
        return _paged(payload, "groups")

    def _list_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        query["groupId"] = str(group_id)
        if params.get("include_inactive_users") is not None:
            query["includeInactiveUsers"] = _bool_str(params["include_inactive_users"])
        payload = http.get_json(
            "/group/member", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "members")

    def _create_group(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/group", json={"name": str(name)}, headers=headers, auth=auth
        )
        return {"group": payload}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        http, headers, auth = self._http(credentials)
        query = {"groupId": str(group_id)}
        _optional(params, (("swap_group_id", "swapGroupId"),), query)
        http.request("DELETE", "/group", params=query, headers=headers, auth=auth)
        return {"deleted_group_id": group_id}

    def _add_user_to_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/group/user",
            params={"groupId": str(group_id)},
            json={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"group": payload}

    def _remove_user_from_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            "/group/user",
            params={"groupId": str(group_id), "accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"group_id": group_id, "removed_account_id": account_id}

    # ---- My preferences, audit and application roles -----------------------

    def _get_my_preference(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "key")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "GET",
            "/mypreferences",
            params={"key": str(key)},
            headers=headers,
            auth=auth,
        )
        return {"key": key, "value": _resp_json(resp) or resp.text or None}

    def _set_my_preference(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "key")
        value = _required(params, "value")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            "/mypreferences",
            params={"key": str(key)},
            json=str(value),
            headers=headers,
            auth=auth,
        )
        return {"key": key, "value": value}

    def _delete_my_preference(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "key")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            "/mypreferences",
            params={"key": str(key)},
            headers=headers,
            auth=auth,
        )
        return {"deleted_key": key}

    def _get_my_locale(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/mypreferences/locale", headers=headers, auth=auth)
        return {"locale": payload.get("locale")}

    def _list_audit_records(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query: dict[str, Any] = {
            "offset": str(max(0, int(params.get("offset", 0) or 0))),
            "limit": str(_clamp(params.get("limit", 100), 1, 1000)),
        }
        _query_flags(
            params, (("filter", "filter"), ("from", "from"), ("to", "to")), query
        )
        payload = http.get_json(
            "/auditing/record", params=query, headers=headers, auth=auth
        )
        return {
            "records": payload.get("records", []),
            "offset": payload.get("offset"),
            "limit": payload.get("limit"),
            "total": payload.get("total"),
        }

    def _list_application_roles(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/applicationrole", headers=headers, auth=auth)
        return {"application_roles": payload if isinstance(payload, list) else []}

    def _get_application_role(self, params: dict, credentials: dict) -> dict:
        key = _seg(_required(params, "key"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/applicationrole/{key}", headers=headers, auth=auth)
        return {"application_role": payload}

    # ---- Filters -----------------------------------------------------------

    def _search_filters(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("filter_name", "filterName"),
                ("account_id", "accountId"),
                ("group_id", "groupId"),
                ("project_id", "projectId"),
                ("ids", "id"),
                ("order_by", "orderBy"),
                ("is_substring_match", "isSubstringMatch"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            "/filter/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "filters")

    def _get_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/filter/{filter_id}", params=query or None, headers=headers, auth=auth
        )
        return {"filter": payload}

    def _list_favourite_filters(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            "/filter/favourite", params=query or None, headers=headers, auth=auth
        )
        return {"filters": payload if isinstance(payload, list) else []}

    def _list_my_filters(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = {}
        if params.get("include_favourites") is not None:
            query["includeFavourites"] = _bool_str(params["include_favourites"])
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            "/filter/my", params=query or None, headers=headers, auth=auth
        )
        return {"filters": payload if isinstance(payload, list) else []}

    def _create_filter(self, params: dict, credentials: dict) -> dict:
        body = _filter_body(params)
        body["name"] = str(_required(params, "name"))
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/filter", json=body, headers=headers, auth=auth)
        return {"filter": payload}

    def _update_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        body = _filter_body(params)
        body["name"] = str(_required(params, "name"))
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/filter/{filter_id}", json=body, headers=headers, auth=auth
        )
        return {"filter": _resp_json(resp)}

    def _delete_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _required(params, "filter_id")
        http, headers, auth = self._http(credentials)
        http.request("DELETE", f"/filter/{_seg(filter_id)}", headers=headers, auth=auth)
        return {"deleted_filter_id": filter_id}

    def _add_filter_favourite(self, params: dict, credentials: dict) -> dict:
        return self._filter_favourite(params, credentials, "PUT")

    def _remove_filter_favourite(self, params: dict, credentials: dict) -> dict:
        return self._filter_favourite(params, credentials, "DELETE")

    def _filter_favourite(self, params: dict, credentials: dict, method: str) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        http, headers, auth = self._http(credentials)
        resp = http.request(
            method, f"/filter/{filter_id}/favourite", headers=headers, auth=auth
        )
        return {"filter": _resp_json(resp)}

    def _get_filter_columns(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/filter/{filter_id}/columns", headers=headers, auth=auth
        )
        return {"columns": payload if isinstance(payload, list) else []}

    def _set_filter_columns(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        columns = _required_list(params, "columns")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/filter/{filter_id}/columns",
            json={"columns": columns},
            headers=headers,
            auth=auth,
        )
        return {"filter_id": params["filter_id"], "columns": columns}

    def _reset_filter_columns(self, params: dict, credentials: dict) -> dict:
        filter_id = _required(params, "filter_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/filter/{_seg(filter_id)}/columns", headers=headers, auth=auth
        )
        return {"filter_id": filter_id, "reset": True}

    def _change_filter_owner(self, params: dict, credentials: dict) -> dict:
        filter_id = _required(params, "filter_id")
        account_id = _required(params, "account_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/filter/{_seg(filter_id)}/owner",
            json={"accountId": str(account_id)},
            headers=headers,
            auth=auth,
        )
        return {"filter_id": filter_id, "owner_account_id": account_id}

    def _list_filter_share_permissions(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/filter/{filter_id}/permission", headers=headers, auth=auth
        )
        return {"permissions": payload if isinstance(payload, list) else []}

    def _get_filter_share_permission(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        permission_id = _seg(_required(params, "permission_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/filter/{filter_id}/permission/{permission_id}",
            headers=headers,
            auth=auth,
        )
        return {"permission": payload}

    def _add_filter_share_permission(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        kind = str(_required(params, "type"))
        if kind not in _SHARE_INPUT_TYPES:
            raise ExecutionError(BAD_REQUEST, f"unsupported share type: {kind}")
        body: dict[str, Any] = {"type": kind}
        _optional(
            params,
            (
                ("project_id", "projectId"),
                ("project_role_id", "projectRoleId"),
                ("group_id", "groupId"),
                ("account_id", "accountId"),
                ("rights", "rights"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/filter/{filter_id}/permission", json=body, headers=headers, auth=auth
        )
        return {"permissions": payload if isinstance(payload, list) else []}

    def _delete_filter_share_permission(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        permission_id = _required(params, "permission_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/filter/{filter_id}/permission/{_seg(permission_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_permission_id": permission_id}

    def _get_default_share_scope(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/filter/defaultShareScope", headers=headers, auth=auth)
        return {"scope": payload.get("scope")}

    def _set_default_share_scope(self, params: dict, credentials: dict) -> dict:
        scope = str(_required(params, "scope"))
        if scope not in ("GLOBAL", "AUTHENTICATED", "PRIVATE"):
            raise ExecutionError(BAD_REQUEST, f"unsupported scope: {scope}")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            "/filter/defaultShareScope",
            json={"scope": scope},
            headers=headers,
            auth=auth,
        )
        return {"scope": _resp_json(resp).get("scope", scope)}

    # ---- Dashboards --------------------------------------------------------

    def _list_dashboards(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params, 20, 1000)
        if params.get("filter"):
            if params["filter"] not in ("my", "favourite"):
                raise ExecutionError(BAD_REQUEST, "filter must be my or favourite")
            query["filter"] = params["filter"]
        payload = http.get_json("/dashboard", params=query, headers=headers, auth=auth)
        return _paged(payload, "dashboards", "dashboards")

    def _search_dashboards(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("dashboard_name", "dashboardName"),
                ("account_id", "accountId"),
                ("group_id", "groupId"),
                ("project_id", "projectId"),
                ("order_by", "orderBy"),
                ("status", "status"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            "/dashboard/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "dashboards")

    def _get_dashboard(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/dashboard/{dashboard_id}", headers=headers, auth=auth
        )
        return {"dashboard": payload}

    def _create_dashboard(self, params: dict, credentials: dict) -> dict:
        body = _dashboard_body(params)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/dashboard",
            json=body,
            params=_extend_admin(params),
            headers=headers,
            auth=auth,
        )
        return {"dashboard": payload}

    def _update_dashboard(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        body = _dashboard_body(params)
        http, headers, auth = self._http(credentials)
        missing = [
            (param, key)
            for param, key in (
                ("share_permissions", "sharePermissions"),
                ("edit_permissions", "editPermissions"),
            )
            if params.get(param) is None
        ]
        if missing:
            current = http.get_json(
                f"/dashboard/{dashboard_id}", headers=headers, auth=auth
            )
            for _, key in missing:
                body[key] = _current_share_permissions(current.get(key))
        resp = http.request(
            "PUT",
            f"/dashboard/{dashboard_id}",
            json=body,
            params=_extend_admin(params),
            headers=headers,
            auth=auth,
        )
        return {"dashboard": _resp_json(resp)}

    def _copy_dashboard(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        body = _dashboard_body(params)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/dashboard/{dashboard_id}/copy",
            json=body,
            params=_extend_admin(params),
            headers=headers,
            auth=auth,
        )
        return {"dashboard": payload}

    def _delete_dashboard(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _required(params, "dashboard_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/dashboard/{_seg(dashboard_id)}", headers=headers, auth=auth
        )
        return {"deleted_dashboard_id": dashboard_id}

    def _list_available_gadgets(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/dashboard/gadgets", headers=headers, auth=auth)
        return {"gadgets": payload.get("gadgets", [])}

    def _list_dashboard_gadgets(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        http, headers, auth = self._http(credentials)
        query = _query_flags(
            params,
            (("module_keys", "moduleKey"), ("uris", "uri"), ("gadget_ids", "gadgetId")),
            {},
        )
        payload = http.get_json(
            f"/dashboard/{dashboard_id}/gadget",
            params=query or None,
            headers=headers,
            auth=auth,
        )
        return {"gadgets": payload.get("gadgets", [])}

    def _add_dashboard_gadget(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        if bool(params.get("module_key")) == bool(params.get("uri")):
            raise ExecutionError(
                BAD_REQUEST, "provide exactly one of module_key or uri"
            )
        body = _gadget_body(params)
        _optional(params, (("module_key", "moduleKey"), ("uri", "uri")), body)
        if params.get("ignore_uri_and_module_key_validation") is not None:
            body["ignoreUriAndModuleKeyValidation"] = bool(
                params["ignore_uri_and_module_key_validation"]
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/dashboard/{dashboard_id}/gadget", json=body, headers=headers, auth=auth
        )
        return {"gadget": payload}

    def _update_dashboard_gadget(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        gadget_id = _seg(_required(params, "gadget_id"))
        body = _gadget_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_dashboard_gadget requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/dashboard/{dashboard_id}/gadget/{gadget_id}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"gadget_id": params["gadget_id"], "updated": True}

    def _remove_dashboard_gadget(self, params: dict, credentials: dict) -> dict:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        gadget_id = _required(params, "gadget_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/dashboard/{dashboard_id}/gadget/{_seg(gadget_id)}",
            headers=headers,
            auth=auth,
        )
        return {"removed_gadget_id": gadget_id}

    def _dashboard_item_path(self, params: dict) -> str:
        dashboard_id = _seg(_required(params, "dashboard_id"))
        item_id = _seg(_required(params, "item_id"))
        return f"/dashboard/{dashboard_id}/items/{item_id}/properties"

    def _list_dashboard_item_property_keys(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._property_keys(credentials, self._dashboard_item_path(params))

    def _get_dashboard_item_property(self, params: dict, credentials: dict) -> dict:
        key = _seg(_required(params, "property_key"))
        return self._property_get(
            credentials, f"{self._dashboard_item_path(params)}/{key}"
        )

    def _set_dashboard_item_property(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "property_key")
        return self._property_set(
            params, credentials, f"{self._dashboard_item_path(params)}/{_seg(key)}", key
        )

    def _delete_dashboard_item_property(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"{self._dashboard_item_path(params)}/{_seg(key)}", key
        )

    # ---- Agile: boards -----------------------------------------------------

    def _list_boards(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials, _AGILE_API)
        query = _page_query(params)
        _query_flags(
            params,
            (
                ("type", "type"),
                ("name", "name"),
                ("project_id_or_key", "projectKeyOrId"),
                ("filter_id", "filterId"),
                ("include_private", "includePrivate"),
                ("order_by", "orderBy"),
            ),
            query,
        )
        payload = http.get_json("/board", params=query, headers=headers, auth=auth)
        return _paged(payload, "boards")

    def _get_board(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(f"/board/{board_id}", headers=headers, auth=auth)
        return {"board": payload}

    def _create_board(self, params: dict, credentials: dict) -> dict:
        board_type = str(_required(params, "type"))
        if board_type not in ("scrum", "kanban"):
            raise ExecutionError(BAD_REQUEST, "type must be scrum or kanban")
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "type": board_type,
            "filterId": int(_required(params, "filter_id")),
        }
        if params.get("location_project_id_or_key"):
            body["location"] = {
                "type": "project",
                "projectKeyOrId": str(params["location_project_id_or_key"]),
            }
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.post_json("/board", json=body, headers=headers, auth=auth)
        return {"board": payload}

    def _delete_board(self, params: dict, credentials: dict) -> dict:
        board_id = _required(params, "board_id")
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request("DELETE", f"/board/{_seg(board_id)}", headers=headers, auth=auth)
        return {"deleted_board_id": board_id}

    def _get_board_by_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(_required(params, "filter_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/filter/{filter_id}",
            params=_page_query(params),
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "boards")

    def _get_board_configuration(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{board_id}/configuration", headers=headers, auth=auth
        )
        return {"configuration": payload}

    def _list_board_issues(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        return self._software_issues(params, credentials, f"/board/{board_id}/issue")

    def _list_backlog_issues(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        return self._software_issues(params, credentials, f"/board/{board_id}/backlog")

    def _count_board_issues(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        path = f"/board/{board_id}/issue/approximate-count"
        if params.get("backlog"):
            path = f"/board/{board_id}/backlog/approximate-count"
        http, headers, auth = self._http(credentials, _SOFTWARE_API)
        query = _optional(params, (("jql", "jql"),))
        payload = http.get_json(path, params=query or None, headers=headers, auth=auth)
        return {"count": payload.get("count")}

    def _software_issues(self, params: dict, credentials: dict, path: str) -> dict:
        """Read issues through the Jira Software token-paginated issue reads."""
        http, headers, auth = self._http(credentials, _SOFTWARE_API)
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(
            params,
            (
                ("next_page_token", "nextPageToken"),
                ("jql", "jql"),
                ("validate_query", "validateQuery"),
                ("fields", "fields"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(path, params=query, headers=headers, auth=auth)
        return {
            "issues": [_annotate_priority(i) for i in payload.get("issues", [])],
            "next_page_token": payload.get("nextPageToken"),
            "is_last": payload.get("isLast"),
        }

    def _move_issues_to_board(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        return self._agile_rank_move(params, credentials, f"/board/{board_id}/issue")

    def _move_issues_to_backlog(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issues")
        if params.get("board_id"):
            board_id = _seg(params["board_id"])
            return self._agile_rank_move(
                params, credentials, f"/backlog/{board_id}/issue"
            )
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request(
            "POST",
            "/backlog/issue",
            json={"issues": issues},
            headers=headers,
            auth=auth,
        )
        return {"moved_issues": issues}

    def _agile_rank_move(self, params: dict, credentials: dict, path: str) -> dict:
        body = _rank_body(params)
        http, headers, auth = self._http(credentials, _AGILE_API)
        resp = http.request("POST", path, json=body, headers=headers, auth=auth)
        return {"moved_issues": body["issues"], "result": _resp_json(resp) or None}

    def _list_board_epics(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        query = _page_query(params)
        if params.get("done") is not None:
            query["done"] = _bool_str(params["done"])
        payload = http.get_json(
            f"/board/{board_id}/epic", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "epics")

    def _list_board_issues_without_epic(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        return self._software_issues(
            params, credentials, f"/board/{board_id}/epic/none/issue"
        )

    def _list_board_epic_issues(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        epic_id = _seg(_required(params, "epic_id"))
        return self._software_issues(
            params, credentials, f"/board/{board_id}/epic/{epic_id}/issue"
        )

    def _list_board_sprints(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        query = _page_query(params)
        if params.get("state"):
            states = _str_list(params["state"])
            for state in states:
                if state not in ("future", "active", "closed"):
                    raise ExecutionError(BAD_REQUEST, f"unsupported state: {state}")
            query["state"] = ",".join(states)
        payload = http.get_json(
            f"/board/{board_id}/sprint", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "sprints")

    def _list_board_sprint_issues(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        sprint_id = _seg(_required(params, "sprint_id"))
        return self._software_issues(
            params, credentials, f"/board/{board_id}/sprint/{sprint_id}/issue"
        )

    def _list_board_versions(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        query = _page_query(params)
        if params.get("released") is not None:
            query["released"] = _bool_str(params["released"])
        payload = http.get_json(
            f"/board/{board_id}/version", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "versions")

    def _list_board_projects(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{board_id}/project",
            params=_page_query(params),
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "projects")

    def _list_board_features(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{board_id}/features", headers=headers, auth=auth
        )
        return {"features": payload.get("features", [])}

    def _toggle_board_feature(self, params: dict, credentials: dict) -> dict:
        board_id = _required(params, "board_id")
        feature = str(_required(params, "feature"))
        if params.get("enabling") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabling")
        http, headers, auth = self._http(credentials, _AGILE_API)
        resp = http.request(
            "PUT",
            f"/board/{_seg(board_id)}/features",
            json={
                "boardId": int(board_id),
                "feature": feature,
                "enabling": bool(params["enabling"]),
            },
            headers=headers,
            auth=auth,
        )
        return {"features": _resp_json(resp).get("features", [])}

    def _list_board_quick_filters(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{board_id}/quickfilter",
            params=_page_query(params),
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "quick_filters")

    def _get_board_quick_filter(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        quick_filter_id = _seg(_required(params, "quick_filter_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{board_id}/quickfilter/{quick_filter_id}",
            headers=headers,
            auth=auth,
        )
        return {"quick_filter": payload}

    def _list_board_reports(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{board_id}/reports", headers=headers, auth=auth
        )
        return {"reports": payload.get("reports", [])}

    def _list_board_property_keys(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        return self._property_keys(
            credentials, f"/board/{board_id}/properties", _AGILE_API
        )

    def _get_board_property(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        key = _seg(_required(params, "property_key"))
        return self._property_get(
            credentials, f"/board/{board_id}/properties/{key}", _AGILE_API
        )

    def _set_board_property(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        key = _required(params, "property_key")
        return self._property_set(
            params,
            credentials,
            f"/board/{board_id}/properties/{_seg(key)}",
            key,
            _AGILE_API,
        )

    def _delete_board_property(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(_required(params, "board_id"))
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"/board/{board_id}/properties/{_seg(key)}", key, _AGILE_API
        )

    # ---- Agile: sprints ----------------------------------------------------

    def _get_sprint(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(f"/sprint/{sprint_id}", headers=headers, auth=auth)
        return {"sprint": payload}

    def _create_sprint(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "originBoardId": int(_required(params, "board_id")),
        }
        _optional(
            params,
            (("goal", "goal"), ("start_date", "startDate"), ("end_date", "endDate")),
            body,
        )
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.post_json("/sprint", json=body, headers=headers, auth=auth)
        return {"sprint": payload}

    def _update_sprint(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        body = _optional(
            params,
            (
                ("name", "name"),
                ("goal", "goal"),
                ("state", "state"),
                ("start_date", "startDate"),
                ("end_date", "endDate"),
                ("complete_date", "completeDate"),
            ),
        )
        if "state" in body and body["state"] not in ("future", "active", "closed"):
            raise ExecutionError(BAD_REQUEST, f"unsupported state: {body['state']}")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_sprint requires at least one field"
            )
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.post_json(
            f"/sprint/{sprint_id}", json=body, headers=headers, auth=auth
        )
        return {"sprint": payload}

    def _delete_sprint(self, params: dict, credentials: dict) -> dict:
        sprint_id = _required(params, "sprint_id")
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request("DELETE", f"/sprint/{_seg(sprint_id)}", headers=headers, auth=auth)
        return {"deleted_sprint_id": sprint_id}

    def _list_sprint_issues(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        return self._software_issues(params, credentials, f"/sprint/{sprint_id}/issue")

    def _move_issues_to_sprint(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        return self._agile_rank_move(params, credentials, f"/sprint/{sprint_id}/issue")

    def _swap_sprint(self, params: dict, credentials: dict) -> dict:
        sprint_id = _required(params, "sprint_id")
        other = _required(params, "sprint_to_swap_with")
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request(
            "POST",
            f"/sprint/{_seg(sprint_id)}/swap",
            json={"sprintToSwapWith": int(other)},
            headers=headers,
            auth=auth,
        )
        return {"sprint_id": sprint_id, "swapped_with": other}

    def _list_sprint_property_keys(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        return self._property_keys(
            credentials, f"/sprint/{sprint_id}/properties", _AGILE_API
        )

    def _get_sprint_property(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        key = _seg(_required(params, "property_key"))
        return self._property_get(
            credentials, f"/sprint/{sprint_id}/properties/{key}", _AGILE_API
        )

    def _set_sprint_property(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        key = _required(params, "property_key")
        return self._property_set(
            params,
            credentials,
            f"/sprint/{sprint_id}/properties/{_seg(key)}",
            key,
            _AGILE_API,
        )

    def _delete_sprint_property(self, params: dict, credentials: dict) -> dict:
        sprint_id = _seg(_required(params, "sprint_id"))
        key = _required(params, "property_key")
        return self._property_delete(
            credentials, f"/sprint/{sprint_id}/properties/{_seg(key)}", key, _AGILE_API
        )

    # ---- Agile: epics and ranking ------------------------------------------

    def _get_epic(self, params: dict, credentials: dict) -> dict:
        epic = _seg(_required(params, "epic_id_or_key"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(f"/epic/{epic}", headers=headers, auth=auth)
        return {"epic": payload}

    def _update_epic(self, params: dict, credentials: dict) -> dict:
        epic = _seg(_required(params, "epic_id_or_key"))
        body = _optional(params, (("name", "name"), ("summary", "summary")))
        if params.get("done") is not None:
            body["done"] = bool(params["done"])
        if params.get("color"):
            body["color"] = {"key": str(params["color"])}
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_epic requires at least one field")
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.post_json(f"/epic/{epic}", json=body, headers=headers, auth=auth)
        return {"epic": payload}

    def _list_epic_issues(self, params: dict, credentials: dict) -> dict:
        epic = _seg(_required(params, "epic_id_or_key"))
        return self._software_issues(params, credentials, f"/epic/{epic}/issue")

    def _list_issues_without_epic(self, params: dict, credentials: dict) -> dict:
        return self._software_issues(params, credentials, "/epic/none/issue")

    def _move_issues_to_epic(self, params: dict, credentials: dict) -> dict:
        epic = _seg(_required(params, "epic_id_or_key"))
        issues = _required_list(params, "issues")
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request(
            "POST",
            f"/epic/{epic}/issue",
            json={"issues": issues},
            headers=headers,
            auth=auth,
        )
        return {"epic_id_or_key": params["epic_id_or_key"], "moved_issues": issues}

    def _remove_issues_from_epic(self, params: dict, credentials: dict) -> dict:
        issues = _required_list(params, "issues")
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request(
            "POST",
            "/epic/none/issue",
            json={"issues": issues},
            headers=headers,
            auth=auth,
        )
        return {"removed_issues": issues}

    def _rank_epic(self, params: dict, credentials: dict) -> dict:
        epic = _required(params, "epic_id_or_key")
        body = _optional(
            params,
            (
                ("rank_before_epic", "rankBeforeEpic"),
                ("rank_after_epic", "rankAfterEpic"),
            ),
        )
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "provide exactly one of rank_before_epic or rank_after_epic",
            )
        if params.get("rank_custom_field_id") is not None:
            body["rankCustomFieldId"] = int(params["rank_custom_field_id"])
        http, headers, auth = self._http(credentials, _AGILE_API)
        http.request(
            "PUT", f"/epic/{_seg(epic)}/rank", json=body, headers=headers, auth=auth
        )
        return {"ranked_epic": epic}

    def _rank_issues(self, params: dict, credentials: dict) -> dict:
        body = _rank_body(params)
        if "rankBeforeIssue" not in body and "rankAfterIssue" not in body:
            raise ExecutionError(
                BAD_REQUEST, "rank_before_issue or rank_after_issue is required"
            )
        http, headers, auth = self._http(credentials, _AGILE_API)
        resp = http.request("PUT", "/issue/rank", json=body, headers=headers, auth=auth)
        return {"ranked_issues": body["issues"], "result": _resp_json(resp) or None}

    def _get_agile_issue(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        http, headers, auth = self._http(credentials, _AGILE_API)
        query = _query_flags(params, (("fields", "fields"),), {})
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        payload = http.get_json(
            f"/issue/{issue}", params=query or None, headers=headers, auth=auth
        )
        return {"issue": _annotate_priority(payload)}

    def _get_issue_estimation(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        board_id = _required(params, "board_id")
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/issue/{issue}/estimation",
            params={"boardId": str(int(board_id))},
            headers=headers,
            auth=auth,
        )
        return {"field_id": payload.get("fieldId"), "value": payload.get("value")}

    def _set_issue_estimation(self, params: dict, credentials: dict) -> dict:
        issue = _seg(_required(params, "issue_id_or_key"))
        board_id = _required(params, "board_id")
        value = _required(params, "value")
        http, headers, auth = self._http(credentials, _AGILE_API)
        resp = http.request(
            "PUT",
            f"/issue/{issue}/estimation",
            params={"boardId": str(int(board_id))},
            json={"value": str(value)},
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"field_id": payload.get("fieldId"), "value": payload.get("value")}

    # ---- Fields, contexts, options and field schemes -----------------------

    def _create_custom_field(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
        }
        _optional(
            params,
            (
                ("description", "description"),
                ("searcher_key", "searcherKey"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/field", json=body, headers=headers, auth=auth)
        return {"field": payload}

    def _update_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("searcher_key", "searcherKey"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_custom_field requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", f"/field/{_seg(field_id)}", json=body, headers=headers, auth=auth
        )
        return {"updated_field_id": field_id}

    def _delete_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        http, headers, auth = self._http(credentials)
        http.request("DELETE", f"/field/{_seg(field_id)}", headers=headers, auth=auth)
        return {"deleted_field_id": field_id}

    def _trash_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/field/{_seg(field_id)}/trash", headers=headers, auth=auth
        )
        return {"result": payload}

    def _restore_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/field/{_seg(field_id)}/restore", headers=headers, auth=auth
        )
        return {"result": payload}

    def _list_field_project_associations(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/association/project",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "associations")

    def _list_project_fields(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["projectId"] = _required_list(params, "project_ids")
        query["workTypeId"] = _required_list(params, "work_type_ids")
        _query_flags(params, (("field_ids", "fieldId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/projects/fields", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "fields")

    def _create_field_associations(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "fields": _required(params, "fields"),
            "associationContexts": _required(params, "association_contexts"),
        }
        http, headers, auth = self._http(credentials)
        http.request("PUT", "/field/association", json=body, headers=headers, auth=auth)
        return {"associated_fields": params.get("fields")}

    def _remove_field_associations(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "fields": _required(params, "fields"),
            "associationContexts": _required(params, "association_contexts"),
        }
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", "/field/association", json=body, headers=headers, auth=auth
        )
        return {"removed_fields": params.get("fields")}

    def _list_custom_field_contexts(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("is_any_issue_type", "isAnyIssueType"),
                ("is_global_context", "isGlobalContext"),
                ("context_ids", "contextId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/context", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "contexts")

    def _create_custom_field_context(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(
            params,
            (
                ("description", "description"),
                ("project_ids", "projectIds"),
                ("issue_type_ids", "issueTypeIds"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/field/{_seg(field_id)}/context", json=body, headers=headers, auth=auth
        )
        return {"context": payload}

    def _update_custom_field_context(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_custom_field_context requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_context_id": context_id}

    def _delete_custom_field_context(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_context_id": context_id}

    def _list_custom_field_context_defaults(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("context_ids", "contextId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/context/defaultValues",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "default_values")

    def _set_custom_field_context_defaults(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        body: dict[str, Any] = {"defaultValues": _required(params, "default_values")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/field/{_seg(field_id)}/context/defaultValues",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_field_id": field_id}

    def _list_custom_field_context_issue_types(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("context_ids", "contextId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/context/issuetypemapping",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "mappings")

    def _list_custom_field_context_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("context_ids", "contextId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/context/projectmapping",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "mappings")

    def _find_custom_field_contexts_for_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        body: dict[str, Any] = {"mappings": _required(params, "mappings")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/field/{_seg(field_id)}/context/mapping",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "contexts")

    def _add_custom_field_context_issue_types(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"issueTypeIds": _required(params, "issue_type_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/issuetype",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_context_id": context_id}

    def _remove_custom_field_context_issue_types(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"issueTypeIds": _required(params, "issue_type_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/issuetype/remove",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_context_id": context_id}

    def _assign_custom_field_context_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"projectIds": _required(params, "project_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/project",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_context_id": context_id}

    def _remove_custom_field_context_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"projectIds": _required(params, "project_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/project/remove",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_context_id": context_id}

    def _get_custom_field_option(self, params: dict, credentials: dict) -> dict:
        option_id = _required(params, "option_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/customFieldOption/{_seg(option_id)}", headers=headers, auth=auth
        )
        return {"option": payload}

    def _list_custom_field_options(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("option_id", "optionId"),
                ("only_options", "onlyOptions"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/option",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "options")

    def _create_custom_field_options(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"options": _required(params, "options")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/option",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"options": payload}

    def _update_custom_field_options(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"options": _required(params, "options")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/option",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"options": payload}

    def _reorder_custom_field_options(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        body: dict[str, Any] = {"customFieldOptionIds": _required(params, "option_ids")}
        _optional(
            params,
            (
                ("after", "after"),
                ("position", "position"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/option/move",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_context_id": context_id}

    def _delete_custom_field_option(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        option_id = _required(params, "option_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/option/{_seg(option_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_option_id": option_id}

    def _replace_custom_field_option(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        context_id = _required(params, "context_id")
        option_id = _required(params, "option_id")
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("replace_with", "replaceWith"),
                ("jql", "jql"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/field/{_seg(field_id)}/context/{_seg(context_id)}/option/{_seg(option_id)}/issue",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"replaced_option_id": option_id}

    def _list_field_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("project_ids", "projectId"),
                ("query", "query"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/config/fieldschemes", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "field_schemes")

    def _create_field_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/config/fieldschemes", json=body, headers=headers, auth=auth
        )
        return {"field_scheme": payload}

    def _get_field_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/config/fieldschemes/{_seg(scheme_id)}", headers=headers, auth=auth
        )
        return {"field_scheme": payload}

    def _update_field_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_field_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/config/fieldschemes/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"field_scheme": payload}

    def _delete_field_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/config/fieldschemes/{_seg(scheme_id)}",
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _clone_field_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/config/fieldschemes/{_seg(scheme_id)}/clone",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"field_scheme": payload}

    def _list_field_scheme_fields(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("field_ids", "fieldId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/config/fieldschemes/{_seg(scheme_id)}/fields",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "fields")

    def _get_field_scheme_field_parameters(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        field_id = _required(params, "field_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/config/fieldschemes/{_seg(scheme_id)}/fields/{_seg(field_id)}/parameters",
            headers=headers,
            auth=auth,
        )
        return {"parameters": payload}

    def _list_field_scheme_projects(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("project_ids", "projectId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/config/fieldschemes/{_seg(scheme_id)}/projects",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "projects")

    def _list_projects_with_field_schemes(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["projectId"] = _required_list(params, "project_ids")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/config/fieldschemes/projects", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "projects")

    def _update_field_scheme_fields(self, params: dict, credentials: dict) -> dict:
        body = _required(params, "associations")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", "/config/fieldschemes/fields", json=body, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _remove_field_scheme_fields(self, params: dict, credentials: dict) -> dict:
        body = _required(params, "associations")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            "/config/fieldschemes/fields",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _update_field_scheme_field_parameters(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _required(params, "parameters")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            "/config/fieldschemes/fields/parameters",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _remove_field_scheme_field_parameters(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _required(params, "parameters")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            "/config/fieldschemes/fields/parameters",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _assign_field_scheme_projects(self, params: dict, credentials: dict) -> dict:
        body = _required(params, "associations")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            "/config/fieldschemes/projects",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _get_issue_navigator_default_columns(
        self, params: dict, credentials: dict
    ) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/settings/columns", headers=headers, auth=auth)
        return {"columns": payload if isinstance(payload, list) else []}

    def _set_issue_navigator_default_columns(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {"columns": _required(params, "columns")}
        http, headers, auth = self._http(credentials)
        http.request("PUT", "/settings/columns", json=body, headers=headers, auth=auth)
        return {"updated_columns": params.get("columns")}

    # ---- Screens, tabs and screen schemes ----------------------------------

    def _list_screens(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("query", "queryString"),
                ("scope", "scope"),
                ("order_by", "orderBy"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/screens", params=query, headers=headers, auth=auth)
        return _paged(payload, "screens")

    def _create_screen(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/screens", json=body, headers=headers, auth=auth)
        return {"screen": payload}

    def _update_screen(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_screen requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/screens/{_seg(screen_id)}", json=body, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"screen": payload}

    def _delete_screen(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/screens/{_seg(screen_id)}", headers=headers, auth=auth
        )
        return {"deleted_screen_id": screen_id}

    def _list_screens_for_field(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/field/{_seg(field_id)}/screens", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "screens")

    def _add_field_to_default_screen(self, params: dict, credentials: dict) -> dict:
        field_id = _required(params, "field_id")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/screens/addToDefault/{_seg(field_id)}", headers=headers, auth=auth
        )
        return {"result": payload}

    def _list_screen_available_fields(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/screens/{_seg(screen_id)}/availableFields", headers=headers, auth=auth
        )
        return {"fields": payload if isinstance(payload, list) else []}

    def _list_screen_tabs(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("project_key", "projectKey"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/screens/{_seg(screen_id)}/tabs", params=query, headers=headers, auth=auth
        )
        return {"tabs": payload if isinstance(payload, list) else []}

    def _bulk_list_screen_tabs(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["maxResult"] = query.pop("maxResults")
        _query_flags(
            params,
            (
                ("screen_ids", "screenId"),
                ("tab_ids", "tabId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/screens/tabs", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "tabs")

    def _create_screen_tab(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/screens/{_seg(screen_id)}/tabs", json=body, headers=headers, auth=auth
        )
        return {"tab": payload}

    def _rename_screen_tab(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"tab": payload}

    def _delete_screen_tab(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_tab_id": tab_id}

    def _move_screen_tab(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        position = _required(params, "position")
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}/move/{_seg(position)}",
            headers=headers,
            auth=auth,
        )
        return {"moved_tab_id": tab_id}

    def _list_screen_tab_fields(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("project_key", "projectKey"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}/fields",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"fields": payload if isinstance(payload, list) else []}

    def _add_screen_tab_field(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("skip_field_association", "skipFieldAssociation"),), query
        )
        body: dict[str, Any] = {"fieldId": _required(params, "field_id")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}/fields",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"field": payload}

    def _remove_screen_tab_field(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        field_id = _required(params, "field_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}/fields/{_seg(field_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_field_id": field_id}

    def _move_screen_tab_field(self, params: dict, credentials: dict) -> dict:
        screen_id = _required(params, "screen_id")
        tab_id = _required(params, "tab_id")
        field_id = _required(params, "field_id")
        body = _optional(
            params,
            (
                ("after", "after"),
                ("position", "position"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "move_screen_tab_field requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/screens/{_seg(screen_id)}/tabs/{_seg(tab_id)}/fields/{_seg(field_id)}/move",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"moved_field_id": field_id}

    def _list_screen_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("query", "queryString"),
                ("order_by", "orderBy"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/screenscheme", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "screen_schemes")

    def _create_screen_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "screens": _required(params, "screens"),
        }
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/screenscheme", json=body, headers=headers, auth=auth)
        return {"screen_scheme": payload}

    def _update_screen_scheme(self, params: dict, credentials: dict) -> dict:
        screen_scheme_id = _required(params, "screen_scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("screens", "screens"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_screen_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/screenscheme/{_seg(screen_scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_screen_scheme_id": screen_scheme_id}

    def _delete_screen_scheme(self, params: dict, credentials: dict) -> dict:
        screen_scheme_id = _required(params, "screen_scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/screenscheme/{_seg(screen_scheme_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_screen_scheme_id": screen_scheme_id}

    # ---- Permission schemes ------------------------------------------------

    def _list_permission_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/permissionscheme", params=query, headers=headers, auth=auth
        )
        return {"permission_schemes": _field_list(payload, "permissionSchemes")}

    def _get_permission_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/permissionscheme/{_seg(scheme_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"permission_scheme": payload}

    def _create_permission_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(
            params,
            (
                ("description", "description"),
                ("permissions", "permissions"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/permissionscheme", json=body, headers=headers, auth=auth
        )
        return {"permission_scheme": payload}

    def _update_permission_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(
            params,
            (
                ("description", "description"),
                ("permissions", "permissions"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/permissionscheme/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"permission_scheme": payload}

    def _delete_permission_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/permissionscheme/{_seg(scheme_id)}", headers=headers, auth=auth
        )
        return {"deleted_scheme_id": scheme_id}

    def _list_permission_scheme_grants(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/permissionscheme/{_seg(scheme_id)}/permission",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"grants": _field_list(payload, "permissions")}

    def _get_permission_scheme_grant(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        grant_id = _required(params, "grant_id")
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/permissionscheme/{_seg(scheme_id)}/permission/{_seg(grant_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"grant": payload}

    def _create_permission_scheme_grant(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {
            "permission": _required(params, "permission"),
            "holder": _required(params, "holder"),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/permissionscheme/{_seg(scheme_id)}/permission",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"grant": payload}

    def _delete_permission_scheme_grant(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        grant_id = _required(params, "grant_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/permissionscheme/{_seg(scheme_id)}/permission/{_seg(grant_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_grant_id": grant_id}

    def _get_project_permission_scheme(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project_id_or_key)}/permissionscheme",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"permission_scheme": payload}

    def _assign_project_permission_scheme(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        body: dict[str, Any] = {"id": _required(params, "scheme_id")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/project/{_seg(project_id_or_key)}/permissionscheme",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"permission_scheme": payload}

    def _get_project_issue_security_scheme(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project_id_or_key)}/issuesecuritylevelscheme",
            headers=headers,
            auth=auth,
        )
        return {"security_scheme": payload}

    def _list_project_security_levels(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project_id_or_key)}/securitylevel",
            headers=headers,
            auth=auth,
        )
        return {"levels": _field_list(payload, "levels")}

    # ---- Notification schemes ----------------------------------------------

    def _list_notification_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("project_ids", "projectId"),
                ("only_default", "onlyDefault"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/notificationscheme", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "notification_schemes")

    def _get_notification_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/notificationscheme/{_seg(scheme_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"notification_scheme": payload}

    def _create_notification_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(
            params,
            (
                ("description", "description"),
                ("events", "notificationSchemeEvents"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/notificationscheme", json=body, headers=headers, auth=auth
        )
        return {"notification_scheme": payload}

    def _update_notification_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_notification_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/notificationscheme/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _add_notification_scheme_notifications(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"notificationSchemeEvents": _required(params, "events")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/notificationscheme/{_seg(scheme_id)}/notification",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _delete_notification_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/notificationscheme/{_seg(scheme_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_scheme_id": scheme_id}

    def _remove_notification_scheme_notification(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        notification_id = _required(params, "notification_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/notificationscheme/{_seg(scheme_id)}/notification/{_seg(notification_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_notification_id": notification_id}

    def _list_notification_scheme_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("scheme_ids", "notificationSchemeId"),
                ("project_ids", "projectId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/notificationscheme/project", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "mappings")

    # ---- Issue security schemes --------------------------------------------

    def _list_issue_security_schemes(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/issuesecurityschemes", headers=headers, auth=auth)
        return {"security_schemes": _field_list(payload, "issueSecuritySchemes")}

    def _search_issue_security_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("project_ids", "projectId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuesecurityschemes/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "security_schemes")

    def _get_issue_security_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issuesecurityschemes/{_seg(scheme_id)}", headers=headers, auth=auth
        )
        return {"security_scheme": payload}

    def _create_issue_security_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(
            params,
            (
                ("description", "description"),
                ("levels", "levels"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issuesecurityschemes", json=body, headers=headers, auth=auth
        )
        return {"security_scheme": payload}

    def _update_issue_security_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_issue_security_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuesecurityschemes/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _delete_issue_security_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issuesecurityschemes/{_seg(scheme_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_scheme_id": scheme_id}

    def _list_issue_security_levels(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("scheme_ids", "schemeId"),
                ("only_default", "onlyDefault"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuesecurityschemes/level", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "levels")

    def _get_issue_security_level(self, params: dict, credentials: dict) -> dict:
        level_id = _required(params, "level_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/securitylevel/{_seg(level_id)}", headers=headers, auth=auth
        )
        return {"level": payload}

    def _add_issue_security_levels(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"levels": _required(params, "levels")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuesecurityschemes/{_seg(scheme_id)}/level",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _update_issue_security_level(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        level_id = _required(params, "level_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_issue_security_level requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuesecurityschemes/{_seg(scheme_id)}/level/{_seg(level_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_level_id": level_id}

    def _remove_issue_security_level(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        level_id = _required(params, "level_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("replace_with", "replaceWith"),), query)
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issuesecurityschemes/{_seg(scheme_id)}/level/{_seg(level_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"deleted_level_id": level_id}

    def _set_default_issue_security_levels(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {"defaultValues": _required(params, "defaults")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            "/issuesecurityschemes/level/default",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_defaults": params.get("defaults")}

    def _list_issue_security_level_members(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("scheme_ids", "schemeId"),
                ("level_ids", "levelId"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuesecurityschemes/level/member",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "members")

    def _list_issue_security_scheme_members(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("level_ids", "issueSecurityLevelId"),), query)
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issuesecurityschemes/{_seg(scheme_id)}/members",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "members")

    def _add_issue_security_level_members(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        level_id = _required(params, "level_id")
        body: dict[str, Any] = {"members": _required(params, "members")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuesecurityschemes/{_seg(scheme_id)}/level/{_seg(level_id)}/member",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_level_id": level_id}

    def _remove_issue_security_level_member(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        level_id = _required(params, "level_id")
        member_id = _required(params, "member_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issuesecurityschemes/{_seg(scheme_id)}/level/{_seg(level_id)}/member/{_seg(member_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_member_id": member_id}

    def _list_issue_security_scheme_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("scheme_ids", "issueSecuritySchemeId"),
                ("project_ids", "projectId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuesecurityschemes/project", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "mappings")

    def _assign_issue_security_scheme_to_project(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {
            "projectId": _required(params, "project_id"),
            "schemeId": _required(params, "scheme_id"),
        }
        _optional(params, (("level_mappings", "oldToNewSecurityLevelMappings"),), body)
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            "/issuesecurityschemes/project",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"assigned_scheme_id": params.get("scheme_id")}

    # ---- Priority schemes --------------------------------------------------

    def _list_priority_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("priority_ids", "priorityId"),
                ("scheme_ids", "schemeId"),
                ("scheme_name", "schemeName"),
                ("only_default", "onlyDefault"),
                ("order_by", "orderBy"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/priorityscheme", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "priority_schemes")

    def _create_priority_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "defaultPriorityId": _required(params, "default_priority_id"),
            "priorityIds": _required(params, "priority_ids"),
        }
        _optional(
            params,
            (
                ("description", "description"),
                ("project_ids", "projectIds"),
                ("mappings", "mappings"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/priorityscheme", json=body, headers=headers, auth=auth
        )
        return {"priority_scheme": payload}

    def _update_priority_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("default_priority_id", "defaultPriorityId"),
                ("priorities", "priorities"),
                ("projects", "projects"),
                ("mappings", "mappings"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_priority_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/priorityscheme/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _delete_priority_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/priorityscheme/{_seg(scheme_id)}", headers=headers, auth=auth
        )
        return {"deleted_scheme_id": scheme_id}

    def _list_priority_scheme_priorities(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/priorityscheme/{_seg(scheme_id)}/priorities",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "priorities")

    def _list_priority_scheme_projects(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("project_ids", "projectId"),
                ("query", "query"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/priorityscheme/{_seg(scheme_id)}/projects",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "projects")

    def _list_available_priorities_for_scheme(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["schemeId"] = str(_required(params, "scheme_id"))
        _query_flags(
            params,
            (
                ("query", "query"),
                ("exclude", "exclude"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/priorityscheme/priorities/available",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "priorities")

    def _suggest_priority_scheme_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _optional(
            params,
            (
                ("scheme_id", "schemeId"),
                ("priorities", "priorities"),
                ("projects", "projects"),
                ("start_at", "startAt"),
            ),
        )
        if params.get("max_results") is not None:
            body["maxResults"] = _clamp(params["max_results"], 1, 100)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "suggest_priority_scheme_mappings requires at least one field",
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/priorityscheme/mappings", json=body, headers=headers, auth=auth
        )
        return {"suggestions": payload}

    # ---- Issue type schemes and issue type screen schemes ------------------

    def _list_issue_type_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("order_by", "orderBy"),
                ("query", "queryString"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetypescheme", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "issue_type_schemes")

    def _create_issue_type_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "issueTypeIds": _required(params, "issue_type_ids"),
        }
        _optional(
            params,
            (
                ("default_issue_type_id", "defaultIssueTypeId"),
                ("description", "description"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issuetypescheme", json=body, headers=headers, auth=auth
        )
        return {"issue_type_scheme": payload}

    def _list_issue_type_scheme_items(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("scheme_ids", "issueTypeSchemeId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetypescheme/mapping", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "items")

    def _list_issue_type_schemes_for_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["projectId"] = _required_list(params, "project_ids")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetypescheme/project", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "schemes")

    def _assign_issue_type_scheme_to_project(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {
            "issueTypeSchemeId": _required(params, "scheme_id"),
            "projectId": _required(params, "project_id"),
        }
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", "/issuetypescheme/project", json=body, headers=headers, auth=auth
        )
        return {"assigned_scheme_id": params.get("scheme_id")}

    def _update_issue_type_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("default_issue_type_id", "defaultIssueTypeId"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_issue_type_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuetypescheme/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _delete_issue_type_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/issuetypescheme/{_seg(scheme_id)}", headers=headers, auth=auth
        )
        return {"deleted_scheme_id": scheme_id}

    def _add_issue_types_to_issue_type_scheme(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"issueTypeIds": _required(params, "issue_type_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuetypescheme/{_seg(scheme_id)}/issuetype",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _reorder_issue_type_scheme_issue_types(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"issueTypeIds": _required(params, "issue_type_ids")}
        _optional(
            params,
            (
                ("after", "after"),
                ("position", "position"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuetypescheme/{_seg(scheme_id)}/issuetype/move",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _remove_issue_type_from_issue_type_scheme(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issuetypescheme/{_seg(scheme_id)}/issuetype/{_seg(issue_type_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_issue_type_id": issue_type_id}

    def _list_issue_type_screen_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("ids", "id"),
                ("query", "queryString"),
                ("order_by", "orderBy"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetypescreenscheme", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "issue_type_screen_schemes")

    def _create_issue_type_screen_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "issueTypeMappings": _required(params, "mappings"),
        }
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issuetypescreenscheme", json=body, headers=headers, auth=auth
        )
        return {"issue_type_screen_scheme": payload}

    def _list_issue_type_screen_scheme_items(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("scheme_ids", "issueTypeScreenSchemeId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetypescreenscheme/mapping", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "items")

    def _list_issue_type_screen_schemes_for_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["projectId"] = _required_list(params, "project_ids")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetypescreenscheme/project", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "schemes")

    def _assign_issue_type_screen_scheme_to_project(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {
            "issueTypeScreenSchemeId": _required(params, "scheme_id"),
            "projectId": _required(params, "project_id"),
        }
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            "/issuetypescreenscheme/project",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"assigned_scheme_id": params.get("scheme_id")}

    def _update_issue_type_screen_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_issue_type_screen_scheme requires at least one field",
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuetypescreenscheme/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _delete_issue_type_screen_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issuetypescreenscheme/{_seg(scheme_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_scheme_id": scheme_id}

    def _append_issue_type_screen_scheme_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"issueTypeMappings": _required(params, "mappings")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuetypescreenscheme/{_seg(scheme_id)}/mapping",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _set_issue_type_screen_scheme_default(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"screenSchemeId": _required(params, "screen_scheme_id")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/issuetypescreenscheme/{_seg(scheme_id)}/mapping/default",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _remove_issue_type_screen_scheme_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"issueTypeIds": _required(params, "issue_type_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/issuetypescreenscheme/{_seg(scheme_id)}/mapping/remove",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_scheme_id": scheme_id}

    def _list_issue_type_screen_scheme_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(params, (("query", "query"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/issuetypescreenscheme/{_seg(scheme_id)}/project",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _paged(payload, "projects")

    # ---- Workflows and transition rules ------------------------------------

    def _search_workflows(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("query", "queryString"),
                ("order_by", "orderBy"),
                ("scope", "scope"),
                ("is_active", "isActive"),
                ("project_id", "projectId"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/workflows/search", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "workflows")

    def _bulk_get_workflows(self, params: dict, credentials: dict) -> dict:
        body = _optional(
            params,
            (
                ("workflow_ids", "workflowIds"),
                ("workflow_names", "workflowNames"),
                ("project_and_issue_types", "projectAndIssueTypes"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "bulk_get_workflows requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/workflows", json=body, headers=headers, auth=auth)
        return {"result": payload}

    def _preview_workflows(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"projectId": _required(params, "project_id")}
        _optional(
            params,
            (
                ("issue_type_ids", "issueTypeIds"),
                ("workflow_ids", "workflowIds"),
                ("workflow_names", "workflowNames"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflows/preview", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _get_workflow_capabilities(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("workflow_id", "workflowId"),
                ("project_id", "projectId"),
                ("issue_type_id", "issueTypeId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/workflows/capabilities", params=query, headers=headers, auth=auth
        )
        return {"capabilities": payload}

    def _create_workflows(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "scope": _required(params, "scope"),
            "workflows": _required(params, "workflows"),
        }
        _optional(params, (("statuses", "statuses"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflows/create", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _validate_create_workflows(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"payload": _required(params, "payload")}
        _optional(params, (("validation_options", "validationOptions"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflows/create/validation", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _update_workflows(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"workflows": _required(params, "workflows")}
        _optional(params, (("statuses", "statuses"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflows/update", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _validate_update_workflows(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"payload": _required(params, "payload")}
        _optional(params, (("validation_options", "validationOptions"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflows/update/validation", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _copy_workflow(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "workflowId": _required(params, "workflow_id"),
            "workflowName": _required(params, "workflow_name"),
        }
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflows/copy", json=body, headers=headers, auth=auth
        )
        return {"workflow": payload}

    def _delete_inactive_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/workflow/{_seg(workflow_id)}", headers=headers, auth=auth
        )
        return {"deleted_workflow_id": workflow_id}

    def _get_default_workflow_editor(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/workflows/defaultEditor", headers=headers, auth=auth)
        return {"editor": payload}

    def _list_workflow_history(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        body: dict[str, Any] = {"workflowId": _required(params, "workflow_id")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflow/history/list",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"history": payload}

    def _get_workflow_history_version(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "workflowId": _required(params, "workflow_id"),
            "version": _required(params, "version"),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflow/history", json=body, headers=headers, auth=auth
        )
        return {"workflow": payload}

    def _list_workflow_project_usages(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflow/{_seg(workflow_id)}/projectUsages",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("projects"), "projects")

    def _list_workflow_scheme_usages(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflow/{_seg(workflow_id)}/workflowSchemes",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("workflowSchemes"), "workflow_schemes")

    def _list_workflow_issue_type_usages(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        project_id = _required(params, "project_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflow/{_seg(workflow_id)}/project/{_seg(project_id)}/issueTypeUsages",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("issueTypes"), "issue_types")

    def _list_workflow_transition_rules(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 10, 50)
        query["types"] = _required_list(params, "types")
        _query_flags(
            params,
            (
                ("keys", "keys"),
                ("workflow_names", "workflowNames"),
                ("with_tags", "withTags"),
                ("draft", "draft"),
            ),
            query,
        )
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/workflow/rule/config", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "workflows")

    def _update_workflow_transition_rules(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {"workflows": _required(params, "workflows")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", "/workflow/rule/config", json=body, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"result": payload}

    # ---- Workflow schemes and drafts ---------------------------------------

    def _list_workflow_schemes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/workflowscheme", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "workflow_schemes")

    def _get_workflow_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("return_draft_if_exists", "returnDraftIfExists"),), query
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"workflow_scheme": payload}

    def _create_workflow_scheme(self, params: dict, credentials: dict) -> dict:
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("default_workflow", "defaultWorkflow"),
                ("issue_type_mappings", "issueTypeMappings"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "create_workflow_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflowscheme", json=body, headers=headers, auth=auth
        )
        return {"workflow_scheme": payload}

    def _update_workflow_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("default_workflow", "defaultWorkflow"),
                ("issue_type_mappings", "issueTypeMappings"),
                ("update_draft_if_needed", "updateDraftIfNeeded"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_workflow_scheme requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _delete_workflow_scheme(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/workflowscheme/{_seg(scheme_id)}", headers=headers, auth=auth
        )
        return {"deleted_scheme_id": scheme_id}

    def _bulk_get_workflow_schemes(self, params: dict, credentials: dict) -> dict:
        body = _optional(
            params,
            (
                ("scheme_ids", "workflowSchemeIds"),
                ("project_ids", "projectIds"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "bulk_get_workflow_schemes requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflowscheme/read", json=body, headers=headers, auth=auth
        )
        return {"workflow_schemes": payload if isinstance(payload, list) else []}

    def _update_workflow_scheme_mappings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "id": _required(params, "scheme_id"),
            "name": _required(params, "name"),
            "description": _required(params, "description"),
            "version": _required(params, "version"),
        }
        _optional(
            params,
            (
                ("default_workflow_id", "defaultWorkflowId"),
                ("workflows_for_issue_types", "workflowsForIssueTypes"),
                ("status_mappings_by_workflows", "statusMappingsByWorkflows"),
                (
                    "status_mappings_by_issue_type_override",
                    "statusMappingsByIssueTypeOverride",
                ),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflowscheme/update", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _get_required_workflow_scheme_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {
            "id": _required(params, "scheme_id"),
            "workflowsForIssueTypes": _required(params, "workflows_for_issue_types"),
        }
        _optional(params, (("default_workflow_id", "defaultWorkflowId"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/workflowscheme/update/mappings", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _switch_project_workflow_scheme(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "projectId": _required(params, "project_id"),
            "targetSchemeId": _required(params, "target_scheme_id"),
        }
        _optional(
            params,
            (("mappings_by_issue_type_override", "mappingsByIssueTypeOverride"),),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            "/workflowscheme/project/switch",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"switched_project_id": params.get("project_id")}

    def _list_workflow_scheme_project_usages(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/projectUsages",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("projects"), "projects")

    def _get_workflow_scheme_default_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("return_draft_if_exists", "returnDraftIfExists"),), query
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/default",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"default_workflow": payload}

    def _set_workflow_scheme_default_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"workflow": _required(params, "workflow")}
        _optional(params, (("update_draft_if_needed", "updateDraftIfNeeded"),), body)
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/default",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _reset_workflow_scheme_default_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("update_draft_if_needed", "updateDraftIfNeeded"),), query
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/default",
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _get_workflow_scheme_issue_type(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("return_draft_if_exists", "returnDraftIfExists"),), query
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/issuetype/{_seg(issue_type_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"mapping": payload}

    def _set_workflow_scheme_issue_type(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        body: dict[str, Any] = {"workflow": _required(params, "workflow")}
        _optional(params, (("update_draft_if_needed", "updateDraftIfNeeded"),), body)
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/issuetype/{_seg(issue_type_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _delete_workflow_scheme_issue_type(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("update_draft_if_needed", "updateDraftIfNeeded"),), query
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/issuetype/{_seg(issue_type_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _get_workflow_scheme_workflow(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("workflow_name", "workflowName"),
                ("return_draft_if_exists", "returnDraftIfExists"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/workflow",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"mapping": payload}

    def _set_workflow_scheme_workflow(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        query["workflowName"] = str(_required(params, "workflow_name"))
        body = _optional(
            params,
            (
                ("issue_types", "issueTypes"),
                ("default_mapping", "defaultMapping"),
                ("update_draft_if_needed", "updateDraftIfNeeded"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "set_workflow_scheme_workflow requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/workflow",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _delete_workflow_scheme_workflow(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        query["workflowName"] = str(_required(params, "workflow_name"))
        _query_flags(
            params, (("update_draft_if_needed", "updateDraftIfNeeded"),), query
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/workflow",
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"workflow_scheme": payload}

    def _list_workflow_scheme_project_associations(
        self, params: dict, credentials: dict
    ) -> dict:
        query: dict[str, Any] = {}
        query["projectId"] = _required_list(params, "project_ids")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/workflowscheme/project", params=query, headers=headers, auth=auth
        )
        return {"associations": _field_list(payload, "values")}

    def _assign_workflow_scheme_to_project(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {"projectId": _required(params, "project_id")}
        _optional(params, (("scheme_id", "workflowSchemeId"),), body)
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", "/workflowscheme/project", json=body, headers=headers, auth=auth
        )
        return {"assigned_project_id": params.get("project_id")}

    def _create_workflow_scheme_draft(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/workflowscheme/{_seg(scheme_id)}/createdraft", headers=headers, auth=auth
        )
        return {"draft": payload}

    def _get_workflow_scheme_draft(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/draft", headers=headers, auth=auth
        )
        return {"draft": payload}

    def _update_workflow_scheme_draft(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("default_workflow", "defaultWorkflow"),
                ("issue_type_mappings", "issueTypeMappings"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_workflow_scheme_draft requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/draft",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"draft": payload}

    def _delete_workflow_scheme_draft(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/draft",
            headers=headers,
            auth=auth,
        )
        return {"deleted_scheme_id": scheme_id}

    def _publish_workflow_scheme_draft(self, params: dict, credentials: dict) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("validate_only", "validateOnly"),), query)
        body = _optional(params, (("status_mappings", "statusMappings"),))
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/workflowscheme/{_seg(scheme_id)}/draft/publish",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"published_scheme_id": scheme_id}

    def _get_workflow_scheme_draft_default_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/draft/default",
            headers=headers,
            auth=auth,
        )
        return {"default_workflow": payload}

    def _set_workflow_scheme_draft_default_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        body: dict[str, Any] = {"workflow": _required(params, "workflow")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/draft/default",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"draft": payload}

    def _reset_workflow_scheme_draft_default_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/draft/default",
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"draft": payload}

    def _get_workflow_scheme_draft_issue_type(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/draft/issuetype/{_seg(issue_type_id)}",
            headers=headers,
            auth=auth,
        )
        return {"mapping": payload}

    def _set_workflow_scheme_draft_issue_type(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        body: dict[str, Any] = {"workflow": _required(params, "workflow")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/draft/issuetype/{_seg(issue_type_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"draft": payload}

    def _delete_workflow_scheme_draft_issue_type(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        issue_type_id = _required(params, "issue_type_id")
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/draft/issuetype/{_seg(issue_type_id)}",
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"draft": payload}

    def _get_workflow_scheme_draft_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("workflow_name", "workflowName"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/workflowscheme/{_seg(scheme_id)}/draft/workflow",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"mapping": payload}

    def _set_workflow_scheme_draft_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        query["workflowName"] = str(_required(params, "workflow_name"))
        body = _optional(
            params,
            (
                ("issue_types", "issueTypes"),
                ("default_mapping", "defaultMapping"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "set_workflow_scheme_draft_workflow requires at least one field",
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/workflowscheme/{_seg(scheme_id)}/draft/workflow",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"draft": payload}

    def _delete_workflow_scheme_draft_workflow(
        self, params: dict, credentials: dict
    ) -> dict:
        scheme_id = _required(params, "scheme_id")
        query: dict[str, Any] = {}
        query["workflowName"] = str(_required(params, "workflow_name"))
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/workflowscheme/{_seg(scheme_id)}/draft/workflow",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"deleted_workflow_name": params.get("workflow_name")}

    # ---- Statuses (bulk) ---------------------------------------------------

    def _get_statuses_by_ids(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        query["id"] = _required_list(params, "ids")
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/statuses", params=query, headers=headers, auth=auth)
        return {"statuses": payload if isinstance(payload, list) else []}

    def _get_statuses_by_names(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        query["name"] = _required_list(params, "names")
        _query_flags(params, (("project_id", "projectId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/statuses/byNames", params=query, headers=headers, auth=auth
        )
        return {"statuses": payload if isinstance(payload, list) else []}

    def _create_statuses(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "scope": _required(params, "scope"),
            "statuses": _required(params, "statuses"),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/statuses", json=body, headers=headers, auth=auth)
        return {"statuses": payload if isinstance(payload, list) else []}

    def _update_statuses(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"statuses": _required(params, "statuses")}
        http, headers, auth = self._http(credentials)
        http.request("PUT", "/statuses", json=body, headers=headers, auth=auth)
        return {"updated_statuses": params.get("statuses")}

    def _delete_statuses(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        query["id"] = _required_list(params, "ids")
        http, headers, auth = self._http(credentials)
        http.request("DELETE", "/statuses", params=query, headers=headers, auth=auth)
        return {"deleted_ids": params.get("ids")}

    def _list_status_project_usages(self, params: dict, credentials: dict) -> dict:
        status_id = _required(params, "status_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/statuses/{_seg(status_id)}/projectUsages",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("projects"), "projects")

    def _list_status_issue_type_usages(self, params: dict, credentials: dict) -> dict:
        status_id = _required(params, "status_id")
        project_id = _required(params, "project_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/statuses/{_seg(status_id)}/project/{_seg(project_id)}/issueTypeUsages",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("issueTypes"), "issue_types")

    def _list_status_workflow_usages(self, params: dict, credentials: dict) -> dict:
        status_id = _required(params, "status_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("next_page_token", "nextPageToken"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/statuses/{_seg(status_id)}/workflowUsages",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _token_page(payload.get("workflows"), "workflows")

    # ---- Priorities, resolutions and issue types (admin) -------------------

    def _create_priority(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "statusColor": _required(params, "status_color"),
        }
        _optional(
            params,
            (
                ("description", "description"),
                ("icon_url", "iconUrl"),
                ("avatar_id", "avatarId"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/priority", json=body, headers=headers, auth=auth)
        return {"priority": payload}

    def _update_priority(self, params: dict, credentials: dict) -> dict:
        priority_id = _required(params, "priority_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("status_color", "statusColor"),
                ("description", "description"),
                ("icon_url", "iconUrl"),
                ("avatar_id", "avatarId"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_priority requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/priority/{_seg(priority_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_priority_id": priority_id}

    def _delete_priority(self, params: dict, credentials: dict) -> dict:
        priority_id = _required(params, "priority_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/priority/{_seg(priority_id)}", headers=headers, auth=auth
        )
        return {"deleted_priority_id": priority_id}

    def _set_default_priority(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"id": _required(params, "priority_id")}
        http, headers, auth = self._http(credentials)
        http.request("PUT", "/priority/default", json=body, headers=headers, auth=auth)
        return {"default_priority_id": params.get("priority_id")}

    def _move_priorities(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"ids": _required(params, "ids")}
        _optional(
            params,
            (
                ("after", "after"),
                ("position", "position"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request("PUT", "/priority/move", json=body, headers=headers, auth=auth)
        return {"moved_ids": params.get("ids")}

    def _create_resolution(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/resolution", json=body, headers=headers, auth=auth)
        return {"resolution": payload}

    def _update_resolution(self, params: dict, credentials: dict) -> dict:
        resolution_id = _required(params, "resolution_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/resolution/{_seg(resolution_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_resolution_id": resolution_id}

    def _delete_resolution(self, params: dict, credentials: dict) -> dict:
        resolution_id = _required(params, "resolution_id")
        query: dict[str, Any] = {}
        query["replaceWith"] = str(_required(params, "replace_with"))
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/resolution/{_seg(resolution_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"deleted_resolution_id": resolution_id}

    def _set_default_resolution(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"id": _required(params, "resolution_id")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", "/resolution/default", json=body, headers=headers, auth=auth
        )
        return {"default_resolution_id": params.get("resolution_id")}

    def _move_resolutions(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"ids": _required(params, "ids")}
        _optional(
            params,
            (
                ("after", "after"),
                ("position", "position"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request("PUT", "/resolution/move", json=body, headers=headers, auth=auth)
        return {"moved_ids": params.get("ids")}

    def _create_issue_type(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(
            params,
            (
                ("description", "description"),
                ("hierarchy_level", "hierarchyLevel"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/issuetype", json=body, headers=headers, auth=auth)
        return {"issue_type": payload}

    def _update_issue_type(self, params: dict, credentials: dict) -> dict:
        issue_type_id = _required(params, "issue_type_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
                ("avatar_id", "avatarId"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_issue_type requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/issuetype/{_seg(issue_type_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"issue_type": payload}

    def _delete_issue_type(self, params: dict, credentials: dict) -> dict:
        issue_type_id = _required(params, "issue_type_id")
        query: dict[str, Any] = {}
        _query_flags(
            params, (("alternative_issue_type_id", "alternativeIssueTypeId"),), query
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issuetype/{_seg(issue_type_id)}",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"deleted_issue_type_id": issue_type_id}

    def _list_issue_types_for_project(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        query["projectId"] = str(_required(params, "project_id"))
        _query_flags(params, (("level", "level"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issuetype/project", params=query, headers=headers, auth=auth
        )
        return {"issue_types": payload if isinstance(payload, list) else []}

    def _list_issue_type_property_keys(self, params: dict, credentials: dict) -> dict:
        issue_type_id = _required(params, "issue_type_id")
        return self._property_keys(
            credentials, f"/issuetype/{_seg(issue_type_id)}/properties"
        )

    def _get_issue_type_property(self, params: dict, credentials: dict) -> dict:
        issue_type_id = _required(params, "issue_type_id")
        property_key = _required(params, "property_key")
        return self._property_get(
            credentials,
            f"/issuetype/{_seg(issue_type_id)}/properties/{_seg(property_key)}",
        )

    def _set_issue_type_property(self, params: dict, credentials: dict) -> dict:
        issue_type_id = _required(params, "issue_type_id")
        property_key = _required(params, "property_key")
        return self._property_set(
            params,
            credentials,
            f"/issuetype/{_seg(issue_type_id)}/properties/{_seg(property_key)}",
            property_key,
        )

    def _delete_issue_type_property(self, params: dict, credentials: dict) -> dict:
        issue_type_id = _required(params, "issue_type_id")
        property_key = _required(params, "property_key")
        return self._property_delete(
            credentials,
            f"/issuetype/{_seg(issue_type_id)}/properties/{_seg(property_key)}",
            property_key,
        )

    # ---- Site settings, licensing and avatars (admin) ----------------------

    def _list_application_properties(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("key", "key"),
                ("permission_level", "permissionLevel"),
                ("key_filter", "keyFilter"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/application-properties", params=query, headers=headers, auth=auth
        )
        return {"properties": payload if isinstance(payload, list) else []}

    def _list_advanced_settings(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/application-properties/advanced-settings", headers=headers, auth=auth
        )
        return {"properties": payload if isinstance(payload, list) else []}

    def _set_application_property(self, params: dict, credentials: dict) -> dict:
        property_id = _required(params, "property_id")
        body: dict[str, Any] = {"value": _required(params, "value")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/application-properties/{_seg(property_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"property": payload}

    def _get_announcement_banner(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/announcementBanner", headers=headers, auth=auth)
        return {"banner": payload}

    def _set_announcement_banner(self, params: dict, credentials: dict) -> dict:
        body = _optional(
            params,
            (
                ("message", "message"),
                ("is_enabled", "isEnabled"),
                ("is_dismissible", "isDismissible"),
                ("visibility", "visibility"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "set_announcement_banner requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", "/announcementBanner", json=body, headers=headers, auth=auth
        )
        return {"updated_message": params.get("message")}

    def _list_time_tracking_providers(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/configuration/timetracking/list", headers=headers, auth=auth
        )
        return {"providers": payload if isinstance(payload, list) else []}

    def _select_time_tracking_provider(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"key": _required(params, "key")}
        _optional(
            params,
            (
                ("name", "name"),
                ("url", "url"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", "/configuration/timetracking", json=body, headers=headers, auth=auth
        )
        return {"selected_key": params.get("key")}

    def _set_time_tracking_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "workingHoursPerDay": _required(params, "working_hours_per_day"),
            "workingDaysPerWeek": _required(params, "working_days_per_week"),
            "timeFormat": _required(params, "time_format"),
            "defaultUnit": _required(params, "default_unit"),
        }
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            "/configuration/timetracking/options",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"settings": payload}

    def _get_license(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/instance/license", headers=headers, auth=auth)
        return {"license": payload}

    def _get_approximate_license_count(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/license/approximateLicenseCount", headers=headers, auth=auth
        )
        return {"license_count": payload}

    def _get_approximate_application_license_count(
        self, params: dict, credentials: dict
    ) -> dict:
        application_key = _required(params, "application_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/license/approximateLicenseCount/product/{_seg(application_key)}",
            headers=headers,
            auth=auth,
        )
        return {"license_count": payload}

    def _list_all_permissions(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/permissions", headers=headers, auth=auth)
        return {"permissions": _field_list(payload, "permissions")}

    def _list_events(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/events", headers=headers, auth=auth)
        return {"events": payload if isinstance(payload, list) else []}

    def _list_classification_levels(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("status", "status"),
                ("order_by", "orderBy"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/classification-levels", params=query, headers=headers, auth=auth
        )
        return {"classifications": _field_list(payload, "classifications")}

    def _list_system_avatars(self, params: dict, credentials: dict) -> dict:
        type = _required(params, "type")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/avatar/{_seg(type)}/system", headers=headers, auth=auth
        )
        return {"avatars": _field_list(payload, "system")}

    def _list_avatars(self, params: dict, credentials: dict) -> dict:
        type = _required(params, "type")
        entity_id = _required(params, "entity_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/universal_avatar/type/{_seg(type)}/owner/{_seg(entity_id)}",
            headers=headers,
            auth=auth,
        )
        return {"avatars": payload}

    def _delete_avatar(self, params: dict, credentials: dict) -> dict:
        type = _required(params, "type")
        entity_id = _required(params, "entity_id")
        avatar_id = _required(params, "avatar_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/universal_avatar/type/{_seg(type)}/owner/{_seg(entity_id)}/avatar/{_seg(avatar_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_avatar_id": avatar_id}

    # ---- Project roles and user administration -----------------------------

    def _list_all_project_roles(self, params: dict, credentials: dict) -> dict:
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/role", headers=headers, auth=auth)
        return {"roles": payload if isinstance(payload, list) else []}

    def _get_role(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(f"/role/{_seg(role_id)}", headers=headers, auth=auth)
        return {"role": payload}

    def _create_project_role(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        _optional(params, (("description", "description"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/role", json=body, headers=headers, auth=auth)
        return {"role": payload}

    def _update_project_role(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        body = _optional(
            params,
            (
                ("name", "name"),
                ("description", "description"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_project_role requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/role/{_seg(role_id)}", json=body, headers=headers, auth=auth
        )
        return {"role": payload}

    def _replace_project_role(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "description": _required(params, "description"),
        }
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", f"/role/{_seg(role_id)}", json=body, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"role": payload}

    def _delete_project_role(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("swap_role_id", "swap"),), query)
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", f"/role/{_seg(role_id)}", params=query, headers=headers, auth=auth
        )
        return {"deleted_role_id": role_id}

    def _list_role_default_actors(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/role/{_seg(role_id)}/actors", headers=headers, auth=auth
        )
        return {"actors": _field_list(payload, "actors")}

    def _add_role_default_actors(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        body = _optional(
            params,
            (
                ("account_ids", "user"),
                ("group_ids", "groupId"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "add_role_default_actors requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/role/{_seg(role_id)}/actors", json=body, headers=headers, auth=auth
        )
        return {"role": payload}

    def _remove_role_default_actor(self, params: dict, credentials: dict) -> dict:
        role_id = _required(params, "role_id")
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("account_id", "user"),
                ("group_id", "groupId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/role/{_seg(role_id)}/actors",
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"role": payload}

    def _set_project_role_actors(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        role_id = _required(params, "role_id")
        body: dict[str, Any] = {
            "categorisedActors": _required(params, "categorised_actors")
        }
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/project/{_seg(project_id_or_key)}/role/{_seg(role_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"role": payload}

    def _list_all_users_default(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 1000)
        if params.get("expand"):
            query["expand"] = _csv(params["expand"])
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/users", params=query, headers=headers, auth=auth)
        return _paged(payload, "users")

    def _find_user_keys_by_query(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        query["maxResult"] = query.pop("maxResults")
        query["query"] = str(_required(params, "query"))
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/user/search/query/key", params=query, headers=headers, auth=auth
        )
        return _paged(payload, "users")

    def _get_account_ids_for_users(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("usernames", "username"),
                ("keys", "key"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/user/bulk/migration", params=query, headers=headers, auth=auth
        )
        return {"users": payload if isinstance(payload, list) else []}

    def _create_user(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "emailAddress": _required(params, "email_address"),
            "products": _required(params, "products"),
        }
        _optional(params, (("display_name", "displayName"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/user", json=body, headers=headers, auth=auth)
        return {"user": payload}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        query["accountId"] = str(_required(params, "account_id"))
        http, headers, auth = self._http(credentials)
        http.request("DELETE", "/user", params=query, headers=headers, auth=auth)
        return {"deleted_account_id": params.get("account_id")}

    def _set_user_default_columns(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(params, (("account_id", "accountId"),), query)
        body: dict[str, Any] = {"columns": _required(params, "columns")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", "/user/columns", json=body, params=query, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _reset_user_default_columns(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(params, (("account_id", "accountId"),), query)
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE", "/user/columns", params=query, headers=headers, auth=auth
        )
        return {"reset_account_id": params.get("account_id")}

    # ---- Projects: avatars, classification, email, templates and policies --

    def _set_project_avatar(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        body: dict[str, Any] = {"id": _required(params, "avatar_id")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/project/{_seg(project_id_or_key)}/avatar",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_project_id_or_key": project_id_or_key}

    def _delete_project_avatar(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        avatar_id = _required(params, "avatar_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/project/{_seg(project_id_or_key)}/avatar/{_seg(avatar_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_avatar_id": avatar_id}

    def _get_project_classification_config(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project_id_or_key)}/classification-config",
            headers=headers,
            auth=auth,
        )
        return {"classification_config": payload}

    def _get_project_default_classification(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project_id_or_key)}/classification-level/default",
            headers=headers,
            auth=auth,
        )
        return {"classification": payload}

    def _set_project_default_classification(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        body: dict[str, Any] = {"id": _required(params, "classification_id")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/project/{_seg(project_id_or_key)}/classification-level/default",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_project_id_or_key": project_id_or_key}

    def _remove_project_default_classification(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/project/{_seg(project_id_or_key)}/classification-level/default",
            headers=headers,
            auth=auth,
        )
        return {"cleared_project_id_or_key": project_id_or_key}

    def _get_project_email(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/{_seg(project_id)}/email", headers=headers, auth=auth
        )
        return {"email": payload}

    def _set_project_email(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        body: dict[str, Any] = {"emailAddress": _required(params, "email_address")}
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT",
            f"/project/{_seg(project_id)}/email",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_project_id": project_id}

    def _get_accessible_project_type(self, params: dict, credentials: dict) -> dict:
        project_type_key = _required(params, "project_type_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/project/type/{_seg(project_type_key)}/accessible",
            headers=headers,
            auth=auth,
        )
        return {"project_type": payload}

    def _delete_project_async(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/project/{_seg(project_id_or_key)}/delete", headers=headers, auth=auth
        )
        return {"task": payload}

    def _find_components_for_projects(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params, 50, 100)
        _query_flags(
            params,
            (
                ("project_ids_or_keys", "projectIdsOrKeys"),
                ("order_by", "orderBy"),
                ("query", "query"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/component", params=query, headers=headers, auth=auth)
        return _paged(payload, "components")

    def _create_project_from_template(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "details": _required(params, "details"),
            "template": _required(params, "template"),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/project-template", json=body, headers=headers, auth=auth
        )
        return {"task": payload}

    def _get_live_project_template(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("project_id", "projectId"),
                ("template_key", "templateKey"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/project-template/live-template", params=query, headers=headers, auth=auth
        )
        return {"template": payload}

    def _save_project_template(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"templateName": _required(params, "template_name")}
        _optional(
            params,
            (
                ("template_description", "templateDescription"),
                ("template_from_project", "templateFromProjectRequest"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/project-template/save-template", json=body, headers=headers, auth=auth
        )
        return {"template": payload}

    def _edit_project_template(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"templateKey": _required(params, "template_key")}
        _optional(
            params,
            (
                ("template_name", "templateName"),
                ("template_description", "templateDescription"),
                ("template_generation_options", "templateGenerationOptions"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            "/project-template/edit-template",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"template": payload}

    def _delete_project_template(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        query["templateKey"] = str(_required(params, "template_key"))
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            "/project-template/remove-template",
            params=query,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _list_policies(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("cursor", "cursor"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/policies", params=query, headers=headers, auth=auth)
        return _cursor_page(payload, "policies")

    def _get_project_policy_state(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/policies/project/{_seg(project_id_or_key)}", headers=headers, auth=auth
        )
        return {"policy_state": payload}

    def _list_project_policy_rules(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        query: dict[str, Any] = {}
        _query_flags(params, (("rule_type_ids", "ruleTypeIds"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/policies/project/{_seg(project_id_or_key)}/rules",
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"rules": payload if isinstance(payload, list) else []}

    def _set_project_policies(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        body: dict[str, Any] = {"policyIds": _required(params, "policy_ids")}
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/policies/project/{_seg(project_id_or_key)}/policies",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _validate_project_policies(self, params: dict, credentials: dict) -> dict:
        project_id_or_key = _required(params, "project_id_or_key")
        body: dict[str, Any] = {"policyIds": _required(params, "policy_ids")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/policies/project/{_seg(project_id_or_key)}/validate",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"result": payload}

    def _apply_policy_to_projects(self, params: dict, credentials: dict) -> dict:
        policy_id = _required(params, "policy_id")
        body: dict[str, Any] = {"projectIds": _required(params, "project_ids")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/policies/{_seg(policy_id)}/apply", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _remove_policy_from_projects(self, params: dict, credentials: dict) -> dict:
        policy_id = _required(params, "policy_id")
        body: dict[str, Any] = {"projectIds": _required(params, "project_ids")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/policies/{_seg(policy_id)}/remove", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    # ---- Plans and plan teams ----------------------------------------------

    def _list_plans(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(
            params,
            (
                ("cursor", "cursor"),
                ("include_trashed", "includeTrashed"),
                ("include_archived", "includeArchived"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json("/plans/plan", params=query, headers=headers, auth=auth)
        return _cursor_page(payload, "plans")

    def _get_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("use_group_id", "useGroupId"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/plans/plan/{_seg(plan_id)}", params=query, headers=headers, auth=auth
        )
        return {"plan": payload}

    def _create_plan(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(params, (("use_group_id", "useGroupId"),), query)
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "issueSources": _required(params, "issue_sources"),
            "scheduling": _required(params, "scheduling"),
        }
        _optional(
            params,
            (
                ("lead_account_id", "leadAccountId"),
                ("permissions", "permissions"),
                ("exclusion_rules", "exclusionRules"),
                ("cross_project_releases", "crossProjectReleases"),
                ("custom_fields", "customFields"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/plans/plan", json=body, params=query, headers=headers, auth=auth
        )
        return {"plan_id": payload}

    def _update_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        query: dict[str, Any] = {}
        _query_flags(params, (("use_group_id", "useGroupId"),), query)
        body = _required(params, "operations")
        http, headers, auth = self._http(credentials)
        headers = {**headers, "Content-Type": "application/json-patch+json"}
        http.request(
            "PUT",
            f"/plans/plan/{_seg(plan_id)}",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"updated_plan_id": plan_id}

    def _archive_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", f"/plans/plan/{_seg(plan_id)}/archive", headers=headers, auth=auth
        )
        return {"archived_plan_id": plan_id}

    def _trash_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "PUT", f"/plans/plan/{_seg(plan_id)}/trash", headers=headers, auth=auth
        )
        return {"trashed_plan_id": plan_id}

    def _duplicate_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        body: dict[str, Any] = {"name": _required(params, "name")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/plans/plan/{_seg(plan_id)}/duplicate",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"plan_id": payload}

    def _list_plan_teams(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(params, (("cursor", "cursor"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/plans/plan/{_seg(plan_id)}/team",
            params=query,
            headers=headers,
            auth=auth,
        )
        return _cursor_page(payload, "teams")

    def _add_atlassian_team_to_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        body: dict[str, Any] = {
            "id": _required(params, "team_id"),
            "planningStyle": _required(params, "planning_style"),
        }
        _optional(
            params,
            (
                ("capacity", "capacity"),
                ("issue_source_id", "issueSourceId"),
                ("sprint_length", "sprintLength"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/plans/plan/{_seg(plan_id)}/team/atlassian",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"added_team_id": params.get("team_id")}

    def _get_plan_atlassian_team(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        team_id = _required(params, "team_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/plans/plan/{_seg(plan_id)}/team/atlassian/{_seg(team_id)}",
            headers=headers,
            auth=auth,
        )
        return {"team": payload}

    def _update_plan_atlassian_team(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        team_id = _required(params, "team_id")
        body = _required(params, "operations")
        http, headers, auth = self._http(credentials)
        headers = {**headers, "Content-Type": "application/json-patch+json"}
        http.request(
            "PUT",
            f"/plans/plan/{_seg(plan_id)}/team/atlassian/{_seg(team_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_team_id": team_id}

    def _remove_atlassian_team_from_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        team_id = _required(params, "team_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/plans/plan/{_seg(plan_id)}/team/atlassian/{_seg(team_id)}",
            headers=headers,
            auth=auth,
        )
        return {"removed_team_id": team_id}

    def _create_plan_only_team(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "planningStyle": _required(params, "planning_style"),
        }
        _optional(
            params,
            (
                ("capacity", "capacity"),
                ("issue_source_id", "issueSourceId"),
                ("member_account_ids", "memberAccountIds"),
                ("sprint_length", "sprintLength"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            f"/plans/plan/{_seg(plan_id)}/team/planonly",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"team_id": payload}

    def _get_plan_only_team(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        team_id = _required(params, "team_id")
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            f"/plans/plan/{_seg(plan_id)}/team/planonly/{_seg(team_id)}",
            headers=headers,
            auth=auth,
        )
        return {"team": payload}

    def _update_plan_only_team(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        team_id = _required(params, "team_id")
        body = _required(params, "operations")
        http, headers, auth = self._http(credentials)
        headers = {**headers, "Content-Type": "application/json-patch+json"}
        http.request(
            "PUT",
            f"/plans/plan/{_seg(plan_id)}/team/planonly/{_seg(team_id)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        return {"updated_team_id": team_id}

    def _delete_plan_only_team(self, params: dict, credentials: dict) -> dict:
        plan_id = _required(params, "plan_id")
        team_id = _required(params, "team_id")
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/plans/plan/{_seg(plan_id)}/team/planonly/{_seg(team_id)}",
            headers=headers,
            auth=auth,
        )
        return {"deleted_team_id": team_id}

    # ---- Issues: bulk properties, worklogs, archive, limits and agents -----

    def _archive_issues_by_jql(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"jql": _required(params, "jql")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issue/archive", json=body, headers=headers, auth=auth
        )
        return {"task": payload}

    def _export_archived_issues(self, params: dict, credentials: dict) -> dict:
        body = _optional(
            params,
            (
                ("projects", "projects"),
                ("issue_types", "issueTypes"),
                ("reporters", "reporters"),
                ("archived_by", "archivedBy"),
                ("archived_date_range", "archivedDateRange"),
            ),
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", "/issues/archive/export", json=body, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"task": payload}

    def _get_issue_limit_report(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(params, (("is_returning_keys", "isReturningKeys"),), query)
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issue/limit/report", params=query, headers=headers, auth=auth
        )
        return {"report": payload}

    def _get_issue_adf_limit_report(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("is_returning_keys", "isReturningKeys"),
                ("field_types", "fieldType"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/issue/limit/adf/report", params=query, headers=headers, auth=auth
        )
        return {"report": payload}

    def _bulk_delete_worklogs(self, params: dict, credentials: dict) -> dict:
        issue_id_or_key = _required(params, "issue_id_or_key")
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("adjust_estimate", "adjustEstimate"),
                ("override_editable_flag", "overrideEditableFlag"),
            ),
            query,
        )
        body: dict[str, Any] = {"ids": _required(params, "worklog_ids")}
        http, headers, auth = self._http(credentials)
        http.request(
            "DELETE",
            f"/issue/{_seg(issue_id_or_key)}/worklog",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"deleted_worklog_ids": params.get("worklog_ids")}

    def _bulk_move_worklogs(self, params: dict, credentials: dict) -> dict:
        issue_id_or_key = _required(params, "issue_id_or_key")
        query: dict[str, Any] = {}
        _query_flags(
            params,
            (
                ("adjust_estimate", "adjustEstimate"),
                ("override_editable_flag", "overrideEditableFlag"),
            ),
            query,
        )
        body: dict[str, Any] = {
            "ids": _required(params, "worklog_ids"),
            "issueIdOrKey": _required(params, "target_issue_id_or_key"),
        }
        http, headers, auth = self._http(credentials)
        http.request(
            "POST",
            f"/issue/{_seg(issue_id_or_key)}/worklog/move",
            json=body,
            params=query,
            headers=headers,
            auth=auth,
        )
        return {"moved_worklog_ids": params.get("worklog_ids")}

    def _bulk_set_issues_properties(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "entitiesIds": _required(params, "issue_ids"),
            "properties": _required(params, "properties"),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issue/properties", json=body, headers=headers, auth=auth
        )
        return {"task": payload}

    def _bulk_set_issue_properties_by_issue(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {"issues": _required(params, "issues")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/issue/properties/multi", json=body, headers=headers, auth=auth
        )
        return {"task": payload}

    def _bulk_set_issue_property(self, params: dict, credentials: dict) -> dict:
        property_key = _required(params, "property_key")
        body = _optional(
            params,
            (
                ("value", "value"),
                ("expression", "expression"),
                ("filter", "filter"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "bulk_set_issue_property requires at least one field"
            )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/issue/properties/{_seg(property_key)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"task": payload}

    def _bulk_delete_issue_property(self, params: dict, credentials: dict) -> dict:
        property_key = _required(params, "property_key")
        body = _optional(
            params,
            (
                ("issue_ids", "entityIds"),
                ("current_value", "currentValue"),
            ),
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/issue/properties/{_seg(property_key)}",
            json=body,
            headers=headers,
            auth=auth,
        )
        payload = _resp_json(resp)
        return {"task": payload}

    def _bulk_move_issues(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "targetToSourcesMapping": _required(params, "target_to_sources_mapping")
        }
        _optional(params, (("send_bulk_notification", "sendBulkNotification"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/bulk/issues/move", json=body, headers=headers, auth=auth
        )
        return {"task": payload}

    def _bulk_edit_dashboards(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "action": _required(params, "action"),
            "entityIds": _required(params, "dashboard_ids"),
        }
        _optional(
            params,
            (
                ("change_owner_details", "changeOwnerDetails"),
                ("permission_details", "permissionDetails"),
                ("extend_admin_permissions", "extendAdminPermissions"),
            ),
            body,
        )
        http, headers, auth = self._http(credentials)
        resp = http.request(
            "PUT", "/dashboard/bulk/edit", json=body, headers=headers, auth=auth
        )
        payload = _resp_json(resp)
        return {"result": payload}

    def _start_agent_sessions_batch(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "clientMutationId": _required(params, "client_mutation_id"),
            "invocations": _required(params, "invocations"),
        }
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/agents/bulk/invoke/batch", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _start_agent_sessions_uniform(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "clientMutationId": _required(params, "client_mutation_id"),
            "agentId": _required(params, "agent_id"),
            "issueIds": _required(params, "issue_ids"),
        }
        _optional(params, (("user_prompt", "userPrompt"),), body)
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/agents/bulk/invoke/uniform", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    # ---- JQL administration and board projects -----------------------------

    def _list_invalid_jql_searches(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 100))
        }
        _query_flags(
            params,
            (
                ("next_page_token", "nextPageToken"),
                ("account_id", "userAccountId"),
            ),
            query,
        )
        http, headers, auth = self._http(credentials)
        payload = http.get_json(
            "/invalid-jqls-access-log", params=query, headers=headers, auth=auth
        )
        return _token_page(payload, "entries", "entries")

    def _convert_jql_user_identifiers(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"queryStrings": _required(params, "queries")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json(
            "/jql/pdcleaner", json=body, headers=headers, auth=auth
        )
        return {"result": payload}

    def _sanitize_jql(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"queries": _required(params, "queries")}
        http, headers, auth = self._http(credentials)
        payload = http.post_json("/jql/sanitize", json=body, headers=headers, auth=auth)
        return {"queries": _field_list(payload, "queries")}

    def _list_board_projects_full(self, params: dict, credentials: dict) -> dict:
        board_id = _required(params, "board_id")
        http, headers, auth = self._http(credentials, _AGILE_API)
        payload = http.get_json(
            f"/board/{_seg(board_id)}/project/full", headers=headers, auth=auth
        )
        return {"projects": _field_list(payload, "values")}


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _csv(value) -> str:
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)


def _project_ref(project_id_or_key: str) -> dict:
    s = str(project_id_or_key)
    if s.isdigit():
        return {"id": s}
    return {"key": s}


def _issuetype_ref(issue_type: str) -> dict:
    s = str(issue_type)
    if s.isdigit():
        return {"id": s}
    return {"name": s}


def _next_start_at(payload: dict, key: str = "values") -> Optional[int]:
    if not isinstance(payload, dict) or payload.get("isLast"):
        return None
    start_at = payload.get("startAt")
    max_results = payload.get("maxResults")
    values = payload.get(key)
    if start_at is None or max_results is None or values is None:
        return None
    if not values:
        return None
    next_start = int(start_at) + len(values)
    total = payload.get("total")
    if total is not None and next_start >= int(total):
        return None
    return next_start


def _seg(value: Any) -> str:
    """Escape a caller-supplied value for use as a single URL path segment."""
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _page_query(params: dict, default: int = 50, cap: int = 100) -> dict:
    return {
        "startAt": str(max(0, int(params.get("start_at", 0) or 0))),
        "maxResults": str(_clamp(params.get("max_results", default), 1, cap)),
    }


def _page(payload: Any, key: str = "values") -> dict:
    """Shape a Jira PageBean into list + pagination fields."""
    if not isinstance(payload, dict):
        return {"items": payload if isinstance(payload, list) else []}
    return {
        "items": payload.get(key, []),
        "total": payload.get("total"),
        "is_last": payload.get("isLast"),
        "next_start_at": _next_start_at(payload, key),
    }


def _paged(payload: Any, name: str, key: str = "values") -> dict:
    shaped = _page(payload, key)
    shaped[name] = shaped.pop("items")
    return shaped


def _resp_json(resp) -> Any:
    if not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError:
        return {}


def _decode_base64(value: Any, name: str) -> bytes:
    try:
        return base64.b64decode(str(value), validate=True)
    except (binascii.Error, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, f"{name} must be base64-encoded") from e


def _capped_bytes(data: bytes) -> bytes:
    if len(data) > _MAX_ATTACHMENT_BYTES:
        raise ExecutionError(
            BAD_REQUEST, f"download exceeds {_MAX_ATTACHMENT_BYTES} bytes"
        )
    return data


def _str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value]
    return [str(value)]


def _required_list(params: dict, name: str) -> list[str]:
    values = _str_list(params.get(name))
    if not values:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return values


def _bool_str(value: Any) -> str:
    return "true" if value else "false"


def _optional(params: dict, mapping: tuple, target: Optional[dict] = None) -> dict:
    """Copy non-empty params into ``target`` under their Jira names."""
    out = {} if target is None else target
    for src, dst in mapping:
        value = params.get(src)
        if value is None or value == "":
            continue
        out[dst] = value
    return out


def _query_flags(params: dict, mapping: tuple, target: dict) -> dict:
    """Copy optional query params, rendering booleans and lists as Jira expects."""
    for src, dst in mapping:
        value = params.get(src)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            target[dst] = _bool_str(value)
        elif isinstance(value, (list, tuple)):
            target[dst] = [str(v) for v in value]
        else:
            target[dst] = str(value)
    return target


def _issue_fields(item: dict) -> dict:
    """Build the ``fields`` object for an issue create payload."""
    project = _required(item, "project_id_or_key")
    summary = _required(item, "summary")
    issue_type = _required(item, "issue_type")
    fields: dict[str, Any] = {
        "project": _project_ref(project),
        "summary": summary,
        "issuetype": _issuetype_ref(issue_type),
    }
    if item.get("description") is not None:
        fields["description"] = _to_adf(item["description"])
    if item.get("assignee_account_id"):
        fields["assignee"] = {"accountId": str(item["assignee_account_id"])}
    if item.get("reporter_account_id"):
        fields["reporter"] = {"accountId": str(item["reporter_account_id"])}
    if item.get("priority"):
        fields["priority"] = {"name": str(item["priority"])}
    if item.get("labels"):
        fields["labels"] = [str(label) for label in item["labels"]]
    if item.get("parent_key"):
        fields["parent"] = {"key": str(item["parent_key"])}
    if item.get("due_date"):
        fields["duedate"] = str(item["due_date"])
    if item.get("custom_fields"):
        fields.update(item["custom_fields"])
    return fields


_SHARE_TYPES = {
    "global",
    "loggedin",
    "authenticated",
    "group",
    "project",
    "projectRole",
    "user",
}


def _share_permissions(items: Any) -> list[dict]:
    """Translate flat share-permission inputs into Jira SharePermission objects."""
    out = []
    for item in items or []:
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, "share permissions must be objects")
        kind = str(item.get("type") or "")
        if kind not in _SHARE_TYPES:
            raise ExecutionError(BAD_REQUEST, f"unsupported share type: {kind}")
        perm: dict[str, Any] = {"type": kind}
        if item.get("project_id"):
            perm["project"] = {"id": str(item["project_id"])}
        if item.get("project_role_id"):
            perm["role"] = {"id": int(item["project_role_id"])}
        if item.get("group_id"):
            perm["group"] = {"groupId": str(item["group_id"])}
        if item.get("account_id"):
            perm["user"] = {"accountId": str(item["account_id"])}
        out.append(perm)
    return out


def _current_share_permissions(items: Any) -> list[dict]:
    """Reduce SharePermission objects read from Jira to the references a write needs."""
    out = []
    for item in items or []:
        if not isinstance(item, dict) or not item.get("type"):
            continue
        perm: dict[str, Any] = {"type": item["type"]}
        if (item.get("project") or {}).get("id") is not None:
            perm["project"] = {"id": str(item["project"]["id"])}
        if (item.get("role") or {}).get("id") is not None:
            perm["role"] = {"id": int(item["role"]["id"])}
        if (item.get("group") or {}).get("groupId"):
            perm["group"] = {"groupId": str(item["group"]["groupId"])}
        if (item.get("user") or {}).get("accountId"):
            perm["user"] = {"accountId": str(item["user"]["accountId"])}
        out.append(perm)
    return out


def _query_value(url: Any, name: str) -> Optional[str]:
    """Pull one query parameter out of a Jira-provided paging URL."""
    if not isinstance(url, str) or not url:
        return None
    values = parse_qs(urlparse(url).query).get(name)
    return values[0] if values else None


def _remote_link_body(params: dict) -> dict:
    """Build a RemoteIssueLinkRequest from flat params."""
    url = _required(params, "url")
    title = _required(params, "title")
    obj: dict[str, Any] = {"url": str(url), "title": str(title)}
    _optional(params, (("summary", "summary"),), obj)
    if params.get("icon_url"):
        obj["icon"] = {"url16x16": str(params["icon_url"])}
    if params.get("resolved") is not None:
        obj["status"] = {"resolved": bool(params["resolved"])}
    body: dict[str, Any] = {"object": obj}
    _optional(
        params,
        (("global_id", "globalId"), ("relationship", "relationship")),
        body,
    )
    application = _optional(
        params, (("application_type", "type"), ("application_name", "name"))
    )
    if application:
        body["application"] = application
    return body


_PROJECT_FIELDS = (
    ("description", "description"),
    ("assignee_type", "assigneeType"),
    ("category_id", "categoryId"),
    ("url", "url"),
)

_COMPONENT_FIELDS = (
    ("description", "description"),
    ("lead_account_id", "leadAccountId"),
    ("assignee_type", "assigneeType"),
)

_VERSION_FIELDS = (
    ("description", "description"),
    ("start_date", "startDate"),
    ("release_date", "releaseDate"),
    ("released", "released"),
    ("archived", "archived"),
)

_SHARE_INPUT_TYPES = {
    "global",
    "authenticated",
    "group",
    "project",
    "projectRole",
    "user",
}


def _filter_body(params: dict) -> dict:
    body = _optional(params, (("jql", "jql"), ("description", "description")))
    if params.get("favourite") is not None:
        body["favourite"] = bool(params["favourite"])
    if params.get("share_permissions") is not None:
        body["sharePermissions"] = _share_permissions(params["share_permissions"])
    if params.get("edit_permissions") is not None:
        body["editPermissions"] = _share_permissions(params["edit_permissions"])
    return body


def _dashboard_body(params: dict) -> dict:
    body: dict[str, Any] = {"name": str(_required(params, "name"))}
    _optional(params, (("description", "description"),), body)
    body["sharePermissions"] = _share_permissions(params.get("share_permissions"))
    body["editPermissions"] = _share_permissions(params.get("edit_permissions"))
    return body


def _extend_admin(params: dict) -> Optional[dict]:
    if params.get("extend_admin_permissions") is None:
        return None
    return {"extendAdminPermissions": _bool_str(params["extend_admin_permissions"])}


_GADGET_COLORS = {"blue", "red", "yellow", "green", "cyan", "purple", "gray", "white"}


def _gadget_body(params: dict) -> dict:
    body = _optional(params, (("title", "title"),))
    if params.get("color"):
        if params["color"] not in _GADGET_COLORS:
            raise ExecutionError(BAD_REQUEST, f"unsupported color: {params['color']}")
        body["color"] = params["color"]
    if params.get("column") is not None or params.get("row") is not None:
        body["position"] = {
            "column": int(params.get("column") or 0),
            "row": int(params.get("row") or 0),
        }
    return body


def _rank_body(params: dict) -> dict:
    body: dict[str, Any] = {"issues": _required_list(params, "issues")}
    _optional(
        params,
        (
            ("rank_before_issue", "rankBeforeIssue"),
            ("rank_after_issue", "rankAfterIssue"),
        ),
        body,
    )
    if "rankBeforeIssue" in body and "rankAfterIssue" in body:
        raise ExecutionError(
            BAD_REQUEST, "provide only one of rank_before_issue or rank_after_issue"
        )
    if params.get("rank_custom_field_id") is not None:
        body["rankCustomFieldId"] = int(params["rank_custom_field_id"])
    return body


def _to_adf(value: Any) -> dict:
    """Wrap plain strings as ADF; pass structured ADF docs through unchanged."""
    if isinstance(value, dict) and value.get("type") == "doc":
        return value
    text = "" if value is None else str(value)
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": text}],
            }
        ],
    }


def _field_list(payload: Any, key: str) -> list:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    return payload.get(key) or []


def _token_page(payload: Any, name: str, key: str = "values") -> dict:
    """Shape a nextPageToken page into list + cursor fields."""
    if not isinstance(payload, dict):
        return {name: [], "next_page_token": None}
    return {
        name: payload.get(key, []),
        "next_page_token": payload.get("nextPageToken"),
    }


def _cursor_page(payload: Any, name: str) -> dict:
    """Shape a cursor-paginated page (plans, teams) into list + cursor fields."""
    if not isinstance(payload, dict):
        return {name: [], "next_cursor": None, "is_last": True}
    return {
        name: payload.get("values", []),
        "next_cursor": payload.get("nextPageCursor") or None,
        "is_last": payload["last"] if "last" in payload else payload.get("isLast"),
        "total": payload.get("total"),
    }
