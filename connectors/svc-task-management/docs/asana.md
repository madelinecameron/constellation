# Asana Connector Spec

**Provider ID:** `asana`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Asana workspaces, projects, sections, and tasks. Read workspace structure, list and inspect tasks in projects, create/update/complete tasks (including subtasks), and add story-style comments. Custom-field writes are free-form per task type.

## Provider config

```go
"asana": {
    ID:              "asana",
    DisplayName:     "Asana",
    Description:     "Manage Asana workspaces, projects, sections, and tasks",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://app.asana.com/-/oauth_authorize",
    TokenURL:        "https://app.asana.com/-/oauth_token",
    ClientIDEnv:     "ASANA_CLIENT_ID",
    ClientSecretEnv: "ASANA_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

OAuth2 with PKCE-style code flow. The operator registers an Asana OAuth app at <https://app.asana.com/0/my-apps>:

1. Create an OAuth app under "My apps" > "Create new app".
2. Add redirect URI: `{host}/v1/integrations/asana/connect/callback`.
3. Copy the Client ID and Client Secret into `ASANA_CLIENT_ID` / `ASANA_CLIENT_SECRET`.
4. Asana scopes use `<resource>:<action>` form (`workspaces:read`, `projects:read`, `tasks:read`, `tasks:write`, `tasks:delete`, `stories:read`, ...). The connector sends only the scopes mapped to capabilities the user grants. Each capability declares the scope Asana's OpenAPI spec lists for its endpoint; endpoints that have no granular scope (sections, memberships, goals writes, status updates, and others) declare `default`, Asana's full-access scope. The OAuth app must have granular scopes enabled for anything other than `default` to be requested.

Personal Access Tokens (`Authorization: Bearer <pat>`) work identically against the same API surface if a no-OAuth path is needed later.

## Capabilities

API base: `https://app.asana.com/api/1.0`. Pagination via `offset` token in `next_page.offset`; `limit` capped at 100.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `asana.get_me` | Get authenticated user | `users:read` | — | no |
| `asana.list_workspaces` | List workspaces the authenticated user belongs to | `workspaces:read` | opt_fields | no |
| `asana.list_users` | List users in a workspace or team | `users:read` | workspace_gid or team_gid, opt_fields | no |
| `asana.list_teams` | List teams in a workspace | `teams:read` | workspace_gid*, opt_fields | no |
| `asana.get_user` | Get a user's profile | `users:read` | workspace_gid, user_gid* | no |
| `asana.update_user` | Update a user's name or workspace-level custom field values | `default` | workspace_gid*, user_gid*, name, custom_fields | yes |
| `asana.list_user_favorites` | List a user's favorited projects, tags, portfolios, or other items | `users:read` | workspace_gid*, user_gid*, resource_type* | no |
| `asana.get_workspace` | Get a workspace or organization | `workspaces:read` | workspace_gid* | no |
| `asana.update_workspace` | Rename a workspace | `default` | workspace_gid*, name* | yes |
| `asana.add_user_to_workspace` | Invite or add a user to a workspace or organization | `default` | workspace_gid*, user* | yes |
| `asana.remove_user_from_workspace` | Remove a user from a workspace or organization (admins only) | `default` | workspace_gid*, user* | yes |
| `asana.typeahead` | Quick name search for tasks, projects, users, tags, and more | `workspaces.typeahead:read` | workspace_gid*, resource_type*, query, count | no |
| `asana.get_team` | Team details: name, description, organization, visibility, and edit settings | `teams:read` | workspace_gid, team_gid* | no |
| `asana.list_user_teams` | List the teams a user belongs to in an organization | `teams:read` | workspace_gid*, user_gid* | no |
| `asana.create_team` | Create a team in an organization | `default` | workspace_gid*, name*, description, html_description, visibility, edit_team_name_or_description_access_level, edit_team_visibility_or_trash_team_access_level, member_invite_management_access_level, guest_invite_management_access_level, join_request_management_access_level, team_member_removal_access_level, team_content_management_access_level, endorsed | yes |
| `asana.update_team` | Update a team's name, description, visibility, or permissions | `default` | workspace_gid, team_gid*, name, description, html_description, visibility, edit_team_name_or_description_access_level, edit_team_visibility_or_trash_team_access_level, member_invite_management_access_level, guest_invite_management_access_level, join_request_management_access_level, team_member_removal_access_level, team_content_management_access_level, endorsed | yes |
| `asana.add_user_to_team` | Make a user a team member; returns the new team membership | `default` | workspace_gid, team_gid*, user* | yes |
| `asana.remove_user_from_team` | Take a user out of a team so they lose team project access | `default` | workspace_gid, team_gid*, user* | yes |
| `asana.list_team_memberships` | List memberships of a team, or a user's team memberships | `team_memberships:read` | workspace_gid, team_gid, user_gid | no |
| `asana.get_team_membership` | Team membership details: user, team, and whether they are guest or admin | `team_memberships:read` | team_membership_gid* | no |
| `asana.list_workspace_memberships` | List memberships of a workspace, or a user's workspace memberships | `default` | workspace_gid, user_gid | no |
| `asana.get_workspace_membership` | Workspace membership details: user, role flags, and active status | `default` | workspace_membership_gid* | no |
| `asana.list_projects` | List projects in a workspace (filterable by team, archived) | `projects:read` | workspace_gid*, team_gid, archived, opt_fields | no |
| `asana.get_project` | Detailed project metadata, with `opt_fields` expansion | `projects:read` | project_gid*, opt_fields | no |
| `asana.create_project` | Create a project in a workspace or team | `projects:write` | workspace_gid*, team_gid, name*, notes, color, public, html_notes, owner_gid, start_on, due_on, privacy_setting, default_view, icon, custom_fields | yes |
| `asana.update_project` | Update project fields | `projects:write` | project_gid*, name, notes, archived, color, due_date, html_notes, owner_gid, start_on, due_on, privacy_setting, default_view, icon, custom_fields | yes |
| `asana.delete_project` | Remove a project from the workspace for every member | `projects:delete` | workspace_gid, project_gid* | yes |
| `asana.duplicate_project` | Asynchronously duplicate a project | `projects:write` | workspace_gid, project_gid*, name*, include, team_gid, schedule_dates | yes |
| `asana.get_project_task_counts` | Get task and milestone counts for a project | `projects:read` | workspace_gid, project_gid* | no |
| `asana.add_project_members` | Add users as members of a project | `default` | workspace_gid, project_gid*, members* | yes |
| `asana.remove_project_members` | Revoke project access for users; their tasks stay in the project | `default` | workspace_gid, project_gid*, members* | yes |
| `asana.add_project_followers` | Add followers to a project (they become members and get updates) | `default` | workspace_gid, project_gid*, followers* | yes |
| `asana.remove_project_followers` | Stop users getting notifications for project updates | `default` | workspace_gid, project_gid*, followers* | yes |
| `asana.add_custom_field_to_project` | Attach a workspace custom field to a project | `projects:write` | workspace_gid, project_gid*, custom_field_gid*, is_important, insert_before, insert_after | yes |
| `asana.remove_custom_field_from_project` | Detach a custom field from a project | `projects:write` | workspace_gid, project_gid*, custom_field_gid* | yes |
| `asana.list_project_memberships` | List who has access to a project and at what level | `default` | workspace_gid, project_gid*, user_gid | no |
| `asana.get_project_membership` | Get a single project membership | `default` | project_membership_gid* | no |
| `asana.save_project_as_template` | Asynchronously save a project as a project template | `default` | workspace_gid, project_gid*, name*, team_gid, public | yes |
| `asana.list_project_templates` | List project templates in a workspace or team | `project_templates:read` | workspace_gid, team_gid | no |
| `asana.get_project_template` | Get a project template, including its date and role placeholders | `project_templates:read` | workspace_gid, project_template_gid* | no |
| `asana.delete_project_template` | Permanently delete a project template; existing projects stay | `default` | workspace_gid, project_template_gid* | yes |
| `asana.instantiate_project_template` | Asynchronously create a project from a template; returns a job | `projects:write` | workspace_gid, project_template_gid*, name*, team_gid, privacy_setting, is_strict, requested_dates, requested_roles | yes |
| `asana.get_project_brief` | Get a project brief (overview document) | `default` | project_brief_gid* | no |
| `asana.create_project_brief` | Create the brief (overview document) for a project | `default` | workspace_gid, project_gid*, title, text, html_text | yes |
| `asana.update_project_brief` | Change the title or rich-text body of a project's overview brief | `default` | project_brief_gid*, title, text, html_text | yes |
| `asana.delete_project_brief` | Remove the overview brief from a project | `default` | project_brief_gid* | yes |
| `asana.list_status_updates` | List status updates posted on a project, portfolio, or goal | `default` | parent_gid*, created_since | no |
| `asana.get_status_update` | Status update details: title, body, status type, author, and parent | `default` | status_update_gid* | no |
| `asana.create_status_update` | Post a status update on a project, portfolio, or goal | `default` | parent_gid*, status_type*, title, text*, html_text | yes |
| `asana.delete_status_update` | Permanently remove a posted status update | `default` | status_update_gid* | yes |
| `asana.list_task_templates` | List task templates in a project | `task_templates:read` | workspace_gid, project_gid* | no |
| `asana.get_task_template` | Task template details: name, project, and the task it creates | `task_templates:read` | workspace_gid, project_gid, task_template_gid* | no |
| `asana.delete_task_template` | Permanently delete a task template; tasks made from it stay | `default` | workspace_gid, project_gid, task_template_gid* | yes |
| `asana.instantiate_task_template` | Asynchronously create a task from a template; returns a job | `default` | workspace_gid, project_gid, task_template_gid*, name | yes |
| `asana.list_sections` | List sections in a project | `default` | project_gid* | no |
| `asana.create_section` | Create a section in a project | `default` | workspace_gid, project_gid*, name*, insert_before, insert_after | yes |
| `asana.update_section` | Rename or reorder a section | `default` | workspace_gid, project_gid, section_gid*, name | yes |
| `asana.delete_section` | Remove an empty section; Asana refuses if it still holds tasks | `default` | workspace_gid, project_gid, section_gid* | yes |
| `asana.get_section` | Section details: name, project, and creation time | `default` | workspace_gid, project_gid, section_gid* | no |
| `asana.insert_section` | Reorder a section before or after another section in a project | `default` | workspace_gid, project_gid*, section_gid*, before_section_gid, after_section_gid | yes |
| `asana.move_task_to_section` | Move a task into a section | `tasks:write` | workspace_gid, project_gid, section_gid*, task_gid*, insert_before, insert_after | yes |
| `asana.list_tasks` | List tasks in a project or section, with completed_since filter | `tasks:read` | one of section_gid, tag_gid, user_task_list_gid, project_gid, or assignee_gid+workspace_gid; completed_since (not with tag_gid), modified_since and custom_type (assignee only), opt_fields | no |
| `asana.search_tasks` | Workspace task search with rich filter parameters | `tasks:read` | workspace_gid*, text, assignee.any, projects.any, tags.any, completed, due_on, modified_on, opt_fields | no |
| `asana.get_task` | Detailed task with `opt_fields` expansion | `tasks:read` | task_gid*, opt_fields | no |
| `asana.list_subtasks` | List subtasks of a task | `tasks:read` | task_gid*, opt_fields | no |
| `asana.create_task` | Create task; attach to project(s) or workspace; supports subtasks, followers, tags, custom_fields | `tasks:write` | name*, workspace_gid or projects, notes/html_notes, assignee_gid, due_on, due_at, start_at, followers, tags, parent_gid, custom_fields, resource_subtype, approval_status, assignee_section_gid | yes |
| `asana.update_task` | Update name, notes, dates, assignee, completion, custom_fields | `tasks:write` | workspace_gid, task_gid*, name, notes, html_notes, due_on, due_at, start_on, start_at, resource_subtype, approval_status, assignee_section_gid, assignee_gid, completed, custom_fields | yes |
| `asana.delete_task` | Delete a task and its subtasks; recoverable in Asana for 30 days | `tasks:delete` | task_gid* | yes |
| `asana.complete_task` | Mark task complete or incomplete | `tasks:write` | task_gid*, completed | yes |
| `asana.add_followers` | Add followers (watchers) to a task | `tasks:write` | task_gid*, followers* | yes |
| `asana.remove_followers` | Remove followers from a task | `tasks:write` | task_gid*, followers* | yes |
| `asana.add_dependencies` | Mark tasks as dependencies of a task | `tasks:write` | task_gid*, dependencies* | yes |
| `asana.set_parent` | Set parent task (turn into subtask) | `tasks:write` | task_gid*, parent_gid | yes |
| `asana.add_project` | Add task to a project | `tasks:write` | workspace_gid, task_gid*, project_gid*, section_gid, insert_before, insert_after | yes |
| `asana.remove_project` | Remove task from a project | `tasks:write` | workspace_gid, task_gid*, project_gid* | yes |
| `asana.add_tag_to_task` | Attach an existing tag to a task | `tasks:write` | workspace_gid, task_gid*, tag_gid* | yes |
| `asana.remove_tag_from_task` | Untag a task | `tasks:write` | workspace_gid, task_gid*, tag_gid* | yes |
| `asana.list_dependencies` | List tasks that a task depends on (blocked by) | `tasks:read` | task_gid* | no |
| `asana.list_dependents` | List tasks that depend on (are blocked by) a task | `tasks:read` | task_gid* | no |
| `asana.remove_dependencies` | Unlink tasks that a task depends on | `tasks:write` | task_gid*, dependencies* | yes |
| `asana.add_dependents` | Mark tasks as blocked by a task | `tasks:write` | task_gid*, dependents* | yes |
| `asana.remove_dependents` | Unlink tasks that are blocked by a task | `tasks:write` | task_gid*, dependents* | yes |
| `asana.duplicate_task` | Asynchronously duplicate a task; returns a job to poll with get_job | `tasks:write` | task_gid*, name*, include | yes |
| `asana.create_subtask` | Create a subtask under an existing task | `tasks:write` | workspace_gid, task_gid*, name*, notes, html_notes, due_on, due_at, start_on, assignee_gid, followers, resource_subtype | yes |
| `asana.get_task_by_custom_id` | Look up a task by its custom ID (e.g. ENG-123) | `tasks:read` | workspace_gid*, custom_id* | no |
| `asana.list_task_projects` | List the projects a task belongs to | `projects:read` | task_gid*, include_inherited_projects | no |
| `asana.list_task_tags` | Tags attached to a task, with names and colors | `tags:read` | task_gid* | no |
| `asana.get_user_task_list` | Get a user's My Tasks list (by list GID, or by user and workspace) | `tasks:read` | workspace_gid, user_gid, user_task_list_gid | no |
| `asana.list_stories` | List comments and audit stories on a task | `stories:read` | task_gid*, opt_fields | no |
| `asana.add_comment` | Add a story (text or html_text) to a task | `stories:write` | task_gid*, text or html_text* | yes |
| `asana.delete_story` | Delete a comment story | `stories:delete` | story_gid*, confirm | yes |
| `asana.get_story` | Get a single comment or activity story | `stories:read` | story_gid* | no |
| `asana.update_story` | Edit, pin, or sticker a comment you wrote | `stories:write` | story_gid*, text, html_text, is_pinned, sticker_name | yes |
| `asana.list_tags` | List tags in a workspace | `tags:read` | workspace_gid* | no |
| `asana.create_tag` | Make a new workspace tag with an optional color | `tags:write` | workspace_gid*, name*, color | yes |
| `asana.get_tag` | Tag details: name, color, notes, followers, and workspace | `tags:read` | workspace_gid, tag_gid* | no |
| `asana.update_tag` | Rename, recolor, or describe a tag | `tags:write` | workspace_gid, tag_gid*, name, color, notes | yes |
| `asana.delete_tag` | Delete a tag (removes it from every task) | `default` | workspace_gid, tag_gid* | yes |
| `asana.list_custom_fields` | List custom field definitions in a workspace | `custom_fields:read` | workspace_gid or project_gid (project_gid also needs `projects:read`; prefer `list_project_custom_field_settings`) | no |
| `asana.list_project_custom_field_settings` | List the custom fields on a project, with their settings | `projects:read` | workspace_gid, project_gid* | no |
| `asana.get_custom_field` | Get a custom field definition, including its enum options | `custom_fields:read` | workspace_gid, custom_field_gid* | no |
| `asana.create_custom_field` | Create a custom field in a workspace | `custom_fields:write` | workspace_gid*, resource_subtype*, name*, description, precision, format, currency_code, custom_label, custom_label_position, has_notifications_enabled, input_restrictions, id_prefix, enum_options | yes |
| `asana.update_custom_field` | Update a custom field definition (type cannot change) | `custom_fields:write` | workspace_gid, custom_field_gid*, name, description, precision, format, currency_code, custom_label, custom_label_position, has_notifications_enabled, input_restrictions, id_prefix | yes |
| `asana.delete_custom_field` | Delete a custom field and its values everywhere it is used | `default` | workspace_gid, custom_field_gid* | yes |
| `asana.create_enum_option` | Add an option to an enum or multi_enum custom field | `custom_fields:write` | workspace_gid, custom_field_gid*, name*, color, enabled, insert_before, insert_after | yes |
| `asana.insert_enum_option` | Reorder an enum option within its custom field | `custom_fields:write` | workspace_gid, custom_field_gid*, enum_option_gid*, before_enum_option_gid, after_enum_option_gid | yes |
| `asana.update_enum_option` | Rename, recolor, enable, or disable an enum option | `custom_fields:write` | enum_option_gid*, name, color, enabled | yes |
| `asana.list_team_custom_field_settings` | List custom fields attached to a team | `teams:read` | workspace_gid, team_gid* | no |
| `asana.list_portfolios` | List portfolios you own in a workspace | `portfolios:read` | workspace_gid*, owner_gid | no |
| `asana.get_portfolio` | Portfolio details: owner, members, color, dates, and custom fields | `portfolios:read` | workspace_gid, portfolio_gid* | no |
| `asana.create_portfolio` | Start a new portfolio in a workspace to group projects | `portfolios:write` | workspace_gid*, name*, color, public, start_on, due_on, default_access_level | yes |
| `asana.update_portfolio` | Update a portfolio's name, color, dates, sharing, or field values | `portfolios:write` | workspace_gid, portfolio_gid*, name, color, public, start_on, due_on, default_access_level, archived, custom_fields | yes |
| `asana.delete_portfolio` | Delete a portfolio (its projects are kept) | `default` | workspace_gid, portfolio_gid* | yes |
| `asana.duplicate_portfolio` | Asynchronously duplicate a portfolio; returns a job | `portfolios:write` | workspace_gid, portfolio_gid*, name*, include | yes |
| `asana.list_portfolio_items` | List the projects and portfolios inside a portfolio | `portfolios:read` | workspace_gid, portfolio_gid* | no |
| `asana.add_portfolio_item` | Add a project or portfolio to a portfolio | `portfolios:write` | workspace_gid, portfolio_gid*, item_gid*, insert_before, insert_after | yes |
| `asana.remove_portfolio_item` | Remove a project or portfolio from a portfolio | `portfolios:write` | workspace_gid, portfolio_gid*, item_gid* | yes |
| `asana.add_portfolio_members` | Share a portfolio with users | `default` | workspace_gid, portfolio_gid*, members* | yes |
| `asana.remove_portfolio_members` | Remove users from a portfolio | `default` | workspace_gid, portfolio_gid*, members* | yes |
| `asana.add_custom_field_to_portfolio` | Attach a custom field to a portfolio | `portfolios:write` | workspace_gid, portfolio_gid*, custom_field_gid*, is_important, insert_before, insert_after | yes |
| `asana.remove_custom_field_from_portfolio` | Detach a custom field from a portfolio | `portfolios:write` | workspace_gid, portfolio_gid*, custom_field_gid* | yes |
| `asana.list_portfolio_custom_field_settings` | List custom fields attached to a portfolio | `portfolios:read` | workspace_gid, portfolio_gid* | no |
| `asana.list_portfolio_memberships` | List who can access a portfolio, or a user's portfolio memberships | `default` | workspace_gid, portfolio_gid, user_gid | no |
| `asana.get_portfolio_membership` | Portfolio membership details: user, portfolio, and access level | `default` | portfolio_membership_gid* | no |
| `asana.list_goals` | List goals in a workspace, team, portfolio, project, or task | `goals:read` | workspace_gid, team_gid, portfolio_gid, project_gid, task_gid, is_workspace_level, time_period_gids | no |
| `asana.get_goal` | Goal details: owner, metric, status, time period, and followers | `goals:read` | workspace_gid, goal_gid* | no |
| `asana.create_goal` | Set a new goal with owner, time period, and team or workspace | `default` | workspace_gid*, name*, notes, html_notes, due_on, start_on, is_workspace_level, team_gid, time_period_gid, owner_gid, followers | yes |
| `asana.update_goal` | Update a goal's details, status, or custom field values | `default` | workspace_gid, goal_gid*, name, notes, html_notes, due_on, start_on, is_workspace_level, team_gid, time_period_gid, owner_gid, status, custom_fields | yes |
| `asana.delete_goal` | Remove a goal from the workspace for every member | `default` | workspace_gid, goal_gid* | yes |
| `asana.list_parent_goals` | List the goals that a goal supports | `goals:read` | workspace_gid, goal_gid* | no |
| `asana.set_goal_metric` | Define how a goal's progress is measured | `default` | workspace_gid, goal_gid*, unit, precision, currency_code, initial_number_value, target_number_value, current_number_value, progress_source, is_custom_weight | yes |
| `asana.update_goal_metric_value` | Record a new current value on a goal's metric | `default` | workspace_gid, goal_gid*, current_number_value* | yes |
| `asana.add_goal_followers` | Subscribe users to notifications about a goal's progress | `default` | workspace_gid, goal_gid*, followers* | yes |
| `asana.remove_goal_followers` | Stop users getting notifications about a goal | `default` | workspace_gid, goal_gid*, followers* | yes |
| `asana.add_custom_field_to_goal` | Attach a custom field to a goal | `goals:write` | workspace_gid, goal_gid*, custom_field_gid*, is_important, insert_before, insert_after | yes |
| `asana.remove_custom_field_from_goal` | Detach a custom field from a goal | `goals:write` | workspace_gid, goal_gid*, custom_field_gid* | yes |
| `asana.list_goal_custom_field_settings` | List custom fields attached to a goal | `goals:read` | workspace_gid, goal_gid* | no |
| `asana.list_goal_relationships` | List the subgoals, projects, and portfolios supporting a goal | `default` | workspace_gid, goal_gid*, resource_subtype | no |
| `asana.get_goal_relationship` | How a project, portfolio, or subgoal supports a goal, with its weight | `default` | goal_relationship_gid* | no |
| `asana.update_goal_relationship` | Change how much a supporting item contributes to a goal | `default` | goal_relationship_gid*, contribution_weight* | yes |
| `asana.add_goal_supporting_relationship` | Link a subgoal, project, task, or portfolio as supporting a goal | `default` | workspace_gid, goal_gid*, supporting_resource_gid*, contribution_weight, insert_before, insert_after | yes |
| `asana.remove_goal_supporting_relationship` | Unlink a supporting item from a goal | `default` | workspace_gid, goal_gid*, supporting_resource_gid* | yes |
| `asana.list_goal_stories` | List comments and activity on a goal | `stories:read` | workspace_gid, goal_gid* | no |
| `asana.add_goal_comment` | Post a comment in a goal's activity feed | `stories:write` | workspace_gid, goal_gid*, text, html_text, is_pinned | yes |
| `asana.list_time_periods` | List goal time periods (quarters, halves, years) in a workspace | `default` | workspace_gid*, start_on, end_on | no |
| `asana.get_time_period` | Get a goal time period | `default` | workspace_gid, time_period_gid* | no |
| `asana.list_time_tracking_entries` | List logged time entries, filtered by task, project, user, or dates | `time_tracking_entries:read` | workspace_gid, task_gid, attributable_to_gid, portfolio_gid, user_gid, assignee_gid, entered_on_start_date, entered_on_end_date, timesheet_approval_status_gid | no |
| `asana.get_time_tracking_entry` | Logged time details: minutes, date, task, category, and who logged it | `time_tracking_entries:read` | time_tracking_entry_gid* | no |
| `asana.create_time_tracking_entry` | Log time on a task | `default` | workspace_gid, task_gid*, duration_minutes*, entered_on, attributable_to_gid, assignee_gid, billable_status, description, category_gids | yes |
| `asana.update_time_tracking_entry` | Edit a time tracking entry | `default` | workspace_gid, time_tracking_entry_gid*, duration_minutes, entered_on, attributable_to_gid, assignee_gid, billable_status, description, category_gids | yes |
| `asana.delete_time_tracking_entry` | Remove logged time from a task | `default` | time_tracking_entry_gid* | yes |
| `asana.list_time_tracking_categories` | List time tracking categories in a workspace | `time_tracking_categories:read` | workspace_gid*, is_archived | no |
| `asana.get_time_tracking_category` | Time category details such as name and color | `time_tracking_categories:read` | workspace_gid, time_tracking_category_gid* | no |
| `asana.create_time_tracking_category` | Add a category people can tag logged time with | `time_tracking_categories:write` | workspace_gid*, name*, color | yes |
| `asana.update_time_tracking_category` | Rename, recolor, or archive a time tracking category | `time_tracking_categories:write` | workspace_gid, time_tracking_category_gid*, name, color, is_archived | yes |
| `asana.delete_time_tracking_category` | Remove a time category from a workspace | `time_tracking_categories:delete` | workspace_gid, time_tracking_category_gid* | yes |
| `asana.list_time_tracking_category_entries` | List time entries tagged with a time tracking category | `time_tracking_categories:read` | workspace_gid, time_tracking_category_gid*, start_date, end_date | no |
| `asana.list_timesheet_approval_statuses` | List timesheet approval statuses in a workspace | `timesheet_approval_statuses:read` | workspace_gid*, user_gid, from_date, to_date, approval_statuses | no |
| `asana.get_timesheet_approval_status` | One user's timesheet: approval state, start and end dates, and user | `timesheet_approval_statuses:read` | timesheet_approval_status_gid* | no |
| `asana.create_timesheet_approval_status` | Start a timesheet for a user and week | `timesheet_approval_statuses:write` | workspace_gid*, user_gid*, start_date*, end_date* | yes |
| `asana.update_timesheet_approval_status` | Submit, approve, reject, or reopen a timesheet | `timesheet_approval_statuses:write` | timesheet_approval_status_gid*, approval_status*, message | yes |
| `asana.list_memberships` | List members of a goal, project, portfolio, field, table, or record | `default` | parent_gid, member_gid, resource_subtype | no |
| `asana.get_membership` | Membership details: member, parent object, and access level | `default` | membership_gid* | no |
| `asana.create_membership` | Share a goal, project, portfolio, field, table, or record with someone | `default` | parent_gid*, member_gid*, access_level | yes |
| `asana.update_membership` | Change a member's access level | `default` | membership_gid*, access_level* | yes |
| `asana.delete_membership` | Remove a member's access | `default` | membership_gid* | yes |
| `asana.list_access_requests` | List pending requests for access to a project or portfolio | `default` | target_gid*, user_gid | no |
| `asana.create_access_request` | Ask for access to a project or portfolio | `default` | target_gid*, message | yes |
| `asana.approve_access_request` | Approve a pending access request | `default` | access_request_gid* | yes |
| `asana.reject_access_request` | Reject a pending access request | `default` | access_request_gid* | yes |
| `asana.list_reactions` | List who reacted with an emoji on a comment or status update | `default` | target_gid*, emoji_base* | no |
| `asana.list_notifications` | List your unarchived inbox notifications, newest first | `notifications:read` | workspace_gid*, user_gid | no |
| `asana.mark_notifications_read` | Mark inbox notifications as read | `notifications:write` | workspace_gid*, user_gid, notification_gids* | yes |
| `asana.mark_notifications_unread` | Mark inbox notifications as unread | `notifications:write` | workspace_gid*, user_gid, notification_gids* | yes |
| `asana.list_ooo_entries` | List a user's out-of-office periods | `ooo_entries:read` | workspace_gid*, user_gid*, start_date, end_date | no |
| `asana.get_ooo_entry` | Get an out-of-office period | `ooo_entries:read` | ooo_entry_gid* | no |
| `asana.create_ooo_entry` | Record an out-of-office period | `ooo_entries:write` | workspace_gid*, user_gid*, start_date*, end_date* | yes |
| `asana.update_ooo_entry` | Change the dates of an out-of-office period | `ooo_entries:write` | ooo_entry_gid*, start_date, end_date | yes |
| `asana.delete_ooo_entry` | Delete an out-of-office period | `ooo_entries:delete` | ooo_entry_gid* | yes |
| `asana.list_custom_types` | List custom task types in a workspace or project | `custom_types:read` | workspace_gid, project_gid | no |
| `asana.get_custom_type` | Get a custom type and its status options | `custom_types:read` | custom_type_gid* | no |
| `asana.list_agents` | List AI teammates configured in a workspace | `default` | workspace_gid* | no |
| `asana.get_agent` | Get an AI teammate | `default` | agent_gid* | no |
| `asana.list_project_portfolio_settings` | List how a project sits in portfolios, or a portfolio's projects | `project_portfolio_settings:read` | workspace_gid, project_gid, portfolio_gid | no |
| `asana.get_project_portfolio_setting` | How a project appears in a portfolio, including portfolio-level fields | `project_portfolio_settings:read` | project_portfolio_setting_gid* | no |
| `asana.update_project_portfolio_setting` | Choose whether a project inherits access from its portfolio | `project_portfolio_settings:write` | project_portfolio_setting_gid*, is_access_control_inherited* | yes |
| `asana.rollup_task_dates` | Widen a task's dates to cover its subtasks; returns a job | `tasks:write` | task_gid* | yes |
| `asana.rollup_project_dates` | Widen parent task dates across a project to cover subtasks; returns a job | `projects:write` | workspace_gid, project_gid* | yes |
| `asana.trigger_rule` | Run a rule that uses an incoming web request trigger | `default` | rule_trigger_gid*, task_gid*, action_data | yes |
| `asana.create_graph_export` | Export a goal, team, portfolio, or project with its tasks; returns a job | `default` | parent_gid* | yes |
| `asana.create_resource_export` | Bulk export tasks, teams, or messages in a workspace; returns a job | `default` | workspace_gid*, export_request_parameters* | yes |
| `asana.search_projects` | Search projects in a workspace with rich filters (paid plans only) | `projects:read` | workspace_gid*, text, sort_by, sort_ascending, completed, teams.any, owner.any, members.any, members.not, portfolios.any, completed_on.before, completed_on.after, created_on.before, created_on.after, due_on, due_on.before, due_on.after, start_on.before, start_on.after | no |
| `asana.list_tables` | List tables in a workspace | `tables:read` | workspace_gid* | no |
| `asana.get_table` | Table details such as name and workspace | `tables:read` | workspace_gid, table_gid* | no |
| `asana.create_table` | Make a new table in a workspace to hold structured records | `tables:write` | workspace_gid*, name* | yes |
| `asana.update_table` | Rename a table | `tables:write` | workspace_gid, table_gid*, name* | yes |
| `asana.delete_table` | Delete a table and its records | `tables:delete` | workspace_gid, table_gid* | yes |
| `asana.add_custom_field_to_table` | Attach a custom field (column) to a table | `tables:write` | workspace_gid, table_gid*, custom_field_gid*, is_important, insert_before, insert_after | yes |
| `asana.remove_custom_field_from_table` | Detach a custom field from a table | `tables:write` | workspace_gid, table_gid*, custom_field_gid* | yes |
| `asana.list_table_custom_field_settings` | List the custom fields (columns) on a table | `tables:read` | workspace_gid, table_gid* | no |
| `asana.list_records` | List records in a table | `records:read` | workspace_gid, table_gid*, modified_since, sort_by | no |
| `asana.search_records` | Search records across tables in a workspace (paid plans only) | `records:read` | workspace_gid*, text, table_gids, team_gids, follower_gids, created_on.before, created_on.after, sort_by, sort_ascending | no |
| `asana.get_record` | Record details such as name, parent table, and custom field values | `records:read` | record_gid* | no |
| `asana.create_record` | Create a record in a table | `records:write` | workspace_gid, table_gid*, name*, custom_fields, unique_fingerprint | yes |
| `asana.update_record` | Update a record's name or field values | `records:write` | record_gid*, name, custom_fields | yes |
| `asana.delete_record` | Permanently remove a row from a table | `records:delete` | record_gid* | yes |
| `asana.list_record_stories` | List comments and activity on a record | `stories:read` | record_gid*, created_after, resource_subtype, sort_ascending | no |
| `asana.add_record_comment` | Post a comment in a table record's activity feed | `stories:write` | record_gid*, text, html_text, is_pinned | yes |
| `asana.list_roles` | List custom permission roles in a workspace (Enterprise) | `roles:read` | workspace_gid*, archived | no |
| `asana.get_role` | Get a custom permission role | `roles:read` | workspace_gid, role_gid* | no |
| `asana.create_role` | Create a custom permission role (Enterprise admins) | `roles:write` | workspace_gid*, name*, description*, base_role_type*, permissions | yes |
| `asana.update_role` | Update a custom permission role | `roles:write` | workspace_gid, role_gid*, name, description, permissions | yes |
| `asana.delete_role` | Delete a custom permission role | `roles:delete` | workspace_gid, role_gid* | yes |
| `asana.list_allocations` | List resource allocations for a project or person | `default` | workspace_gid, project_gid, assignee_gid | no |
| `asana.get_allocation` | Get a resource allocation | `default` | allocation_gid* | no |
| `asana.create_allocation` | Allocate a person's time to a project for a date range | `default` | workspace_gid, project_gid*, assignee_gid*, start_date*, end_date*, effort | yes |
| `asana.update_allocation` | Change an allocation's dates, effort, or assignee | `default` | workspace_gid, allocation_gid*, assignee_gid, start_date, end_date, effort | yes |
| `asana.delete_allocation` | Delete a resource allocation | `default` | allocation_gid* | yes |
| `asana.list_budgets` | Get the budget configured on a project | `default` | workspace_gid, project_gid* | no |
| `asana.get_budget` | Get a project budget | `default` | budget_gid* | no |
| `asana.create_budget` | Create a time or cost budget on a project | `default` | workspace_gid, project_gid*, budget_type*, estimate, actual, total | yes |
| `asana.update_budget` | Update a project budget | `default` | budget_gid*, budget_type, estimate, actual, total | yes |
| `asana.delete_budget` | Delete a project budget | `default` | budget_gid* | yes |
| `asana.list_rates` | List billing rates on a project | `default` | workspace_gid, project_gid, resource_gid | no |
| `asana.get_rate` | Get a billing rate | `default` | rate_gid* | no |
| `asana.create_rate` | Set a person's hourly billing rate on a project | `default` | workspace_gid, project_gid*, resource_gid*, rate* | yes |
| `asana.update_rate` | Change a billing rate | `default` | rate_gid*, rate* | yes |
| `asana.delete_rate` | Delete a billing rate | `default` | rate_gid* | yes |
| `asana.list_attachments` | List attachments on a task, project, or project brief | `attachments:read` | task_gid or parent_gid | no |
| `asana.create_attachment` | Upload an attachment to a task | `attachments:write` | task_gid*, file (base64) or url, name, content_type, resource_subtype | yes |
| `asana.delete_attachment` | Permanently remove a file or link attached to a task | `attachments:delete` | attachment_gid* | yes |
| `asana.get_attachment` | Get an attachment, including its temporary download URL | `attachments:read` | attachment_gid* | no |
| `asana.list_webhooks` | List webhook subscriptions in a workspace | `webhooks:read` | workspace_gid* | no |
| `asana.create_webhook` | Subscribe a webhook to a resource | `webhooks:write` | resource*, target*, filters | yes |
| `asana.delete_webhook` | Unsubscribe a webhook | `webhooks:delete` | webhook_gid*, confirm | yes |
| `asana.get_webhook` | Get a webhook subscription | `webhooks:read` | workspace_gid, webhook_gid* | no |
| `asana.update_webhook` | Replace the event filters on a webhook subscription | `webhooks:write` | workspace_gid, webhook_gid*, filters* | yes |
| `asana.get_events` | Poll change events on a task, project, or goal using a sync token | `default` | resource_gid*, sync | no |
| `asana.get_workspace_events` | Poll change events across a whole workspace using a sync token | `default` | workspace_gid*, sync | no |
| `asana.get_job` | Check the status of an async job (duplicate, instantiate, export) | `jobs:read` | job_gid* | no |

