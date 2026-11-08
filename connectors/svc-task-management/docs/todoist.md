# Todoist Connector Spec

**Provider ID:** `todoist`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Todoist projects, tasks, and labels. List/get projects; list/get tasks with filters (project, section, label, Todoist filter query); create/update/complete tasks with rich due-date inputs (natural-language `due_string`, `due_date`, `due_datetime`); list labels.

## Provider config

```go
"todoist": {
    ID:              "todoist",
    DisplayName:     "Todoist",
    Description:     "Manage Todoist projects, sections, tasks, and comments",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://todoist.com/oauth/authorize",
    TokenURL:        "https://todoist.com/oauth/access_token",
    ClientIDEnv:     "TODOIST_CLIENT_ID",
    ClientSecretEnv: "TODOIST_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

OAuth2 code flow. The operator registers an app in the Todoist App Console at <https://developer.todoist.com/appconsole.html>:

1. Create an app in the App Management Console.
2. Add OAuth redirect URI: `{host}/v1/integrations/todoist/connect/callback`.
3. Copy Client ID / Client Secret into `TODOIST_CLIENT_ID` / `TODOIST_CLIENT_SECRET`.
4. Todoist scopes: `data:read` for read-only, `data:read_write` for full read/write, `data:delete` for deletes, `project:delete` for project deletes, `backups:read` to list backups. The connector offers each as a scope option; only `data:read` is on by default.

Personal API tokens (under Settings > Integrations > Developer) also work against the same API v1.

## Capabilities

API base: `https://api.todoist.com/api/v1` (the unified Todoist API v1). REST v2 and Sync v9 are retired; REST v2 answers `410 Gone`.

Some resources exist only on the Sync endpoint (`POST /api/v1/sync`): saved and team filters, view options, user settings and goals, plan limits, live notifications, project sharing, project and section moves, workspace default ordering, and saved locations. Each one is a typed capability that sends a single named command (or reads a single resource type with `sync_token=*`). The connector never exposes raw Sync commands. A failed command's `sync_status` error is mapped by its `http_code` the same way as HTTP errors (400 `BAD_REQUEST`, 401/403 `INVALID_TOKEN`, 404 `NOT_FOUND`, 429 `RATE_LIMITED`, 5xx `UPSTREAM_ERROR`).

Paginated list capabilities accept optional `cursor` and `limit` (1-200) and return `next_cursor` next to the results. Pass `next_cursor` back as `cursor` to read the next page; it is `null` on the last page.

