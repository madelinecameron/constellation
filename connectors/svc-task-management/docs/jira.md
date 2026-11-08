# Jira Cloud Connector Spec

**Provider ID:** `jira`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Jira Cloud projects, issues, JQL searches, workflow transitions, comments, worklogs, filters, dashboards, users and groups, webhooks, and Jira Software boards, sprints and epics. Read project metadata and issue types; search via JQL; create/update issues with assignee/priority/labels/parent/due_date/custom_fields; apply workflow transitions; add comments. Description and comment bodies accept plain text (auto-wrapped as ADF).

## Provider config

```go
"jira": {
    ID:              "jira",
    DisplayName:     "Jira Cloud",
    Description:     "Manage Jira projects, issues, JQL searches, transitions, and comments",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://auth.atlassian.com/authorize",
    TokenURL:        "https://auth.atlassian.com/oauth/token",
    ClientIDEnv:     "JIRA_CLIENT_ID",
    ClientSecretEnv: "JIRA_CLIENT_SECRET",
    AdditionalAuthParams: map[string]string{
        "audience": "api.atlassian.com",
        "prompt":   "consent",
    },
},
```

## Auth setup (operator notes)

Atlassian 3LO OAuth. The operator registers an OAuth 2.0 (3LO) app at <https://developer.atlassian.com/console/myapps/>:

1. Create an OAuth 2.0 (3LO) app, add the Jira API permission.
2. Add redirect URI: `{host}/v1/integrations/jira/connect/callback`.
3. Copy Client ID / Secret into `JIRA_CLIENT_ID` / `JIRA_CLIENT_SECRET`.
4. The provider config injects `audience=api.atlassian.com` (required by Atlassian) and `prompt=consent` (forces the cloud-site picker each time so users can select the right Jira site).
5. After token exchange the adapter calls `GET https://api.atlassian.com/oauth/token/accessible-resources` to obtain a `cloud_id`, which is stored alongside the access token. All API calls go via `https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3`.

Alternate credential shape: API token + email + site (`{site}.atlassian.net`) using HTTP Basic. The adapter supports both; OAuth is the primary path.

## Capabilities