\* required

Resolver bindings:

- `workspace_gid` ← `asana.list_workspaces`
- `project_gid` ← `asana.list_projects` (depends on `workspace_gid`)
- `section_gid` ← `asana.list_sections` (depends on `project_gid`)
- `team_gid` ← `asana.list_teams` (depends on `workspace_gid`)
- `assignee_gid`, `followers[]` ← `asana.list_users` (depends on `workspace_gid`)
- `tags[]`, `tag_gid` ← `asana.list_tags` (depends on `workspace_gid`)
- `task_gid`, `parent_gid` are runtime inputs.

## Scope options

| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `workspaces:read` | Read your Asana workspaces | list_workspaces, get_workspace | on |
| `projects:read` | Read Asana projects | list_projects, get_project, get_project_task_counts, list_task_projects, list_project_custom_field_settings, search_projects | on |
| `projects:write` | Create and modify Asana projects | create_project, update_project, duplicate_project, add_custom_field_to_project, remove_custom_field_from_project, instantiate_project_template, rollup_project_dates | off |
| `tasks:read` | Read Asana tasks and subtasks | list_tasks, search_tasks, get_task, list_subtasks, list_dependencies, list_dependents, get_task_by_custom_id, get_user_task_list | on |
| `tasks:write` | Create and modify Asana tasks | move_task_to_section, create_task, update_task, complete_task, add_followers, remove_followers, add_dependencies, set_parent, add_project, remove_project, add_tag_to_task, remove_tag_from_task, remove_dependencies, add_dependents, remove_dependents, duplicate_task, create_subtask, rollup_task_dates | off |
| `tasks:delete` | Delete Asana tasks | delete_task | off |
| `projects:delete` | Delete Asana projects | delete_project | off |
| `users:read` | Read Asana user profiles and favorites | get_me, list_users, get_user, list_user_favorites | on |
| `teams:read` | Read Asana teams | list_teams, get_team, list_user_teams, list_team_custom_field_settings | on |
| `team_memberships:read` | Read Asana team memberships | list_team_memberships, get_team_membership | on |
| `workspaces.typeahead:read` | Search Asana objects by name (typeahead) | typeahead | on |
| `stories:read` | Read Asana comments and activity stories | list_stories, get_story, list_goal_stories, list_record_stories | on |
| `stories:write` | Post and edit Asana comments | add_comment, update_story, add_goal_comment, add_record_comment | off |
| `stories:delete` | Delete Asana comments | delete_story | off |
| `tags:read` | Read Asana tags | list_task_tags, list_tags, get_tag | on |
| `tags:write` | Create and modify Asana tags | create_tag, update_tag | off |
| `attachments:read` | Read Asana attachments | list_attachments, get_attachment | on |
| `attachments:write` | Upload Asana attachments | create_attachment | off |
| `attachments:delete` | Delete Asana attachments | delete_attachment | off |
| `custom_fields:read` | Read Asana custom field definitions | list_custom_fields, get_custom_field | on |
| `custom_fields:write` | Create and modify Asana custom fields | create_custom_field, update_custom_field, create_enum_option, insert_enum_option, update_enum_option | off |
| `project_templates:read` | Read Asana project templates | list_project_templates, get_project_template | on |
| `task_templates:read` | Read Asana task templates | list_task_templates, get_task_template | on |
| `jobs:read` | Check progress of Asana background jobs | get_job | on |
| `webhooks:read` | Read Asana webhook subscriptions | list_webhooks, get_webhook | on |
| `webhooks:write` | Create and modify Asana webhook subscriptions | create_webhook, update_webhook | off |
| `webhooks:delete` | Delete Asana webhook subscriptions | delete_webhook | off |
| `portfolios:read` | Read Asana portfolios | list_portfolios, get_portfolio, list_portfolio_items, list_portfolio_custom_field_settings | on |
| `portfolios:write` | Create and modify Asana portfolios | create_portfolio, update_portfolio, duplicate_portfolio, add_portfolio_item, remove_portfolio_item, add_custom_field_to_portfolio, remove_custom_field_from_portfolio | off |
| `goals:read` | Read Asana goals | list_goals, get_goal, list_parent_goals, list_goal_custom_field_settings | on |
| `goals:write` | Manage custom fields on Asana goals | add_custom_field_to_goal, remove_custom_field_from_goal | off |
| `time_tracking_entries:read` | Read Asana time tracking entries | list_time_tracking_entries, get_time_tracking_entry | on |
| `time_tracking_categories:read` | Read Asana time tracking categories | list_time_tracking_categories, get_time_tracking_category, list_time_tracking_category_entries | on |
| `time_tracking_categories:write` | Create and modify Asana time tracking categories | create_time_tracking_category, update_time_tracking_category | off |
| `time_tracking_categories:delete` | Delete Asana time tracking categories | delete_time_tracking_category | off |
| `timesheet_approval_statuses:read` | Read Asana timesheet approval statuses | list_timesheet_approval_statuses, get_timesheet_approval_status | on |
| `timesheet_approval_statuses:write` | Submit and approve Asana timesheets | create_timesheet_approval_status, update_timesheet_approval_status | off |
| `notifications:read` | Read your Asana inbox notifications | list_notifications | on |
| `notifications:write` | Mark Asana inbox notifications read or unread | mark_notifications_read, mark_notifications_unread | off |
| `ooo_entries:read` | Read Asana out-of-office periods | list_ooo_entries, get_ooo_entry | on |
| `ooo_entries:write` | Create and modify Asana out-of-office periods | create_ooo_entry, update_ooo_entry | off |
| `ooo_entries:delete` | Delete Asana out-of-office periods | delete_ooo_entry | off |
| `custom_types:read` | Read Asana custom task types | list_custom_types, get_custom_type | on |
| `project_portfolio_settings:read` | Read how Asana projects inherit portfolio access | list_project_portfolio_settings, get_project_portfolio_setting | on |
| `project_portfolio_settings:write` | Change how Asana projects inherit portfolio access | update_project_portfolio_setting | off |
| `tables:read` | Read Asana tables | list_tables, get_table, list_table_custom_field_settings | on |
| `tables:write` | Create and modify Asana tables | create_table, update_table, add_custom_field_to_table, remove_custom_field_from_table | off |
| `tables:delete` | Delete Asana tables | delete_table | off |
| `records:read` | Read Asana table records | list_records, search_records, get_record | on |
| `records:write` | Create and modify Asana table records | create_record, update_record | off |
| `records:delete` | Delete Asana table records | delete_record | off |
| `roles:read` | Read Asana custom permission roles | list_roles, get_role | on |
| `roles:write` | Create and modify Asana custom permission roles | create_role, update_role | off |
| `roles:delete` | Delete Asana custom permission roles | delete_role | off |
| `default` | Full Asana access (needed for endpoints without a granular scope) | update_user, update_workspace, add_user_to_workspace, remove_user_from_workspace, create_team, update_team, add_user_to_team, remove_user_from_team, list_workspace_memberships, get_workspace_membership, add_project_members, remove_project_members, add_project_followers, remove_project_followers, list_project_memberships, get_project_membership, save_project_as_template, delete_project_template, get_project_brief, create_project_brief, update_project_brief, delete_project_brief, list_status_updates, get_status_update, create_status_update, delete_status_update, delete_task_template, instantiate_task_template, list_sections, create_section, update_section, delete_section, get_section, insert_section, delete_tag, delete_custom_field, delete_portfolio, add_portfolio_members, remove_portfolio_members, list_portfolio_memberships, get_portfolio_membership, create_goal, update_goal, delete_goal, set_goal_metric, update_goal_metric_value, add_goal_followers, remove_goal_followers, list_goal_relationships, get_goal_relationship, update_goal_relationship, add_goal_supporting_relationship, remove_goal_supporting_relationship, list_time_periods, get_time_period, create_time_tracking_entry, update_time_tracking_entry, delete_time_tracking_entry, list_memberships, get_membership, create_membership, update_membership, delete_membership, list_access_requests, create_access_request, approve_access_request, reject_access_request, list_reactions, list_agents, get_agent, trigger_rule, create_graph_export, create_resource_export, list_allocations, get_allocation, create_allocation, update_allocation, delete_allocation, list_budgets, get_budget, create_budget, update_budget, delete_budget, list_rates, get_rate, create_rate, update_rate, delete_rate, get_events, get_workspace_events | off |