API v1 returns 50 items per page by default. `list_projects`, `list_sections`, `list_collaborators`, `list_tasks`, `list_labels`, `list_shared_labels`, `list_comments`, `list_reminders`, `list_location_reminders`, and `list_folders` feed ID pickers and returned full lists on REST v2. When the caller passes neither `cursor` nor `limit`, they follow `next_cursor` in pages of 200, up to 50 pages, and return everything. `next_cursor` is then `null`, or the cursor to resume from if the page cap was hit. Pass `cursor` or `limit` to get a single page.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `todoist.list_projects` | List projects the authenticated user has access to | `data:read` | workspace_id, folder_id, cursor, limit | no |
| `todoist.get_project` | Get detailed information about a specific project | `data:read` | project_id* | no |
| `todoist.create_project` | Create a project | `data:read_write` | name*, parent_id, color, is_favorite, view_style, description, icon, workspace_id | yes |
| `todoist.update_project` | Update project fields | `data:read_write` | project_id*, name, color, is_favorite, view_style, description, icon, child_order, is_collapsed, folder_id | yes |
| `todoist.archive_project` | Archive a project (reversible) | `data:read_write` | project_id* | yes |
| `todoist.unarchive_project` | Restore an archived project | `data:read_write` | project_id* | yes |
| `todoist.delete_project` | Permanently delete a project with all of its sections and tasks | `project:delete` | project_id* | yes |
| `todoist.list_archived_projects` | List projects the user has archived, which list_projects leaves out | `data:read` | cursor, limit | no |
| `todoist.search_projects` | Search active projects by name | `data:read` | query*, cursor, limit | no |
| `todoist.get_project_permissions` | List project roles and the actions each role can perform | `data:read` | — | no |
| `todoist.join_project` | Join a workspace project the user can see but has not joined | `data:read_write` | project_id* | yes |
| `todoist.list_sections` | List sections (optionally scoped to a project) | `data:read` | project_id, workspace_id, cursor, limit | no |
| `todoist.get_section` | Get a section | `data:read` | section_id* | no |
| `todoist.create_section` | Create a section in a project | `data:read_write` | name*, project_id*, order, description | yes |
| `todoist.update_section` | Rename, reorder, collapse, or describe a section. Requires at least one field. | `data:read_write` | section_id*, name, section_order, is_collapsed, description | yes |
| `todoist.delete_section` | Permanently delete a section and all of its tasks | `data:delete` | project_id, section_id* | yes |
| `todoist.archive_section` | Archive a section so it leaves the project view; unarchive_section restores it | `data:read_write` | project_id, section_id* | yes |
| `todoist.unarchive_section` | Restore an archived section | `data:read_write` | section_id* | yes |
| `todoist.search_sections` | Search active sections by name, optionally within a project or workspace | `data:read` | query*, project_id, workspace_id, cursor, limit | no |
| `todoist.list_collaborators` | List collaborators on a shared project | `data:read` | project_id*, cursor, limit | no |
| `todoist.list_tasks` | List active (non-completed) tasks, optionally filtered by project, section, label, or Todoist filter query | `data:read` | project_id, section_id, parent_id, label, filter, lang, ids, cursor, limit | no |
| `todoist.get_task` | Get detailed information about a specific task | `data:read` | task_id* | no |
| `todoist.list_completed_tasks` | List completed tasks in a date range, by completion date or by due date | `data:read` | since*, until*, by, workspace_id, project_id, section_id, parent_id, filter_query, filter_lang, cursor, limit | no |
| `todoist.get_productivity_stats` | Get completion counts, karma, and goal progress for the user | `data:read` | — | no |
| `todoist.list_labels` | List all personal labels | `data:read` | cursor, limit | no |
| `todoist.create_label` | Create a personal label | `data:read_write` | name*, order, color, is_favorite | yes |
| `todoist.update_label` | Update a label | `data:read_write` | label_id*, name, order, color, is_favorite | yes |
| `todoist.get_label` | Get a personal label's name, color, sidebar order, and favorite flag | `data:read` | label_id* | no |
| `todoist.delete_label` | Delete a personal label and remove it from all tasks | `data:delete` | label_id* | yes |
| `todoist.search_labels` | Search personal labels by name | `data:read` | query*, cursor, limit | no |
| `todoist.list_shared_labels` | List shared label names used on active tasks | `data:read` | omit_personal, cursor, limit | no |
| `todoist.rename_shared_label` | Rename a shared label on all active tasks | `data:read_write` | name*, new_name* | yes |
| `todoist.remove_shared_label` | Remove a shared label from all active tasks | `data:read_write` | name* | yes |
| `todoist.create_task` | Create a new task | `data:read_write` | content*, description, project_id, section_id, parent_id, order, labels, priority, due_string, due_date, due_datetime, due_lang, assignee_id, duration, duration_unit, deadline_date | yes |
| `todoist.quick_add_task` | Create a task from Quick Add text that parses dates, #project, @label, and p1-p4 | `data:read_write` | text*, note, reminder, auto_reminder, meta | yes |
| `todoist.update_task` | Update fields on an existing task. Requires at least one updatable field. | `data:read_write` | task_id*, content, description, labels, priority, due_string, due_date, due_datetime, due_lang, assignee_id, duration, duration_unit, deadline_date, child_order, is_collapsed, day_order | yes |
| `todoist.move_task` | Move a task to another project, section, or parent task | `data:read_write` | task_id*, project_id, section_id, parent_id | yes |
| `todoist.complete_task` | Mark a task as completed. For recurring tasks this advances to the next occurrence. | `data:read_write` | task_id*, date_completed | yes |
| `todoist.reopen_task` | Reopen a completed task | `data:read_write` | task_id* | yes |
| `todoist.delete_task` | Permanently delete a task and all of its subtasks | `data:delete` | task_id* | yes |
| `todoist.list_comments` | List comments on a task or project | `data:read` | task_id, project_id, cursor, limit | no |
| `todoist.get_comment` | Get a single comment | `data:read` | comment_id* | no |
| `todoist.create_comment` | Add a comment to a task or project | `data:read_write` | task_id, project_id, content*, attachment, uids_to_notify | yes |
| `todoist.update_comment` | Edit a comment body | `data:read_write` | comment_id*, content* | yes |
| `todoist.delete_comment` | Permanently delete a comment | `data:delete` | comment_id* | yes |
| `todoist.add_comment_reaction` | Add the user's emoji reaction to a comment | `data:read_write` | comment_id*, reaction* | yes |
| `todoist.remove_comment_reaction` | Remove the user's emoji reaction from a comment | `data:read_write` | comment_id*, reaction* | yes |
| `todoist.list_reminders` | List active time-based reminders, optionally for one task | `data:read` | task_id, cursor, limit | no |
| `todoist.get_reminder` | Get a time-based reminder | `data:read` | reminder_id* | no |
| `todoist.create_reminder` | Add a reminder to a task, relative to its due time or at a fixed time | `data:read_write` | task_id*, reminder_type, minute_offset, due, service, is_urgent, notify_uid | yes |
| `todoist.update_reminder` | Update a time-based reminder | `data:read_write` | reminder_id*, minute_offset, due, service, is_urgent, notify_uid | yes |
| `todoist.delete_reminder` | Delete a time-based reminder | `data:delete` | reminder_id* | yes |
| `todoist.list_location_reminders` | List active location reminders, optionally for one task | `data:read` | task_id, cursor, limit | no |
| `todoist.get_location_reminder` | Get a location reminder's place name, coordinates, radius, and trigger | `data:read` | reminder_id* | no |
| `todoist.create_location_reminder` | Add a reminder that fires when arriving at or leaving a place | `data:read_write` | task_id*, name*, loc_lat*, loc_long*, loc_trigger*, radius, notify_uid | yes |
| `todoist.update_location_reminder` | Change a location reminder's place, radius, trigger, or who it notifies | `data:read_write` | reminder_id*, name, loc_lat, loc_long, loc_trigger, radius, notify_uid | yes |
| `todoist.delete_location_reminder` | Delete a location reminder so it no longer fires for its task | `data:delete` | reminder_id* | yes |
| `todoist.get_user` | Get the authenticated user's profile, plan, and settings | `data:read` | — | no |
| `todoist.update_notification_setting` | Turn one notification type on or off for email or push | `data:read_write` | notification_type*, service*, dont_notify | yes |
| `todoist.list_activities` | List activity log events such as added, updated, and completed items | `data:read` | object_type, object_id, parent_project_id, parent_item_id, include_parent_object, include_child_objects, initiator_id, event_type, object_event_types, workspace_id, annotate_notes, annotate_parents, date_from, date_to, cursor, limit | no |
| `todoist.list_backups` | List the daily backup archives Todoist keeps for the account | `backups:read` | — | no |
| `todoist.download_backup` | Download one backup archive from list_backups as base64; limit 2 MB | `data:read_write` | file* | yes |
| `todoist.delete_filter` | Delete a personal saved filter | `data:delete` | filter_id* | yes |
| `todoist.translate_ids` | Translate object IDs between the old v2 format and the current format | `data:read` | object_type*, ids* | no |
| `todoist.get_object_email` | Get or create the email address that adds tasks or comments to an object | `data:read_write` | obj_type*, obj_id* | yes |
| `todoist.disable_object_email` | Turn off the email address for a project or task | `data:read_write` | obj_type*, obj_id* | yes |
| `todoist.upload_file` | Upload a file to Todoist so it can be attached to a comment | `data:read_write` | file*, file_name*, content_type, project_id | yes |
| `todoist.delete_upload` | Delete a file the user uploaded as a comment attachment | `data:delete` | file_url* | yes |
| `todoist.export_project_template_url` | Export a project as a template and get a download URL for the CSV | `data:read` | project_id*, use_relative_dates | no |
| `todoist.import_template_into_project` | Import a saved Todoist template into an existing project | `data:read_write` | project_id*, template_id*, locale | yes |
| `todoist.export_project_template_file` | Export a project as template CSV text that can be imported again | `data:read` | project_id*, use_relative_dates | no |
| `todoist.import_template_file_into_project` | Add the sections and tasks from template CSV to an existing project | `data:read_write` | project_id*, template_csv* | yes |
| `todoist.create_project_from_template_file` | Create a new project filled with the sections and tasks from template CSV | `data:read_write` | name*, workspace_id, template_csv* | yes |
| `todoist.list_templates` | Browse or search curated, personal, and workspace templates | `data:read` | template_type, template_source, locale, query, category_id, ids, cursor, limit | no |
| `todoist.get_template` | Get one template's name, descriptions, images, and categories | `data:read` | template_id*, locale | no |
| `todoist.preview_template` | Preview the projects, sections, and tasks a template would create | `data:read` | template_id*, locale, for_workspace, resolve_dates | no |
| `todoist.use_template` | Create a project, or a full setup of projects, from a template | `data:read_write` | template_id*, locale, workspace_id, folder_id | yes |
| `todoist.list_template_categories` | List the categories of the curated template gallery | `data:read` | template_type, locale | no |
| `todoist.preview_project_as_template` | Preview a project as a template graph without saving anything | `data:read` | project_id*, resolve_dates | no |
| `todoist.generate_template_description` | Have Todoist AI write a description for a project or saved template | `data:read_write` | project_id, template_id, locale | yes |
| `todoist.create_user_template` | Save a project as a reusable personal or workspace template | `data:read_write` | project_id*, name*, description*, color*, for_workspace, content | yes |
| `todoist.update_user_template` | Change a saved template's details, sharing, or content; new content replaces the old | `data:read_write` | template_id*, name, description, color, workspace_id, shared_with_workspace_members, project_id, content | yes |
| `todoist.preview_template_csv` | Stage template CSV and preview it; pass uploaded_file_name to import_user_template | `data:read_write` | template_csv*, file_name, resolve_dates | yes |
| `todoist.import_user_template` | Save template CSV, or a CSV staged by preview_template_csv, as a personal template | `data:read_write` | name*, description*, color*, template_csv, uploaded_file_name | yes |
| `todoist.create_project_from_template` | Create a new project from a project template and return its ID | `data:read_write` | template_id*, name, locale, workspace_id, folder_id | yes |
| `todoist.create_project_from_csv` | Create a new project from template CSV and return the created objects | `data:read_write` | name*, workspace_id, template_csv* | yes |
| `todoist.apply_template_to_project` | Add a template's sections and tasks to an existing project | `data:read_write` | project_id*, template_id*, locale | yes |
| `todoist.import_csv_into_project` | Add the sections, tasks, and comments from template CSV to an existing project | `data:read_write` | project_id*, template_csv* | yes |
| `todoist.list_folders` | List project folders in a workspace | `data:read` | workspace_id*, cursor, limit | no |
| `todoist.get_folder` | Get a workspace folder's name, workspace, and position | `data:read` | workspace_id, folder_id* | no |
| `todoist.create_folder` | Create a project folder in a workspace | `data:read_write` | workspace_id*, name*, default_order, child_order | yes |
| `todoist.update_folder` | Rename or reorder a workspace folder | `data:read_write` | workspace_id, folder_id*, name, default_order | yes |
| `todoist.delete_folder` | Delete a workspace folder; its projects move out of it | `data:delete` | workspace_id, folder_id* | yes |
| `todoist.list_workspaces` | List workspaces the user belongs to | `data:read` | — | no |
| `todoist.get_workspace` | Get a workspace's name, plan, member limits, and sharing settings | `data:read` | workspace_id* | no |
| `todoist.create_workspace` | Create a team workspace owned by the user, with optional sharing settings | `data:read_write` | name*, description, is_link_sharing_enabled, is_guest_allowed, domain_name, domain_discovery, restrict_email_domains | yes |
| `todoist.update_workspace` | Update workspace name, description, and sharing settings | `data:read_write` | workspace_id*, name, description, is_link_sharing_enabled, is_guest_allowed, domain_name, domain_discovery, restrict_email_domains, is_collapsed | yes |
| `todoist.update_workspace_logo` | Upload a new workspace logo image, or remove the current logo | `data:read_write` | workspace_id*, file, file_name, content_type, delete | yes |
| `todoist.delete_workspace` | Permanently delete a workspace and its projects | `data:delete` | workspace_id* | yes |
| `todoist.get_workspace_plan_details` | Get a workspace's plan, member count, and project limits | `data:read` | workspace_id* | no |
| `todoist.list_workspace_users` | List members of one workspace, or of all the user's workspaces | `data:read` | workspace_id, sort, cursor, limit | no |
| `todoist.update_workspace_user_role` | Change a member's role in a workspace | `data:read_write` | workspace_id*, user_id*, role* | yes |
| `todoist.remove_workspace_user` | Remove a member from a workspace | `data:read_write` | workspace_id*, user_id* | yes |
| `todoist.list_workspace_projects` | List active or archived projects in a workspace, including unjoined ones | `data:read` | workspace_id*, state, cursor, limit | no |
| `todoist.list_workspace_invitations` | List pending invitations to a workspace | `data:read` | workspace_id* | no |
| `todoist.list_workspace_invited_emails` | List only the email addresses with a pending invitation to a workspace | `data:read` | workspace_id* | no |
| `todoist.invite_workspace_users` | Invite people to a workspace by email | `data:read_write` | workspace_id*, email_list*, role | yes |
| `todoist.delete_workspace_invitation` | Cancel a pending workspace invitation (admins only) | `data:read_write` | workspace_id*, user_email* | yes |
| `todoist.accept_workspace_invitation` | Accept an invitation to join a workspace | `data:read_write` | invite_code* | yes |
| `todoist.reject_workspace_invitation` | Decline an invitation to join a workspace | `data:read_write` | invite_code* | yes |
| `todoist.join_workspace` | Join a workspace with an invite link code or by matching email domain | `data:read_write` | invite_code, workspace_id | yes |
| `todoist.list_filters` | List the user's personal saved filters | `data:read` | — | no |
| `todoist.create_filter` | Create a personal saved filter from a Todoist filter query | `data:read_write` | name*, query*, description, color, item_order, order_key, is_favorite | yes |
| `todoist.update_filter` | Change a personal saved filter's name, query, color, or order | `data:read_write` | filter_id*, name, query, description, color, item_order, order_key, is_favorite | yes |
| `todoist.list_workspace_filters` | List team filters shared in the user's workspaces | `data:read` | workspace_id | no |
| `todoist.create_workspace_filter` | Create a team filter that every workspace member can use | `data:read_write` | workspace_id*, name*, query*, description, color, item_order, order_key | yes |
| `todoist.update_workspace_filter` | Change a team filter's name, query, color, or order | `data:read_write` | workspace_filter_id*, name, query, description, color, item_order, order_key, is_favorite | yes |
| `todoist.delete_workspace_filter` | Delete a team filter for every workspace member | `data:delete` | workspace_filter_id* | yes |
| `todoist.list_view_options` | List the user's saved view settings such as grouping, sorting, and layout | `data:read` | — | no |
| `todoist.set_view_option` | Save how one view groups, sorts, filters, and lays out tasks for the user | `data:read_write` | view_type*, object_id, view_mode, grouped_by, sorted_by, sort_order, show_completed_tasks, filtered_by, calendar_settings, deadline | yes |
| `todoist.delete_view_option` | Reset one view back to the default grouping, sorting, and layout | `data:delete` | view_type*, object_id | yes |
| `todoist.list_project_view_defaults` | List each project's default view settings for all its members | `data:read` | project_id | no |
| `todoist.set_project_view_defaults` | Set a project's default view for all members (project admins only) | `data:read_write` | project_id*, view_mode, grouped_by, sorted_by, sort_order, show_completed_tasks, filtered_by, calendar_settings | yes |
| `todoist.get_user_settings` | Get the user's reminder delivery and completion sound settings | `data:read` | — | no |
| `todoist.update_user_settings` | Change where reminders are delivered and whether completion sounds play | `data:read_write` | reminder_push, reminder_desktop, reminder_email, completed_sound_desktop, completed_sound_mobile | yes |
| `todoist.update_user` | Change the user's name, time zone, start page, and date preferences | `data:read_write` | full_name, timezone, start_page, start_day, next_week, weekend_start_day, time_format, date_format, sort_order, auto_reminder, theme | yes |
| `todoist.update_karma_goals` | Set daily and weekly task goals, days off, and vacation mode | `data:read_write` | daily_goal, weekly_goal, ignore_days, vacation_mode, karma_disabled | yes |
| `todoist.get_user_plan_limits` | Get the feature limits of the user's current and next Todoist plan | `data:read` | — | no |
| `todoist.list_completed_info` | Count completed tasks in each project, section, and parent task | `data:read` | — | no |
| `todoist.list_live_notifications` | List in-app notifications such as shares, assignments, and comments | `data:read` | unread_only | no |
| `todoist.mark_notifications_read` | Mark in-app notifications as read | `data:read_write` | notification_ids* | yes |
| `todoist.mark_all_notifications_read` | Mark every in-app notification as read | `data:read_write` | — | yes |
| `todoist.mark_notifications_unread` | Mark in-app notifications as unread | `data:read_write` | notification_ids* | yes |
| `todoist.set_notifications_last_read` | Set the last-read notification, the last_read_id that list_live_notifications returns | `data:read_write` | notification_id* | yes |
| `todoist.list_collaborator_states` | List collaborators across shared projects with their invited or active state | `data:read` | project_id | no |
| `todoist.share_project` | Invite someone by email to collaborate on a project | `data:read_write` | project_id*, email*, role | yes |
| `todoist.remove_project_collaborator` | Remove a collaborator from a shared project | `data:read_write` | project_id*, email* | yes |
| `todoist.accept_project_invitation` | Accept an invitation to a shared project | `data:read_write` | notification_id* | yes |
| `todoist.reject_project_invitation` | Decline an invitation to a shared project | `data:read_write` | notification_id* | yes |
| `todoist.delete_project_invitation` | Cancel a project invitation the user sent | `data:read_write` | invitation_id* | yes |
| `todoist.change_project_role` | Change a collaborator's role in a workspace project | `data:read_write` | project_id*, user_id*, role* | yes |
| `todoist.move_project` | Nest a project under another project, or move it back to the top level | `data:read_write` | project_id*, parent_id | yes |
| `todoist.move_project_to_workspace` | Move a personal project and its subprojects into a workspace | `data:read_write` | project_id*, workspace_id*, is_invite_only, folder_id | yes |
| `todoist.move_project_to_personal` | Move a workspace project back to the user's personal projects | `data:read_write` | project_id* | yes |
| `todoist.leave_project` | Leave a shared project so it no longer appears for the user | `data:read_write` | project_id* | yes |
| `todoist.move_section` | Move a section and its tasks to another project | `data:read_write` | section_id*, project_id* | yes |
| `todoist.complete_recurring_task` | Complete one occurrence of a recurring task and move it to its next date | `data:read_write` | task_id*, due_string, due_date, due_lang, reset_subtasks | yes |
| `todoist.list_user_item_orders` | List where the user placed tasks in the Today view | `data:read` | — | no |
| `todoist.update_user_item_order` | Place a task in the user's Today view order, or clear its placement. Requires exactly one of order_key or clear. | `data:read_write` | task_id*, order_key, clear | yes |
| `todoist.leave_workspace` | Leave a workspace the user belongs to | `data:read_write` | workspace_id* | yes |
| `todoist.resend_workspace_invitation` | Send a pending workspace invitation email again | `data:read_write` | workspace_id*, email* | yes |
| `todoist.update_workspace_sidebar_preference` | Choose how a workspace's projects are sorted in the user's sidebar | `data:read_write` | workspace_id*, sidebar_preference* | yes |
| `todoist.set_workspace_default_order` | Set the default order of projects and folders for all workspace members | `data:read_write` | workspace_id*, projects, folders | yes |
| `todoist.list_locations` | List places the user saved for location reminders | `data:read` | — | no |
| `todoist.clear_locations` | Clear the user's list of saved reminder places | `data:delete` | — | yes |
| `todoist.get_usage_billing_state` | Get the user's usage credit balance and whether usage is allowed | `data:read` | product | no |
| `todoist.get_usage_billing_summary` | Total the user's settled usage and its cost over a time window | `data:read` | product, category, since, until, group_by | no |
| `todoist.list_usage_billing_history` | List the user's usage-billing ledger entries, newest first | `data:read` | product, types, cursor, limit | no |
| `todoist.get_subscription_info` | Get the user's plan, subscription status, and renewal date | `data:read` | — | no |

