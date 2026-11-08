# ClickUp Connector Spec

**Provider ID:** `clickup`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Manage ClickUp workspaces (teams), spaces, folders, lists, and tasks. List the hierarchy, create/update/delete tasks with statuses/priorities/dates/assignees/custom fields, and comment on tasks. Folderless lists supported.

## Provider config

```go
"clickup": {
    ID:              "clickup",
    DisplayName:     "ClickUp",
    Description:     "Manage ClickUp workspaces, spaces, folders, lists, and tasks",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://app.clickup.com/api",
    TokenURL:        "https://api.clickup.com/api/v2/oauth/token",
    ClientIDEnv:     "CLICKUP_CLIENT_ID",
    ClientSecretEnv: "CLICKUP_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

OAuth2 code flow. The operator registers a ClickUp app at <https://clickup.com/api> > Apps:

1. Create an OAuth app in the ClickUp settings (workspace > Apps > "Create new app").
2. Add redirect URI: `{host}/v1/integrations/clickup/connect/callback`.
3. Copy Client ID / Client Secret into `CLICKUP_CLIENT_ID` / `CLICKUP_CLIENT_SECRET`.
4. ClickUp does NOT accept a `scope` parameter on its authorize URL — access is bounded by workspaces the user selects during install. The connector sends an empty scope value.

Personal API tokens (prefixed `pk_`) also work against the same endpoints; the adapter detects them and sends the raw token (no `Bearer` prefix). PATs bypass OAuth entirely.

## Capabilities

API base: `https://api.clickup.com/api/v2`; Docs, Chat, ACL, v3 attachment, audit log, task move and per-user estimate capabilities use `https://api.clickup.com/api/v3/workspaces/{team_id}`. Hierarchy: workspace (team) > space > folder > list > task.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `clickup.get_authorized_user` | Authenticated user (verify probe) | — | — | no |
| `clickup.list_workspaces` | List workspaces (teams) the user belongs to | — | — | no |
| `clickup.list_workspace_members` | List members in a workspace | — | team_id* | no |
| `clickup.list_spaces` | List spaces in a workspace | — | team_id*, archived | no |
| `clickup.create_space` | Create a space | — | team_id*, name*, features | yes |
| `clickup.update_space` | Update space fields | — | space_id*, name, color, features | yes |
| `clickup.delete_space` | Delete a space | — | space_id*, confirm | yes |
| `clickup.list_folders` | List folders in a space | — | space_id*, archived | no |
| `clickup.create_folder` | Create a folder in a space | — | space_id*, name* | yes |
| `clickup.update_folder` | Rename a folder | — | folder_id*, name* | yes |
| `clickup.delete_folder` | Delete a folder | — | folder_id*, confirm | yes |
| `clickup.list_lists` | List task lists (foldered via `folder_id` or folderless via `space_id`) | — | folder_id or space_id, archived | no |
| `clickup.create_list` | Create a list in a folder | — | folder_id*, name*, content, due_date, priority, status | yes |
| `clickup.create_folderless_list` | Create a folderless list in a space | — | space_id*, name*, content, due_date, priority, status | yes |
| `clickup.update_list` | Update a list | — | list_id*, name, content, due_date, priority, status, unset_status | yes |
| `clickup.delete_list` | Delete a list | — | list_id*, confirm | yes |
| `clickup.list_tasks` | List tasks in a list with status/assignee/tag filters, order_by, archived/closed toggles | — | list_id*, page, archived, statuses, assignees, tags, due_date_gt, due_date_lt, order_by | no |
| `clickup.list_filtered_team_tasks` | Cross-list workspace search | — | team_id*, page, statuses, assignees, tags, due_date_gt, list_ids, project_ids, custom_fields | no |
| `clickup.get_task` | Get task detail; optional subtasks; supports `custom_task_ids` (team_id required) | — | task_id*, include_subtasks, custom_task_ids, team_id | no |
| `clickup.create_task` | Create task: name, description, status, priority, dates (epoch ms), assignees, tags, custom_fields, parent (subtask) | — | list_id*, name*, description, assignees, tags, status, priority, due_date, due_date_time, start_date, time_estimate, parent, links_to, custom_fields | yes |
| `clickup.update_task` | Update fields incl. add/remove assignees, archive, parent | — | task_id*, name, description, status, priority, due_date, assignees (add/rem), archived, parent | yes |
| `clickup.delete_task` | Delete task | — | task_id*, confirm | yes |
| `clickup.add_assignee` | Add an assignee to a task | — | task_id*, assignee_id* | yes |
| `clickup.remove_assignee` | Remove an assignee from a task | — | task_id*, assignee_id* | yes |
| `clickup.add_watcher` | Add a watcher to a task | — | task_id*, watcher_id* | yes |
| `clickup.remove_watcher` | Remove a watcher from a task | — | task_id*, watcher_id* | yes |
| `clickup.add_dependency` | Add a dependency between tasks | — | task_id*, depends_on or depencency_of* | yes |
| `clickup.delete_dependency` | Delete a dependency | — | task_id*, depends_on or dependency_of* | yes |
| `clickup.add_task_link` | Link two tasks | — | task_id*, links_to* | yes |
| `clickup.delete_task_link` | Unlink two tasks | — | task_id*, links_to* | yes |
| `clickup.add_tag_to_task` | Add a tag to a task | — | task_id*, tag_name* | yes |
| `clickup.remove_tag_from_task` | Remove a tag from a task | — | task_id*, tag_name* | yes |
| `clickup.list_comments` | List comments on a task | — | task_id*, start, start_id | no |
| `clickup.add_comment` | Add a comment with optional assignee and notify_all | — | task_id*, comment_text*, assignee, notify_all | yes |
| `clickup.update_comment` | Update a comment | — | comment_id*, comment_text*, assignee, resolved | yes |
| `clickup.delete_comment` | Delete a comment | — | comment_id* | yes |
| `clickup.list_list_comments` | List comments on a list | — | list_id* | no |
| `clickup.add_list_comment` | Add a comment on a list | — | list_id*, comment_text*, assignee, notify_all | yes |
| `clickup.list_checklists` | List checklists on a task (returned via get_task) | — | task_id* | no |
| `clickup.create_checklist` | Add a checklist to a task | — | task_id*, name* | yes |
| `clickup.update_checklist` | Update a checklist | — | checklist_id*, name, position | yes |
| `clickup.delete_checklist` | Delete a checklist | — | checklist_id* | yes |
| `clickup.create_checklist_item` | Add an item to a checklist | — | checklist_id*, name*, assignee | yes |
| `clickup.update_checklist_item` | Update or check an item | — | checklist_id*, checklist_item_id*, name, resolved, assignee | yes |
| `clickup.delete_checklist_item` | Delete a checklist item | — | checklist_id*, checklist_item_id* | yes |
| `clickup.list_accessible_custom_fields` | List custom fields available on a list | — | list_id* | no |
| `clickup.set_custom_field_value` | Set a custom field value on a task | — | task_id*, field_id*, value* | yes |
| `clickup.remove_custom_field_value` | Clear a custom field value | — | task_id*, field_id* | yes |
| `clickup.create_attachment` | Upload a file attachment to a task | — | task_id*, attachment* (multipart) | yes |
| `clickup.list_space_tags` | List tags configured on a space | — | space_id* | no |
| `clickup.create_space_tag` | Create a space-level tag | — | space_id*, tag_name*, tag_fg, tag_bg | yes |
| `clickup.edit_space_tag` | Edit a space tag | — | space_id*, tag_name*, new_tag_name, tag_fg, tag_bg | yes |
| `clickup.delete_space_tag` | Delete a space tag | — | space_id*, tag_name* | yes |
| `clickup.list_time_entries` | List time entries in a workspace | — | team_id*, start_date, end_date, assignee, include_task_tags | no |
| `clickup.create_time_entry` | Log time against a task | — | team_id*, start*, duration*, task_id, description, tags, billable | yes |
| `clickup.list_goals` | List goals in a workspace | — | team_id*, include_completed | no |
| `clickup.create_goal` | Create a goal | — | team_id*, name*, due_date, description, multiple_owners, owners, color | yes |
| `clickup.list_views` | List views (workspace/space/folder/list) | — | scope*, parent_id* | no |
| `clickup.list_webhooks` | List webhooks in a workspace | — | team_id* | no |
| `clickup.create_webhook` | Subscribe a webhook to workspace events | — | team_id*, endpoint*, events, space_id, folder_id, list_id, task_id | yes |
| `clickup.delete_webhook` | Unsubscribe a webhook | — | webhook_id*, confirm | yes |
| `clickup.get_space` | Get a space with its statuses and enabled features | — | team_id, space_id* | no |
| `clickup.get_folder` | Get a folder with its lists | — | space_id, folder_id*, team_id | no |
| `clickup.move_folder` | Move a folder to another space or nest it under another folder | — | folder_id*, space_id, parent_folder_id, position, custom_type_map, team_id | yes |
| `clickup.get_list` | Get a list with its statuses | — | folder_id, space_id, list_id*, team_id | no |
| `clickup.add_task_to_list` | Add an existing task to an additional list | — | list_id*, task_id*, team_id, space_id, folder_id | yes |
| `clickup.remove_task_from_list` | Remove a task from an additional list (not its home list) | — | list_id*, task_id*, team_id, space_id, folder_id | yes |
| `clickup.get_shared_hierarchy` | List tasks, lists and folders shared with the user | — | team_id* | no |
| `clickup.list_task_members` | List users who have access to a task | — | task_id* | no |
| `clickup.list_list_members` | List users who have access to a list | — | list_id*, team_id, space_id, folder_id | no |
| `clickup.list_task_templates` | List task templates with their t- prefixed IDs for create_task_from_template | — | team_id*, page | no |
| `clickup.list_list_templates` | List list templates with their t- prefixed IDs for create_list_from_template | — | team_id* | no |
| `clickup.list_folder_templates` | List folder templates with their t- prefixed IDs for create_folder_from_template | — | team_id* | no |
| `clickup.create_task_from_template` | Create a task in a list from a task template | — | team_id, list_id*, template_id*, name*, space_id, folder_id | yes |
| `clickup.create_list_from_template` | Create a list from a template in a folder or directly in a space | — | team_id, space_id, folder_id, template_id*, name*, options | yes |
| `clickup.create_folder_from_template` | Create a folder in a space from a folder template | — | team_id, space_id*, template_id*, name*, parent_folder_id, options | yes |
| `clickup.merge_tasks` | Merge source tasks into a target task; sources are removed | — | task_id*, source_task_ids* | yes |
| `clickup.get_task_time_in_status` | Get how long a task has spent in each status | — | task_id*, team_id, custom_task_ids | no |
| `clickup.get_bulk_time_in_status` | Get time in status for up to 100 tasks | — | task_ids*, team_id, custom_task_ids | no |
| `clickup.list_folder_custom_fields` | List custom fields defined on a folder | — | space_id, folder_id*, team_id | no |
| `clickup.list_space_custom_fields` | List custom fields defined on a space | — | team_id, space_id* | no |
| `clickup.list_workspace_custom_fields` | List custom fields defined at the workspace level | — | team_id* | no |
| `clickup.list_custom_task_types` | List custom task types available in a workspace | — | team_id* | no |
| `clickup.list_comment_replies` | List threaded replies to a comment | — | comment_id* | no |
| `clickup.add_comment_reply` | Reply to a comment in its thread | — | comment_id*, comment_text*, notify_all, team_id, assignee, group_assignee | yes |
| `clickup.list_view_comments` | List comments posted in a chat view | — | view_id*, start, start_id | no |
| `clickup.add_view_comment` | Post a comment in a chat view | — | view_id*, comment_text*, notify_all | yes |
| `clickup.create_view` | Create a view on a workspace, space, folder or list | — | scope*, parent_id*, name*, type*, grouping, divide, sorting, filters, columns, team_sidebar, settings | yes |
| `clickup.get_view` | Get a view's configuration | — | view_id* | no |
| `clickup.update_view` | Rename, reconfigure or move a view | — | view_id*, name, type, parent_id, parent_type, grouping, divide, sorting, filters, columns, team_sidebar, settings | yes |
| `clickup.delete_view` | Delete a view; the tasks it shows are not affected | — | view_id* | yes |
| `clickup.list_view_tasks` | List tasks visible in a view, honoring its filters | — | view_id*, page | no |
| `clickup.get_goal` | Get a goal with its key results (targets) | — | team_id, goal_id* | no |
| `clickup.update_goal` | Update a goal's name, dates, description, color or owners | — | team_id, goal_id*, name, due_date, description, color, add_owners, remove_owners | yes |
| `clickup.delete_goal` | Delete a goal and its key results | — | team_id, goal_id* | yes |
| `clickup.create_key_result` | Add a key result (target) to a goal | — | team_id, goal_id*, name*, type*, owners, steps_start, steps_end, unit, task_ids, list_ids | yes |
| `clickup.update_key_result` | Record progress on or edit a key result | — | key_result_id*, steps_current, note, name, unit, steps_start, steps_end, team_id, owners | yes |
| `clickup.delete_key_result` | Delete a key result from its goal | — | key_result_id* | yes |
| `clickup.get_time_entry` | Get a single time entry | — | team_id*, timer_id*, include_task_tags, include_location_names | no |
| `clickup.update_time_entry` | Edit a time entry's times, description, task, tags or billable flag | — | team_id*, timer_id*, description, start, end, duration, billable, task_id, custom_task_ids, tags, tag_action | yes |
| `clickup.delete_time_entry` | Delete a time entry, removing its tracked time from the task | — | team_id*, timer_id* | yes |
| `clickup.get_time_entry_history` | List changes made to a time entry | — | team_id*, timer_id* | no |
| `clickup.get_running_time_entry` | Get the currently running timer for you or another user | — | team_id*, assignee | no |
| `clickup.start_time_entry` | Start a timer for the authenticated user | — | team_id*, task_id, custom_task_ids, description, billable, tags | yes |
| `clickup.stop_time_entry` | Stop the authenticated user's running timer | — | team_id* | yes |
| `clickup.list_time_entry_tags` | List all tags used on time entries in a workspace | — | team_id* | no |
| `clickup.add_time_entry_tags` | Add tags to one or more time entries | — | team_id*, time_entry_ids*, tags* | yes |
| `clickup.remove_time_entry_tags` | Remove tags from one or more time entries | — | team_id*, time_entry_ids*, tags* | yes |
| `clickup.rename_time_entry_tag` | Rename or recolor a time entry tag across the workspace | — | team_id*, name*, new_name*, tag_bg*, tag_fg* | yes |
| `clickup.get_workspace_seats` | Get used and available member and guest seats | — | team_id* | no |
| `clickup.get_workspace_plan` | Get the workspace's current billing plan | — | team_id* | no |
| `clickup.list_custom_roles` | List custom roles with their IDs, optionally with the members holding each | — | team_id*, include_members | no |
| `clickup.invite_workspace_user` | Invite a user to the workspace by email (Enterprise plan) | — | team_id*, email*, admin, custom_role_id | yes |
| `clickup.get_workspace_user` | Get a workspace member's role and profile (Enterprise plan) | — | team_id*, user_id*, include_shared | no |
| `clickup.update_workspace_user` | Set a member's name, admin flag and custom role; ClickUp needs all three (Enterprise plan) | — | team_id*, user_id*, username*, admin*, custom_role_id* | yes |
| `clickup.remove_workspace_user` | Remove a user from the workspace (Enterprise plan) | — | team_id*, user_id* | yes |
| `clickup.invite_guest` | Invite a guest to the workspace by email (Enterprise plan) | — | team_id*, email*, can_edit_tags, can_see_time_spent, can_see_time_estimated, can_create_views, can_see_points_estimated, custom_role_id | yes |
| `clickup.get_guest` | Get a guest's permissions and shared items (Enterprise plan) | — | team_id*, guest_id* | no |
| `clickup.update_guest` | Change a guest's permissions or custom role (Enterprise plan) | — | team_id*, guest_id*, can_edit_tags, can_see_time_spent, can_see_time_estimated, can_create_views, can_see_points_estimated, custom_role_id | yes |
| `clickup.remove_guest` | Remove a guest from the workspace (Enterprise plan) | — | team_id*, guest_id* | yes |
| `clickup.add_guest_to_task` | Share a task with a guest (Enterprise plan) | — | task_id*, guest_id*, permission_level*, include_shared, team_id, custom_task_ids | yes |
| `clickup.remove_guest_from_task` | Revoke a guest's access to a task (Enterprise plan) | — | task_id*, guest_id*, include_shared, team_id, custom_task_ids | yes |
| `clickup.add_guest_to_list` | Share a list with a guest (Enterprise plan) | — | list_id*, guest_id*, permission_level*, include_shared, team_id, space_id, folder_id | yes |
| `clickup.remove_guest_from_list` | Revoke a guest's access to a list (Enterprise plan) | — | list_id*, guest_id*, include_shared, team_id, space_id, folder_id | yes |
| `clickup.add_guest_to_folder` | Share a folder with a guest (Enterprise plan) | — | folder_id*, guest_id*, permission_level*, include_shared, team_id, space_id | yes |
| `clickup.remove_guest_from_folder` | Revoke a guest's access to a folder (Enterprise plan) | — | folder_id*, guest_id*, include_shared, team_id, space_id | yes |
| `clickup.list_user_groups` | List user groups with their handles and members | — | team_id*, group_ids | no |
| `clickup.create_user_group` | Create a user group with a name, optional @handle and member list | — | team_id*, name*, handle, members | yes |
| `clickup.update_user_group` | Rename a user group or change its members | — | team_id, group_id*, name, handle, add_members, remove_members | yes |
| `clickup.delete_user_group` | Delete a user group; its members stay in the workspace | — | team_id, group_id* | yes |
| `clickup.update_webhook` | Change a webhook's endpoint, events or active status | — | team_id, webhook_id*, endpoint, events, status | yes |
| `clickup.move_task_home_list` | Move a task to a new home list | — | team_id*, task_id*, list_id*, move_custom_fields, custom_fields_to_move, status_mappings, space_id, folder_id | yes |
| `clickup.update_time_estimates_by_user` | Set time estimates for some assignees on a task | — | team_id*, task_id*, estimates* | yes |
| `clickup.replace_time_estimates_by_user` | Replace all per-assignee time estimates on a task | — | team_id*, task_id*, estimates* | yes |
| `clickup.update_object_access` | Change privacy and sharing of a task, list, doc or other item | — | team_id*, object_type*, object_id*, private, entries | yes |
| `clickup.list_attachments` | List attachments on a task or File custom field | — | team_id*, entity_type, entity_id*, cursor, limit | no |
| `clickup.upload_attachment` | Upload a small file (up to 10 MB) to a task or File custom field | — | team_id*, entity_type, entity_id*, filename*, content_base64*, content_type | yes |
| `clickup.query_audit_logs` | Query workspace audit logs (Enterprise plan, workspace owner) | — | team_id*, applicability, user_ids, user_emails, event_type, event_status, start_time, end_time, page_rows, page_timestamp, page_direction | no |
| `clickup.list_chat_channels` | List chat channels and direct messages in a workspace | — | team_id*, cursor, limit, description_format, is_follower, include_closed, with_message_since, channel_types | no |
| `clickup.create_chat_channel` | Create a chat channel, or return the one with that name | — | team_id*, name*, description, topic, visibility, user_ids | yes |
| `clickup.create_location_chat_channel` | Create or return the chat channel on a space, folder or list | — | team_id*, location_type*, location_id*, description, topic, visibility, user_ids | yes |
| `clickup.create_direct_message` | Open a direct message with up to 15 users, or return the existing one | — | team_id*, user_ids | yes |
| `clickup.get_chat_channel` | Get a chat channel's name, topic, visibility, parent location and counts | — | team_id*, channel_id*, description_format | no |
| `clickup.update_chat_channel` | Rename, move or change a chat channel's details | — | team_id*, channel_id*, name, description, topic, visibility, location_type, location_id, content_format | yes |
| `clickup.delete_chat_channel` | Delete a chat channel, whether tied to a location or not | — | team_id*, channel_id* | yes |
| `clickup.list_chat_channel_followers` | List followers of a chat channel | — | team_id*, channel_id*, cursor, limit | no |
| `clickup.list_chat_channel_members` | List members of a chat channel | — | team_id*, channel_id*, cursor, limit | no |
| `clickup.list_chat_messages` | List top-level messages in a chat channel, newest first | — | team_id*, channel_id*, cursor, limit, content_format | no |
| `clickup.send_chat_message` | Send a message or post to a chat channel | — | team_id*, channel_id*, content*, content_format, type, post_title, post_subtype_id, assignee, group_assignee, followers | yes |
| `clickup.update_chat_message` | Edit, reassign or resolve a chat message | — | team_id*, message_id*, content, content_format, assignee, group_assignee, resolved, post_title, post_subtype_id | yes |
| `clickup.delete_chat_message` | Permanently delete a chat message from its channel | — | team_id*, message_id* | yes |
| `clickup.list_chat_message_reactions` | List reactions on a chat message | — | team_id*, message_id*, cursor, limit | no |
| `clickup.add_chat_message_reaction` | React to a chat message with an emoji | — | team_id*, message_id*, reaction* | yes |
| `clickup.delete_chat_message_reaction` | Remove your emoji reaction from a chat message | — | team_id*, message_id*, reaction* | yes |
| `clickup.list_chat_message_replies` | List replies in a chat message thread | — | team_id*, message_id*, cursor, limit, content_format | no |
| `clickup.send_chat_reply` | Reply in a chat message thread | — | team_id*, message_id*, content*, content_format, type, post_title, post_subtype_id, assignee, group_assignee, followers | yes |
| `clickup.list_chat_message_tagged_users` | List users @mentioned in a chat message | — | team_id*, message_id*, cursor, limit | no |
| `clickup.list_post_subtypes` | List post subtype IDs (Announcement, Discussion, Idea, Update) | — | team_id*, comment_type | no |
| `clickup.search_docs` | Find Docs you can access, filtered by parent, creator or archived state | — | team_id*, id, creator, parent_id, parent_type, deleted, archived, cursor, limit | no |
| `clickup.create_doc` | Create a Doc in a space, folder, list or the workspace, with visibility | — | team_id*, name*, parent_id, parent_type, visibility, create_page | yes |
| `clickup.get_doc` | Get a Doc's details | — | team_id*, doc_id* | no |
| `clickup.get_doc_page_listing` | Get a Doc's page tree without page content | — | team_id*, doc_id*, max_page_depth | no |
| `clickup.list_doc_pages` | List a Doc's pages with their content | — | team_id*, doc_id*, max_page_depth, content_format | no |
| `clickup.create_doc_page` | Add a page to a Doc | — | team_id*, doc_id*, name*, parent_page_id, sub_title, content, content_format | yes |
| `clickup.get_doc_page` | Get one Doc page with its content | — | team_id*, doc_id*, page_id*, content_format | no |
| `clickup.update_doc_page` | Rename a Doc page or replace, append or prepend its content | — | team_id*, doc_id*, page_id*, name, sub_title, content, content_edit_mode, content_format | yes |