API base (OAuth): `https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3`. Pagination via `start_at`/`max_results` (cap 100). `search_issues` uses Jira's newer `next_page_token` cursor.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `jira.get_myself` | Authenticated user (Basic verify probe) | `read:jira-user` | — | no |
| `jira.list_accessible_resources` | List Atlassian cloud sites the token can reach (OAuth verify) | — | — | no |
| `jira.list_projects` | List browseable projects (query/order_by/start_at) | `read:jira-work` | query, order_by, start_at, max_results | no |
| `jira.get_project` | Project detail with `expand` (description, lead, issueTypes) | `read:jira-work` | project_id_or_key*, expand | no |
| `jira.list_project_components` | List components in a project | `read:jira-work` | project_id_or_key* | no |
| `jira.list_project_versions` | List versions (releases) in a project | `read:jira-work` | project_id_or_key* | no |
| `jira.search_issues` | JQL search with `fields`, `expand`, cursor pagination | `read:jira-work` | jql*, fields, expand, next_page_token, max_results | no |
| `jira.get_issue` | Single issue by ID or key (PROJ-123) | `read:jira-work` | issue_id_or_key*, fields, expand | no |
| `jira.list_transitions` | Available workflow transitions for an issue | `read:jira-work` | issue_id_or_key* | no |
| `jira.list_issue_types` | Issue types in a project | `read:jira-work` | project_id* | no |
| `jira.list_priorities` | Workspace issue priorities | `read:jira-work` | — | no |
| `jira.list_statuses` | Workspace statuses (or project-scoped) | `read:jira-work` | project_id_or_key | no |
| `jira.list_issue_link_types` | Issue link types | `read:jira-work` | — | no |
| `jira.list_fields` | All fields including custom field IDs | `read:jira-work` | — | no |
| `jira.list_labels` | Workspace labels (paginated) | `read:jira-work` | start_at, max_results | no |
| `jira.search_users` | Search users by query (assignable / picker) | `read:jira-user` | query, account_id, project, issue_key, start_at, max_results | no |
| `jira.list_comments` | List comments on an issue | `read:jira-work` | issue_id_or_key*, start_at, max_results, order_by | no |
| `jira.get_comment` | Single comment | `read:jira-work` | issue_id_or_key*, comment_id* | no |
| `jira.list_worklogs` | List worklogs on an issue | `read:jira-work` | issue_id_or_key*, start_at, max_results | no |
| `jira.list_watchers` | List watchers on an issue | `read:jira-work` | issue_id_or_key* | no |
| `jira.list_attachments` | List attachments on an issue (via issue fields) | `read:jira-work` | issue_id_or_key* | no |
| `jira.create_issue` | Create issue: summary, type, description (ADF), assignee_account_id, priority, labels, parent_key, due_date, custom_fields | `write:jira-work` | project_id_or_key*, summary*, issue_type*, description, assignee_account_id, reporter_account_id, priority, labels, parent_key, due_date, custom_fields | yes |
| `jira.update_issue` | Update summary/description/assignee/priority/labels/due_date/custom_fields | `write:jira-work` | issue_id_or_key*, summary, description, assignee_account_id, priority, labels, due_date, custom_fields | yes |
| `jira.delete_issue` | Delete an issue (hard) | `write:jira-work` | issue_id_or_key*, delete_subtasks, confirm | yes |
| `jira.assign_issue` | Set or clear issue assignee | `write:jira-work` | issue_id_or_key*, account_id (or empty to clear) | yes |
| `jira.transition_issue` | Apply a transition with optional comment and field updates | `write:jira-work` | issue_id_or_key*, transition_id*, fields, comment | yes |
| `jira.add_comment` | Add a comment (plain text auto-wrapped as ADF) | `write:jira-work` | issue_id_or_key*, body* | yes |
| `jira.update_comment` | Edit a comment | `write:jira-work` | issue_id_or_key*, comment_id*, body* | yes |
| `jira.delete_comment` | Delete a comment | `write:jira-work` | issue_id_or_key*, comment_id*, confirm | yes |
| `jira.add_watcher` | Add a watcher to an issue | `write:jira-work` | issue_id_or_key*, account_id* | yes |
| `jira.remove_watcher` | Remove a watcher from an issue | `write:jira-work` | issue_id_or_key*, account_id* | yes |
| `jira.create_worklog` | Log time against an issue | `write:jira-work` | issue_id_or_key*, time_spent or time_spent_seconds*, comment, started, visibility | yes |
| `jira.update_worklog` | Update a worklog | `write:jira-work` | issue_id_or_key*, worklog_id*, time_spent_seconds, comment, started | yes |
| `jira.delete_worklog` | Delete a worklog | `write:jira-work` | issue_id_or_key*, worklog_id*, confirm | yes |
| `jira.create_issue_link` | Link two issues with a typed relationship | `write:jira-work` | type_name*, inward_issue_key*, outward_issue_key*, comment | yes |
| `jira.delete_issue_link` | Remove an issue link | `write:jira-work` | link_id*, confirm | yes |
| `jira.add_attachment` | Upload a file of up to 2 MB to an issue as a multipart attachment | `write:jira-work` | issue_id_or_key*, file* (base64), filename, content_type | yes |
| `jira.delete_attachment` | Delete an attachment | `write:jira-work` | attachment_id*, confirm | yes |
| `jira.get_create_issue_types` | List issue types a project allows when creating issues | `read:jira-work` | project_id_or_key*, start_at, max_results | no |
| `jira.get_create_fields` | List fields for creating an issue of one type in a project | `read:jira-work` | project_id_or_key*, issue_type_id*, start_at, max_results | no |
| `jira.get_edit_meta` | List the fields that can be edited on an issue | `read:jira-work` | issue_id_or_key* | no |
| `jira.list_changelogs` | List the change history of an issue (paginated) | `read:jira-work` | issue_id_or_key*, start_at, max_results | no |
| `jira.list_changelogs_by_ids` | Get specific changelog entries of an issue by ID | `read:jira-work` | issue_id_or_key*, changelog_ids* | no |
| `jira.bulk_fetch_changelogs` | Fetch changelogs for up to 1000 issues at once | `read:jira-work` | issue_ids_or_keys*, field_ids, next_page_token, max_results | no |
| `jira.bulk_fetch_issues` | Fetch up to 100 issues by ID or key in one call | `read:jira-work` | issue_ids_or_keys*, fields, expand, properties | no |
| `jira.count_issues` | Get an approximate count of issues matching a JQL query | `read:jira-work` | jql* | no |
| `jira.get_issue_picker_suggestions` | Suggest issues for a picker from text or JQL | `read:jira-work` | query, current_jql, current_issue_key, current_project_id, show_subtasks, show_subtask_parent | no |
| `jira.match_issues_jql` | Check which issues match each of a set of JQL queries | `read:jira-work` | issue_ids*, jqls* | no |
| `jira.bulk_create_issues` | Create up to 50 issues in one call | `write:jira-work` | issues* | yes |
| `jira.notify_issue` | Send an email notification about an issue | `write:jira-work` | issue_id_or_key*, subject, text_body, html_body, notify_reporter, notify_assignee, notify_watchers, notify_voters, account_ids, group_ids | yes |
| `jira.archive_issues` | Archive up to 1000 issues by ID or key | `write:jira-work` | issue_ids_or_keys* | yes |
| `jira.unarchive_issues` | Restore up to 1000 archived issues by ID or key | `write:jira-work` | issue_ids_or_keys* | yes |
| `jira.get_watching_status` | Check whether you watch each of a set of issues | `read:jira-work` | issue_ids* | no |
| `jira.get_votes` | Get the vote count and voters for an issue | `read:jira-work` | issue_id_or_key* | no |
| `jira.add_vote` | Vote for an issue as the current user | `write:jira-work` | issue_id_or_key* | yes |
| `jira.remove_vote` | Remove your vote from an issue | `write:jira-work` | issue_id_or_key* | yes |
| `jira.list_remote_links` | List remote (web) links on an issue | `read:jira-work` | issue_id_or_key*, global_id | no |
| `jira.get_remote_link` | Get one remote link on an issue | `read:jira-work` | issue_id_or_key*, link_id* | no |
| `jira.create_remote_link` | Create or update (by global_id) a remote link on an issue | `write:jira-work` | issue_id_or_key*, url*, title*, summary, icon_url, resolved, relationship, global_id, application_type, application_name | yes |
| `jira.update_remote_link` | Replace a remote link on an issue | `write:jira-work` | issue_id_or_key*, link_id*, url*, title*, summary, icon_url, resolved, relationship, global_id, application_type, application_name | yes |
| `jira.delete_remote_link` | Delete a remote link by link ID or global ID | `write:jira-work` | issue_id_or_key*, link_id, global_id | yes |
| `jira.get_issue_link` | Get an issue link with its link type and the inward and outward issues | `read:jira-work` | link_id* | no |
| `jira.get_issue_link_type` | Get an issue link type with its name and inward and outward labels | `read:jira-work` | issue_link_type_id* | no |
| `jira.create_issue_link_type` | Create an issue link type (admin) | `manage:jira-configuration` | name*, inward*, outward* | yes |
| `jira.update_issue_link_type` | Rename or relabel an issue link type (admin) | `manage:jira-configuration` | issue_link_type_id*, name, inward, outward | yes |
| `jira.delete_issue_link_type` | Delete an issue link type (admin) | `manage:jira-configuration` | issue_link_type_id* | yes |
| `jira.list_issue_property_keys` | List property keys stored on an issue | `read:jira-work` | issue_id_or_key* | no |
| `jira.get_issue_property` | Get a property value stored on an issue | `read:jira-work` | issue_id_or_key*, property_key* | no |
| `jira.set_issue_property` | Set a property value on an issue | `write:jira-work` | issue_id_or_key*, property_key*, value* | yes |
| `jira.delete_issue_property` | Remove one entity property key and its JSON value from an issue | `write:jira-work` | issue_id_or_key*, property_key* | yes |
| `jira.list_comment_property_keys` | List property keys stored on a comment | `read:jira-work` | comment_id* | no |
| `jira.get_comment_property` | Get a property value stored on a comment | `read:jira-work` | comment_id*, property_key* | no |
| `jira.set_comment_property` | Set a property value on a comment | `write:jira-work` | comment_id*, property_key*, value* | yes |
| `jira.delete_comment_property` | Remove one entity property key and its JSON value from a comment | `write:jira-work` | comment_id*, property_key* | yes |
| `jira.list_worklog_property_keys` | List property keys stored on a worklog | `read:jira-work` | issue_id_or_key*, worklog_id* | no |
| `jira.get_worklog_property` | Get a property value stored on a worklog | `read:jira-work` | issue_id_or_key*, worklog_id*, property_key* | no |
| `jira.set_worklog_property` | Set a property value on a worklog | `write:jira-work` | issue_id_or_key*, worklog_id*, property_key*, value* | yes |
| `jira.delete_worklog_property` | Remove one entity property key and its JSON value from a worklog | `write:jira-work` | issue_id_or_key*, worklog_id*, property_key* | yes |
| `jira.get_attachment` | Get attachment metadata by ID | `read:jira-work` | attachment_id* | no |
| `jira.get_attachment_content` | Download an attachment of up to 2 MB as base64 with its filename and MIME type | `read:jira-work` | attachment_id* | no |
| `jira.get_attachment_thumbnail` | Download the image thumbnail of an attachment as base64 | `read:jira-work` | attachment_id*, width, height, fallback_to_default | no |
| `jira.get_attachment_settings` | Get whether attachments are enabled and the size limit | `read:jira-work` | — | no |
| `jira.list_attachment_archive_entries` | List the files inside a zip or archive attachment | `read:jira-work` | attachment_id* | no |
| `jira.get_comments_by_ids` | Get comments by ID across issues | `read:jira-work` | comment_ids*, expand | no |
| `jira.get_worklog` | Get one worklog on an issue | `read:jira-work` | issue_id_or_key*, worklog_id* | no |
| `jira.list_updated_worklogs` | List IDs of worklogs updated since a time | `read:jira-work` | since | no |
| `jira.list_deleted_worklogs` | List IDs of worklogs deleted since a time | `read:jira-work` | since | no |
| `jira.get_worklogs_by_ids` | Get up to 1000 worklogs by ID | `read:jira-work` | worklog_ids* | no |
| `jira.get_bulk_transitions` | List transitions available to a set of issues | `read:jira-work` | issue_ids_or_keys*, starting_after, ending_before | no |
| `jira.get_bulk_editable_fields` | List fields that can be bulk edited for a set of issues | `read:jira-work` | issue_ids_or_keys*, search_text, starting_after, ending_before | no |
| `jira.bulk_edit_issues` | Start a bulk edit of fields on up to 1000 issues | `write:jira-work` | issue_ids_or_keys*, selected_actions*, edited_fields_input*, send_notification | yes |
| `jira.bulk_transition_issues` | Start a bulk workflow transition of issues | `write:jira-work` | transitions*, send_notification | yes |
| `jira.bulk_watch_issues` | Start watching up to 1000 issues | `write:jira-work` | issue_ids_or_keys* | yes |
| `jira.bulk_unwatch_issues` | Stop watching up to 1000 issues | `write:jira-work` | issue_ids_or_keys* | yes |
| `jira.bulk_delete_issues` | Start a bulk delete of up to 1000 issues | `write:jira-work` | issue_ids_or_keys*, send_notification | yes |
| `jira.get_bulk_operation_progress` | Get progress of a bulk issue operation | `read:jira-work` | task_id* | no |
| `jira.get_task` | Get status of a long-running Jira task | `read:jira-work` | task_id* | no |
| `jira.cancel_task` | Request cancellation of a long-running Jira task | `write:jira-work` | task_id* | yes |
| `jira.get_jql_autocomplete_data` | Get JQL field names, functions and reserved words | `read:jira-work` | project_ids, include_collapsed_fields | no |
| `jira.get_jql_field_suggestions` | Suggest JQL values for a field | `read:jira-work` | field_name, field_value, predicate_name, predicate_value | no |
| `jira.parse_jql` | Parse and validate JQL queries | `read:jira-work` | queries*, validation | no |
| `jira.evaluate_jira_expression` | Evaluate a Jira expression against issues or a project | `read:jira-work`, `read:jira-user` | expression*, context, expand | no |
| `jira.analyse_jira_expressions` | Check Jira expressions for syntax, type or complexity | `read:jira-work`, `read:jira-user` | expressions*, check, context_variables | no |
| `jira.get_my_permissions` | Check which permissions you hold, globally or in a project | `read:jira-work` | permissions*, project_key, project_id, issue_key, issue_id | no |
| `jira.list_permitted_projects` | List projects where you hold all given permissions | `read:jira-work` | permissions* | no |
| `jira.check_permissions` | Check global and project permissions for you or a user | `read:jira-work` | global_permissions, project_permissions, account_id | no |
| `jira.get_server_info` | Get Jira site version, base URL and deployment type | — | — | no |
| `jira.get_jira_configuration` | Get site settings such as voting and time tracking | `read:jira-user` | — | no |
| `jira.get_time_tracking_settings` | Get the time tracking provider and its settings (admin) | `manage:jira-configuration` | — | no |
| `jira.list_webhooks` | List dynamic webhooks registered by this app | `read:jira-work`, `manage:jira-webhook` | start_at, max_results | no |
| `jira.register_webhooks` | Register dynamic webhooks for issue and comment events | `read:jira-work`, `manage:jira-webhook` | url*, webhooks* | yes |
| `jira.delete_webhooks` | Delete dynamic webhooks by ID | `read:jira-work`, `manage:jira-webhook` | webhook_ids* | yes |
| `jira.refresh_webhooks` | Extend the 30-day expiry of dynamic webhooks | `read:jira-work`, `manage:jira-webhook` | webhook_ids* | yes |
| `jira.list_failed_webhooks` | List recent webhook deliveries that failed | `read:jira-work`, `manage:jira-webhook` | max_results, after | no |
| `jira.create_project` | Create a project (admin) | `manage:jira-configuration` | key*, name*, project_type_key*, lead_account_id*, project_template_key, description, assignee_type, category_id, url | yes |
| `jira.update_project` | Update a project's name, key, lead or details | `manage:jira-project` | project_id_or_key*, name, key, lead_account_id, description, assignee_type, category_id, url | yes |
| `jira.delete_project` | Delete a project, to the trash by default (admin) | `manage:jira-configuration` | project_id_or_key*, enable_undo | yes |
| `jira.archive_project` | Archive a project; only the Jira UI can restore it, and it cannot be deleted while archived (admin) | `manage:jira-project` | project_id_or_key* | yes |
| `jira.restore_project` | Restore an archived or trashed project | `manage:jira-configuration` | project_id_or_key* | yes |
| `jira.list_recent_projects` | List up to 20 projects you viewed recently | `read:jira-work` | expand | no |
| `jira.get_project_hierarchy` | Get the issue type hierarchy of a project | `read:jira-work` | project_id* | no |
| `jira.list_project_features` | List features of a project and whether they are on | `read:jira-work` | project_id_or_key* | no |
| `jira.set_project_feature` | Turn a project feature on or off | `manage:jira-project` | project_id_or_key*, feature_key*, state* | yes |
| `jira.list_project_property_keys` | List property keys stored on a project | `read:jira-work` | project_id_or_key* | no |
| `jira.get_project_property` | Get a property value stored on a project | `read:jira-work` | project_id_or_key*, property_key* | no |
| `jira.set_project_property` | Set a property value on a project | `manage:jira-project` | project_id_or_key*, property_key*, value* | yes |
| `jira.delete_project_property` | Remove one entity property key and its JSON value from a project | `manage:jira-project` | project_id_or_key*, property_key* | yes |
| `jira.list_project_avatars` | List system and custom avatars for a project | `read:jira-work` | project_id_or_key* | no |
| `jira.get_project_notification_scheme` | Get the notification scheme used by a project | `read:jira-work` | project_id_or_key*, expand | no |
| `jira.validate_project_key` | Check whether a project key is valid and free | `read:jira-work` | key* | no |
| `jira.get_valid_project_key` | Suggest a free project key based on a proposed key | `read:jira-work` | key* | no |
| `jira.get_valid_project_name` | Suggest a free project name based on a proposed name | `read:jira-work` | name* | no |
| `jira.list_project_categories` | List every project category with its ID, name and description | `read:jira-work` | — | no |
| `jira.get_project_category` | Get the name and description of a project category | `read:jira-work` | category_id* | no |
| `jira.create_project_category` | Create a category for grouping projects (admin) | `manage:jira-project` | name*, description | yes |
| `jira.update_project_category` | Rename or describe a project category | `manage:jira-project` | category_id*, name, description | yes |
| `jira.delete_project_category` | Delete a project category by ID (needs Administer Jira) | `manage:jira-project` | category_id* | yes |
| `jira.list_project_types` | List project types, or only those you can access | `read:jira-work` | accessible_only | no |
| `jira.get_project_type` | Get a project type by key | `read:jira-work` | project_type_key* | no |
| `jira.list_project_roles` | List roles in a project with their IDs | `read:jira-work` | project_id_or_key*, current_member | no |
| `jira.get_project_role` | Get a project role with its users and groups | `read:jira-work` | project_id_or_key*, role_id* | no |
| `jira.add_project_role_actors` | Add users or groups to a project role | `manage:jira-configuration` | project_id_or_key*, role_id*, account_ids, group_ids | yes |
| `jira.remove_project_role_actor` | Remove a user or group from a project role | `manage:jira-project` | project_id_or_key*, role_id*, account_id, group_id | yes |
| `jira.search_project_components` | Search components in a project (paginated) | `read:jira-work` | project_id_or_key*, query, order_by, start_at, max_results | no |
| `jira.get_component` | Get a component with its project, lead and default assignee | `read:jira-work` | component_id* | no |
| `jira.create_component` | Create a component in a project | `manage:jira-project` | project_key*, name*, description, lead_account_id, assignee_type | yes |
| `jira.update_component` | Change a component's name, description, lead or default assignee type | `manage:jira-project` | component_id*, name, description, lead_account_id, assignee_type | yes |
| `jira.delete_component` | Delete a component, optionally moving its issues | `manage:jira-project` | component_id*, move_issues_to | yes |
| `jira.get_component_issue_count` | Count issues that use a component | `read:jira-work` | component_id* | no |
| `jira.search_project_versions` | Search versions in a project (paginated) | `read:jira-work` | project_id_or_key*, query, status, order_by, expand, start_at, max_results | no |
| `jira.get_version` | Get a version with its dates, released and archived flags | `read:jira-work` | version_id*, expand | no |
| `jira.create_version` | Create a version (release) in a project | `manage:jira-project` | project_id*, name*, description, start_date, release_date, released, archived | yes |
| `jira.update_version` | Update or release a version | `manage:jira-project` | version_id*, name, description, start_date, release_date, released, archived | yes |
| `jira.delete_version` | Delete a version, optionally moving its issues to another | `manage:jira-project` | version_id*, move_fix_issues_to, move_affected_issues_to | yes |
| `jira.merge_versions` | Merge a version into another and delete it | `manage:jira-project` | version_id*, move_issues_to* | yes |
| `jira.move_version` | Reorder a version in its project | `manage:jira-project` | version_id*, position* | yes |
| `jira.get_version_issue_counts` | Count fixed, affected and unresolved issues of a version | `read:jira-work` | version_id* | no |
| `jira.list_version_related_work` | List related work items linked to a version | `read:jira-work` | version_id* | no |
| `jira.create_version_related_work` | Link related work to a version | `write:jira-work` | version_id*, category*, title, url | yes |
| `jira.update_version_related_work` | Update related work linked to a version | `write:jira-work` | version_id*, related_work_id*, category*, title, url | yes |
| `jira.delete_version_related_work` | Remove related work from a version | `write:jira-work` | version_id*, related_work_id* | yes |
| `jira.list_all_issue_types` | List all issue types you can see | `read:jira-work` | — | no |
| `jira.get_issue_type` | Get an issue type with its name, hierarchy level and avatar | `read:jira-work` | issue_type_id* | no |
| `jira.list_alternative_issue_types` | List issue types an issue type can be changed to | `read:jira-work` | issue_type_id* | no |
| `jira.get_priority` | Get an issue priority by ID | `read:jira-work` | priority_id* | no |
| `jira.search_priorities` | Search issue priorities (paginated) | `manage:jira-configuration` | ids, project_ids, priority_name, only_default, start_at, max_results | no |
| `jira.search_resolutions` | Search issue resolutions (paginated) | `read:jira-work` | ids, only_default, start_at, max_results | no |
| `jira.get_resolution` | Get an issue resolution by ID | `read:jira-work` | resolution_id* | no |
| `jira.get_status` | Get a workflow status by ID or name | `read:jira-work` | status_id_or_name* | no |
| `jira.search_statuses` | Search workflow statuses (paginated, admin) | `manage:jira-configuration` | project_id, search_string, status_category, include_global_statuses, start_at, max_results | no |
| `jira.list_status_categories` | List status categories (To Do, In Progress, Done) | `read:jira-work` | — | no |
| `jira.get_status_category` | Get a status category by ID or key | `read:jira-work` | status_category_id_or_key* | no |
| `jira.search_fields` | Search system and custom fields (paginated) | `read:jira-work` | types, ids, query, order_by, project_ids, expand, trashed, start_at, max_results | no |
| `jira.get_user` | Get a user by Atlassian accountId | `read:jira-user` | account_id*, expand | no |
| `jira.bulk_get_users` | Get up to 50 users by accountId | `read:jira-user` | account_ids*, start_at, max_results | no |
| `jira.list_users` | List all users on the site, including app users | `read:jira-user` | start_at, max_results | no |
| `jira.find_assignable_users` | Find users who can be assigned issues in a project or issue | `read:jira-user` | query, account_id, project, issue_key, action_descriptor_id, start_at, max_results | no |
| `jira.find_bulk_assignable_users` | Find users assignable in all of several projects | `read:jira-user` | project_keys*, query, account_id, start_at, max_results | no |
| `jira.find_users_for_picker` | Find users for a picker with highlighted matches | `read:jira-user` | query*, max_results, show_avatar, exclude_account_ids | no |
| `jira.find_users_by_query` | Find users with a structured query, e.g. is assignee of PROJ | `read:jira-user` | query*, start_at, max_results | no |
| `jira.find_users_with_permissions` | Find users holding permissions in a project or issue | `read:jira-user` | permissions*, query, account_id, project_key, issue_key, start_at, max_results | no |
| `jira.find_users_with_browse_permission` | Find users who can see a project or issue | `read:jira-user` | query, account_id, project_key, issue_key, start_at, max_results | no |
| `jira.find_users_and_groups` | Find users and groups matching text in one call | `read:jira-work` | query*, max_results, show_avatar, field_id, project_ids, issue_type_ids | no |
| `jira.list_user_groups` | List the groups a user belongs to | `read:jira-user` | account_id* | no |
| `jira.get_user_default_columns` | Get the issue navigator columns for a user | `read:jira-user` | account_id | no |
| `jira.list_user_property_keys` | List property keys stored on a user | `read:jira-user` | account_id* | no |
| `jira.get_user_property` | Get a property value stored on a user | `read:jira-user` | account_id*, property_key* | no |
| `jira.set_user_property` | Set a property value on a user | `write:jira-work` | account_id*, property_key*, value* | yes |
| `jira.delete_user_property` | Remove one property key and its JSON value from a user | `write:jira-work` | account_id*, property_key* | yes |
| `jira.find_groups` | Find groups by name | `read:jira-user` | query, account_id, exclude, exclude_ids, case_insensitive, max_results | no |
| `jira.bulk_get_groups` | Get groups by ID or name (paginated) | `read:jira-user` | group_ids, group_names, access_type, application_key, start_at, max_results | no |
| `jira.list_group_members` | List users in a group (admin) | `manage:jira-configuration` | group_id*, include_inactive_users, start_at, max_results | no |
| `jira.create_group` | Create a group (admin) | `manage:jira-configuration` | name* | yes |
| `jira.delete_group` | Delete a group (admin) | `manage:jira-configuration` | group_id*, swap_group_id | yes |
| `jira.add_user_to_group` | Add a user to a group (admin) | `manage:jira-configuration` | group_id*, account_id* | yes |
| `jira.remove_user_from_group` | Remove a user from a group (admin) | `manage:jira-configuration` | group_id*, account_id* | yes |
| `jira.get_my_preference` | Get one of your user preferences | `manage:jira-configuration` | key* | no |
| `jira.set_my_preference` | Set one of your user preferences | `manage:jira-configuration` | key*, value* | yes |
| `jira.delete_my_preference` | Reset one of your user preferences | `manage:jira-configuration` | key* | yes |
| `jira.get_my_locale` | Get your locale setting | `manage:jira-configuration` | — | no |
| `jira.list_audit_records` | List audit log records (admin) | `manage:jira-configuration` | offset, limit, filter, from, to | no |
| `jira.list_application_roles` | List application roles and seat usage (admin) | `manage:jira-configuration` | — | no |
| `jira.get_application_role` | Get an application role by key (admin) | `manage:jira-configuration` | key* | no |
| `jira.search_filters` | Search saved filters (paginated) | `read:jira-work` | filter_name, account_id, group_id, project_id, ids, order_by, is_substring_match, expand, start_at, max_results | no |
| `jira.get_filter` | Get a saved filter by ID | `read:jira-work` | filter_id*, expand | no |
| `jira.list_favourite_filters` | List your favourite filters | `read:jira-work` | expand | no |
| `jira.list_my_filters` | List filters you own | `read:jira-work` | include_favourites, expand | no |
| `jira.create_filter` | Create a saved filter | `write:jira-work` | name*, jql, description, favourite, share_permissions, edit_permissions | yes |
| `jira.update_filter` | Update a saved filter's name, JQL or sharing | `write:jira-work` | filter_id*, name*, jql, description, favourite, share_permissions, edit_permissions | yes |
| `jira.delete_filter` | Delete a saved filter | `write:jira-work` | filter_id* | yes |
| `jira.add_filter_favourite` | Add a filter to your favourites | `write:jira-work` | filter_id* | yes |
| `jira.remove_filter_favourite` | Remove a filter from your favourites | `write:jira-work` | filter_id* | yes |
| `jira.get_filter_columns` | Get the issue navigator columns of a filter | `read:jira-work` | filter_id* | no |
| `jira.set_filter_columns` | Set the issue navigator columns of a filter | `write:jira-work` | filter_id*, columns* | yes |
| `jira.reset_filter_columns` | Reset a filter's columns to the default | `write:jira-work` | filter_id* | yes |
| `jira.change_filter_owner` | Transfer a filter to another owner | `write:jira-work` | filter_id*, account_id* | yes |
| `jira.list_filter_share_permissions` | List who a filter is shared with | `read:jira-work` | filter_id* | no |
| `jira.get_filter_share_permission` | Get one share grant of a filter: its type and the project, group or role | `read:jira-work` | filter_id*, permission_id* | no |
| `jira.add_filter_share_permission` | Share a filter with a project, role, group or user | `write:jira-work` | filter_id*, type*, project_id, project_role_id, group_id, account_id, rights | yes |
| `jira.delete_filter_share_permission` | Stop sharing a filter with one audience | `write:jira-work` | filter_id*, permission_id* | yes |
| `jira.get_default_share_scope` | Get the default sharing for new filters and dashboards | `read:jira-work` | — | no |
| `jira.set_default_share_scope` | Set the default sharing for new filters and dashboards | `write:jira-work` | scope* | yes |
| `jira.list_dashboards` | List dashboards, or only yours or your favourites | `read:jira-work` | filter, start_at, max_results | no |
| `jira.search_dashboards` | Search dashboards (paginated) | `read:jira-work` | dashboard_name, account_id, group_id, project_id, order_by, status, expand, start_at, max_results | no |
| `jira.get_dashboard` | Get a dashboard with its owner, view URL and share and edit grants | `read:jira-work` | dashboard_id* | no |
| `jira.create_dashboard` | Create a dashboard; it is private unless share permissions are given | `write:jira-work` | name*, description, share_permissions, edit_permissions, extend_admin_permissions | yes |
| `jira.update_dashboard` | Replace a dashboard's name, description and sharing. Omitted sharing lists keep their current value | `write:jira-work` | dashboard_id*, name*, description, share_permissions, edit_permissions, extend_admin_permissions | yes |
| `jira.copy_dashboard` | Copy a dashboard under a new name | `write:jira-work` | dashboard_id*, name*, description, share_permissions, edit_permissions, extend_admin_permissions | yes |
| `jira.delete_dashboard` | Delete a dashboard and its gadgets for every user | `write:jira-work` | dashboard_id* | yes |
| `jira.list_available_gadgets` | List gadgets that can be added to dashboards | `read:jira-work` | — | no |
| `jira.list_dashboard_gadgets` | List gadgets on a dashboard with position, color and module key | `read:jira-work` | dashboard_id*, module_keys, uris, gadget_ids | no |
| `jira.add_dashboard_gadget` | Place a gadget on a dashboard by module key or URI | `write:jira-work`, `read:jira-work` | dashboard_id*, module_key, uri, ignore_uri_and_module_key_validation, title, color, column, row | yes |
| `jira.update_dashboard_gadget` | Change a gadget's title, color or position | `write:jira-work` | dashboard_id*, gadget_id*, title, color, column, row | yes |
| `jira.remove_dashboard_gadget` | Take a gadget off a dashboard; other gadgets move up to fill the gap | `write:jira-work` | dashboard_id*, gadget_id* | yes |
| `jira.list_dashboard_item_property_keys` | List property keys stored on a dashboard gadget | `read:jira-work` | dashboard_id*, item_id* | no |
| `jira.get_dashboard_item_property` | Get a property value stored on a dashboard gadget | `read:jira-work` | dashboard_id*, item_id*, property_key* | no |
| `jira.set_dashboard_item_property` | Set a property value on a dashboard gadget | `write:jira-work` | dashboard_id*, item_id*, property_key*, value* | yes |
| `jira.delete_dashboard_item_property` | Delete a property from a dashboard gadget | `write:jira-work` | dashboard_id*, item_id*, property_key* | yes |
| `jira.list_boards` | List Scrum and Kanban boards | `read:board-scope:jira-software`, `read:project:jira` | type, name, project_id_or_key, filter_id, include_private, order_by, start_at, max_results | no |
| `jira.get_board` | Get a board's name, type (scrum or kanban) and location | `read:board-scope:jira-software`, `read:issue-details:jira` | board_id* | no |
| `jira.create_board` | Create a Scrum or Kanban board from a filter | `write:board-scope:jira-software` | name*, type*, filter_id*, location_project_id_or_key | yes |
| `jira.delete_board` | Delete a board, even one the admin cannot view; its issues are kept | `write:board-scope:jira-software` | board_id* | yes |
| `jira.get_board_by_filter` | List boards that use a saved filter | `read:board-scope.admin:jira-software` | filter_id*, start_at, max_results | no |
| `jira.get_board_configuration` | Get a board's columns, estimation and ranking setup | `read:board-scope.admin:jira-software`, `read:project:jira` | board_id* | no |
| `jira.list_board_issues` | List issues on a board, optionally narrowed by JQL (token paginated) | `read:board-scope:jira-software`, `read:issue-details:jira` | board_id*, validate_query, jql, fields, expand, next_page_token, max_results | no |
| `jira.list_backlog_issues` | List issues in a board's backlog | `read:board-scope:jira-software`, `read:issue-details:jira` | board_id*, validate_query, jql, fields, expand, next_page_token, max_results | no |
| `jira.count_board_issues` | Count issues on a board or in its backlog | `read:board-scope:jira-software`, `read:issue-details:jira` | board_id*, jql, backlog | no |
| `jira.move_issues_to_board` | Move issues from the backlog onto a board and rank them | `write:board-scope:jira-software` | board_id*, issues*, rank_before_issue, rank_after_issue, rank_custom_field_id | yes |
| `jira.move_issues_to_backlog` | Move issues to the backlog, removing them from sprints | `write:board-scope:jira-software` | issues*, board_id, rank_before_issue, rank_after_issue, rank_custom_field_id | yes |
| `jira.list_board_epics` | List epics shown on a board, optionally only done or open ones | `read:epic:jira-software` | board_id*, done, start_at, max_results | no |
| `jira.list_board_issues_without_epic` | List board issues that have no epic | `read:epic:jira-software`, `read:issue-details:jira`, `read:jql:jira` | board_id*, jql, fields, expand, next_page_token, max_results | no |
| `jira.list_board_epic_issues` | List board issues that belong to an epic | `read:epic:jira-software`, `read:issue-details:jira`, `read:jql:jira` | board_id*, epic_id*, jql, fields, expand, next_page_token, max_results | no |
| `jira.list_board_sprints` | List sprints on a board, filtered by future, active or closed state | `read:sprint:jira-software` | board_id*, state, start_at, max_results | no |
| `jira.list_board_sprint_issues` | List issues of a sprint as shown on one board (token paginated) | `read:sprint:jira-software`, `read:issue-details:jira`, `read:jql:jira` | board_id*, sprint_id*, jql, fields, expand, next_page_token, max_results | no |
| `jira.list_board_versions` | List versions of the projects on a board | `read:board-scope:jira-software` | board_id*, released, start_at, max_results | no |
| `jira.list_board_projects` | List projects whose issues appear on a board | `read:board-scope.admin:jira-software`, `read:project:jira` | board_id*, start_at, max_results | no |
| `jira.list_board_features` | List board features and whether they are on | `read:board-scope.admin:jira-software` | board_id* | no |
| `jira.toggle_board_feature` | Turn a board feature such as estimation on or off | `write:board-scope.admin:jira-software` | board_id*, feature*, enabling* | yes |
| `jira.list_board_quick_filters` | List a board's quick filters with their JQL | `read:board-scope.admin:jira-software`, `read:jql:jira` | board_id*, start_at, max_results | no |
| `jira.get_board_quick_filter` | Get one board quick filter with its name and JQL | `read:board-scope.admin:jira-software`, `read:jql:jira` | board_id*, quick_filter_id* | no |
| `jira.list_board_reports` | List reports available on a board | `read:board-scope:jira-software` | board_id* | no |
| `jira.list_board_property_keys` | List property keys stored on a board | `read:board-scope.admin:jira-software` | board_id* | no |
| `jira.get_board_property` | Get a property value stored on a board | `read:board-scope.admin:jira-software` | board_id*, property_key* | no |
| `jira.set_board_property` | Set a property value on a board | `write:board-scope.admin:jira-software` | board_id*, property_key*, value* | yes |
| `jira.delete_board_property` | Remove one entity property key and its JSON value from a board | `delete:board-scope.admin:jira-software` | board_id*, property_key* | yes |
| `jira.get_sprint` | Get a sprint's state, goal and start, end and complete dates | `read:sprint:jira-software` | sprint_id* | no |
| `jira.create_sprint` | Create a future sprint on a board | `write:sprint:jira-software` | name*, board_id*, goal, start_date, end_date | yes |
| `jira.update_sprint` | Update a sprint, or start or close it via state | `write:sprint:jira-software` | sprint_id*, name, goal, state, complete_date, start_date, end_date | yes |
| `jira.delete_sprint` | Delete a sprint; its issues return to the backlog | `delete:sprint:jira-software` | sprint_id* | yes |
| `jira.list_sprint_issues` | List issues in a sprint, optionally narrowed by JQL (token paginated) | `read:sprint:jira-software`, `read:issue-details:jira`, `read:jql:jira` | sprint_id*, jql, fields, expand, next_page_token, max_results | no |
| `jira.move_issues_to_sprint` | Move issues into a sprint and rank them | `write:sprint:jira-software` | sprint_id*, issues*, rank_before_issue, rank_after_issue, rank_custom_field_id | yes |
| `jira.swap_sprint` | Swap the order of two sprints | `write:sprint:jira-software` | sprint_id*, sprint_to_swap_with* | yes |
| `jira.list_sprint_property_keys` | List property keys stored on a sprint | `read:sprint:jira-software` | sprint_id* | no |
| `jira.get_sprint_property` | Get a property value stored on a sprint | `read:sprint:jira-software` | sprint_id*, property_key* | no |
| `jira.set_sprint_property` | Set a property value on a sprint | `write:sprint:jira-software` | sprint_id*, property_key*, value* | yes |
| `jira.delete_sprint_property` | Remove one entity property key and its JSON value from a sprint | `delete:sprint:jira-software` | sprint_id*, property_key* | yes |
| `jira.get_epic` | Get an epic by ID or key | `read:epic:jira-software` | epic_id_or_key* | no |
| `jira.update_epic` | Update an epic's name, summary, color or done flag | `write:epic:jira-software` | epic_id_or_key*, name, summary, color, done | yes |
| `jira.list_epic_issues` | List issues that belong to an epic | `read:epic:jira-software`, `read:issue-details:jira`, `read:jql:jira` | epic_id_or_key*, jql, fields, expand, next_page_token, max_results | no |
| `jira.list_issues_without_epic` | List issues that have no epic | `read:epic:jira-software`, `read:issue-details:jira`, `read:jql:jira` | jql, fields, expand, next_page_token, max_results | no |
| `jira.move_issues_to_epic` | Move up to 50 issues into an epic | `write:epic:jira-software` | epic_id_or_key*, issues* | yes |
| `jira.remove_issues_from_epic` | Remove up to 50 issues from their epics | `write:epic:jira-software` | issues* | yes |
| `jira.rank_epic` | Rank an epic before or after another epic | `write:epic:jira-software` | epic_id_or_key*, rank_before_epic, rank_after_epic, rank_custom_field_id | yes |
| `jira.rank_issues` | Rank up to 50 issues before or after another issue | `write:issue:jira-software` | issues*, rank_before_issue, rank_after_issue, rank_custom_field_id | yes |
| `jira.get_agile_issue` | Get an issue with agile fields such as sprint and epic | `read:issue:jira-software` | issue_id_or_key*, fields, expand | no |
| `jira.get_issue_estimation` | Get an issue's estimate as configured for a board | `read:issue:jira-software`, `read:issue-details:jira` | issue_id_or_key*, board_id* | no |
| `jira.set_issue_estimation` | Set an issue's estimate for a board, e.g. story points | `write:issue:jira-software`, `read:issue-details:jira` | issue_id_or_key*, board_id*, value* | yes |
| `jira.create_custom_field` | Create a custom field (admin) | `manage:jira-configuration` | name*, type*, description, searcher_key | yes |
| `jira.update_custom_field` | Rename or redescribe a custom field (admin) | `manage:jira-configuration` | field_id*, name, description, searcher_key | yes |
| `jira.delete_custom_field` | Delete a custom field permanently (admin) | `manage:jira-configuration` | field_id* | yes |
| `jira.trash_custom_field` | Move a custom field to the trash (admin) | `manage:jira-configuration` | field_id* | yes |
| `jira.restore_custom_field` | Restore a custom field from the trash (admin) | `manage:jira-configuration` | field_id* | yes |
| `jira.list_field_project_associations` | List projects a field is associated with | `read:jira-work` | field_id*, start_at, max_results | no |
| `jira.list_project_fields` | List fields available for projects and work types | `read:jira-work` | project_ids*, work_type_ids*, field_ids, start_at, max_results | no |
| `jira.create_field_associations` | Associate fields with projects and issue types (admin) | `manage:jira-configuration` | fields*, association_contexts* | yes |
| `jira.remove_field_associations` | Remove field associations from projects and issue types (admin) | `manage:jira-configuration` | fields*, association_contexts* | yes |
| `jira.list_custom_field_contexts` | List contexts of a custom field (admin) | `manage:jira-configuration` | field_id*, is_any_issue_type, is_global_context, context_ids, start_at, max_results | no |
| `jira.create_custom_field_context` | Create a context for a custom field (admin) | `manage:jira-configuration` | field_id*, name*, description, project_ids, issue_type_ids | yes |
| `jira.update_custom_field_context` | Rename or redescribe a custom field context (admin) | `manage:jira-configuration` | field_id*, context_id*, name, description | yes |
| `jira.delete_custom_field_context` | Delete a custom field context (admin) | `manage:jira-configuration` | field_id*, context_id* | yes |
| `jira.list_custom_field_context_defaults` | List default values of a custom field per context | `manage:jira-configuration` | field_id*, context_ids, start_at, max_results | no |
| `jira.set_custom_field_context_defaults` | Set default values of a custom field per context (admin) | `manage:jira-configuration` | field_id*, default_values* | yes |
| `jira.list_custom_field_context_issue_types` | List issue types mapped to custom field contexts | `manage:jira-configuration` | field_id*, context_ids, start_at, max_results | no |
| `jira.list_custom_field_context_projects` | List projects mapped to custom field contexts | `manage:jira-configuration` | field_id*, context_ids, start_at, max_results | no |
| `jira.find_custom_field_contexts_for_projects` | Find which custom field context applies to project and issue type pairs | `manage:jira-configuration` | field_id*, mappings*, start_at, max_results | no |
| `jira.add_custom_field_context_issue_types` | Add issue types to a custom field context (admin) | `manage:jira-configuration` | field_id*, context_id*, issue_type_ids* | yes |
| `jira.remove_custom_field_context_issue_types` | Remove issue types from a custom field context (admin) | `manage:jira-configuration` | field_id*, context_id*, issue_type_ids* | yes |
| `jira.assign_custom_field_context_projects` | Assign a custom field context to projects (admin) | `manage:jira-configuration` | field_id*, context_id*, project_ids* | yes |
| `jira.remove_custom_field_context_projects` | Remove a custom field context from projects (admin) | `manage:jira-configuration` | field_id*, context_id*, project_ids* | yes |
| `jira.get_custom_field_option` | Get the value and parent option of a select-list custom field option | `read:jira-work` | option_id* | no |
| `jira.list_custom_field_options` | List options of a select custom field in a context (admin) | `manage:jira-configuration` | field_id*, context_id*, option_id, only_options, start_at, max_results | no |
| `jira.create_custom_field_options` | Add options to a select custom field in a context (admin) | `manage:jira-configuration` | field_id*, context_id*, options* | yes |
| `jira.update_custom_field_options` | Rename or disable options of a select custom field (admin) | `manage:jira-configuration` | field_id*, context_id*, options* | yes |
| `jira.reorder_custom_field_options` | Reorder options of a select custom field (admin) | `manage:jira-configuration` | field_id*, context_id*, option_ids*, after, position | yes |
| `jira.delete_custom_field_option` | Delete an option of a select custom field (admin) | `manage:jira-configuration` | field_id*, context_id*, option_id* | yes |
| `jira.replace_custom_field_option` | Replace an option on issues with another option, as an async task (admin) | `manage:jira-configuration` | field_id*, context_id*, option_id*, replace_with, jql | yes |
| `jira.list_field_schemes` | List field schemes (admin) | `manage:jira-configuration` | project_ids, query, start_at, max_results | no |
| `jira.create_field_scheme` | Create a field scheme (admin) | `manage:jira-configuration` | name*, description | yes |
| `jira.get_field_scheme` | Get a field scheme (admin) | `manage:jira-configuration` | scheme_id* | no |
| `jira.update_field_scheme` | Rename or redescribe a field scheme (admin) | `manage:jira-configuration` | scheme_id*, name, description | yes |
| `jira.delete_field_scheme` | Delete a field scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.clone_field_scheme` | Clone a field scheme under a new name (admin) | `manage:jira-configuration` | scheme_id*, name*, description | yes |
| `jira.list_field_scheme_fields` | List fields in a field scheme (admin) | `manage:jira-configuration` | scheme_id*, field_ids, start_at, max_results | no |
| `jira.get_field_scheme_field_parameters` | Get a field's parameters in a field scheme (admin) | `manage:jira-configuration` | scheme_id*, field_id* | no |
| `jira.list_field_scheme_projects` | List projects using a field scheme (admin) | `manage:jira-configuration` | scheme_id*, project_ids, start_at, max_results | no |
| `jira.list_projects_with_field_schemes` | List the field scheme each project uses (admin) | `manage:jira-configuration` | project_ids*, start_at, max_results | no |
| `jira.update_field_scheme_fields` | Associate fields with field schemes and work types (admin) | `manage:jira-configuration` | associations* | yes |
| `jira.remove_field_scheme_fields` | Remove fields from field schemes (admin) | `manage:jira-configuration` | associations* | yes |
| `jira.update_field_scheme_field_parameters` | Set field parameters such as required or description in field schemes (admin) | `manage:jira-configuration` | parameters* | yes |
| `jira.remove_field_scheme_field_parameters` | Remove field parameter overrides from field schemes (admin) | `manage:jira-configuration` | parameters* | yes |
| `jira.assign_field_scheme_projects` | Associate projects with field schemes (admin) | `manage:jira-configuration` | associations* | yes |
| `jira.get_issue_navigator_default_columns` | Get the default issue navigator columns (admin) | `manage:jira-configuration` | — | no |
| `jira.set_issue_navigator_default_columns` | Set the default issue navigator columns (admin) | `manage:jira-configuration` | columns* | yes |
| `jira.list_screens` | List screens (admin) | `manage:jira-project` | ids, query, scope, order_by, start_at, max_results | no |
| `jira.create_screen` | Create a screen (admin) | `manage:jira-project` | name*, description | yes |
| `jira.update_screen` | Rename or redescribe a screen (admin) | `manage:jira-project` | screen_id*, name, description | yes |
| `jira.delete_screen` | Delete a screen (admin) | `manage:jira-project` | screen_id* | yes |
| `jira.list_screens_for_field` | List screens a field is on (admin) | `manage:jira-project` | field_id*, expand, start_at, max_results | no |
| `jira.add_field_to_default_screen` | Add a field to the default screen (admin) | `manage:jira-project` | field_id* | yes |
| `jira.list_screen_available_fields` | List fields that can be added to a screen (admin) | `manage:jira-project` | screen_id* | no |
| `jira.list_screen_tabs` | List tabs of a screen (admin) | `manage:jira-project` | screen_id*, project_key | no |
| `jira.bulk_list_screen_tabs` | List tabs across several screens (admin) | `manage:jira-project` | screen_ids, tab_ids, start_at, max_results | no |
| `jira.create_screen_tab` | Add a tab to a screen (admin) | `manage:jira-project` | screen_id*, name* | yes |
| `jira.rename_screen_tab` | Rename a screen tab (admin) | `manage:jira-project` | screen_id*, tab_id*, name* | yes |
| `jira.delete_screen_tab` | Delete a screen tab (admin) | `manage:jira-project` | screen_id*, tab_id* | yes |
| `jira.move_screen_tab` | Move a screen tab to a new position (admin) | `manage:jira-project` | screen_id*, tab_id*, position* | yes |
| `jira.list_screen_tab_fields` | List fields on a screen tab (admin) | `manage:jira-project` | screen_id*, tab_id*, project_key | no |
| `jira.add_screen_tab_field` | Add a field to a screen tab (admin) | `manage:jira-project` | screen_id*, tab_id*, skip_field_association, field_id* | yes |
| `jira.remove_screen_tab_field` | Remove a field from a screen tab (admin) | `manage:jira-project` | screen_id*, tab_id*, field_id* | yes |
| `jira.move_screen_tab_field` | Move a field on a screen tab (admin) | `manage:jira-project` | screen_id*, tab_id*, field_id*, after, position | yes |
| `jira.list_screen_schemes` | List screen schemes (admin) | `manage:jira-project` | ids, query, order_by, expand, start_at, max_results | no |
| `jira.create_screen_scheme` | Create a screen scheme (admin) | `manage:jira-configuration` | name*, screens*, description | yes |
| `jira.update_screen_scheme` | Update a screen scheme's name or screens (admin) | `manage:jira-configuration` | screen_scheme_id*, name, description, screens | yes |
| `jira.delete_screen_scheme` | Delete a screen scheme (admin) | `manage:jira-project` | screen_scheme_id* | yes |
| `jira.list_permission_schemes` | List all permission schemes with names and descriptions; expand adds grants | `read:jira-work` | expand | no |
| `jira.get_permission_scheme` | Get a permission scheme's name and description; expand adds its grants | `read:jira-work` | scheme_id*, expand | no |
| `jira.create_permission_scheme` | Create a permission scheme with optional grants (admin) | `manage:jira-configuration` | name*, description, permissions | yes |
| `jira.update_permission_scheme` | Update a permission scheme; grants passed replace all grants (admin) | `manage:jira-configuration` | scheme_id*, name*, description, permissions | yes |
| `jira.delete_permission_scheme` | Delete a permission scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.list_permission_scheme_grants` | List who holds each permission in a permission scheme | `read:jira-work` | scheme_id*, expand | no |
| `jira.get_permission_scheme_grant` | Get one permission grant: the permission key and its holder | `read:jira-work` | scheme_id*, grant_id*, expand | no |
| `jira.create_permission_scheme_grant` | Add a grant to a permission scheme (admin) | `manage:jira-configuration` | scheme_id*, permission*, holder* | yes |
| `jira.delete_permission_scheme_grant` | Remove a grant from a permission scheme (admin) | `manage:jira-configuration` | scheme_id*, grant_id* | yes |
| `jira.get_project_permission_scheme` | Get the permission scheme assigned to a project | `read:jira-work` | project_id_or_key*, expand | no |
| `jira.assign_project_permission_scheme` | Assign a permission scheme to a project (admin) | `manage:jira-project` | project_id_or_key*, scheme_id* | yes |
| `jira.get_project_issue_security_scheme` | Get the issue security scheme assigned to a project | `read:jira-work` | project_id_or_key* | no |
| `jira.list_project_security_levels` | List issue security levels the user can set in a project | `read:jira-work` | project_id_or_key* | no |
| `jira.list_notification_schemes` | List notification schemes with who gets emailed per event (paginated, admin) | `manage:jira-configuration` | ids, project_ids, only_default, expand, start_at, max_results | no |
| `jira.get_notification_scheme` | Get a notification scheme with its events | `manage:jira-configuration` | scheme_id*, expand | no |
| `jira.create_notification_scheme` | Create a notification scheme (admin) | `manage:jira-configuration` | name*, description, events | yes |
| `jira.update_notification_scheme` | Rename or redescribe a notification scheme (admin) | `manage:jira-configuration` | scheme_id*, name, description | yes |
| `jira.add_notification_scheme_notifications` | Add notifications to a notification scheme (admin) | `manage:jira-configuration` | scheme_id*, events* | yes |
| `jira.delete_notification_scheme` | Delete a notification scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.remove_notification_scheme_notification` | Remove a notification from a notification scheme (admin) | `manage:jira-configuration` | scheme_id*, notification_id* | yes |
| `jira.list_notification_scheme_projects` | List projects using notification schemes (admin) | `manage:jira-configuration` | scheme_ids, project_ids, start_at, max_results | no |
| `jira.list_issue_security_schemes` | List issue security schemes with their default level (admin) | `manage:jira-project` | — | no |
| `jira.search_issue_security_schemes` | Search issue security schemes by ID or project (admin) | `manage:jira-configuration` | ids, project_ids, start_at, max_results | no |
| `jira.get_issue_security_scheme` | Get an issue security scheme with its levels | `manage:jira-project` | scheme_id* | no |
| `jira.create_issue_security_scheme` | Create an issue security scheme (admin) | `manage:jira-configuration` | name*, description, levels | yes |
| `jira.update_issue_security_scheme` | Rename or redescribe an issue security scheme (admin) | `manage:jira-configuration` | scheme_id*, name, description | yes |
| `jira.delete_issue_security_scheme` | Delete an issue security scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.list_issue_security_levels` | List issue security levels across schemes (admin) | `manage:jira-configuration` | ids, scheme_ids, only_default, start_at, max_results | no |
| `jira.get_issue_security_level` | Get the name and description of an issue security level (admin) | `manage:jira-configuration` | level_id* | no |
| `jira.add_issue_security_levels` | Add levels to an issue security scheme (admin) | `manage:jira-configuration` | scheme_id*, levels* | yes |
| `jira.update_issue_security_level` | Rename or redescribe an issue security level (admin) | `manage:jira-configuration` | scheme_id*, level_id*, name, description | yes |
| `jira.remove_issue_security_level` | Remove a level from an issue security scheme, as an async task (admin) | `manage:jira-configuration` | scheme_id*, level_id*, replace_with | yes |
| `jira.set_default_issue_security_levels` | Set the default level of issue security schemes (admin) | `manage:jira-configuration` | defaults* | yes |
| `jira.list_issue_security_level_members` | List members of issue security levels (admin) | `manage:jira-configuration` | ids, scheme_ids, level_ids, expand, start_at, max_results | no |
| `jira.list_issue_security_scheme_members` | List level members of one issue security scheme (admin) | `manage:jira-configuration` | scheme_id*, level_ids, expand, start_at, max_results | no |
| `jira.add_issue_security_level_members` | Add members to an issue security level (admin) | `manage:jira-configuration` | scheme_id*, level_id*, members* | yes |
| `jira.remove_issue_security_level_member` | Remove a member from an issue security level (admin) | `manage:jira-configuration` | scheme_id*, level_id*, member_id* | yes |
| `jira.list_issue_security_scheme_projects` | List projects using issue security schemes (admin) | `manage:jira-configuration` | scheme_ids, project_ids, start_at, max_results | no |
| `jira.assign_issue_security_scheme_to_project` | Assign an issue security scheme to a project, as an async task (admin) | `manage:jira-configuration` | project_id*, scheme_id*, level_mappings | yes |
| `jira.list_priority_schemes` | List priority schemes (admin) | `manage:jira-configuration` | priority_ids, scheme_ids, scheme_name, only_default, order_by, expand, start_at, max_results | no |
| `jira.create_priority_scheme` | Create a priority scheme, possibly as an async task (admin) | `manage:jira-configuration` | name*, default_priority_id*, priority_ids*, description, project_ids, mappings | yes |
| `jira.update_priority_scheme` | Update a priority scheme, possibly as an async task (admin) | `manage:jira-configuration` | scheme_id*, name, description, default_priority_id, priorities, projects, mappings | yes |
| `jira.delete_priority_scheme` | Delete a priority scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.list_priority_scheme_priorities` | List priorities in a priority scheme (admin) | `manage:jira-configuration` | scheme_id*, start_at, max_results | no |
| `jira.list_priority_scheme_projects` | List projects using a priority scheme (admin) | `manage:jira-configuration` | scheme_id*, project_ids, query, start_at, max_results | no |
| `jira.list_available_priorities_for_scheme` | List priorities that can be added to a priority scheme (admin) | `manage:jira-configuration` | scheme_id*, query, exclude, start_at, max_results | no |
| `jira.suggest_priority_scheme_mappings` | Suggest priority mappings needed when changing a priority scheme (admin) | `manage:jira-configuration` | scheme_id, priorities, projects, start_at, max_results | no |
| `jira.list_issue_type_schemes` | List issue type schemes (admin) | `manage:jira-configuration` | ids, order_by, expand, query, start_at, max_results | no |
| `jira.create_issue_type_scheme` | Create an issue type scheme (admin) | `manage:jira-configuration` | name*, issue_type_ids*, default_issue_type_id, description | yes |
| `jira.list_issue_type_scheme_items` | List issue types in issue type schemes (admin) | `manage:jira-configuration` | scheme_ids, start_at, max_results | no |
| `jira.list_issue_type_schemes_for_projects` | List the issue type scheme each project uses (admin) | `manage:jira-configuration` | project_ids*, start_at, max_results | no |
| `jira.assign_issue_type_scheme_to_project` | Assign an issue type scheme to a project (admin) | `manage:jira-configuration` | scheme_id*, project_id* | yes |
| `jira.update_issue_type_scheme` | Update an issue type scheme's name, description or default type (admin) | `manage:jira-configuration` | scheme_id*, name, description, default_issue_type_id | yes |
| `jira.delete_issue_type_scheme` | Delete an issue type scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.add_issue_types_to_issue_type_scheme` | Add issue types to an issue type scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_ids* | yes |
| `jira.reorder_issue_type_scheme_issue_types` | Change the order of issue types in an issue type scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_ids*, after, position | yes |
| `jira.remove_issue_type_from_issue_type_scheme` | Remove an issue type from an issue type scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id* | yes |
| `jira.list_issue_type_screen_schemes` | List issue type screen schemes (admin) | `manage:jira-configuration` | ids, query, order_by, expand, start_at, max_results | no |
| `jira.create_issue_type_screen_scheme` | Create an issue type screen scheme (admin) | `manage:jira-configuration` | name*, mappings*, description | yes |
| `jira.list_issue_type_screen_scheme_items` | List issue type to screen scheme mappings (admin) | `manage:jira-configuration` | scheme_ids, start_at, max_results | no |
| `jira.list_issue_type_screen_schemes_for_projects` | List the issue type screen scheme each project uses (admin) | `manage:jira-configuration` | project_ids*, start_at, max_results | no |
| `jira.assign_issue_type_screen_scheme_to_project` | Assign an issue type screen scheme to a project (admin) | `manage:jira-configuration` | scheme_id*, project_id* | yes |
| `jira.update_issue_type_screen_scheme` | Rename or redescribe an issue type screen scheme (admin) | `manage:jira-configuration` | scheme_id*, name, description | yes |
| `jira.delete_issue_type_screen_scheme` | Delete an issue type screen scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.append_issue_type_screen_scheme_mappings` | Add issue type to screen scheme mappings (admin) | `manage:jira-configuration` | scheme_id*, mappings* | yes |
| `jira.set_issue_type_screen_scheme_default` | Set the default screen scheme of an issue type screen scheme (admin) | `manage:jira-configuration` | scheme_id*, screen_scheme_id* | yes |
| `jira.remove_issue_type_screen_scheme_mappings` | Remove issue type mappings from an issue type screen scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_ids* | yes |
| `jira.list_issue_type_screen_scheme_projects` | List projects using an issue type screen scheme (admin) | `manage:jira-configuration` | scheme_id*, query, start_at, max_results | no |
| `jira.search_workflows` | Search workflows with their statuses (admin) | `manage:jira-configuration` | query, order_by, scope, is_active, project_id, expand, start_at, max_results | no |
| `jira.bulk_get_workflows` | Get workflows by ID, name or project and issue type (admin) | `manage:jira-configuration` | workflow_ids, workflow_names, project_and_issue_types | no |
| `jira.preview_workflows` | Preview workflows used by a project (admin) | `manage:jira-configuration` | project_id*, issue_type_ids, workflow_ids, workflow_names | no |
| `jira.get_workflow_capabilities` | List rules and triggers available to a workflow (admin) | `manage:jira-configuration` | workflow_id, project_id, issue_type_id | no |
| `jira.create_workflows` | Create workflows and statuses in bulk (admin) | `manage:jira-configuration` | scope*, statuses, workflows* | yes |
| `jira.validate_create_workflows` | Validate a create_workflows payload without saving it (admin) | `manage:jira-configuration` | payload*, validation_options | no |
| `jira.update_workflows` | Update workflows and statuses in bulk (admin) | `manage:jira-configuration` | statuses, workflows* | yes |
| `jira.validate_update_workflows` | Validate an update_workflows payload without saving it (admin) | `manage:jira-configuration` | payload*, validation_options | no |
| `jira.copy_workflow` | Copy a workflow under a new name (admin) | `manage:jira-configuration` | workflow_id*, workflow_name*, description | yes |
| `jira.delete_inactive_workflow` | Delete an inactive workflow (admin) | `manage:jira-configuration` | workflow_id* | yes |
| `jira.get_default_workflow_editor` | Get the user's default workflow editor | `manage:jira-configuration` | — | no |
| `jira.list_workflow_history` | List saved versions of a workflow (admin) | `manage:jira-configuration` | expand, workflow_id* | no |
| `jira.get_workflow_history_version` | Read one saved version of a workflow (admin) | `manage:jira-configuration` | workflow_id*, version* | no |
| `jira.list_workflow_project_usages` | List projects using a workflow (admin) | `manage:jira-configuration` | workflow_id*, next_page_token, max_results | no |
| `jira.list_workflow_scheme_usages` | List workflow schemes using a workflow (admin) | `manage:jira-configuration` | workflow_id*, next_page_token, max_results | no |
| `jira.list_workflow_issue_type_usages` | List issue types in a project that use a workflow (admin) | `manage:jira-configuration` | workflow_id*, project_id*, next_page_token, max_results | no |
| `jira.list_workflow_transition_rules` | List configurations of Forge or Connect transition rules (admin) | `manage:jira-configuration` | types*, keys, workflow_names, with_tags, draft, expand, start_at, max_results | no |
| `jira.update_workflow_transition_rules` | Update configurations of Forge or Connect transition rules (admin) | `manage:jira-configuration` | workflows* | yes |
| `jira.list_workflow_schemes` | List workflow schemes (admin) | `manage:jira-configuration` | start_at, max_results | no |
| `jira.get_workflow_scheme` | Get a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, return_draft_if_exists | no |
| `jira.create_workflow_scheme` | Create a workflow scheme (admin) | `manage:jira-configuration` | name, description, default_workflow, issue_type_mappings | yes |
| `jira.update_workflow_scheme` | Update a workflow scheme or its draft (admin) | `manage:jira-configuration` | scheme_id*, name, description, default_workflow, issue_type_mappings, update_draft_if_needed | yes |
| `jira.delete_workflow_scheme` | Delete an inactive workflow scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.bulk_get_workflow_schemes` | Get workflow schemes by ID or project (admin) | `manage:jira-configuration` | scheme_ids, project_ids | no |
| `jira.update_workflow_scheme_mappings` | Update a workflow scheme with status mappings, as an async task (admin) | `manage:jira-configuration` | scheme_id*, name*, description*, version*, default_workflow_id, workflows_for_issue_types, status_mappings_by_workflows, status_mappings_by_issue_type_override | yes |
| `jira.get_required_workflow_scheme_mappings` | List status mappings needed for a workflow scheme update (admin) | `manage:jira-configuration` | scheme_id*, workflows_for_issue_types*, default_workflow_id | no |
| `jira.switch_project_workflow_scheme` | Switch a project to another workflow scheme, as an async task (admin) | `manage:jira-configuration` | project_id*, target_scheme_id*, mappings_by_issue_type_override | yes |
| `jira.list_workflow_scheme_project_usages` | List projects using a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, next_page_token, max_results | no |
| `jira.get_workflow_scheme_default_workflow` | Get the default workflow of a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, return_draft_if_exists | no |
| `jira.set_workflow_scheme_default_workflow` | Set the default workflow of a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, workflow*, update_draft_if_needed | yes |
| `jira.reset_workflow_scheme_default_workflow` | Reset the default workflow of a workflow scheme to jira (admin) | `manage:jira-configuration` | scheme_id*, update_draft_if_needed | yes |
| `jira.get_workflow_scheme_issue_type` | Get the workflow an issue type uses in a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id*, return_draft_if_exists | no |
| `jira.set_workflow_scheme_issue_type` | Set the workflow for an issue type in a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id*, workflow*, update_draft_if_needed | yes |
| `jira.delete_workflow_scheme_issue_type` | Remove an issue type's workflow from a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id*, update_draft_if_needed | yes |
| `jira.get_workflow_scheme_workflow` | Get issue types mapped to workflows in a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, workflow_name, return_draft_if_exists | no |
| `jira.set_workflow_scheme_workflow` | Set the issue types for a workflow in a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, workflow_name*, issue_types, default_mapping, update_draft_if_needed | yes |
| `jira.delete_workflow_scheme_workflow` | Remove a workflow's issue types from a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, workflow_name*, update_draft_if_needed | yes |
| `jira.list_workflow_scheme_project_associations` | List the workflow scheme each project uses (admin) | `manage:jira-configuration` | project_ids* | no |
| `jira.assign_workflow_scheme_to_project` | Assign a workflow scheme to a company-managed project (admin) | `manage:jira-configuration` | project_id*, scheme_id | yes |
| `jira.create_workflow_scheme_draft` | Create a draft of an active workflow scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.get_workflow_scheme_draft` | Get the draft of a workflow scheme (admin) | `manage:jira-configuration` | scheme_id* | no |
| `jira.update_workflow_scheme_draft` | Update the draft of a workflow scheme (admin) | `manage:jira-configuration` | scheme_id*, name, description, default_workflow, issue_type_mappings | yes |
| `jira.delete_workflow_scheme_draft` | Delete the draft of a workflow scheme (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.publish_workflow_scheme_draft` | Publish the draft of a workflow scheme, as an async task (admin) | `manage:jira-configuration` | scheme_id*, validate_only, status_mappings | yes |
| `jira.get_workflow_scheme_draft_default_workflow` | Get the default workflow of a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id* | no |
| `jira.set_workflow_scheme_draft_default_workflow` | Set the default workflow of a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, workflow* | yes |
| `jira.reset_workflow_scheme_draft_default_workflow` | Reset the default workflow of a workflow scheme draft to jira (admin) | `manage:jira-configuration` | scheme_id* | yes |
| `jira.get_workflow_scheme_draft_issue_type` | Get the workflow an issue type uses in a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id* | no |
| `jira.set_workflow_scheme_draft_issue_type` | Set the workflow for an issue type in a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id*, workflow* | yes |
| `jira.delete_workflow_scheme_draft_issue_type` | Remove an issue type's workflow from a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, issue_type_id* | yes |
| `jira.get_workflow_scheme_draft_workflow` | Get issue types mapped to workflows in a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, workflow_name | no |
| `jira.set_workflow_scheme_draft_workflow` | Set the issue types for a workflow in a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, workflow_name*, issue_types, default_mapping | yes |
| `jira.delete_workflow_scheme_draft_workflow` | Remove a workflow's issue types from a workflow scheme draft (admin) | `manage:jira-configuration` | scheme_id*, workflow_name* | yes |
| `jira.get_statuses_by_ids` | Get statuses by ID (admin) | `manage:jira-configuration` | ids* | no |
| `jira.get_statuses_by_names` | Get statuses by name (admin) | `manage:jira-configuration` | names*, project_id | no |
| `jira.create_statuses` | Create statuses in bulk (admin) | `manage:jira-configuration` | scope*, statuses* | yes |
| `jira.update_statuses` | Update statuses in bulk (admin) | `manage:jira-configuration` | statuses* | yes |
| `jira.delete_statuses` | Delete statuses by ID (admin) | `manage:jira-configuration` | ids* | yes |
| `jira.list_status_project_usages` | List projects using a status (admin) | `manage:jira-configuration` | status_id*, next_page_token, max_results | no |
| `jira.list_status_issue_type_usages` | List issue types in a project that use a status (admin) | `manage:jira-configuration` | status_id*, project_id*, next_page_token, max_results | no |
| `jira.list_status_workflow_usages` | List workflows using a status (admin) | `manage:jira-configuration` | status_id*, next_page_token, max_results | no |
| `jira.create_priority` | Create an issue priority (admin) | `manage:jira-configuration` | name*, status_color*, description, icon_url, avatar_id | yes |
| `jira.update_priority` | Update an issue priority (admin) | `manage:jira-configuration` | priority_id*, name, status_color, description, icon_url, avatar_id | yes |
| `jira.delete_priority` | Delete an issue priority, as an async task (admin) | `manage:jira-configuration` | priority_id* | yes |
| `jira.set_default_priority` | Set the default issue priority (admin) | `manage:jira-configuration` | priority_id* | yes |
| `jira.move_priorities` | Change the order of issue priorities (admin) | `manage:jira-configuration` | ids*, after, position | yes |
| `jira.create_resolution` | Create an issue resolution (admin) | `manage:jira-configuration` | name*, description | yes |
| `jira.update_resolution` | Update an issue resolution (admin) | `manage:jira-configuration` | resolution_id*, name*, description | yes |
| `jira.delete_resolution` | Delete a resolution and move its issues to another, as an async task (admin) | `manage:jira-configuration` | resolution_id*, replace_with* | yes |
| `jira.set_default_resolution` | Set the default issue resolution (admin) | `manage:jira-configuration` | resolution_id* | yes |
| `jira.move_resolutions` | Change the order of issue resolutions (admin) | `manage:jira-configuration` | ids*, after, position | yes |
| `jira.create_issue_type` | Create an issue type (admin) | `manage:jira-configuration` | name*, description, hierarchy_level | yes |
| `jira.update_issue_type` | Update an issue type's name, description or avatar (admin) | `manage:jira-configuration` | issue_type_id*, name, description, avatar_id | yes |
| `jira.delete_issue_type` | Delete an issue type (admin) | `manage:jira-configuration` | issue_type_id*, alternative_issue_type_id | yes |
| `jira.list_issue_types_for_project` | List issue types of a project by hierarchy level | `read:jira-work` | project_id*, level | no |
| `jira.list_issue_type_property_keys` | List the entity property keys stored on an issue type | `read:jira-work` | issue_type_id* | no |
| `jira.get_issue_type_property` | Read the JSON value of one entity property on an issue type | `read:jira-work` | issue_type_id*, property_key* | no |
| `jira.set_issue_type_property` | Set a property on an issue type (admin) | `manage:jira-configuration` | issue_type_id*, property_key*, value* | yes |
| `jira.delete_issue_type_property` | Delete a property from an issue type (admin) | `manage:jira-configuration` | issue_type_id*, property_key* | yes |
| `jira.list_application_properties` | List Jira application properties, or one by key (admin) | `manage:jira-configuration` | key, permission_level, key_filter | no |
| `jira.list_advanced_settings` | List the advanced settings shown in Jira admin (admin) | `manage:jira-configuration` | — | no |
| `jira.set_application_property` | Set an application property or advanced setting (admin) | `manage:jira-configuration` | property_id*, value* | yes |
| `jira.get_announcement_banner` | Get the announcement banner configuration (admin) | `manage:jira-configuration` | — | no |
| `jira.set_announcement_banner` | Update the announcement banner (admin) | `manage:jira-configuration` | message, is_enabled, is_dismissible, visibility | yes |
| `jira.list_time_tracking_providers` | List available time tracking providers (admin) | `manage:jira-configuration` | — | no |
| `jira.select_time_tracking_provider` | Select the time tracking provider (admin) | `manage:jira-configuration` | key*, name, url | yes |
| `jira.set_time_tracking_settings` | Set time tracking settings such as hours per day (admin) | `manage:jira-configuration` | working_hours_per_day*, working_days_per_week*, time_format*, default_unit* | yes |
| `jira.get_license` | Get licensed applications of the site (admin) | `manage:jira-configuration` | — | no |
| `jira.get_approximate_license_count` | Get the approximate number of licensed users (admin) | `manage:jira-configuration` | — | no |
| `jira.get_approximate_application_license_count` | Get the approximate number of licensed users of one product (admin) | `manage:jira-configuration` | application_key* | no |
| `jira.list_all_permissions` | List all global and project permissions on the site (admin) | `manage:jira-configuration` | — | no |
| `jira.list_events` | List issue events used by notification schemes (admin) | `manage:jira-configuration` | — | no |
| `jira.list_classification_levels` | List data classification levels | `read:jira-work` | status, order_by | no |
| `jira.list_system_avatars` | List system avatars for a type (admin) | `manage:jira-configuration` | type* | no |
| `jira.list_avatars` | List system and custom avatars for a project, issue type or priority | `manage:jira-configuration` | type*, entity_id* | no |
| `jira.delete_avatar` | Delete a custom avatar (admin) | `manage:jira-configuration` | type*, entity_id*, avatar_id* | yes |
| `jira.list_all_project_roles` | List all project roles on the site (admin) | `manage:jira-configuration` | — | no |
| `jira.get_role` | Get a project role with its default actors (admin) | `manage:jira-configuration` | role_id* | no |
| `jira.create_project_role` | Create a project role (admin) | `manage:jira-configuration` | name*, description | yes |
| `jira.update_project_role` | Update a project role's name or description (admin) | `manage:jira-configuration` | role_id*, name, description | yes |
| `jira.replace_project_role` | Replace a project role's name and description (admin) | `manage:jira-configuration` | role_id*, name*, description* | yes |
| `jira.delete_project_role` | Delete a project role, optionally swapping it in schemes (admin) | `manage:jira-configuration` | role_id*, swap_role_id | yes |
| `jira.list_role_default_actors` | List default actors of a project role (admin) | `manage:jira-configuration` | role_id* | no |
| `jira.add_role_default_actors` | Add default actors to a project role (admin) | `manage:jira-configuration` | role_id*, account_ids, group_ids | yes |
| `jira.remove_role_default_actor` | Remove a default user or group actor from a project role (admin) | `manage:jira-configuration` | role_id*, account_id, group_id | yes |
| `jira.set_project_role_actors` | Replace the actors of a role in a project (admin) | `manage:jira-project` | project_id_or_key*, role_id*, categorised_actors* | yes |
| `jira.list_all_users_default` | List all users, including app and inactive users | `read:jira-user` | expand, start_at, max_results | no |
| `jira.find_user_keys_by_query` | Find account IDs of users matching a structured query | `read:jira-user` | query*, start_at, max_results | no |
| `jira.get_account_ids_for_users` | Look up account IDs for legacy usernames or user keys | `read:jira-user` | usernames, keys | no |
| `jira.create_user` | Invite a user to the site and grant product access (admin) | `manage:jira-configuration` | email_address*, products*, display_name | yes |
| `jira.delete_user` | Remove a user from the site (admin) | `manage:jira-configuration` | account_id* | yes |
| `jira.set_user_default_columns` | Set a user's default issue navigator columns (admin) | `manage:jira-configuration` | account_id, columns* | yes |
| `jira.reset_user_default_columns` | Reset a user's issue navigator columns to the site default (admin) | `manage:jira-configuration` | account_id | yes |
| `jira.set_project_avatar` | Set the avatar shown for a project (admin) | `manage:jira-project` | project_id_or_key*, avatar_id* | yes |
| `jira.delete_project_avatar` | Delete a custom project avatar (admin) | `manage:jira-project` | project_id_or_key*, avatar_id* | yes |
| `jira.get_project_classification_config` | Get the data classification levels allowed in a project | `read:jira-work` | project_id_or_key* | no |
| `jira.get_project_default_classification` | Get the default data classification level of a project | `read:jira-work` | project_id_or_key* | no |
| `jira.set_project_default_classification` | Set the default data classification level of a project (admin) | `manage:jira-project` | project_id_or_key*, classification_id* | yes |
| `jira.remove_project_default_classification` | Remove the default data classification level from a project (admin) | `manage:jira-project` | project_id_or_key* | yes |
| `jira.get_project_email` | Get the sender email address of a project (admin) | `manage:jira-project` | project_id* | no |
| `jira.set_project_email` | Set the sender email address of a project (admin) | `manage:jira-project` | project_id*, email_address* | yes |
| `jira.get_accessible_project_type` | Get a project type the user can access | `read:jira-work` | project_type_key* | no |
| `jira.delete_project_async` | Delete a project as an async task that skips the trash (admin) | `manage:jira-configuration` | project_id_or_key* | yes |
| `jira.find_components_for_projects` | Search components across projects | `read:jira-work` | project_ids_or_keys, order_by, query, start_at, max_results | no |
| `jira.create_project_from_template` | Create a project from a custom template, as an async task (admin) | `manage:jira-configuration` | details*, template* | yes |
| `jira.get_live_project_template` | Get a custom project template by project or template key (admin) | `manage:jira-configuration` | project_id, template_key | no |
| `jira.save_project_template` | Save a project as a custom project template (admin) | `manage:jira-configuration` | template_name*, template_description, template_from_project | yes |
| `jira.edit_project_template` | Edit a custom project template (admin) | `manage:jira-configuration` | template_key*, template_name, template_description, template_generation_options | yes |
| `jira.delete_project_template` | Delete a custom project template (admin) | `manage:jira-configuration` | template_key* | yes |
| `jira.list_policies` | List project policies defined on the site (admin) | `manage:jira-configuration` | cursor, max_results | no |
| `jira.get_project_policy_state` | Get the policies applied to a project (admin) | `manage:jira-project` | project_id_or_key* | no |
| `jira.list_project_policy_rules` | List the policy rules in effect for a project (admin) | `manage:jira-project` | project_id_or_key*, rule_type_ids | no |
| `jira.set_project_policies` | Set the policies applied to a project (admin) | `manage:jira-project` | project_id_or_key*, policy_ids* | yes |
| `jira.validate_project_policies` | Check whether policies can be applied to a project (admin) | `manage:jira-project` | project_id_or_key*, policy_ids* | no |
| `jira.apply_policy_to_projects` | Apply a policy to projects (admin) | `manage:jira-configuration` | policy_id*, project_ids* | yes |
| `jira.remove_policy_from_projects` | Remove a policy from projects (admin) | `manage:jira-configuration` | policy_id*, project_ids* | yes |
| `jira.list_plans` | List plans (Advanced Roadmaps) | `read:jira-work` | include_trashed, include_archived, cursor, max_results | no |
| `jira.get_plan` | Get a plan's issue sources, scheduling, permissions and exclusion rules | `read:jira-work` | plan_id*, use_group_id | no |
| `jira.create_plan` | Create a plan from issue sources with scheduling settings; returns the plan ID | `write:jira-work` | use_group_id, name*, issue_sources*, scheduling*, lead_account_id, permissions, exclusion_rules, cross_project_releases, custom_fields | yes |
| `jira.update_plan` | Update a plan with JSON Patch operations | `write:jira-work` | plan_id*, use_group_id, operations* | yes |
| `jira.archive_plan` | Archive a plan; list_plans hides it unless include_archived is set (admin) | `write:jira-work` | plan_id* | yes |
| `jira.trash_plan` | Move a plan to the trash | `write:jira-work` | plan_id* | yes |
| `jira.duplicate_plan` | Duplicate a plan under a new name | `write:jira-work` | plan_id*, name* | yes |
| `jira.list_plan_teams` | List Atlassian and plan-only teams in a plan (cursor paginated) | `read:jira-work` | plan_id*, cursor, max_results | no |
| `jira.add_atlassian_team_to_plan` | Add an existing Atlassian team to a plan with its planning style and capacity | `write:jira-work` | plan_id*, team_id*, planning_style*, capacity, issue_source_id, sprint_length | yes |
| `jira.get_plan_atlassian_team` | Get planning settings of an Atlassian team in a plan | `read:jira-work` | plan_id*, team_id* | no |
| `jira.update_plan_atlassian_team` | Update an Atlassian team in a plan with JSON Patch operations | `write:jira-work` | plan_id*, team_id*, operations* | yes |
| `jira.remove_atlassian_team_from_plan` | Detach an Atlassian team from a plan; the team itself is kept | `write:jira-work` | plan_id*, team_id* | yes |
| `jira.create_plan_only_team` | Create a team that exists only in a plan | `write:jira-work` | plan_id*, name*, planning_style*, capacity, issue_source_id, member_account_ids, sprint_length | yes |
| `jira.get_plan_only_team` | Get a team that exists only in one plan, with members and capacity | `read:jira-work` | plan_id*, team_id* | no |
| `jira.update_plan_only_team` | Update a plan-only team with JSON Patch operations | `write:jira-work` | plan_id*, team_id*, operations* | yes |
| `jira.delete_plan_only_team` | Delete a team that exists only in one plan | `write:jira-work` | plan_id*, team_id* | yes |
| `jira.archive_issues_by_jql` | Archive issues matching JQL, as an async task | `write:jira-work` | jql* | yes |
| `jira.export_archived_issues` | Export archived issues to a CSV emailed to the caller, as an async task | `read:jira-work` | projects, issue_types, reporters, archived_by, archived_date_range | yes |
| `jira.get_issue_limit_report` | Report issues close to or over Jira's per-issue limits | `read:jira-work` | is_returning_keys | no |
| `jira.get_issue_adf_limit_report` | Report issues close to Jira's rich-text field size limits | `read:jira-work` | is_returning_keys, field_types | no |
| `jira.bulk_delete_worklogs` | Delete up to 5000 worklogs from an issue | `write:jira-work` | issue_id_or_key*, adjust_estimate, override_editable_flag, worklog_ids* | yes |
| `jira.bulk_move_worklogs` | Move up to 5000 worklogs to another issue | `write:jira-work` | issue_id_or_key*, adjust_estimate, override_editable_flag, worklog_ids*, target_issue_id_or_key* | yes |
| `jira.bulk_set_issues_properties` | Set properties on many issues by ID, as an async task | `write:jira-work` | issue_ids*, properties* | yes |
| `jira.bulk_set_issue_properties_by_issue` | Set different properties on each of many issues, as an async task | `write:jira-work` | issues* | yes |
| `jira.bulk_set_issue_property` | Set one property on issues matching a filter, as an async task | `write:jira-work` | property_key*, value, expression, filter | yes |
| `jira.bulk_delete_issue_property` | Delete one property from many issues, as an async task | `write:jira-work` | property_key*, issue_ids, current_value | yes |
| `jira.bulk_move_issues` | Move issues to other projects and issue types, as an async task | `write:jira-work` | target_to_sources_mapping*, send_bulk_notification | yes |
| `jira.bulk_edit_dashboards` | Change owner or permissions of many dashboards | `write:jira-work` | action*, dashboard_ids*, change_owner_details, permission_details, extend_admin_permissions | yes |
| `jira.start_agent_sessions_batch` | Start Rovo agent sessions on issues, each with its own agent and prompt | `write:jira-work` | client_mutation_id*, invocations* | yes |
| `jira.start_agent_sessions_uniform` | Start one Rovo agent with one prompt on many issues | `write:jira-work` | client_mutation_id*, agent_id*, issue_ids*, user_prompt | yes |
| `jira.list_invalid_jql_searches` | List recent JQL searches that failed validation (admin) | `manage:jira-configuration` | account_id, next_page_token, max_results | no |
| `jira.convert_jql_user_identifiers` | Convert usernames and user keys in JQL to account IDs | `read:jira-user` | queries* | no |
| `jira.sanitize_jql` | Remove references the user cannot see from JQL queries (admin) | `manage:jira-configuration` | queries* | no |
| `jira.list_board_projects_full` | List all projects tied to a board, including via its filter | `read:board-scope.admin:jira-software`, `read:project:jira` | board_id* | no |
\* required