\* required

Resolver bindings: `project_id` (x-enum-from: list_projects); `section_id` (x-enum-from: list_sections, depends-on project_id); `label` (x-enum-from: list_labels); `assignee_id` (x-enum-from: list_collaborators, depends-on project_id); `label_id` (list_labels); `workspace_id` (list_workspaces); `folder_id` (list_folders, depends-on workspace_id); `reminder_id` (list_reminders / list_location_reminders); shared label `name` (list_shared_labels); `filter_id` (list_filters); `workspace_filter_id` (list_workspace_filters). `task_id`, `comment_id`, `notification_id`, `invitation_id`, and `invite_code` are runtime inputs.

Scrubbed fields: `get_user` drops `token` (the user's own API token) and `urgent_reminder_device.device_token` (the push token of the user's registered phone). Workspace responses drop `invite_code` (a join secret). `list_live_notifications` drops `invitation_secret`; `accept_project_invitation` and `reject_project_invitation` take the notification ID and look the secret up server side. `update_user` does not accept `email`, `password`, or `current_password`. `get_subscription_info` drops `billing_portal_url` and `billing_portal_switch_to_annual_url` (one-time Stripe portal sessions that can change the plan and payment method).

## Scope options


| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `data:read` | Read projects, tasks, sections, comments, and labels | list_projects, get_project, list_sections, get_section, list_collaborators, list_tasks, get_task, list_labels, list_comments, get_comment, list_archived_projects, search_projects, get_project_permissions, search_sections, list_completed_tasks, get_productivity_stats, get_label, search_labels, list_shared_labels, list_reminders, get_reminder, list_location_reminders, get_location_reminder, get_user, list_activities, translate_ids, export_project_template_url, export_project_template_file, list_folders, get_folder, list_workspaces, get_workspace, get_workspace_plan_details, list_workspace_users, list_workspace_projects, list_workspace_invitations, list_filters, list_workspace_filters, list_view_options, list_project_view_defaults, get_user_settings, get_user_plan_limits, list_completed_info, list_live_notifications, list_collaborator_states, list_user_item_orders, list_locations, list_templates, get_template, preview_template, list_template_categories, preview_project_as_template, list_workspace_invited_emails, get_usage_billing_state, get_usage_billing_summary, list_usage_billing_history, get_subscription_info | on |
| `data:read_write` | Create and modify projects, tasks, sections, labels, and comments | create_project, update_project, archive_project, unarchive_project, create_section, update_section, create_label, update_label, create_task, update_task, complete_task, reopen_task, create_comment, update_comment, join_project, archive_section, unarchive_section, quick_add_task, move_task, rename_shared_label, remove_shared_label, add_comment_reaction, remove_comment_reaction, create_reminder, update_reminder, create_location_reminder, update_location_reminder, update_notification_setting, get_object_email, disable_object_email, upload_file, import_template_into_project, import_template_file_into_project, create_project_from_template_file, create_folder, update_folder, create_workspace, update_workspace, update_workspace_logo, update_workspace_user_role, remove_workspace_user, invite_workspace_users, delete_workspace_invitation, accept_workspace_invitation, reject_workspace_invitation, join_workspace, create_filter, update_filter, create_workspace_filter, update_workspace_filter, set_view_option, set_project_view_defaults, update_user_settings, update_user, update_karma_goals, mark_notifications_read, mark_all_notifications_read, mark_notifications_unread, share_project, remove_project_collaborator, accept_project_invitation, reject_project_invitation, delete_project_invitation, change_project_role, move_project, move_project_to_workspace, move_project_to_personal, leave_project, move_section, complete_recurring_task, update_user_item_order, leave_workspace, resend_workspace_invitation, update_workspace_sidebar_preference, set_workspace_default_order, use_template, generate_template_description, create_user_template, update_user_template, preview_template_csv, import_user_template, create_project_from_template, create_project_from_csv, apply_template_to_project, import_csv_into_project, download_backup, set_notifications_last_read | off |
| `data:delete` | Delete tasks, sections, labels, comments, reminders, and filters | delete_task, delete_section, delete_label, delete_comment, delete_reminder, delete_location_reminder, delete_filter, delete_upload, delete_folder, delete_workspace, delete_workspace_filter, delete_view_option, clear_locations | off |
| `project:delete` | Delete projects | delete_project | off |
| `backups:read` | List daily account backups | list_backups | off |