## Verify method

**Probe:** `asana.get_me` (`GET https://app.asana.com/api/1.0/users/me`, scope `users:read`). Run once through `probe_verify`. No other capability is tried. Returns the authenticated user record.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Asana returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Auth header:** OAuth2 access tokens and PATs both use `Authorization: Bearer <token>`. No distinction at the API layer.
- **Pagination is offset-token based**, not page-numbered. Stop when `next_page` is missing or `next_page.offset` is null.
- **`opt_fields` is comma-separated** in the query string (the adapter joins lists). Use it to expand response shapes — Asana returns only `gid` + `name` + `resource_type` by default.
- **`create_task` requires either `project_gid(s)` or `workspace_gid`** — the schema can't express the XOR, so the adapter enforces it at runtime with a 400.
- **`html_notes` and `notes` are mutually exclusive** on create/update; same for `html_text` vs `text` on `add_comment`. Adapter raises 400 when neither is supplied to `add_comment`.
- **Custom fields** are free-form `{custom_field_gid: value}` — schema can't encode the per-project field types (text/number/enum/multi-enum/date/people). Granting `tasks:write` is effectively full task control.
- **Subtasks** are created by passing `parent_gid` on `create_task`. The new task inherits the parent's project membership.
- **`update_task` requires at least one field**; the adapter raises 400 if no updatable field is supplied.
- **`complete_task` is a thin wrapper over `update_task` with `completed`** — pass `completed: false` to reopen.
- **Workspace vs organization:** Asana distinguishes "workspaces" (no domain) from "organizations" (email-domain-bound). The API doesn't separate them in `/workspaces`; the field `is_organization` on each entry surfaces the difference.