Resolver bindings: `project_id_or_key` (x-enum-from: list_projects); `issue_type` (x-enum-from: list_issue_types, depends-on project_id_or_key); `transition_id` (x-enum-from: list_transitions, depends-on issue_id_or_key); `assignee_account_id`/`reporter_account_id`/`account_id` (x-enum-from: search_users); `labels` (x-enum-from: list_labels); `priority` (x-enum-from: list_priorities); `type_name` (x-enum-from: list_issue_link_types). `issue_id_or_key`, `parent_key`, `comment_id`, `worklog_id`, `link_id`, `attachment_id` are runtime inputs.

## Scope options

Each capability is listed under every scope it requires; the full lists live in `connector-jira/capabilities.py` (`_SCOPE_OPTIONS`).

| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `read:jira-work` | Read issues, projects, comments, worklogs, attachments, filters, dashboards, permissions, webhooks | 145 capabilities | on |
| `read:jira-user` | Read users (search and self) | 24 capabilities | on |
| `write:jira-work` | Edit issues, comments, worklogs, links, attachments, votes, properties, filters, dashboards | 85 capabilities | off |
| `manage:jira-configuration` | Administer Jira: fields, screens, schemes, workflows, statuses, roles, users | 241 capabilities | off |
| `manage:jira-webhook` | Register and manage dynamic webhooks | 5 capabilities | off |
| `manage:jira-project` | Manage project settings, components, versions, roles, screens, policies | 50 capabilities | off |
| `read:board-scope:jira-software` | Read boards, board issues, backlog, versions and reports | 7 capabilities | off |
| `read:project:jira` | Read project details used by board reads | 4 capabilities | off |
| `read:issue-details:jira` | Read issue details returned by board, sprint and epic reads | 12 capabilities | off |
| `write:board-scope:jira-software` | Create boards and move issues to boards and backlogs | 4 capabilities | off |
| `read:board-scope.admin:jira-software` | Read board configuration, features, projects, properties, quick filters | 9 capabilities | off |
| `read:epic:jira-software` | Read epics and their issues | 6 capabilities | off |
| `read:jql:jira` | Run JQL for board, sprint and epic issue lists | 8 capabilities | off |
| `read:sprint:jira-software` | Read sprints, sprint issues and sprint properties | 6 capabilities | off |
| `write:board-scope.admin:jira-software` | Toggle board features and set board properties | 2 capabilities | off |
| `delete:board-scope.admin:jira-software` | Delete board properties | 1 capabilities | off |
| `write:sprint:jira-software` | Create, update, start, close and reorder sprints; move issues into sprints | 5 capabilities | off |
| `delete:sprint:jira-software` | Delete sprints and sprint properties | 2 capabilities | off |
| `write:epic:jira-software` | Update and rank epics; move issues into or out of epics | 4 capabilities | off |
| `write:issue:jira-software` | Rank issues and set estimates | 2 capabilities | off |
| `read:issue:jira-software` | Read agile issue details and estimates | 2 capabilities | off |