## Verify method

**Probe:** `todoist.get_user` (`GET https://api.todoist.com/api/v1/user`). `verify()` runs it once with no fallback. Needs only `data:read`.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Todoist returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **`due_string` is the killer feature.** Accepts natural language ("tomorrow at 5pm", "every Monday", "next week"). Todoist parses server-side. Mutually exclusive with `due_date` / `due_datetime`.
- **Priority 1-4: 1=Normal, 4=Urgent.** Inverse of ClickUp/Asana/Linear's "1 is highest". Surface clearly in help text.
- **Recurring tasks** advance to the next occurrence on `complete_task` instead of closing. Calling `complete_task` twice on a daily-recurring task completes today's instance and then tomorrow's.
- **Filter query language.** `list_tasks.filter` accepts Todoist's filter DSL — power-user grammar (`@work & p1 & overdue`). Distinct from regex/JQL. Docs at <https://todoist.com/help/articles/introduction-to-filters>.
- **Sections are scoped to a project.** `section_id` is meaningful only with `project_id`.
- **Labels are workspace-level (personal) or shared.** `labels` parameter accepts label names (strings), not IDs.
- **Assignees only for shared projects.** `assignee_id` is silently dropped by Todoist for personal projects.
- **Duration**: `duration` is an integer + `duration_unit` (`minute` or `day`). No standalone "estimate" field.
- **No bulk operations.** Each create/update/complete is one HTTP call; the platform may add throttling for tight loops.
- **`list_tasks.filter` switches endpoints.** With `filter` set the call goes to `GET /tasks/filter?query=...` and the project, section, parent, label, and ids filters are ignored.
- **Completed tasks** come from `list_completed_tasks`; the range is capped at 3 months by completion date and 6 weeks by due date.
- **IDs changed in v1.** Records stored from REST v2 use old numeric IDs. `translate_ids` maps them to v1 IDs.
- **`complete_task.date_completed`** switches the call to the Sync `item_complete` command so the completion can be backdated. `item_complete` archives a task for good, so the connector first reads the task and refuses `date_completed` when `due.is_recurring` is true. Use `complete_recurring_task` for recurring tasks.
- **Project view defaults use their own values.** `set_project_view_defaults` groups by `due_date`, `created_at`, `label`, `assignee`, `priority`, or `project`, and sorts by `due_date`, `created_at`, `task_order`, `assignee`, `alphabetically`, or `priority`. Its `filtered_by` is a JSON string of filter criteria, not a filter query. Personal `set_view_option` keeps the view option values.
- **Files travel as base64.** `upload_file` and `update_workspace_logo` take base64 `file` contents and send them as multipart form data, so keep files small. Pass the `upload` object from `upload_file` as `create_comment.attachment`. Template CSV is plain text in `template_csv`.
- **Sync deletes.** `delete_workspace_filter`, `delete_view_option`, and `clear_locations` are gated on `data:delete` like the REST deletes.
- **Template IDs.** Curated templates use a slug such as `reading-list`; saved personal and workspace templates use a `UT_` ID. `list_templates` shows only the curated gallery unless `template_source` is `user`, `workspace`, or `all`. `import_user_template` takes CSV or an `uploaded_file_name` from `preview_template_csv`; send a template graph through `create_user_template` or `update_user_template` instead.
- **Backup download.** `download_backup` needs `data:read_write`, not `backups:read`. Todoist redirects to a signed CloudFront URL that expires after one minute; the connector follows it and returns the zip as `content_base64` with its `content_type` and `size`. Archives over 2 MB are refused so the base64 reply fits the default 4 MB gRPC message.
- **Billing reads.** `get_usage_billing_state`, `get_usage_billing_summary`, `list_usage_billing_history`, and `get_subscription_info` only read. Todoist documents no OAuth scope for them; they are gated on `data:read`.
- **Workspace scopes.** Todoist documents no workspace-specific OAuth scope. Workspace writes use `data:read_write`; `delete_workspace` and `delete_folder` are gated on `data:delete`.