## Provider notes (additions)

- **`delete_task` / `delete_project`.** Hard delete with no soft-delete in API. Permanent. Pair with explicit user confirmation in policy.
- **`duplicate_project` is async.** Returns a job; poll `/jobs/{gid}` for completion.

## Excluded endpoints

These parts of the Asana REST API are intentionally not exposed:

| Endpoint | Reason |
|---|---|
| `POST /batch` | Runs arbitrary sub-requests; would bypass per-capability grants. |
| `GET /workspaces/{gid}/audit_log_events` | Service-account only (Enterprise+). OAuth user tokens are rejected. |
| `GET /workspaces/{gid}/ai_studio/runs`, `/ai_studio/seats` | Service-account only usage reporting. |
| `POST /organization_exports`, `GET /organization_exports/{gid}` | Admin/service-account org export that produces a large archive outside the JSON contract. |
| `/project_statuses/*`, `/projects/{gid}/project_statuses` | Deprecated by Asana in favour of status updates (`asana.*_status_update`). |
| `GET /tables/{gid}/getCustomFieldSettings` | Deprecated alias of `/tables/{gid}/custom_field_settings`. |
| `GET /tags`, `POST /workspaces/{gid}/tags`, `GET /workspaces/{gid}/projects`, `GET /teams/{gid}/projects`, `POST /teams/{gid}/projects`, `POST /workspaces/{gid}/projects` | Duplicates of endpoints already covered by `list_tags`, `create_tag`, `list_projects` and `create_project`. |