Jira Software (board, sprint, epic, rank, estimation) capabilities use Atlassian granular scopes (`*:jira-software`, plus `read:project:jira`, `read:issue-details:jira`, `read:jql:jira`). A 3LO app can request granular and classic scopes together. Their issue lists use the token-paginated `/rest/software/1.0` reads that replace the deprecated `/rest/agile/1.0` issue lists.

The connector also needs `offline_access` to obtain a refresh token (added automatically by the OAuth builder).

## Verify method

**Probe:** `jira.get_myself` (`GET {base}/rest/api/3/myself`), called once via `probe_verify`. No other capability is tried. The base is `https://api.atlassian.com/ex/jira/{cloud_id}` for OAuth and `https://{site}.atlassian.net` for Basic auth, so the probe also checks the stored `cloud_id` or site.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` (3LO mode) or `email:api_token` HTTP Basic credentials (Basic-auth mode). Standard `FlowGenericOAuth2` refresh runs before verify for OAuth.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Atlassian returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `list_accessible_resources` is not the probe because it only works for OAuth tokens and does not check the stored `cloud_id`.

## Provider notes

- **Cloud ID indirection.** Unlike most providers, Jira tokens are not site-scoped — the adapter must resolve `cloud_id` via `accessible-resources` and persist it. Multi-site users will see a picker only if `prompt=consent` is set (it is).
- **ADF (Atlassian Document Format) for rich text.** Descriptions and comment bodies use ADF. The adapter wraps plain strings as `{type: "doc", version: 1, content: [{type: "paragraph", content: [{type: "text", text: "..."}]}]}`. Passing a dict with `type == "doc"` bypasses the wrap.
- **`assignee_account_id` clearing.** Pass an empty string `""` (not null) to unassign on update.
- **`custom_fields` are `customfield_XXXXX`** keys — operators must paste IDs; per-project shapes vary (text/select/cascading/user). Granting `write:jira-work` is full issue control.
- **JQL is the primary list interface.** No "list issues in project X" shortcut — agents must construct JQL (e.g. `project = PROJ AND status = "To Do"`). Surface this in help text.
- **Transition fields.** `transition_issue` accepts `fields` and `comment` alongside the `transition_id`. Comment body is auto-wrapped as ADF.
- **`parent_key`** sets the parent issue (subtask or hierarchy). Schema can't enforce type-vs-parent compatibility — adapter forwards and lets Jira return 400 if mismatched.
- **Pagination is split.** Legacy endpoints (`list_projects`) use `start_at`/`max_results`; `search_issues` uses `next_page_token`. Both surfaces present `max_results` capped at 100.
- **Refresh token rotation.** Atlassian rotates refresh tokens on every use — the platform's token-refresh path must persist the new RT.

## Provider notes (additions)

- **`delete_issue` is hard delete.** `delete_subtasks=true` cascades; default `false` leaves orphan subtasks that block UI navigation. Default to confirmation.
- **Bulk operations are async.** `bulk_edit_issues`, `bulk_transition_issues`, `bulk_watch_issues`, `bulk_unwatch_issues` and `bulk_delete_issues` return a `task_id`; poll `get_bulk_operation_progress`. Other long-running work reports through `get_task`.
- **Dynamic webhooks.** `register_webhooks` only accepts `https://` URLs. Jira expires dynamic webhooks after 30 days; call `refresh_webhooks` to extend them.
- **`delete_project` is recoverable by default.** Jira keeps the project for 60 days unless `enable_undo=false`; `restore_project` brings back deleted or archived projects.
- **`delete_version` uses `removeAndSwap`.** The plain `DELETE /version/{id}` is deprecated; issues can be moved to another version in the same call.
- **Path segments are URL-escaped.** IDs and keys taken from params are percent-encoded before they go into a path, so a value cannot change the endpoint.
- **`assign_issue` clearing.** Pass `account_id=""` (or `-1` legacy) to unassign — matches `update_issue` semantics.
- **Admin configuration needs `manage:jira-configuration`.** Field, context, option, screen and scheme writes require the Administer Jira global permission; project-scoped screen reads use `manage:jira-project`.
- **Workflow scheme edits on active schemes go through a draft.** Pass `update_draft_if_needed=true`, then `publish_workflow_scheme_draft`. `update_workflow_scheme_mappings` and `switch_project_workflow_scheme` run as async tasks; poll `get_task`.
- **Some deletes are async.** `delete_priority`, `delete_resolution`, `remove_issue_security_level` and `delete_project_async` answer with a task (303 to the task resource); poll `get_task`.
- **Plan and team updates use JSON Patch.** `update_plan`, `update_plan_atlassian_team` and `update_plan_only_team` send `operations` as `application/json-patch+json`. Plan lists page with `cursor`/`next_cursor`.
- **Rovo agent bulk starts are idempotent.** `start_agent_sessions_batch` and `start_agent_sessions_uniform` require `client_mutation_id`; reuse it on retry so agents are not started twice.