## Out of scope

- **Generic Sync passthrough** (`POST /api/v1/sync` with arbitrary commands or incremental `sync_token`). Not allowed; Sync-only resources are covered by typed capabilities instead. Sync commands that duplicate a REST endpoint (task, project, section, label, comment, reminder, folder, and workspace CRUD, and `label_delete_occurrences`, which is `remove_shared_label`) are not exposed twice.
- **Account credentials and first-party fields.** `user_update` email and password changes, the `onboarding_*` and guide fields, `workspace_update` invite code regeneration, and the deprecated `day_orders` / `item_update_day_orders` (use `update_task.day_order` or `update_user_item_order`).
- **Deprecated bulk reorder commands** (`filter_update_orders`, `workspace_filter_update_orders`, `project_reorder`, `section_reorder`, `label_update_orders`, `item_reorder`). Todoist marks them deprecated and due for removal. Reorder one object at a time instead: `update_filter` and `update_workspace_filter` take `order_key` or `item_order`, `update_project` and `update_task` take `child_order`, `update_section` takes `section_order`, and `update_label` takes `order`. `set_workspace_default_order` still sends the deprecated `workspace_set_default_project_ordering`, because no typed replacement exists for a workspace project's `default_order_key`.
- **Long-running project moves** (`use_lro` on `project_move_to_workspace` / `project_move_to_personal`). The connector runs the synchronous form.
- **OAuth and token plumbing** (`/oauth/*`, `/access_tokens`, `/revoke`, `/access_tokens/migrate_personal_token`). Handled by the platform's auth flow.
- **Billing and payment changes** (`/usage_billing/top_up`, `/payments/cancel_plan_with_redirect_to_stripe`, `/payments/reactivate_plan`). They move money or change the subscription. The read-only billing endpoints are covered.
- **Hosted MCP server** (`https://ai.todoist.net/mcp`). Not an API surface.