\* required

Resolver bindings: `team_id` ← list_workspaces; `space_id` ← list_spaces (depends on team_id); `folder_id` ← list_folders (depends on space_id); `list_id` ← list_lists (depends on folder_id, also accepts space_id via from-args); `assignee_id`/`watcher_id` ← list_workspace_members. Also bound to team_id: `goal_id` ← list_goals; `timer_id` ← list_time_entries; `group_id` ← list_user_groups; `custom_role_id` ← list_custom_roles; `webhook_id` (update_webhook) ← list_webhooks; `template_id` ← list_task_templates / list_list_templates / list_folder_templates. v3: `channel_id` ← list_chat_channels and `doc_id` ← search_docs (both depend on team_id); `page_id`/`parent_page_id` ← get_doc_page_listing (depends on doc_id). Chat `message_id` stays runtime.

## Scope options

OAuth scope parameter is unused. Single scope option with empty string covers all capabilities:

| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `` (empty) | Access ClickUp workspaces you select during install | all | on |

Capability-level deny is the permissioning lever — particularly for `create_task`, `update_task`, `delete_task`, `add_comment`.

## Verify method

**Probe:** `clickup.get_authorized_user` (`GET https://api.clickup.com/api/v2/user`). Exposed as a tool capability and reused as the verify hook — returns the authenticated user record.