## Roadmap

- **Multi-site support.** The current `cloud_id` is fixed at install; switching Jira sites requires reconnecting. Worth surfacing a "switch site" action that re-runs `accessible-resources`.

## Endpoint map

REST endpoint(s) behind each capability added beyond the original set.

| Capability | Endpoint |
|---|---|
| `jira.get_create_issue_types` | `GET /rest/api/3/issue/createmeta/{projectIdOrKey}/issuetypes` |
| `jira.get_create_fields` | `GET /rest/api/3/issue/createmeta/{projectIdOrKey}/issuetypes/{issueTypeId}` |
| `jira.get_edit_meta` | `GET /rest/api/3/issue/{issueIdOrKey}/editmeta` |
| `jira.list_changelogs` | `GET /rest/api/3/issue/{issueIdOrKey}/changelog` |
| `jira.list_changelogs_by_ids` | `POST /rest/api/3/issue/{issueIdOrKey}/changelog/list` |
| `jira.bulk_fetch_changelogs` | `POST /rest/api/3/changelog/bulkfetch` |
| `jira.bulk_fetch_issues` | `POST /rest/api/3/issue/bulkfetch` |
| `jira.count_issues` | `POST /rest/api/3/search/approximate-count` |
| `jira.get_issue_picker_suggestions` | `GET /rest/api/3/issue/picker` |
| `jira.match_issues_jql` | `POST /rest/api/3/jql/match` |
| `jira.bulk_create_issues` | `POST /rest/api/3/issue/bulk` |
| `jira.notify_issue` | `POST /rest/api/3/issue/{issueIdOrKey}/notify` |
| `jira.archive_issues` | `PUT /rest/api/3/issue/archive` |
| `jira.unarchive_issues` | `PUT /rest/api/3/issue/unarchive` |
| `jira.get_watching_status` | `POST /rest/api/3/issue/watching` |
| `jira.get_votes` | `GET /rest/api/3/issue/{issueIdOrKey}/votes` |
| `jira.add_vote` | `POST /rest/api/3/issue/{issueIdOrKey}/votes` |
| `jira.remove_vote` | `DELETE /rest/api/3/issue/{issueIdOrKey}/votes` |
| `jira.list_remote_links` | `GET /rest/api/3/issue/{issueIdOrKey}/remotelink` |
| `jira.get_remote_link` | `GET /rest/api/3/issue/{issueIdOrKey}/remotelink/{linkId}` |
| `jira.create_remote_link` | `POST /rest/api/3/issue/{issueIdOrKey}/remotelink` |
| `jira.update_remote_link` | `PUT /rest/api/3/issue/{issueIdOrKey}/remotelink/{linkId}` |
| `jira.delete_remote_link` | `DELETE /rest/api/3/issue/{issueIdOrKey}/remotelink/{linkId}`<br>`DELETE /rest/api/3/issue/{issueIdOrKey}/remotelink` |
| `jira.get_issue_link` | `GET /rest/api/3/issueLink/{linkId}` |
| `jira.get_issue_link_type` | `GET /rest/api/3/issueLinkType/{issueLinkTypeId}` |
| `jira.create_issue_link_type` | `POST /rest/api/3/issueLinkType` |
| `jira.update_issue_link_type` | `PUT /rest/api/3/issueLinkType/{issueLinkTypeId}` |
| `jira.delete_issue_link_type` | `DELETE /rest/api/3/issueLinkType/{issueLinkTypeId}` |
| `jira.list_issue_property_keys` | `GET /rest/api/3/issue/{issueIdOrKey}/properties` |
| `jira.get_issue_property` | `GET /rest/api/3/issue/{issueIdOrKey}/properties/{propertyKey}` |
| `jira.set_issue_property` | `PUT /rest/api/3/issue/{issueIdOrKey}/properties/{propertyKey}` |
| `jira.delete_issue_property` | `DELETE /rest/api/3/issue/{issueIdOrKey}/properties/{propertyKey}` |
| `jira.list_comment_property_keys` | `GET /rest/api/3/comment/{commentId}/properties` |
| `jira.get_comment_property` | `GET /rest/api/3/comment/{commentId}/properties/{propertyKey}` |
| `jira.set_comment_property` | `PUT /rest/api/3/comment/{commentId}/properties/{propertyKey}` |
| `jira.delete_comment_property` | `DELETE /rest/api/3/comment/{commentId}/properties/{propertyKey}` |
| `jira.list_worklog_property_keys` | `GET /rest/api/3/issue/{issueIdOrKey}/worklog/{worklogId}/properties` |
| `jira.get_worklog_property` | `GET /rest/api/3/issue/{issueIdOrKey}/worklog/{worklogId}/properties/{propertyKey}` |
| `jira.set_worklog_property` | `PUT /rest/api/3/issue/{issueIdOrKey}/worklog/{worklogId}/properties/{propertyKey}` |
| `jira.delete_worklog_property` | `DELETE /rest/api/3/issue/{issueIdOrKey}/worklog/{worklogId}/properties/{propertyKey}` |
| `jira.get_attachment` | `GET /rest/api/3/attachment/{id}` |
| `jira.get_attachment_content` | `GET /rest/api/3/attachment/{id}`<br>`GET /rest/api/3/attachment/content/{id}` |
| `jira.get_attachment_thumbnail` | `GET /rest/api/3/attachment/thumbnail/{id}` |
| `jira.get_attachment_settings` | `GET /rest/api/3/attachment/meta` |
| `jira.list_attachment_archive_entries` | `GET /rest/api/3/attachment/{id}/expand/human` |
| `jira.get_comments_by_ids` | `POST /rest/api/3/comment/list` |
| `jira.get_worklog` | `GET /rest/api/3/issue/{issueIdOrKey}/worklog/{id}` |
| `jira.list_updated_worklogs` | `GET /rest/api/3/worklog/updated` |
| `jira.list_deleted_worklogs` | `GET /rest/api/3/worklog/deleted` |
| `jira.get_worklogs_by_ids` | `POST /rest/api/3/worklog/list` |
| `jira.get_bulk_transitions` | `GET /rest/api/3/bulk/issues/transition` |
| `jira.get_bulk_editable_fields` | `GET /rest/api/3/bulk/issues/fields` |
| `jira.bulk_edit_issues` | `POST /rest/api/3/bulk/issues/fields` |
| `jira.bulk_transition_issues` | `POST /rest/api/3/bulk/issues/transition` |
| `jira.bulk_watch_issues` | `POST /rest/api/3/bulk/issues/watch` |
| `jira.bulk_unwatch_issues` | `POST /rest/api/3/bulk/issues/unwatch` |
| `jira.bulk_delete_issues` | `POST /rest/api/3/bulk/issues/delete` |
| `jira.get_bulk_operation_progress` | `GET /rest/api/3/bulk/queue/{taskId}` |
| `jira.get_task` | `GET /rest/api/3/task/{taskId}` |
| `jira.cancel_task` | `POST /rest/api/3/task/{taskId}/cancel` |
| `jira.get_jql_autocomplete_data` | `POST /rest/api/3/jql/autocompletedata` |
| `jira.get_jql_field_suggestions` | `GET /rest/api/3/jql/autocompletedata/suggestions` |
| `jira.parse_jql` | `POST /rest/api/3/jql/parse` |
| `jira.evaluate_jira_expression` | `POST /rest/api/3/expression/evaluate` |
| `jira.analyse_jira_expressions` | `POST /rest/api/3/expression/analyse` |
| `jira.get_my_permissions` | `GET /rest/api/3/mypermissions` |
| `jira.list_permitted_projects` | `POST /rest/api/3/permissions/project` |
| `jira.check_permissions` | `POST /rest/api/3/permissions/check` |
| `jira.get_server_info` | `GET /rest/api/3/serverInfo` |
| `jira.get_jira_configuration` | `GET /rest/api/3/configuration` |
| `jira.get_time_tracking_settings` | `GET /rest/api/3/configuration/timetracking`<br>`GET /rest/api/3/configuration/timetracking/options` |
| `jira.list_webhooks` | `GET /rest/api/3/webhook` |
| `jira.register_webhooks` | `POST /rest/api/3/webhook` |
| `jira.delete_webhooks` | `DELETE /rest/api/3/webhook` |
| `jira.refresh_webhooks` | `PUT /rest/api/3/webhook/refresh` |
| `jira.list_failed_webhooks` | `GET /rest/api/3/webhook/failed` |
| `jira.create_project` | `POST /rest/api/3/project` |
| `jira.update_project` | `PUT /rest/api/3/project/{projectIdOrKey}` |
| `jira.delete_project` | `DELETE /rest/api/3/project/{projectIdOrKey}` |
| `jira.archive_project` | `POST /rest/api/3/project/{projectIdOrKey}/archive` |
| `jira.restore_project` | `POST /rest/api/3/project/{projectIdOrKey}/restore` |
| `jira.list_recent_projects` | `GET /rest/api/3/project/recent` |
| `jira.get_project_hierarchy` | `GET /rest/api/3/project/{projectId}/hierarchy` |
| `jira.list_project_features` | `GET /rest/api/3/project/{projectIdOrKey}/features` |
| `jira.set_project_feature` | `PUT /rest/api/3/project/{projectIdOrKey}/features/{featureKey}` |
| `jira.list_project_property_keys` | `GET /rest/api/3/project/{projectIdOrKey}/properties` |
| `jira.get_project_property` | `GET /rest/api/3/project/{projectIdOrKey}/properties/{propertyKey}` |
| `jira.set_project_property` | `PUT /rest/api/3/project/{projectIdOrKey}/properties/{propertyKey}` |
| `jira.delete_project_property` | `DELETE /rest/api/3/project/{projectIdOrKey}/properties/{propertyKey}` |
| `jira.list_project_avatars` | `GET /rest/api/3/project/{projectIdOrKey}/avatars` |
| `jira.get_project_notification_scheme` | `GET /rest/api/3/project/{projectKeyOrId}/notificationscheme` |
| `jira.validate_project_key` | `GET /rest/api/3/projectvalidate/key` |
| `jira.get_valid_project_key` | `GET /rest/api/3/projectvalidate/validProjectKey` |
| `jira.get_valid_project_name` | `GET /rest/api/3/projectvalidate/validProjectName` |
| `jira.list_project_categories` | `GET /rest/api/3/projectCategory` |
| `jira.get_project_category` | `GET /rest/api/3/projectCategory/{id}` |
| `jira.create_project_category` | `POST /rest/api/3/projectCategory` |
| `jira.update_project_category` | `PUT /rest/api/3/projectCategory/{id}` |
| `jira.delete_project_category` | `DELETE /rest/api/3/projectCategory/{id}` |
| `jira.list_project_types` | `GET /rest/api/3/project/type`<br>`GET /rest/api/3/project/type/accessible` |
| `jira.get_project_type` | `GET /rest/api/3/project/type/{projectTypeKey}` |
| `jira.list_project_roles` | `GET /rest/api/3/project/{projectIdOrKey}/roledetails` |
| `jira.get_project_role` | `GET /rest/api/3/project/{projectIdOrKey}/role/{id}` |
| `jira.add_project_role_actors` | `POST /rest/api/3/project/{projectIdOrKey}/role/{id}` |
| `jira.remove_project_role_actor` | `DELETE /rest/api/3/project/{projectIdOrKey}/role/{id}` |
| `jira.search_project_components` | `GET /rest/api/3/project/{projectIdOrKey}/component` |
| `jira.get_component` | `GET /rest/api/3/component/{id}` |
| `jira.create_component` | `POST /rest/api/3/component` |
| `jira.update_component` | `PUT /rest/api/3/component/{id}` |
| `jira.delete_component` | `DELETE /rest/api/3/component/{id}` |
| `jira.get_component_issue_count` | `GET /rest/api/3/component/{id}/relatedIssueCounts` |
| `jira.search_project_versions` | `GET /rest/api/3/project/{projectIdOrKey}/version` |
| `jira.get_version` | `GET /rest/api/3/version/{id}` |
| `jira.create_version` | `POST /rest/api/3/version` |
| `jira.update_version` | `PUT /rest/api/3/version/{id}` |
| `jira.delete_version` | `POST /rest/api/3/version/{id}/removeAndSwap` |
| `jira.merge_versions` | `PUT /rest/api/3/version/{id}/mergeto/{moveIssuesTo}` |
| `jira.move_version` | `POST /rest/api/3/version/{id}/move` |
| `jira.get_version_issue_counts` | `GET /rest/api/3/version/{id}/relatedIssueCounts`<br>`GET /rest/api/3/version/{id}/unresolvedIssueCount` |
| `jira.list_version_related_work` | `GET /rest/api/3/version/{id}/relatedwork` |
| `jira.create_version_related_work` | `POST /rest/api/3/version/{id}/relatedwork` |
| `jira.update_version_related_work` | `PUT /rest/api/3/version/{id}/relatedwork` |
| `jira.delete_version_related_work` | `DELETE /rest/api/3/version/{versionId}/relatedwork/{relatedWorkId}` |
| `jira.list_all_issue_types` | `GET /rest/api/3/issuetype` |
| `jira.get_issue_type` | `GET /rest/api/3/issuetype/{id}` |
| `jira.list_alternative_issue_types` | `GET /rest/api/3/issuetype/{id}/alternatives` |
| `jira.get_priority` | `GET /rest/api/3/priority/{id}` |
| `jira.search_priorities` | `GET /rest/api/3/priority/search` |
| `jira.search_resolutions` | `GET /rest/api/3/resolution/search` |
| `jira.get_resolution` | `GET /rest/api/3/resolution/{id}` |
| `jira.get_status` | `GET /rest/api/3/status/{idOrName}` |
| `jira.search_statuses` | `GET /rest/api/3/statuses/search` |
| `jira.list_status_categories` | `GET /rest/api/3/statuscategory` |
| `jira.get_status_category` | `GET /rest/api/3/statuscategory/{idOrKey}` |
| `jira.search_fields` | `GET /rest/api/3/field/search`<br>`GET /rest/api/3/field/search/trashed` |
| `jira.get_user` | `GET /rest/api/3/user` |
| `jira.bulk_get_users` | `GET /rest/api/3/user/bulk` |
| `jira.list_users` | `GET /rest/api/3/users/search` |
| `jira.find_assignable_users` | `GET /rest/api/3/user/assignable/search` |
| `jira.find_bulk_assignable_users` | `GET /rest/api/3/user/assignable/multiProjectSearch` |
| `jira.find_users_for_picker` | `GET /rest/api/3/user/picker` |
| `jira.find_users_by_query` | `GET /rest/api/3/user/search/query` |
| `jira.find_users_with_permissions` | `GET /rest/api/3/user/permission/search` |
| `jira.find_users_with_browse_permission` | `GET /rest/api/3/user/viewissue/search` |
| `jira.find_users_and_groups` | `GET /rest/api/3/groupuserpicker` |
| `jira.list_user_groups` | `GET /rest/api/3/user/groups` |
| `jira.get_user_default_columns` | `GET /rest/api/3/user/columns` |
| `jira.list_user_property_keys` | `GET /rest/api/3/user/properties` |
| `jira.get_user_property` | `GET /rest/api/3/user/properties/{propertyKey}` |
| `jira.set_user_property` | `PUT /rest/api/3/user/properties/{propertyKey}` |
| `jira.delete_user_property` | `DELETE /rest/api/3/user/properties/{propertyKey}` |
| `jira.find_groups` | `GET /rest/api/3/groups/picker` |
| `jira.bulk_get_groups` | `GET /rest/api/3/group/bulk` |
| `jira.list_group_members` | `GET /rest/api/3/group/member` |
| `jira.create_group` | `POST /rest/api/3/group` |
| `jira.delete_group` | `DELETE /rest/api/3/group` |
| `jira.add_user_to_group` | `POST /rest/api/3/group/user` |
| `jira.remove_user_from_group` | `DELETE /rest/api/3/group/user` |
| `jira.get_my_preference` | `GET /rest/api/3/mypreferences` |
| `jira.set_my_preference` | `PUT /rest/api/3/mypreferences` |
| `jira.delete_my_preference` | `DELETE /rest/api/3/mypreferences` |
| `jira.get_my_locale` | `GET /rest/api/3/mypreferences/locale` |
| `jira.list_audit_records` | `GET /rest/api/3/auditing/record` |
| `jira.list_application_roles` | `GET /rest/api/3/applicationrole` |
| `jira.get_application_role` | `GET /rest/api/3/applicationrole/{key}` |
| `jira.search_filters` | `GET /rest/api/3/filter/search` |
| `jira.get_filter` | `GET /rest/api/3/filter/{id}` |
| `jira.list_favourite_filters` | `GET /rest/api/3/filter/favourite` |
| `jira.list_my_filters` | `GET /rest/api/3/filter/my` |
| `jira.create_filter` | `POST /rest/api/3/filter` |
| `jira.update_filter` | `PUT /rest/api/3/filter/{id}` |
| `jira.delete_filter` | `DELETE /rest/api/3/filter/{id}` |
| `jira.add_filter_favourite` | `PUT /rest/api/3/filter/{id}/favourite` |
| `jira.remove_filter_favourite` | `DELETE /rest/api/3/filter/{id}/favourite` |
| `jira.get_filter_columns` | `GET /rest/api/3/filter/{id}/columns` |
| `jira.set_filter_columns` | `PUT /rest/api/3/filter/{id}/columns` |
| `jira.reset_filter_columns` | `DELETE /rest/api/3/filter/{id}/columns` |
| `jira.change_filter_owner` | `PUT /rest/api/3/filter/{id}/owner` |
| `jira.list_filter_share_permissions` | `GET /rest/api/3/filter/{id}/permission` |
| `jira.get_filter_share_permission` | `GET /rest/api/3/filter/{id}/permission/{permissionId}` |
| `jira.add_filter_share_permission` | `POST /rest/api/3/filter/{id}/permission` |
| `jira.delete_filter_share_permission` | `DELETE /rest/api/3/filter/{id}/permission/{permissionId}` |
| `jira.get_default_share_scope` | `GET /rest/api/3/filter/defaultShareScope` |
| `jira.set_default_share_scope` | `PUT /rest/api/3/filter/defaultShareScope` |
| `jira.list_dashboards` | `GET /rest/api/3/dashboard` |
| `jira.search_dashboards` | `GET /rest/api/3/dashboard/search` |
| `jira.get_dashboard` | `GET /rest/api/3/dashboard/{id}` |
| `jira.create_dashboard` | `POST /rest/api/3/dashboard` |
| `jira.update_dashboard` | `GET /rest/api/3/dashboard/{id}` (only when a sharing list is omitted)<br>`PUT /rest/api/3/dashboard/{id}` |
| `jira.copy_dashboard` | `POST /rest/api/3/dashboard/{id}/copy` |
| `jira.delete_dashboard` | `DELETE /rest/api/3/dashboard/{id}` |
| `jira.list_available_gadgets` | `GET /rest/api/3/dashboard/gadgets` |
| `jira.list_dashboard_gadgets` | `GET /rest/api/3/dashboard/{dashboardId}/gadget` |
| `jira.add_dashboard_gadget` | `POST /rest/api/3/dashboard/{dashboardId}/gadget` |
| `jira.update_dashboard_gadget` | `PUT /rest/api/3/dashboard/{dashboardId}/gadget/{gadgetId}` |
| `jira.remove_dashboard_gadget` | `DELETE /rest/api/3/dashboard/{dashboardId}/gadget/{gadgetId}` |
| `jira.list_dashboard_item_property_keys` | `GET /rest/api/3/dashboard/{dashboardId}/items/{itemId}/properties` |
| `jira.get_dashboard_item_property` | `GET /rest/api/3/dashboard/{dashboardId}/items/{itemId}/properties/{propertyKey}` |
| `jira.set_dashboard_item_property` | `PUT /rest/api/3/dashboard/{dashboardId}/items/{itemId}/properties/{propertyKey}` |
| `jira.delete_dashboard_item_property` | `DELETE /rest/api/3/dashboard/{dashboardId}/items/{itemId}/properties/{propertyKey}` |
| `jira.list_boards` | `GET /rest/agile/1.0/board` |
| `jira.get_board` | `GET /rest/agile/1.0/board/{boardId}` |
| `jira.create_board` | `POST /rest/agile/1.0/board` |
| `jira.delete_board` | `DELETE /rest/agile/1.0/board/{boardId}` |
| `jira.get_board_by_filter` | `GET /rest/agile/1.0/board/filter/{filterId}` |
| `jira.get_board_configuration` | `GET /rest/agile/1.0/board/{boardId}/configuration` |
| `jira.list_board_issues` | `GET /rest/software/1.0/board/{boardId}/issue` |
| `jira.list_backlog_issues` | `GET /rest/software/1.0/board/{boardId}/backlog` |
| `jira.count_board_issues` | `GET /rest/software/1.0/board/{boardId}/issue/approximate-count`<br>`GET /rest/software/1.0/board/{boardId}/backlog/approximate-count` |
| `jira.move_issues_to_board` | `POST /rest/agile/1.0/board/{boardId}/issue` |
| `jira.move_issues_to_backlog` | `POST /rest/agile/1.0/backlog/issue`<br>`POST /rest/agile/1.0/backlog/{boardId}/issue` |
| `jira.list_board_epics` | `GET /rest/agile/1.0/board/{boardId}/epic` |
| `jira.list_board_issues_without_epic` | `GET /rest/software/1.0/board/{boardId}/epic/none/issue` |
| `jira.list_board_epic_issues` | `GET /rest/software/1.0/board/{boardId}/epic/{epicId}/issue` |
| `jira.list_board_sprints` | `GET /rest/agile/1.0/board/{boardId}/sprint` |
| `jira.list_board_sprint_issues` | `GET /rest/software/1.0/board/{boardId}/sprint/{sprintId}/issue` |
| `jira.list_board_versions` | `GET /rest/agile/1.0/board/{boardId}/version` |
| `jira.list_board_projects` | `GET /rest/agile/1.0/board/{boardId}/project` |
| `jira.list_board_features` | `GET /rest/agile/1.0/board/{boardId}/features` |
| `jira.toggle_board_feature` | `PUT /rest/agile/1.0/board/{boardId}/features` |
| `jira.list_board_quick_filters` | `GET /rest/agile/1.0/board/{boardId}/quickfilter` |
| `jira.get_board_quick_filter` | `GET /rest/agile/1.0/board/{boardId}/quickfilter/{quickFilterId}` |
| `jira.list_board_reports` | `GET /rest/agile/1.0/board/{boardId}/reports` |
| `jira.list_board_property_keys` | `GET /rest/agile/1.0/board/{boardId}/properties` |
| `jira.get_board_property` | `GET /rest/agile/1.0/board/{boardId}/properties/{propertyKey}` |
| `jira.set_board_property` | `PUT /rest/agile/1.0/board/{boardId}/properties/{propertyKey}` |
| `jira.delete_board_property` | `DELETE /rest/agile/1.0/board/{boardId}/properties/{propertyKey}` |
| `jira.get_sprint` | `GET /rest/agile/1.0/sprint/{sprintId}` |
| `jira.create_sprint` | `POST /rest/agile/1.0/sprint` |
| `jira.update_sprint` | `POST /rest/agile/1.0/sprint/{sprintId}` |
| `jira.delete_sprint` | `DELETE /rest/agile/1.0/sprint/{sprintId}` |
| `jira.list_sprint_issues` | `GET /rest/software/1.0/sprint/{sprintId}/issue` |
| `jira.move_issues_to_sprint` | `POST /rest/agile/1.0/sprint/{sprintId}/issue` |
| `jira.swap_sprint` | `POST /rest/agile/1.0/sprint/{sprintId}/swap` |
| `jira.list_sprint_property_keys` | `GET /rest/agile/1.0/sprint/{sprintId}/properties` |
| `jira.get_sprint_property` | `GET /rest/agile/1.0/sprint/{sprintId}/properties/{propertyKey}` |
| `jira.set_sprint_property` | `PUT /rest/agile/1.0/sprint/{sprintId}/properties/{propertyKey}` |
| `jira.delete_sprint_property` | `DELETE /rest/agile/1.0/sprint/{sprintId}/properties/{propertyKey}` |
| `jira.get_epic` | `GET /rest/agile/1.0/epic/{epicIdOrKey}` |
| `jira.update_epic` | `POST /rest/agile/1.0/epic/{epicIdOrKey}` |
| `jira.list_epic_issues` | `GET /rest/software/1.0/epic/{epicIdOrKey}/issue` |
| `jira.list_issues_without_epic` | `GET /rest/software/1.0/epic/none/issue` |
| `jira.move_issues_to_epic` | `POST /rest/agile/1.0/epic/{epicIdOrKey}/issue` |
| `jira.remove_issues_from_epic` | `POST /rest/agile/1.0/epic/none/issue` |
| `jira.rank_epic` | `PUT /rest/agile/1.0/epic/{epicIdOrKey}/rank` |
| `jira.rank_issues` | `PUT /rest/agile/1.0/issue/rank` |
| `jira.get_agile_issue` | `GET /rest/agile/1.0/issue/{issueIdOrKey}` |
| `jira.get_issue_estimation` | `GET /rest/agile/1.0/issue/{issueIdOrKey}/estimation` |
| `jira.set_issue_estimation` | `PUT /rest/agile/1.0/issue/{issueIdOrKey}/estimation` |
| `jira.create_custom_field` | `POST /rest/api/3/field` |
| `jira.update_custom_field` | `PUT /rest/api/3/field/{fieldId}` |
| `jira.delete_custom_field` | `DELETE /rest/api/3/field/{id}` |
| `jira.trash_custom_field` | `POST /rest/api/3/field/{id}/trash` |
| `jira.restore_custom_field` | `POST /rest/api/3/field/{id}/restore` |
| `jira.list_field_project_associations` | `GET /rest/api/3/field/{fieldId}/association/project` |
| `jira.list_project_fields` | `GET /rest/api/3/projects/fields` |
| `jira.create_field_associations` | `PUT /rest/api/3/field/association` |
| `jira.remove_field_associations` | `DELETE /rest/api/3/field/association` |
| `jira.list_custom_field_contexts` | `GET /rest/api/3/field/{fieldId}/context` |
| `jira.create_custom_field_context` | `POST /rest/api/3/field/{fieldId}/context` |
| `jira.update_custom_field_context` | `PUT /rest/api/3/field/{fieldId}/context/{contextId}` |
| `jira.delete_custom_field_context` | `DELETE /rest/api/3/field/{fieldId}/context/{contextId}` |
| `jira.list_custom_field_context_defaults` | `GET /rest/api/3/field/{fieldId}/context/defaultValues` |
| `jira.set_custom_field_context_defaults` | `PUT /rest/api/3/field/{fieldId}/context/defaultValues` |
| `jira.list_custom_field_context_issue_types` | `GET /rest/api/3/field/{fieldId}/context/issuetypemapping` |
| `jira.list_custom_field_context_projects` | `GET /rest/api/3/field/{fieldId}/context/projectmapping` |
| `jira.find_custom_field_contexts_for_projects` | `POST /rest/api/3/field/{fieldId}/context/mapping` |
| `jira.add_custom_field_context_issue_types` | `PUT /rest/api/3/field/{fieldId}/context/{contextId}/issuetype` |
| `jira.remove_custom_field_context_issue_types` | `POST /rest/api/3/field/{fieldId}/context/{contextId}/issuetype/remove` |
| `jira.assign_custom_field_context_projects` | `PUT /rest/api/3/field/{fieldId}/context/{contextId}/project` |
| `jira.remove_custom_field_context_projects` | `POST /rest/api/3/field/{fieldId}/context/{contextId}/project/remove` |
| `jira.get_custom_field_option` | `GET /rest/api/3/customFieldOption/{id}` |
| `jira.list_custom_field_options` | `GET /rest/api/3/field/{fieldId}/context/{contextId}/option` |
| `jira.create_custom_field_options` | `POST /rest/api/3/field/{fieldId}/context/{contextId}/option` |
| `jira.update_custom_field_options` | `PUT /rest/api/3/field/{fieldId}/context/{contextId}/option` |
| `jira.reorder_custom_field_options` | `PUT /rest/api/3/field/{fieldId}/context/{contextId}/option/move` |
| `jira.delete_custom_field_option` | `DELETE /rest/api/3/field/{fieldId}/context/{contextId}/option/{optionId}` |
| `jira.replace_custom_field_option` | `DELETE /rest/api/3/field/{fieldId}/context/{contextId}/option/{optionId}/issue` |
| `jira.list_field_schemes` | `GET /rest/api/3/config/fieldschemes` |
| `jira.create_field_scheme` | `POST /rest/api/3/config/fieldschemes` |
| `jira.get_field_scheme` | `GET /rest/api/3/config/fieldschemes/{id}` |
| `jira.update_field_scheme` | `PUT /rest/api/3/config/fieldschemes/{id}` |
| `jira.delete_field_scheme` | `DELETE /rest/api/3/config/fieldschemes/{id}` |
| `jira.clone_field_scheme` | `POST /rest/api/3/config/fieldschemes/{id}/clone` |
| `jira.list_field_scheme_fields` | `GET /rest/api/3/config/fieldschemes/{id}/fields` |
| `jira.get_field_scheme_field_parameters` | `GET /rest/api/3/config/fieldschemes/{id}/fields/{fieldId}/parameters` |
| `jira.list_field_scheme_projects` | `GET /rest/api/3/config/fieldschemes/{id}/projects` |
| `jira.list_projects_with_field_schemes` | `GET /rest/api/3/config/fieldschemes/projects` |
| `jira.update_field_scheme_fields` | `PUT /rest/api/3/config/fieldschemes/fields` |
| `jira.remove_field_scheme_fields` | `DELETE /rest/api/3/config/fieldschemes/fields` |
| `jira.update_field_scheme_field_parameters` | `PUT /rest/api/3/config/fieldschemes/fields/parameters` |
| `jira.remove_field_scheme_field_parameters` | `DELETE /rest/api/3/config/fieldschemes/fields/parameters` |
| `jira.assign_field_scheme_projects` | `PUT /rest/api/3/config/fieldschemes/projects` |
| `jira.get_issue_navigator_default_columns` | `GET /rest/api/3/settings/columns` |
| `jira.set_issue_navigator_default_columns` | `PUT /rest/api/3/settings/columns` |
| `jira.list_screens` | `GET /rest/api/3/screens` |
| `jira.create_screen` | `POST /rest/api/3/screens` |
| `jira.update_screen` | `PUT /rest/api/3/screens/{screenId}` |
| `jira.delete_screen` | `DELETE /rest/api/3/screens/{screenId}` |
| `jira.list_screens_for_field` | `GET /rest/api/3/field/{fieldId}/screens` |
| `jira.add_field_to_default_screen` | `POST /rest/api/3/screens/addToDefault/{fieldId}` |
| `jira.list_screen_available_fields` | `GET /rest/api/3/screens/{screenId}/availableFields` |
| `jira.list_screen_tabs` | `GET /rest/api/3/screens/{screenId}/tabs` |
| `jira.bulk_list_screen_tabs` | `GET /rest/api/3/screens/tabs` |
| `jira.create_screen_tab` | `POST /rest/api/3/screens/{screenId}/tabs` |
| `jira.rename_screen_tab` | `PUT /rest/api/3/screens/{screenId}/tabs/{tabId}` |
| `jira.delete_screen_tab` | `DELETE /rest/api/3/screens/{screenId}/tabs/{tabId}` |
| `jira.move_screen_tab` | `POST /rest/api/3/screens/{screenId}/tabs/{tabId}/move/{pos}` |
| `jira.list_screen_tab_fields` | `GET /rest/api/3/screens/{screenId}/tabs/{tabId}/fields` |
| `jira.add_screen_tab_field` | `POST /rest/api/3/screens/{screenId}/tabs/{tabId}/fields` |
| `jira.remove_screen_tab_field` | `DELETE /rest/api/3/screens/{screenId}/tabs/{tabId}/fields/{id}` |
| `jira.move_screen_tab_field` | `POST /rest/api/3/screens/{screenId}/tabs/{tabId}/fields/{id}/move` |
| `jira.list_screen_schemes` | `GET /rest/api/3/screenscheme` |
| `jira.create_screen_scheme` | `POST /rest/api/3/screenscheme` |
| `jira.update_screen_scheme` | `PUT /rest/api/3/screenscheme/{screenSchemeId}` |
| `jira.delete_screen_scheme` | `DELETE /rest/api/3/screenscheme/{screenSchemeId}` |
| `jira.list_permission_schemes` | `GET /rest/api/3/permissionscheme` |
| `jira.get_permission_scheme` | `GET /rest/api/3/permissionscheme/{schemeId}` |
| `jira.create_permission_scheme` | `POST /rest/api/3/permissionscheme` |
| `jira.update_permission_scheme` | `PUT /rest/api/3/permissionscheme/{schemeId}` |
| `jira.delete_permission_scheme` | `DELETE /rest/api/3/permissionscheme/{schemeId}` |
| `jira.list_permission_scheme_grants` | `GET /rest/api/3/permissionscheme/{schemeId}/permission` |
| `jira.get_permission_scheme_grant` | `GET /rest/api/3/permissionscheme/{schemeId}/permission/{permissionId}` |
| `jira.create_permission_scheme_grant` | `POST /rest/api/3/permissionscheme/{schemeId}/permission` |
| `jira.delete_permission_scheme_grant` | `DELETE /rest/api/3/permissionscheme/{schemeId}/permission/{permissionId}` |
| `jira.get_project_permission_scheme` | `GET /rest/api/3/project/{projectKeyOrId}/permissionscheme` |
| `jira.assign_project_permission_scheme` | `PUT /rest/api/3/project/{projectKeyOrId}/permissionscheme` |
| `jira.get_project_issue_security_scheme` | `GET /rest/api/3/project/{projectKeyOrId}/issuesecuritylevelscheme` |
| `jira.list_project_security_levels` | `GET /rest/api/3/project/{projectKeyOrId}/securitylevel` |
| `jira.list_notification_schemes` | `GET /rest/api/3/notificationscheme` |
| `jira.get_notification_scheme` | `GET /rest/api/3/notificationscheme/{id}` |
| `jira.create_notification_scheme` | `POST /rest/api/3/notificationscheme` |
| `jira.update_notification_scheme` | `PUT /rest/api/3/notificationscheme/{id}` |
| `jira.add_notification_scheme_notifications` | `PUT /rest/api/3/notificationscheme/{id}/notification` |
| `jira.delete_notification_scheme` | `DELETE /rest/api/3/notificationscheme/{notificationSchemeId}` |
| `jira.remove_notification_scheme_notification` | `DELETE /rest/api/3/notificationscheme/{notificationSchemeId}/notification/{notificationId}` |
| `jira.list_notification_scheme_projects` | `GET /rest/api/3/notificationscheme/project` |
| `jira.list_issue_security_schemes` | `GET /rest/api/3/issuesecurityschemes` |
| `jira.search_issue_security_schemes` | `GET /rest/api/3/issuesecurityschemes/search` |
| `jira.get_issue_security_scheme` | `GET /rest/api/3/issuesecurityschemes/{id}` |
| `jira.create_issue_security_scheme` | `POST /rest/api/3/issuesecurityschemes` |
| `jira.update_issue_security_scheme` | `PUT /rest/api/3/issuesecurityschemes/{id}` |
| `jira.delete_issue_security_scheme` | `DELETE /rest/api/3/issuesecurityschemes/{schemeId}` |
| `jira.list_issue_security_levels` | `GET /rest/api/3/issuesecurityschemes/level` |
| `jira.get_issue_security_level` | `GET /rest/api/3/securitylevel/{id}` |
| `jira.add_issue_security_levels` | `PUT /rest/api/3/issuesecurityschemes/{schemeId}/level` |
| `jira.update_issue_security_level` | `PUT /rest/api/3/issuesecurityschemes/{schemeId}/level/{levelId}` |
| `jira.remove_issue_security_level` | `DELETE /rest/api/3/issuesecurityschemes/{schemeId}/level/{levelId}` |
| `jira.set_default_issue_security_levels` | `PUT /rest/api/3/issuesecurityschemes/level/default` |
| `jira.list_issue_security_level_members` | `GET /rest/api/3/issuesecurityschemes/level/member` |
| `jira.list_issue_security_scheme_members` | `GET /rest/api/3/issuesecurityschemes/{issueSecuritySchemeId}/members` |
| `jira.add_issue_security_level_members` | `PUT /rest/api/3/issuesecurityschemes/{schemeId}/level/{levelId}/member` |
| `jira.remove_issue_security_level_member` | `DELETE /rest/api/3/issuesecurityschemes/{schemeId}/level/{levelId}/member/{memberId}` |
| `jira.list_issue_security_scheme_projects` | `GET /rest/api/3/issuesecurityschemes/project` |
| `jira.assign_issue_security_scheme_to_project` | `PUT /rest/api/3/issuesecurityschemes/project` |
| `jira.list_priority_schemes` | `GET /rest/api/3/priorityscheme` |
| `jira.create_priority_scheme` | `POST /rest/api/3/priorityscheme` |
| `jira.update_priority_scheme` | `PUT /rest/api/3/priorityscheme/{schemeId}` |
| `jira.delete_priority_scheme` | `DELETE /rest/api/3/priorityscheme/{schemeId}` |
| `jira.list_priority_scheme_priorities` | `GET /rest/api/3/priorityscheme/{schemeId}/priorities` |
| `jira.list_priority_scheme_projects` | `GET /rest/api/3/priorityscheme/{schemeId}/projects` |
| `jira.list_available_priorities_for_scheme` | `GET /rest/api/3/priorityscheme/priorities/available` |
| `jira.suggest_priority_scheme_mappings` | `POST /rest/api/3/priorityscheme/mappings` |
| `jira.list_issue_type_schemes` | `GET /rest/api/3/issuetypescheme` |
| `jira.create_issue_type_scheme` | `POST /rest/api/3/issuetypescheme` |
| `jira.list_issue_type_scheme_items` | `GET /rest/api/3/issuetypescheme/mapping` |
| `jira.list_issue_type_schemes_for_projects` | `GET /rest/api/3/issuetypescheme/project` |
| `jira.assign_issue_type_scheme_to_project` | `PUT /rest/api/3/issuetypescheme/project` |
| `jira.update_issue_type_scheme` | `PUT /rest/api/3/issuetypescheme/{issueTypeSchemeId}` |
| `jira.delete_issue_type_scheme` | `DELETE /rest/api/3/issuetypescheme/{issueTypeSchemeId}` |
| `jira.add_issue_types_to_issue_type_scheme` | `PUT /rest/api/3/issuetypescheme/{issueTypeSchemeId}/issuetype` |
| `jira.reorder_issue_type_scheme_issue_types` | `PUT /rest/api/3/issuetypescheme/{issueTypeSchemeId}/issuetype/move` |
| `jira.remove_issue_type_from_issue_type_scheme` | `DELETE /rest/api/3/issuetypescheme/{issueTypeSchemeId}/issuetype/{issueTypeId}` |
| `jira.list_issue_type_screen_schemes` | `GET /rest/api/3/issuetypescreenscheme` |
| `jira.create_issue_type_screen_scheme` | `POST /rest/api/3/issuetypescreenscheme` |
| `jira.list_issue_type_screen_scheme_items` | `GET /rest/api/3/issuetypescreenscheme/mapping` |
| `jira.list_issue_type_screen_schemes_for_projects` | `GET /rest/api/3/issuetypescreenscheme/project` |
| `jira.assign_issue_type_screen_scheme_to_project` | `PUT /rest/api/3/issuetypescreenscheme/project` |
| `jira.update_issue_type_screen_scheme` | `PUT /rest/api/3/issuetypescreenscheme/{issueTypeScreenSchemeId}` |
| `jira.delete_issue_type_screen_scheme` | `DELETE /rest/api/3/issuetypescreenscheme/{issueTypeScreenSchemeId}` |
| `jira.append_issue_type_screen_scheme_mappings` | `PUT /rest/api/3/issuetypescreenscheme/{issueTypeScreenSchemeId}/mapping` |
| `jira.set_issue_type_screen_scheme_default` | `PUT /rest/api/3/issuetypescreenscheme/{issueTypeScreenSchemeId}/mapping/default` |
| `jira.remove_issue_type_screen_scheme_mappings` | `POST /rest/api/3/issuetypescreenscheme/{issueTypeScreenSchemeId}/mapping/remove` |
| `jira.list_issue_type_screen_scheme_projects` | `GET /rest/api/3/issuetypescreenscheme/{issueTypeScreenSchemeId}/project` |
| `jira.search_workflows` | `GET /rest/api/3/workflows/search` |
| `jira.bulk_get_workflows` | `POST /rest/api/3/workflows` |
| `jira.preview_workflows` | `POST /rest/api/3/workflows/preview` |
| `jira.get_workflow_capabilities` | `GET /rest/api/3/workflows/capabilities` |
| `jira.create_workflows` | `POST /rest/api/3/workflows/create` |
| `jira.validate_create_workflows` | `POST /rest/api/3/workflows/create/validation` |
| `jira.update_workflows` | `POST /rest/api/3/workflows/update` |
| `jira.validate_update_workflows` | `POST /rest/api/3/workflows/update/validation` |
| `jira.copy_workflow` | `POST /rest/api/3/workflows/copy` |
| `jira.delete_inactive_workflow` | `DELETE /rest/api/3/workflow/{entityId}` |
| `jira.get_default_workflow_editor` | `GET /rest/api/3/workflows/defaultEditor` |
| `jira.list_workflow_history` | `POST /rest/api/3/workflow/history/list` |
| `jira.get_workflow_history_version` | `POST /rest/api/3/workflow/history` |
| `jira.list_workflow_project_usages` | `GET /rest/api/3/workflow/{workflowId}/projectUsages` |
| `jira.list_workflow_scheme_usages` | `GET /rest/api/3/workflow/{workflowId}/workflowSchemes` |
| `jira.list_workflow_issue_type_usages` | `GET /rest/api/3/workflow/{workflowId}/project/{projectId}/issueTypeUsages` |
| `jira.list_workflow_transition_rules` | `GET /rest/api/3/workflow/rule/config` |
| `jira.update_workflow_transition_rules` | `PUT /rest/api/3/workflow/rule/config` |
| `jira.list_workflow_schemes` | `GET /rest/api/3/workflowscheme` |
| `jira.get_workflow_scheme` | `GET /rest/api/3/workflowscheme/{id}` |
| `jira.create_workflow_scheme` | `POST /rest/api/3/workflowscheme` |
| `jira.update_workflow_scheme` | `PUT /rest/api/3/workflowscheme/{id}` |
| `jira.delete_workflow_scheme` | `DELETE /rest/api/3/workflowscheme/{id}` |
| `jira.bulk_get_workflow_schemes` | `POST /rest/api/3/workflowscheme/read` |
| `jira.update_workflow_scheme_mappings` | `POST /rest/api/3/workflowscheme/update` |
| `jira.get_required_workflow_scheme_mappings` | `POST /rest/api/3/workflowscheme/update/mappings` |
| `jira.switch_project_workflow_scheme` | `POST /rest/api/3/workflowscheme/project/switch` |
| `jira.list_workflow_scheme_project_usages` | `GET /rest/api/3/workflowscheme/{workflowSchemeId}/projectUsages` |
| `jira.get_workflow_scheme_default_workflow` | `GET /rest/api/3/workflowscheme/{id}/default` |
| `jira.set_workflow_scheme_default_workflow` | `PUT /rest/api/3/workflowscheme/{id}/default` |
| `jira.reset_workflow_scheme_default_workflow` | `DELETE /rest/api/3/workflowscheme/{id}/default` |
| `jira.get_workflow_scheme_issue_type` | `GET /rest/api/3/workflowscheme/{id}/issuetype/{issueType}` |
| `jira.set_workflow_scheme_issue_type` | `PUT /rest/api/3/workflowscheme/{id}/issuetype/{issueType}` |
| `jira.delete_workflow_scheme_issue_type` | `DELETE /rest/api/3/workflowscheme/{id}/issuetype/{issueType}` |
| `jira.get_workflow_scheme_workflow` | `GET /rest/api/3/workflowscheme/{id}/workflow` |
| `jira.set_workflow_scheme_workflow` | `PUT /rest/api/3/workflowscheme/{id}/workflow` |
| `jira.delete_workflow_scheme_workflow` | `DELETE /rest/api/3/workflowscheme/{id}/workflow` |
| `jira.list_workflow_scheme_project_associations` | `GET /rest/api/3/workflowscheme/project` |
| `jira.assign_workflow_scheme_to_project` | `PUT /rest/api/3/workflowscheme/project` |
| `jira.create_workflow_scheme_draft` | `POST /rest/api/3/workflowscheme/{id}/createdraft` |
| `jira.get_workflow_scheme_draft` | `GET /rest/api/3/workflowscheme/{id}/draft` |
| `jira.update_workflow_scheme_draft` | `PUT /rest/api/3/workflowscheme/{id}/draft` |
| `jira.delete_workflow_scheme_draft` | `DELETE /rest/api/3/workflowscheme/{id}/draft` |
| `jira.publish_workflow_scheme_draft` | `POST /rest/api/3/workflowscheme/{id}/draft/publish` |
| `jira.get_workflow_scheme_draft_default_workflow` | `GET /rest/api/3/workflowscheme/{id}/draft/default` |
| `jira.set_workflow_scheme_draft_default_workflow` | `PUT /rest/api/3/workflowscheme/{id}/draft/default` |
| `jira.reset_workflow_scheme_draft_default_workflow` | `DELETE /rest/api/3/workflowscheme/{id}/draft/default` |
| `jira.get_workflow_scheme_draft_issue_type` | `GET /rest/api/3/workflowscheme/{id}/draft/issuetype/{issueType}` |
| `jira.set_workflow_scheme_draft_issue_type` | `PUT /rest/api/3/workflowscheme/{id}/draft/issuetype/{issueType}` |
| `jira.delete_workflow_scheme_draft_issue_type` | `DELETE /rest/api/3/workflowscheme/{id}/draft/issuetype/{issueType}` |
| `jira.get_workflow_scheme_draft_workflow` | `GET /rest/api/3/workflowscheme/{id}/draft/workflow` |
| `jira.set_workflow_scheme_draft_workflow` | `PUT /rest/api/3/workflowscheme/{id}/draft/workflow` |
| `jira.delete_workflow_scheme_draft_workflow` | `DELETE /rest/api/3/workflowscheme/{id}/draft/workflow` |
| `jira.get_statuses_by_ids` | `GET /rest/api/3/statuses` |
| `jira.get_statuses_by_names` | `GET /rest/api/3/statuses/byNames` |
| `jira.create_statuses` | `POST /rest/api/3/statuses` |
| `jira.update_statuses` | `PUT /rest/api/3/statuses` |
| `jira.delete_statuses` | `DELETE /rest/api/3/statuses` |
| `jira.list_status_project_usages` | `GET /rest/api/3/statuses/{statusId}/projectUsages` |
| `jira.list_status_issue_type_usages` | `GET /rest/api/3/statuses/{statusId}/project/{projectId}/issueTypeUsages` |
| `jira.list_status_workflow_usages` | `GET /rest/api/3/statuses/{statusId}/workflowUsages` |
| `jira.create_priority` | `POST /rest/api/3/priority` |
| `jira.update_priority` | `PUT /rest/api/3/priority/{id}` |
| `jira.delete_priority` | `DELETE /rest/api/3/priority/{id}` |
| `jira.set_default_priority` | `PUT /rest/api/3/priority/default` |
| `jira.move_priorities` | `PUT /rest/api/3/priority/move` |
| `jira.create_resolution` | `POST /rest/api/3/resolution` |
| `jira.update_resolution` | `PUT /rest/api/3/resolution/{id}` |
| `jira.delete_resolution` | `DELETE /rest/api/3/resolution/{id}` |
| `jira.set_default_resolution` | `PUT /rest/api/3/resolution/default` |
| `jira.move_resolutions` | `PUT /rest/api/3/resolution/move` |
| `jira.create_issue_type` | `POST /rest/api/3/issuetype` |
| `jira.update_issue_type` | `PUT /rest/api/3/issuetype/{id}` |
| `jira.delete_issue_type` | `DELETE /rest/api/3/issuetype/{id}` |
| `jira.list_issue_types_for_project` | `GET /rest/api/3/issuetype/project` |
| `jira.list_issue_type_property_keys` | `GET /rest/api/3/issuetype/{issueTypeId}/properties` |
| `jira.get_issue_type_property` | `GET /rest/api/3/issuetype/{issueTypeId}/properties/{propertyKey}` |
| `jira.set_issue_type_property` | `PUT /rest/api/3/issuetype/{issueTypeId}/properties/{propertyKey}` |
| `jira.delete_issue_type_property` | `DELETE /rest/api/3/issuetype/{issueTypeId}/properties/{propertyKey}` |
| `jira.list_application_properties` | `GET /rest/api/3/application-properties` |
| `jira.list_advanced_settings` | `GET /rest/api/3/application-properties/advanced-settings` |
| `jira.set_application_property` | `PUT /rest/api/3/application-properties/{id}` |
| `jira.get_announcement_banner` | `GET /rest/api/3/announcementBanner` |
| `jira.set_announcement_banner` | `PUT /rest/api/3/announcementBanner` |
| `jira.list_time_tracking_providers` | `GET /rest/api/3/configuration/timetracking/list` |
| `jira.select_time_tracking_provider` | `PUT /rest/api/3/configuration/timetracking` |
| `jira.set_time_tracking_settings` | `PUT /rest/api/3/configuration/timetracking/options` |
| `jira.get_license` | `GET /rest/api/3/instance/license` |
| `jira.get_approximate_license_count` | `GET /rest/api/3/license/approximateLicenseCount` |
| `jira.get_approximate_application_license_count` | `GET /rest/api/3/license/approximateLicenseCount/product/{applicationKey}` |
| `jira.list_all_permissions` | `GET /rest/api/3/permissions` |
| `jira.list_events` | `GET /rest/api/3/events` |
| `jira.list_classification_levels` | `GET /rest/api/3/classification-levels` |
| `jira.list_system_avatars` | `GET /rest/api/3/avatar/{type}/system` |
| `jira.list_avatars` | `GET /rest/api/3/universal_avatar/type/{type}/owner/{entityId}` |
| `jira.delete_avatar` | `DELETE /rest/api/3/universal_avatar/type/{type}/owner/{owningObjectId}/avatar/{id}` |
| `jira.list_all_project_roles` | `GET /rest/api/3/role` |
| `jira.get_role` | `GET /rest/api/3/role/{id}` |
| `jira.create_project_role` | `POST /rest/api/3/role` |
| `jira.update_project_role` | `POST /rest/api/3/role/{id}` |
| `jira.replace_project_role` | `PUT /rest/api/3/role/{id}` |
| `jira.delete_project_role` | `DELETE /rest/api/3/role/{id}` |
| `jira.list_role_default_actors` | `GET /rest/api/3/role/{id}/actors` |
| `jira.add_role_default_actors` | `POST /rest/api/3/role/{id}/actors` |
| `jira.remove_role_default_actor` | `DELETE /rest/api/3/role/{id}/actors` |
| `jira.set_project_role_actors` | `PUT /rest/api/3/project/{projectIdOrKey}/role/{id}` |
| `jira.list_all_users_default` | `GET /rest/api/3/users` |
| `jira.find_user_keys_by_query` | `GET /rest/api/3/user/search/query/key` |
| `jira.get_account_ids_for_users` | `GET /rest/api/3/user/bulk/migration` |
| `jira.create_user` | `POST /rest/api/3/user` |
| `jira.delete_user` | `DELETE /rest/api/3/user` |
| `jira.set_user_default_columns` | `PUT /rest/api/3/user/columns` |
| `jira.reset_user_default_columns` | `DELETE /rest/api/3/user/columns` |
| `jira.set_project_avatar` | `PUT /rest/api/3/project/{projectIdOrKey}/avatar` |
| `jira.delete_project_avatar` | `DELETE /rest/api/3/project/{projectIdOrKey}/avatar/{id}` |
| `jira.get_project_classification_config` | `GET /rest/api/3/project/{projectIdOrKey}/classification-config` |
| `jira.get_project_default_classification` | `GET /rest/api/3/project/{projectIdOrKey}/classification-level/default` |
| `jira.set_project_default_classification` | `PUT /rest/api/3/project/{projectIdOrKey}/classification-level/default` |
| `jira.remove_project_default_classification` | `DELETE /rest/api/3/project/{projectIdOrKey}/classification-level/default` |
| `jira.get_project_email` | `GET /rest/api/3/project/{projectId}/email` |
| `jira.set_project_email` | `PUT /rest/api/3/project/{projectId}/email` |
| `jira.get_accessible_project_type` | `GET /rest/api/3/project/type/{projectTypeKey}/accessible` |
| `jira.delete_project_async` | `POST /rest/api/3/project/{projectIdOrKey}/delete` |
| `jira.find_components_for_projects` | `GET /rest/api/3/component` |
| `jira.create_project_from_template` | `POST /rest/api/3/project-template` |
| `jira.get_live_project_template` | `GET /rest/api/3/project-template/live-template` |
| `jira.save_project_template` | `POST /rest/api/3/project-template/save-template` |
| `jira.edit_project_template` | `PUT /rest/api/3/project-template/edit-template` |
| `jira.delete_project_template` | `DELETE /rest/api/3/project-template/remove-template` |
| `jira.list_policies` | `GET /rest/api/3/policies` |
| `jira.get_project_policy_state` | `GET /rest/api/3/policies/project/{projectIdOrKey}` |
| `jira.list_project_policy_rules` | `GET /rest/api/3/policies/project/{projectIdOrKey}/rules` |
| `jira.set_project_policies` | `PUT /rest/api/3/policies/project/{projectIdOrKey}/policies` |
| `jira.validate_project_policies` | `POST /rest/api/3/policies/project/{projectIdOrKey}/validate` |
| `jira.apply_policy_to_projects` | `POST /rest/api/3/policies/{policyId}/apply` |
| `jira.remove_policy_from_projects` | `POST /rest/api/3/policies/{policyId}/remove` |
| `jira.list_plans` | `GET /rest/api/3/plans/plan` |
| `jira.get_plan` | `GET /rest/api/3/plans/plan/{planId}` |
| `jira.create_plan` | `POST /rest/api/3/plans/plan` |
| `jira.update_plan` | `PUT /rest/api/3/plans/plan/{planId}` |
| `jira.archive_plan` | `PUT /rest/api/3/plans/plan/{planId}/archive` |
| `jira.trash_plan` | `PUT /rest/api/3/plans/plan/{planId}/trash` |
| `jira.duplicate_plan` | `POST /rest/api/3/plans/plan/{planId}/duplicate` |
| `jira.list_plan_teams` | `GET /rest/api/3/plans/plan/{planId}/team` |
| `jira.add_atlassian_team_to_plan` | `POST /rest/api/3/plans/plan/{planId}/team/atlassian` |
| `jira.get_plan_atlassian_team` | `GET /rest/api/3/plans/plan/{planId}/team/atlassian/{atlassianTeamId}` |
| `jira.update_plan_atlassian_team` | `PUT /rest/api/3/plans/plan/{planId}/team/atlassian/{atlassianTeamId}` |
| `jira.remove_atlassian_team_from_plan` | `DELETE /rest/api/3/plans/plan/{planId}/team/atlassian/{atlassianTeamId}` |
| `jira.create_plan_only_team` | `POST /rest/api/3/plans/plan/{planId}/team/planonly` |
| `jira.get_plan_only_team` | `GET /rest/api/3/plans/plan/{planId}/team/planonly/{planOnlyTeamId}` |
| `jira.update_plan_only_team` | `PUT /rest/api/3/plans/plan/{planId}/team/planonly/{planOnlyTeamId}` |
| `jira.delete_plan_only_team` | `DELETE /rest/api/3/plans/plan/{planId}/team/planonly/{planOnlyTeamId}` |
| `jira.archive_issues_by_jql` | `POST /rest/api/3/issue/archive` |
| `jira.export_archived_issues` | `PUT /rest/api/3/issues/archive/export` |
| `jira.get_issue_limit_report` | `GET /rest/api/3/issue/limit/report` |
| `jira.get_issue_adf_limit_report` | `GET /rest/api/3/issue/limit/adf/report` |
| `jira.bulk_delete_worklogs` | `DELETE /rest/api/3/issue/{issueIdOrKey}/worklog` |
| `jira.bulk_move_worklogs` | `POST /rest/api/3/issue/{issueIdOrKey}/worklog/move` |
| `jira.bulk_set_issues_properties` | `POST /rest/api/3/issue/properties` |
| `jira.bulk_set_issue_properties_by_issue` | `POST /rest/api/3/issue/properties/multi` |
| `jira.bulk_set_issue_property` | `PUT /rest/api/3/issue/properties/{propertyKey}` |
| `jira.bulk_delete_issue_property` | `DELETE /rest/api/3/issue/properties/{propertyKey}` |
| `jira.bulk_move_issues` | `POST /rest/api/3/bulk/issues/move` |
| `jira.bulk_edit_dashboards` | `PUT /rest/api/3/dashboard/bulk/edit` |
| `jira.start_agent_sessions_batch` | `POST /rest/api/3/agents/bulk/invoke/batch` |
| `jira.start_agent_sessions_uniform` | `POST /rest/api/3/agents/bulk/invoke/uniform` |
| `jira.list_invalid_jql_searches` | `GET /rest/api/3/invalid-jqls-access-log` |
| `jira.convert_jql_user_identifiers` | `POST /rest/api/3/jql/pdcleaner` |
| `jira.sanitize_jql` | `POST /rest/api/3/jql/sanitize` |
| `jira.list_board_projects_full` | `GET /rest/agile/1.0/board/{boardId}/project/full` |