**Credentials exercised:** the OAuth2 access token (or Personal API Token) in `Authorization:` (ClickUp uses a raw token, NOT `Bearer <token>` — common adapter pitfall). Standard `FlowGenericOAuth2` refresh runs before verify for OAuth credentials.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; ClickUp returns `X-RateLimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **OAuth scope is non-functional.** ClickUp's authorize endpoint ignores `scope` and instead asks the user to pick workspaces at install. The connector ships an empty-scope option to satisfy the generic OAuth builder.
- **Auth header switches by token shape.** PATs (`pk_...`) go in `Authorization: <token>` raw; OAuth tokens go in `Authorization: Bearer <token>`. Adapter inspects `token_type` or the `pk_` prefix.
- **Dates are epoch milliseconds, not ISO.** `due_date`, `start_date` are integers. Pair with `due_date_time: true` to mark them as having a time component.
- **Priorities are 1-4 (urgent..low).** Inverse of most providers' "1 is highest" — already 1=urgent here so it aligns; just call out the meaning.
- **Statuses are per-list strings.** Pass the human-readable status name (must match a status on the list). No enum-from binding because statuses are list-scoped and not enumerated by an existing capability.
- **`list_id` depends on `folder_id` OR `space_id`.** The resolver's `x-enum-depends-on` only declares `folder_id`; folderless-list flows need to pass `space_id` directly. Documented as a known schema-expression limit.
- **`custom_task_ids` mode** lets you address tasks by their human-readable custom ID instead of UUID. Requires `team_id`. The connector surfaces it on get/update/delete/add_comment.
- **Pagination is zero-indexed `page` integer**, ~100 tasks per page. Stop when an empty page is returned.
- **Tags must exist on the space before assignment.** Schema accepts tag names; the API rejects unknown names.
- **Assignees are integer user IDs.** Distinct from most providers' string GIDs/UUIDs.
- **`update_workspace_user` sends a full body.** ClickUp requires `username`, `admin` and `custom_role_id` together, so pass the current values for fields you keep.
- **`update/replace_time_estimates_by_user` take at most 10 estimates** per call, the ClickUp v3 limit.
- **Enterprise-only endpoints.** Workspace user and guest management (`invite_workspace_user`, `*_guest*`) work with the same OAuth token but ClickUp rejects them unless the workspace is on the Enterprise plan.
- **Webhook secrets are scrubbed** from `list_webhooks` and `update_webhook` responses. `create_webhook` still returns the secret once so the receiver can verify signatures.
- **API v3 uses `team_id` as `workspace_id`.** v3 capabilities take the same `team_id` as v2 and place it in `/api/v3/workspaces/{team_id}`. List endpoints use cursor pagination: pass the returned `next_cursor` as `cursor`.
- **Chat endpoints are marked experimental by ClickUp** and may change. `create_chat_channel`, `create_location_chat_channel` and `create_direct_message` return the existing channel when one already matches.
- **`upload_attachment` sends multipart/form-data** decoded from `content_base64`, capped at 10 MB to fit the JSON contract. Larger files are out of scope.
- **`update_object_access` may incur charges** when sharing adds paid seats. `object_type` is limited to shareable items (task, list, folder, space, view, doc, page, dashboard, goal, goalFolder, whiteboard, customField, form).
- **Audit logs are Enterprise-only** and only the workspace owner can query them.
- **Path segments are percent-escaped in every capability.** IDs and names placed in URL paths cannot add path segments; `.` and `..` are rejected.
- **Not covered:** the OAuth token exchange (`POST /oauth/token`, owned by the platform) and the legacy `/task/{id}/time` tracking endpoints (deprecated in favour of `time_entries`). Also skipped on v3: the `reactions` and `triaged_*` fields on message create (reactions are added with `add_chat_message_reaction`; triage fields are undocumented).

