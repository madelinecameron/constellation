# Linear Connector Spec

**Provider ID:** `linear`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Linear teams, projects, issues, comments, workflow states, and users. List teams/projects/issues with filters; full-text issue search; create/update issues with state/assignee/priority/labels/due_date; add comments. GraphQL-only API surface; the adapter constructs every query server-side from typed params — no agent-supplied GraphQL.

## Provider config

```go
"linear": {
    ID:              "linear",
    DisplayName:     "Linear",
    Description:     "Manage Linear teams, projects, issues, and comments",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://linear.app/oauth/authorize",
    TokenURL:        "https://api.linear.app/oauth/token",
    ClientIDEnv:     "LINEAR_CLIENT_ID",
    ClientSecretEnv: "LINEAR_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

OAuth2 code flow. The operator registers an OAuth app at <https://linear.app/settings/api/applications>:

1. Create an OAuth application.
2. Add redirect URI: `{host}/v1/integrations/linear/connect/callback`.
3. Copy Client ID / Secret into `LINEAR_CLIENT_ID` / `LINEAR_CLIENT_SECRET`.
4. Linear scopes are coarse: `read`, `write`, `issues:create`, `comments:create`, `timeSchedule:write`, `admin`. The connector uses `read`, `write`, `timeSchedule:write` and `admin`. Request `timeSchedule:write` only for grants that manage on-call time schedules. Request `admin` only when the grant needs webhooks, the audit log, invites or member role changes; the token's user must also be a workspace admin.

Personal API keys (`lin_api_...`) also work — Authorization header is the raw key (no `Bearer`). The adapter distinguishes by `token_type` in credentials.

## Capabilities

API URL: `https://api.linear.app/graphql` (POST). Pagination is GraphQL connection-style: list capabilities take `first` and `after`, and return `page_info` (`hasNextPage`, `endCursor`) next to the results. Pass `page_info.endCursor` as `after` to fetch the next page. Exceptions: `list_issue_relations` returns the first `first` relations in each direction with no cursor, and lists that Linear returns as plain arrays (templates, audit entry types, issue priorities, SLA configurations, sessions, archived integrations, release search) return every result at once.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `linear.viewer` | Authenticated user (verify probe) | `read` | — | no |
| `linear.list_teams` | List teams in the workspace | `read` | first, after | no |
| `linear.list_projects` | List projects, optionally scoped to a team | `read` | team_id, first, after | no |
| `linear.get_project` | Project detail | `read` | project_id* | no |
| `linear.create_project` | Create a project | `write` | name*, team_ids*, description, lead_id, state, target_date, status_id, start_date, priority, label_ids, member_ids, content, icon, color | yes |
| `linear.update_project` | Update a project | `write` | project_id*, name, description, state, lead_id, target_date, status_id, start_date, priority, label_ids, member_ids, content, icon, color | yes |
| `linear.archive_project` | Archive a project. Uses Linear's deprecated projectArchive; prefer delete_project | `write` | project_id* | yes |
| `linear.list_issues` | Filter by team_id, project_id, state_id, assignee_id | `read` | team_id, project_id, state_id, assignee_id, cycle_id, label_id, parent_id, first, after | no |
| `linear.get_issue` | Detail by UUID or identifier (ENG-123), includes comments | `read` | id_or_identifier* | no |
| `linear.list_workflow_states` | Workflow states for a team — source for `state_id` | `read` | team_id*, first, after | no |
| `linear.list_labels` | List labels (workspace-wide or team-scoped) | `read` | team_id, first, after | no |
| `linear.create_label` | Create an issue label | `write` | name*, team_id, color, description, parent_id, is_group | yes |
| `linear.list_users` | List workspace users (optionally include disabled/archived) | `read` | include_archived, include_disabled, first, after, limit | no |
| `linear.get_user` | Get a user by ID | `read` | user_id* | no |
| `linear.list_cycles` | List cycles for a team | `read` | team_id*, first, after | no |
| `linear.list_project_milestones` | List milestones for a project | `read` | project_id*, first, after | no |
| `linear.list_documents` | List documents (project or workspace) | `read` | project_id, first, after | no |
| `linear.list_comments` | List comments on an issue | `read` | issue_id*, first, after | no |
| `linear.search_issues` | Free-text search across title + description, optional team scope | `read` | query*, team_id, first, after, include_archived | no |
| `linear.create_issue` | Create issue: title, description (Markdown), project, assignee, state, priority (0-4), labels, due_date | `write` | title*, team_id*, description, project_id, assignee_id, state_id, priority, label_ids, due_date, parent_id, cycle_id, estimate, project_milestone_id | yes |
| `linear.update_issue` | Update title/description/state/assignee/project/priority/labels/due_date | `write` | issue_id*, title, description, state_id, assignee_id, project_id, priority, label_ids, due_date, team_id, cycle_id, parent_id, estimate, project_milestone_id, added_label_ids, removed_label_ids | yes |
| `linear.archive_issue` | Archive an issue (Linear has no hard delete via the standard write path) | `write` | issue_id* | yes |
| `linear.add_label_to_issue` | Attach a label to an issue (additive) | `write` | issue_id*, label_id* | yes |
| `linear.remove_label_from_issue` | Detach a label from an issue | `write` | issue_id*, label_id* | yes |
| `linear.subscribe_issue` | Subscribe to issue updates | `write` | issue_id* | yes |
| `linear.unsubscribe_issue` | Unsubscribe from issue updates | `write` | issue_id* | yes |
| `linear.create_comment` | Add a comment (Markdown supported) | `write` | issue_id*, body*, parent_id | yes |
| `linear.update_comment` | Edit a comment | `write` | comment_id*, body* | yes |
| `linear.delete_comment` | Delete a comment | `write` | comment_id*, confirm | yes |
| `linear.list_attachments` | List attachments on an issue | `read` | issue_id*, first, after | no |
| `linear.create_attachment` | Attach a URL+title to an issue (Linear's "link as attachment" model) | `write` | issue_id*, url*, title*, subtitle, icon_url, metadata | yes |
| `linear.delete_attachment` | Delete an attachment | `write` | attachment_id*, confirm | yes |
| `linear.unarchive_issue` | Restore an archived or trashed issue | `write` | issue_id* | yes |
| `linear.delete_issue` | Move an issue to the trash (admins can delete permanently) | `write` | issue_id*, permanently_delete | yes |
| `linear.batch_create_issues` | Create up to 50 issues atomically | `write` | issues* | yes |
| `linear.batch_update_issues` | Apply the same field changes to up to 50 issues | `write` | issue_ids*, state_id, assignee_id, project_id, cycle_id, priority, estimate, due_date, added_label_ids, removed_label_ids, project_milestone_id | yes |
| `linear.set_issue_reminder` | Schedule a reminder notification for an issue | `write` | issue_id*, reminder_at* | yes |
| `linear.find_issue_by_branch` | Find the issue linked to a Git branch name | `read` | branch_name* | no |
| `linear.list_issue_priorities` | List issue priority values and labels | `read` | none | no |
| `linear.list_issue_history` | List the change history of an issue | `read` | issue_id*, first, after | no |
| `linear.list_sub_issues` | List sub-issues of an issue | `read` | issue_id*, first, after | no |
| `linear.list_issue_relations` | List blocking, duplicate and related links of an issue | `read` | issue_id*, first | no |
| `linear.get_issue_relation` | Get an issue relation with its type and both linked issues | `read` | relation_id* | no |
| `linear.create_issue_relation` | Link two issues as blocking, duplicate, related or similar | `write` | issue_id*, related_issue_id*, type* | yes |
| `linear.update_issue_relation` | Change the type or issues of an issue relation | `write` | relation_id*, type, issue_id, related_issue_id | yes |
| `linear.delete_issue_relation` | Remove a link between two issues | `write` | relation_id* | yes |
| `linear.get_comment` | Get a comment with its reactions | `read` | comment_id* | no |
| `linear.resolve_comment` | Mark a comment thread as resolved | `write` | comment_id*, resolving_comment_id | yes |
| `linear.unresolve_comment` | Reopen a resolved comment thread | `write` | comment_id* | yes |
| `linear.create_reaction` | Add an emoji reaction to an issue, comment or update | `write` | emoji*, issue_id, comment_id, project_update_id, initiative_update_id | yes |
| `linear.delete_reaction` | Remove a reaction | `write` | reaction_id* | yes |
| `linear.get_label` | Get an issue label | `read` | label_id* | no |
| `linear.update_label` | Rename, recolor or regroup an issue label | `write` | label_id*, name, color, description, is_group, parent_id | yes |
| `linear.delete_label` | Delete an issue label | `write` | label_id* | yes |
| `linear.retire_label` | Retire a label so it can no longer be applied | `write` | label_id* | yes |
| `linear.restore_label` | Restore a retired label | `write` | label_id* | yes |
| `linear.get_workflow_state` | Get a workflow state with its type, color, position and team | `read` | state_id* | no |
| `linear.create_workflow_state` | Add a workflow state to a team | `write` | team_id*, name*, type*, color*, description, position | yes |
| `linear.update_workflow_state` | Rename, recolor or reorder a workflow state | `write` | state_id*, name, color, description, position | yes |
| `linear.archive_workflow_state` | Archive a workflow state with no active issues | `write` | state_id* | yes |
| `linear.get_team` | Get team settings | `read` | team_id* | no |
| `linear.create_team` | Create a team; the caller becomes its owner | `write` | name*, key, description, timezone, color, icon, cycles_enabled, cycle_duration, cycle_start_day, triage_enabled, parent_id, copy_settings_from_team_id | yes |
| `linear.update_team` | Update team settings | `write` | team_id*, name, key, description, timezone, color, icon, cycles_enabled, cycle_duration, cycle_start_day, triage_enabled, parent_id, private | yes |
| `linear.delete_team` | Archive a team and schedule its data for deletion | `write` | team_id* | yes |
| `linear.unarchive_team` | Restore an archived team and cancel its deletion | `write` | team_id* | yes |
| `linear.list_team_memberships` | List members of a team | `read` | team_id*, first, after | no |
| `linear.add_team_member` | Add a user to a team | `write` | team_id*, user_id* | yes |
| `linear.update_team_membership` | Move a team membership in the member's sidebar order | `write` | membership_id*, sort_order | yes |
| `linear.remove_team_member` | Remove a user from a team | `write` | membership_id*, also_leave_parent_teams | yes |
| `linear.get_cycle` | Get a cycle with its dates, progress and whether it is active, past or future | `read` | cycle_id* | no |
| `linear.update_cycle` | Rename or reschedule a cycle | `write` | cycle_id*, name, description, starts_at, ends_at, completed_at | yes |
| `linear.archive_cycle` | Archive a cycle; its issues are taken out of the cycle first | `write` | cycle_id* | yes |
| `linear.shift_cycles` | Shift this cycle and all later cycles by a number of days | `write` | cycle_id*, days_to_shift* | yes |
| `linear.start_upcoming_cycle` | Start the upcoming cycle today and close the current one | `write` | cycle_id* | yes |
| `linear.delete_project` | Move a project to the trash | `write` | project_id* | yes |
| `linear.unarchive_project` | Restore a trashed or archived project | `write` | project_id* | yes |
| `linear.add_project_label` | Attach an existing project label to a project; other labels stay | `write` | project_id*, label_id* | yes |
| `linear.remove_project_label` | Detach a project label from a project; the label itself is kept | `write` | project_id*, label_id* | yes |
| `linear.search_projects` | Full-text search across projects | `read` | query*, team_id, include_archived, first, after | no |
| `linear.list_project_labels` | Labels used to group projects, with group parent and retired state | `read` | first, after | no |
| `linear.get_project_label` | Get a project label with its color, group parent and retired state | `read` | label_id* | no |
| `linear.create_project_label` | Create a label that can be attached to projects, optionally inside a group | `write` | name*, color, description, is_group, parent_id | yes |
| `linear.update_project_label` | Rename, recolor or regroup a project label | `write` | label_id*, name, color, description, is_group, parent_id | yes |
| `linear.delete_project_label` | Delete a project label from the workspace, not just from one project | `write` | label_id* | yes |
| `linear.retire_project_label` | Retire a project label so it can no longer be applied | `write` | label_id* | yes |
| `linear.restore_project_label` | Restore a retired project label | `write` | label_id* | yes |
| `linear.get_project_milestone` | Get a project milestone with its target date, progress and status | `read` | project_id, milestone_id* | no |
| `linear.create_project_milestone` | Add a milestone to a project | `write` | project_id*, name*, description, target_date, sort_order | yes |
| `linear.update_project_milestone` | Update or move a project milestone | `write` | project_id, milestone_id*, name, description, target_date, sort_order | yes |
| `linear.delete_project_milestone` | Delete a project milestone; its issues stay in the project | `write` | project_id, milestone_id* | yes |
| `linear.list_project_updates` | List project status updates, optionally for one project | `read` | project_id, first, after | no |
| `linear.get_project_update` | Get a project status update | `read` | update_id* | no |
| `linear.create_project_update` | Post a status update on a project | `write` | project_id*, body*, health | yes |
| `linear.update_project_update` | Edit a project status update | `write` | update_id*, body, health | yes |
| `linear.archive_project_update` | Archive a project status update | `write` | update_id* | yes |
| `linear.unarchive_project_update` | Restore an archived project status update | `write` | update_id* | yes |
| `linear.list_project_relations` | List project dependencies, optionally for one project | `read` | project_id, first, after | no |
| `linear.delete_project_relation` | Remove a dependency between projects | `write` | relation_id* | yes |
| `linear.list_project_statuses` | Workspace project statuses with type and order; source for status_id | `read` | first, after | no |
| `linear.get_project_status` | Get a project status with its type, color and position | `read` | status_id* | no |
| `linear.create_project_status` | Create a custom project status | `write` | name*, type*, color*, position*, description, indefinite | yes |
| `linear.update_project_status` | Rename, recolor, reorder or retype a project status | `write` | status_id*, name, type, color, position, description, indefinite | yes |
| `linear.archive_project_status` | Archive a project status with no active projects | `write` | status_id* | yes |
| `linear.unarchive_project_status` | Restore an archived project status | `write` | status_id* | yes |
| `linear.get_document` | Get a document with its Markdown content | `read` | document_id* | no |
| `linear.create_document` | Create a document, optionally inside a project or on an issue | `write` | title*, content, icon, color, project_id, issue_id | yes |
| `linear.update_document` | Edit a document's title, content, icon, project or issue | `write` | document_id*, title, content, icon, color, project_id, issue_id | yes |
| `linear.delete_document` | Move a document to the trash | `write` | document_id* | yes |
| `linear.unarchive_document` | Restore a trashed document | `write` | document_id* | yes |
| `linear.search_documents` | Full-text search across documents | `read` | query*, team_id, include_archived, first, after | no |
| `linear.list_initiatives` | List initiatives, optionally by status | `read` | status, first, after | no |
| `linear.get_initiative` | Get an initiative with its status, health, owner and target date | `read` | initiative_id* | no |
| `linear.create_initiative` | Create an initiative to group projects toward a goal | `write` | name*, description, content, owner_id, status, target_date, priority, color, icon | yes |
| `linear.update_initiative` | Change an initiative's name, owner, status, dates or content | `write` | initiative_id*, name, description, content, owner_id, status, target_date, priority, color, icon | yes |
| `linear.archive_initiative` | Archive an initiative; restore it with unarchive_initiative | `write` | initiative_id* | yes |
| `linear.unarchive_initiative` | Restore an archived initiative | `write` | initiative_id* | yes |
| `linear.delete_initiative` | Move an initiative to the trash | `write` | initiative_id* | yes |
| `linear.list_initiative_projects` | Projects linked to an initiative, with status, lead and dates | `read` | initiative_id*, first, after | no |
| `linear.add_project_to_initiative` | Link a project to an initiative so it counts toward it | `write` | initiative_id*, project_id* | yes |
| `linear.remove_project_from_initiative` | Unlink a project from an initiative; both stay otherwise unchanged | `write` | initiative_id*, project_id* | yes |
| `linear.list_initiative_updates` | List initiative status updates, optionally for one initiative | `read` | initiative_id, first, after | no |
| `linear.get_initiative_update` | Get an initiative status update | `read` | update_id* | no |
| `linear.create_initiative_update` | Post a status update on an initiative | `write` | initiative_id*, body*, health | yes |
| `linear.update_initiative_update` | Edit an initiative status update | `write` | update_id*, body, health | yes |
| `linear.archive_initiative_update` | Archive an initiative status update | `write` | update_id* | yes |
| `linear.unarchive_initiative_update` | Restore an archived initiative status update | `write` | update_id* | yes |
| `linear.get_attachment` | Get an attachment with its URL, source type, metadata and issue | `read` | attachment_id* | no |
| `linear.update_attachment` | Edit an attachment's title, subtitle, icon or metadata | `write` | attachment_id*, title*, subtitle, icon_url, metadata | yes |
| `linear.list_attachments_for_url` | Find attachments that point at a URL | `read` | url*, first, after | no |
| `linear.link_url_to_issue` | Link a URL to an issue, unfurled by a matching integration | `write` | issue_id*, url*, title | yes |
| `linear.get_organization` | Get workspace details and settings | `read` | none | no |
| `linear.get_rate_limit_status` | Show remaining API rate limit for this credential | `read` | none | no |
| `linear.semantic_search` | Natural language search across issues, projects, initiatives, documents | `read` | query*, types, max_results, include_archived | no |
| `linear.list_notifications` | List the viewer's notifications, newest first | `read` | type, include_archived, first, after | no |
| `linear.list_inbox_notifications` | List notifications as shown in the viewer's inbox | `read` | unread_only, first, after | no |
| `linear.get_notification` | Get a notification with its type, read state and linked entity | `read` | notification_id* | no |
| `linear.update_notification` | Mark one notification read or snooze it | `write` | notification_id*, read_at, snoozed_until_at | yes |
| `linear.archive_notification` | Archive a notification out of the inbox; undo with unarchive_notification | `write` | notification_id* | yes |
| `linear.unarchive_notification` | Restore an archived notification | `write` | notification_id* | yes |
| `linear.archive_notifications` | Archive all notifications for one issue, project, initiative or update | `write` | notification_id, issue_id, project_id, initiative_id, project_update_id, initiative_update_id | yes |
| `linear.mark_notifications_read` | Mark all notifications for one entity as read | `write` | notification_id, issue_id, project_id, initiative_id, project_update_id, initiative_update_id, read_at | yes |
| `linear.mark_notifications_unread` | Mark all notifications for one entity as unread | `write` | notification_id, issue_id, project_id, initiative_id, project_update_id, initiative_update_id | yes |
| `linear.snooze_notifications` | Snooze all notifications for one entity until a time | `write` | notification_id, issue_id, project_id, initiative_id, project_update_id, initiative_update_id, snoozed_until_at* | yes |
| `linear.unsnooze_notifications` | Wake all snoozed notifications for one entity now | `write` | notification_id, issue_id, project_id, initiative_id, project_update_id, initiative_update_id | yes |
| `linear.list_notification_subscriptions` | List what the viewer is subscribed to for notifications | `read` | include_archived, first, after | no |
| `linear.get_notification_subscription` | Get what a notification subscription follows, such as a team, project or label | `read` | subscription_id* | no |
| `linear.create_notification_subscription` | Subscribe to notifications for a team, project, cycle, label, view or more | `write` | team_id, project_id, cycle_id, label_id, custom_view_id, initiative_id, user_id, context_view_type, notification_subscription_types, active, include_sub_initiative_updates | yes |
| `linear.update_notification_subscription` | Pause, resume or change event types of a notification subscription | `write` | subscription_id*, active, notification_subscription_types, include_sub_initiative_updates | yes |
| `linear.list_custom_views` | List saved custom views | `read` | team_id, shared, include_archived, first, after | no |
| `linear.get_custom_view` | Get a custom view and its filters | `read` | view_id* | no |
| `linear.list_custom_view_issues` | List the issues a custom view matches | `read` | view_id*, first, after | no |
| `linear.custom_view_has_subscribers` | Check whether anyone is subscribed to a custom view | `read` | view_id* | no |
| `linear.create_custom_view` | Save a custom view of issues or projects | `write` | name*, description, icon, color, team_id, project_id, initiative_id, owner_id, shared, filter_data, project_filter_data | yes |
| `linear.update_custom_view` | Edit a custom view | `write` | view_id*, name, description, icon, color, team_id, owner_id, shared, filter_data, project_filter_data | yes |
| `linear.delete_custom_view` | Delete a saved custom view for everyone it is shared with | `write` | view_id* | yes |
| `linear.list_favorites` | List the viewer's sidebar favorites | `read` | first, after | no |
| `linear.get_favorite` | Get a favorite and its children | `read` | favorite_id* | no |
| `linear.create_favorite` | Add an issue, project, view or other entity to the sidebar favorites | `write` | issue_id, project_id, cycle_id, custom_view_id, document_id, label_id, project_label_id, user_id, folder_name, parent_id, sort_order | yes |
| `linear.update_favorite` | Rename a favorite folder or move a favorite | `write` | favorite_id*, folder_name, parent_id, sort_order | yes |
| `linear.delete_favorite` | Remove a favorite from the sidebar | `write` | favorite_id* | yes |
| `linear.list_templates` | List issue, project and document templates | `read` | type, team_id | no |
| `linear.get_template` | Get a template and its pre-filled data | `read` | template_id* | no |
| `linear.create_template` | Create an issue, project or document template | `write` | type*, name*, description, team_id, template_data*, icon, color, sort_order | yes |
| `linear.update_template` | Edit a template | `write` | template_id*, name, description, team_id, template_data, icon, color, sort_order | yes |
| `linear.delete_template` | Delete an issue, project or document template | `write` | template_id* | yes |
| `linear.list_emojis` | List the workspace's custom emojis | `read` | name, first, after | no |
| `linear.get_emoji` | Get a custom emoji | `read` | emoji_id* | no |
| `linear.create_emoji` | Add a custom emoji from an image URL | `write` | name*, url* | yes |
| `linear.delete_emoji` | Delete a custom emoji | `write` | emoji_id* | yes |
| `linear.list_initiative_labels` | Labels used to group initiatives, with group parent and retired state | `read` | include_archived, first, after | no |
| `linear.get_initiative_label` | Get an initiative label with its color, group parent and retired state | `read` | label_id* | no |
| `linear.create_initiative_label` | Create a label that can be attached to initiatives, optionally in a group | `write` | name*, color, description, is_group, parent_id | yes |
| `linear.update_initiative_label` | Edit an initiative label | `write` | label_id*, name, color, description, is_group, parent_id | yes |
| `linear.delete_initiative_label` | Delete an initiative label from the workspace, not just from one initiative | `write` | label_id* | yes |
| `linear.retire_initiative_label` | Retire an initiative label so it cannot be applied | `write` | label_id* | yes |
| `linear.restore_initiative_label` | Restore a retired initiative label | `write` | label_id* | yes |
| `linear.add_initiative_label` | Apply a label to an initiative | `write` | initiative_id*, label_id* | yes |
| `linear.remove_initiative_label` | Detach a label from an initiative; the label itself is kept | `write` | initiative_id*, label_id* | yes |
| `linear.list_initiative_relations` | List parent and child links between initiatives | `read` | include_archived, first, after | no |
| `linear.get_initiative_relation` | Get a dependency between two initiatives and who created it | `read` | relation_id* | no |
| `linear.create_initiative_relation` | Nest one initiative under another | `write` | initiative_id*, related_initiative_id*, sort_order | yes |
| `linear.update_initiative_relation` | Reorder a child initiative under its parent | `write` | relation_id*, sort_order* | yes |
| `linear.delete_initiative_relation` | Unlink a child initiative from its parent | `write` | relation_id* | yes |
| `linear.get_initiative_project_link` | Get the link between an initiative and one of its projects, with sort order | `read` | link_id* | no |
| `linear.reorder_initiative_project` | Change where a project sorts inside an initiative | `write` | link_id*, sort_order* | yes |
| `linear.remind_initiative_update` | Send a reminder to post an initiative update | `write` | initiative_id*, user_id | yes |
| `linear.remind_project_update` | Send a reminder to post a project update | `write` | project_id*, user_id | yes |
| `linear.share_issue` | Share an issue with a user who cannot otherwise see it | `write` | issue_id*, user_id* | yes |
| `linear.unshare_issue` | Stop sharing an issue with a user | `write` | issue_id*, user_id* | yes |
| `linear.disable_issue_sync` | Stop syncing an issue with the external item behind an attachment | `write` | attachment_id* | yes |
| `linear.disable_project_sync` | Stop syncing a project with GitHub, Jira or Slack | `write` | project_id*, sync_source* | yes |
| `linear.find_issues_by_figma_file` | Find issues linked to a Figma file | `read` | file_key*, first, after | no |
| `linear.list_all_comments` | List comments across the workspace, filtered by author or parent entity | `read` | user_id, issue_id, project_update_id, initiative_update_id, document_id, body_contains, include_archived, first, after | no |
| `linear.create_update_comment` | Comment on a project update or an initiative update | `write` | project_update_id, initiative_update_id, body*, parent_id | yes |
| `linear.create_document_comment` | Add a comment, or a reply with parent_id, to a document | `write` | document_id*, body*, parent_id, quoted_text | yes |
| `linear.list_administrable_teams` | List teams whose settings the viewer can change | `read` | first, after | no |
| `linear.delete_team_cycles` | Delete all cycles of a team and turn cycles off | `write` | team_id* | yes |
| `linear.get_document_history` | Get the content history snapshots of a document | `read` | document_id* | no |
| `linear.get_user_settings` | Get the viewer's notification and email preferences | `read` | none | no |
| `linear.update_user_settings` | Change the viewer's email subscription preferences | `write` | subscribed_to_changelog, subscribed_to_dpa, subscribed_to_invite_accepted, subscribed_to_privacy_legal_updates | yes |
| `linear.update_user` | Update a user's profile; changing other users needs admin rights | `write` | user_id*, name, display_name, description, title, timezone, status_emoji, status_label, status_until_at, avatar_url | yes |
| `linear.list_webhooks` | Webhooks with their URL, resource types, teams and enabled state | `admin` | include_archived, first, after | no |
| `linear.get_webhook` | Get a webhook and its recent delivery failures | `admin` | webhook_id* | no |
| `linear.create_webhook` | Create a webhook for one team or all public teams | `admin` | url*, resource_types*, team_id, all_public_teams, label, enabled, secret | yes |
| `linear.update_webhook` | Edit a webhook's URL, events, label, secret or enabled state | `admin` | webhook_id*, url, resource_types, label, enabled, secret | yes |
| `linear.delete_webhook` | Delete a webhook so Linear stops sending events to its URL | `admin` | webhook_id* | yes |
| `linear.list_audit_entries` | List workspace audit log entries, newest first | `admin` | type, actor_id, created_after, created_before, first, after | no |
| `linear.list_audit_entry_types` | List audit log entry types and what they mean | `admin` | none | no |
| `linear.list_organization_invites` | List pending and accepted workspace invites | `admin` | first, after | no |
| `linear.get_organization_invite` | Get a workspace invite with its email, role, inviter and expiry | `admin` | invite_id* | no |
| `linear.create_organization_invite` | Invite someone to the workspace by email | `admin` | email*, role, team_ids | yes |
| `linear.update_organization_invite` | Change which teams an invitee joins | `admin` | invite_id*, team_ids* | yes |
| `linear.delete_organization_invite` | Revoke a workspace invite | `admin` | invite_id* | yes |
| `linear.resend_organization_invite` | Email a pending invite again | `admin` | invite_id* | yes |
| `linear.change_user_role` | Change a member's workspace role | `admin` | user_id*, role* | yes |
| `linear.suspend_user` | Suspend a member so they can no longer sign in | `admin` | user_id* | yes |
| `linear.unsuspend_user` | Reactivate a suspended member | `admin` | user_id* | yes |
| `linear.list_customers` | List customers, optionally filtered by name, domain, status, tier or owner | `read` | name_contains, domain, status_id, tier_id, owner_id, include_archived, first, after | no |
| `linear.get_customer` | Get a customer and its requests | `read` | customer_id* | no |
| `linear.create_customer` | Create a customer record with domains, owner, status and tier | `write` | name*, domains, owner_id, status_id, tier_id, revenue, size, logo_url, slack_channel_id, external_ids, main_source_id | yes |
| `linear.update_customer` | Change a customer's name, domains, owner, status, tier or revenue | `write` | customer_id*, name, domains, owner_id, status_id, tier_id, revenue, size, logo_url, slack_channel_id, external_ids, main_source_id | yes |
| `linear.upsert_customer` | Create a customer, or update the one matching customer_id or external_id | `write` | customer_id, external_id, tier_name, name, domains, owner_id, status_id, tier_id, revenue, size, logo_url, slack_channel_id | yes |
| `linear.merge_customers` | Move all requests from one customer to another and delete the source | `write` | source_customer_id*, target_customer_id* | yes |
| `linear.unsync_customer` | Stop syncing a customer from its data source integration | `write` | customer_id* | yes |
| `linear.delete_customer` | Delete a customer record from the workspace; find IDs with list_customers | `write` | customer_id* | yes |
| `linear.list_customer_needs` | List customer requests, optionally for one customer, issue or project | `read` | customer_id, issue_id, project_id, important_only, include_archived, first, after | no |
| `linear.get_customer_need` | Get one customer request | `read` | need_id* | no |
| `linear.create_customer_need` | Record a customer request on an issue | `write` | customer_id, customer_external_id, issue_id, body, priority, attachment_url, attachment_id, comment_id | yes |
| `linear.create_customer_need_from_attachment` | Turn an issue attachment, such as a support ticket, into a customer request | `write` | attachment_id* | yes |
| `linear.update_customer_need` | Edit a customer request or move it to another customer or issue | `write` | need_id*, customer_id, customer_external_id, issue_id, body, priority, attachment_url, apply_priority_to_related_needs, clear_attachment | yes |
| `linear.archive_customer_need` | Archive a customer request | `write` | need_id* | yes |
| `linear.unarchive_customer_need` | Restore an archived customer request | `write` | need_id* | yes |
| `linear.delete_customer_need` | Delete a customer request | `write` | need_id*, keep_attachment | yes |
| `linear.list_customer_statuses` | List the workspace's customer statuses | `read` | include_archived, first, after | no |
| `linear.get_customer_status` | Get a customer status with its display name, color and position | `read` | status_id* | no |
| `linear.create_customer_status` | Create a customer status; name or display_name is required | `write` | name, display_name, description, color*, position | yes |
| `linear.update_customer_status` | Rename, recolor or reorder a customer status | `write` | status_id*, name, display_name, description, color, position | yes |
| `linear.delete_customer_status` | Delete a customer status; the last one cannot be deleted | `write` | status_id* | yes |
| `linear.list_customer_tiers` | List the workspace's customer tiers | `read` | include_archived, first, after | no |
| `linear.get_customer_tier` | Get a customer tier with its display name, color and position | `read` | tier_id* | no |
| `linear.create_customer_tier` | Create a customer tier; name or display_name is required | `write` | name, display_name, description, color*, position | yes |
| `linear.update_customer_tier` | Rename, recolor or reorder a customer tier | `write` | tier_id*, name, display_name, description, color, position | yes |
| `linear.delete_customer_tier` | Delete a customer tier that no customer uses | `write` | tier_id* | yes |
| `linear.list_release_pipelines` | List release pipelines, optionally for one team | `read` | team_id, type, is_production, include_archived, first, after | no |
| `linear.get_release_pipeline` | Get a release pipeline and its stages | `read` | pipeline_id* | no |
| `linear.create_release_pipeline` | Create a release pipeline with default stages | `write` | name*, type, slug_id, team_ids, is_production, include_path_patterns, auto_generate_release_notes, rollover_issues_on_completion | yes |
| `linear.update_release_pipeline` | Change a release pipeline's name, teams, path patterns or completion rules | `write` | pipeline_id*, name, type, slug_id, team_ids, is_production, include_path_patterns, auto_generate_release_notes, rollover_issues_on_completion | yes |
| `linear.archive_release_pipeline` | Archive a release pipeline; restore it with unarchive_release_pipeline | `write` | pipeline_id* | yes |
| `linear.unarchive_release_pipeline` | Restore an archived or deleted release pipeline | `write` | pipeline_id* | yes |
| `linear.delete_release_pipeline` | Move a release pipeline to the trash | `write` | pipeline_id* | yes |
| `linear.list_release_stages` | List release stages, optionally for one pipeline | `read` | pipeline_id, type, include_archived, first, after | no |
| `linear.get_release_stage` | Get a release stage with its type, color, position and pipeline | `read` | stage_id* | no |
| `linear.create_release_stage` | Add a stage to a release pipeline | `write` | pipeline_id*, type*, name*, color*, position*, frozen | yes |
| `linear.update_release_stage` | Update a started release stage | `write` | stage_id*, name, color, position, frozen | yes |
| `linear.archive_release_stage` | Archive a started release stage | `write` | stage_id* | yes |
| `linear.unarchive_release_stage` | Restore an archived release stage | `write` | stage_id* | yes |
| `linear.list_releases` | List releases, optionally by pipeline or stage | `read` | pipeline_id, stage_id, stage_type, has_release_notes, include_archived, first, after | no |
| `linear.search_releases` | Search releases by name, version or commit | `read` | query, pipeline_id, stage_id, stage_type, has_release_notes, first | no |
| `linear.get_release` | Get a release with its progress, notes and links | `read` | release_id* | no |
| `linear.list_release_issues` | Issues shipped in a release, with state, assignee and priority | `read` | release_id*, include_archived, first, after | no |
| `linear.create_release` | Create a release in a pipeline | `write` | pipeline_id*, name*, version, description, commit_sha, stage_id, start_date, target_date, started_at, completed_at | yes |
| `linear.update_release` | Update a release, including moving it to another stage | `write` | release_id*, name, version, description, commit_sha, stage_id, start_date, target_date, started_at, completed_at | yes |
| `linear.update_release_by_pipeline` | Update a pipeline's release by version, or its latest started one | `write` | pipeline_id*, version, stage, name, description, release_notes, links, documents | yes |
| `linear.complete_release` | Mark a pipeline's release completed, by version or the latest started | `write` | pipeline_id*, version, commit_sha, name, description, release_notes, links, documents | yes |
| `linear.sync_release` | Create or update a release from a commit and link the issues it references | `write` | pipeline_id*, commit_sha*, version, name, description, preserve_stored_commit_sha, issue_references, reverted_issue_references, pull_request_references, repository, release_notes, links, documents | yes |
| `linear.archive_release` | Archive a release; restore it with unarchive_release | `write` | release_id* | yes |
| `linear.unarchive_release` | Restore an archived or deleted release | `write` | release_id* | yes |
| `linear.delete_release` | Move a release to the trash | `write` | release_id* | yes |
| `linear.list_release_notes` | List release notes, optionally for one pipeline or release | `read` | pipeline_id, release_id, include_archived, first, after | no |
| `linear.get_release_note` | Get a release note with its content | `read` | release_note_id* | no |
| `linear.create_release_note` | Write a release note covering a set or range of releases | `write` | pipeline_id*, title, content, release_ids, range_from_release_id, range_to_release_id | yes |
| `linear.update_release_note` | Edit a release note or the releases it covers | `write` | release_note_id*, title, content, release_ids, range_from_release_id, range_to_release_id | yes |
| `linear.delete_release_note` | Delete a release note; the releases it covered are kept | `write` | release_note_id* | yes |
| `linear.list_issue_releases` | List the releases an issue ships in | `read` | issue_id*, include_archived, first, after | no |
| `linear.list_issue_release_links` | List every issue to release link in the workspace | `read` | include_archived, first, after | no |
| `linear.get_issue_release_link` | Get the link between an issue and a release | `read` | link_id* | no |
| `linear.add_issue_to_release` | Mark an issue as shipped in a release | `write` | issue_id*, release_id* | yes |
| `linear.remove_issue_from_release` | Remove an issue from a release, by link_id or by issue and release | `write` | link_id, issue_id, release_id | yes |
| `linear.list_time_schedules` | List on-call time schedules | `read` | include_archived, first, after | no |
| `linear.get_time_schedule` | Get a time schedule and its shifts | `read` | schedule_id* | no |
| `linear.create_time_schedule` | Create an on-call time schedule | `timeSchedule:write` | name*, entries*, external_id, external_url | yes |
| `linear.update_time_schedule` | Update a time schedule; entries replace the current shifts | `timeSchedule:write` | schedule_id*, name, entries, external_id, external_url | yes |
| `linear.upsert_external_time_schedule` | Create or update the schedule synced from an external on-call tool | `timeSchedule:write` | name, entries, external_id*, external_url | yes |
| `linear.refresh_time_schedule` | Pull fresh shifts for a schedule from its integration | `timeSchedule:write` | schedule_id* | yes |
| `linear.delete_time_schedule` | Delete an on-call time schedule and all of its shift entries | `timeSchedule:write` | schedule_id* | yes |
| `linear.list_triage_responsibilities` | List who is responsible for triage in each team | `read` | include_archived, first, after | no |
| `linear.get_triage_responsibility` | Get one triage responsibility and who is on duty | `read` | responsibility_id* | no |
| `linear.create_triage_responsibility` | Set up triage duty for a team from people or a time schedule | `write` | team_id*, action*, user_ids, time_schedule_id | yes |
| `linear.update_triage_responsibility` | Change a team's triage duty | `write` | responsibility_id*, action, user_ids, time_schedule_id | yes |
| `linear.delete_triage_responsibility` | Remove a team's triage duty | `write` | responsibility_id* | yes |
| `linear.list_git_automations` | List a team's Git automation rules and their target branches | `read` | team_id*, include_archived, first, after | no |
| `linear.create_git_automation` | Move a team's issues to a state when a Git event happens | `write` | team_id*, event*, state_id, target_branch_id | yes |
| `linear.update_git_automation` | Change a Git automation rule | `write` | automation_id*, event, state_id, target_branch_id | yes |
| `linear.delete_git_automation` | Delete a Git automation rule | `write` | automation_id* | yes |
| `linear.create_git_target_branch` | Add a target branch that Git automation rules can be scoped to | `write` | team_id*, branch_pattern*, is_regex | yes |
| `linear.update_git_target_branch` | Change a Git target branch pattern | `write` | target_branch_id*, branch_pattern, is_regex | yes |
| `linear.delete_git_target_branch` | Delete a Git target branch and its automation rules | `write` | target_branch_id* | yes |
| `linear.list_email_intake_addresses` | List email addresses that turn incoming mail into issues | `read` | include_archived, first, after | no |
| `linear.get_email_intake_address` | Get an email intake address with its routing and auto-reply settings | `read` | intake_address_id* | no |
| `linear.create_email_intake_address` | Create an email address that files issues for a team or template | `write` | type, team_id, template_id, sender_name, forwarding_email_address, replies_enabled, use_user_names_in_replies, reopen_on_reply, customer_requests_enabled, issue_created_auto_reply_enabled, issue_created_auto_reply, issue_completed_auto_reply_enabled, issue_completed_auto_reply, issue_canceled_auto_reply_enabled, issue_canceled_auto_reply | yes |
| `linear.update_email_intake_address` | Change an email intake address's settings | `write` | intake_address_id*, enabled, team_id, template_id, sender_name, forwarding_email_address, replies_enabled, use_user_names_in_replies, reopen_on_reply, customer_requests_enabled, issue_created_auto_reply_enabled, issue_created_auto_reply, issue_completed_auto_reply_enabled, issue_completed_auto_reply, issue_canceled_auto_reply_enabled, issue_canceled_auto_reply | yes |
| `linear.rotate_email_intake_address` | Replace an intake address with a new one; the old address stops working | `write` | intake_address_id* | yes |
| `linear.refresh_email_intake_domain` | Check the custom sending domain's verification status now | `write` | intake_address_id* | yes |
| `linear.delete_email_intake_address` | Delete an email intake address so mail to it no longer creates issues | `write` | intake_address_id* | yes |
| `linear.list_external_links` | List resource links on one project, initiative or release | `read` | project_id, initiative_id, release_id, include_archived, first, after | no |
| `linear.get_external_link` | Get one resource link | `read` | link_id* | no |
| `linear.create_external_link` | Add a resource link to one project, initiative or release | `write` | url*, label*, sort_order, project_id, initiative_id, release_id | yes |
| `linear.update_external_link` | Edit a resource link | `write` | link_id*, url, label, sort_order | yes |
| `linear.delete_external_link` | Delete a resource link | `write` | link_id* | yes |
| `linear.list_all_team_memberships` | List team memberships across every team in the workspace | `read` | include_archived, first, after | no |
| `linear.list_sla_configurations` | List the SLA rules that can apply to a team's issues | `read` | team_id* | no |
| `linear.link_github_pr_to_issue` | Link a GitHub pull request to an issue; the workspace needs that integration | `write` | issue_id*, url*, link_kind, title | yes |
| `linear.link_github_issue_to_issue` | Link a GitHub issue to a Linear issue; the workspace needs that integration | `write` | issue_id*, url*, title | yes |
| `linear.link_gitlab_mr_to_issue` | Link a GitLab merge request to an issue; the workspace needs that integration | `write` | issue_id*, url*, project_path*, number*, title | yes |
| `linear.link_jira_issue_to_issue` | Link a Jira issue to a Linear issue; the workspace needs that integration | `write` | issue_id*, jira_issue_id*, url, title | yes |
| `linear.link_slack_message_to_issue` | Link a Slack message to an issue; the workspace needs that integration | `write` | issue_id*, url*, sync_to_comment_thread, title | yes |
| `linear.link_discord_message_to_issue` | Link a Discord message to an issue; the workspace needs that integration | `write` | issue_id*, url*, channel_id*, message_id*, title | yes |
| `linear.link_front_conversation_to_issue` | Link a Front conversation to an issue; the workspace needs that integration | `write` | issue_id*, conversation_id*, title | yes |
| `linear.link_intercom_conversation_to_issue` | Link an Intercom conversation to an issue; the workspace needs that integration | `write` | issue_id*, conversation_id*, part_id, title | yes |
| `linear.link_zendesk_ticket_to_issue` | Link a Zendesk ticket to an issue; the workspace needs that integration | `write` | issue_id*, ticket_id*, url, title | yes |
| `linear.link_salesforce_case_to_issue` | Link a Salesforce case to an issue; the workspace needs that integration | `write` | issue_id*, url*, title | yes |
| `linear.sync_attachment_to_slack` | Start syncing a linked Slack message thread with the issue's comments | `write` | attachment_id* | yes |
| `linear.list_all_attachments` | List attachments across the workspace | `read` | title_contains, url_contains, source_type, creator_id, include_archived, first, after | no |
| `linear.get_project_relation` | Get one project dependency | `read` | relation_id* | no |
| `linear.create_project_relation` | Add a dependency between two projects or their milestones | `write` | project_id*, related_project_id*, type*, anchor_type*, related_anchor_type*, project_milestone_id, related_project_milestone_id | yes |
| `linear.update_project_relation` | Change a project dependency | `write` | relation_id*, project_id, related_project_id, type, anchor_type, related_anchor_type, project_milestone_id, related_project_milestone_id | yes |
| `linear.list_external_users` | List people from integrations who act in Linear without an account | `read` | include_archived, first, after | no |
| `linear.get_external_user` | Get a user from a connected tool, such as Slack, with name and email | `read` | external_user_id* | no |
| `linear.set_notification_channel` | Turn one notification category on or off for one delivery channel | `write` | category*, channel*, subscribe* | yes |
| `linear.resend_organization_invite_by_email` | Email a pending invite again, found by the invitee's address | `admin` | email* | yes |
| `linear.update_organization` | Change workspace settings such as name, URL key and Git branch format | `admin` | name, url_key, logo_url, git_branch_format, git_linkback_messages_enabled, git_public_linkback_messages_enabled, fiscal_year_start_month, roadmap_enabled, feed_enabled, project_update_reminder_frequency_in_weeks, project_update_reminders_day, project_update_reminders_hour, oauth_app_review, restrict_agent_invocation_to_members, ai_discussion_summaries_enabled, ai_thread_summaries_enabled, allowed_file_upload_content_types, default_feed_summary_schedule, git_linkback_descriptions_enabled, hipaa_compliance_enabled, pull_request_issue_mode, pull_request_tour_enabled, reduced_personal_information, slack_project_channel_integration_id, slack_project_channel_prefix, suggested_branch_name_enabled, auth_settings, security_settings | yes |
| `linear.export_workspace_csv` | Email the caller a CSV export of the workspace's issues | `admin` | include_private_team_ids, include_restricted_team_ids | yes |
| `linear.list_sessions` | List the viewer's active sign-in sessions | `read` | — | no |
| `linear.list_user_sessions` | List a member's active sign-in sessions | `admin` | user_id* | no |
| `linear.revoke_user_session` | Sign a member out of one session | `admin` | user_id*, session_id* | yes |
| `linear.revoke_all_user_sessions` | Sign a member out of every session | `admin` | user_id* | yes |
| `linear.list_quotas` | List the workspace's resource quotas and limits | `read` | scope, first, after | no |
| `linear.list_usage_alerts` | List usage-based billing alerts | `read` | include_archived, first, after | no |
| `linear.get_usage_alert` | Get one usage-based billing alert | `read` | alert_id* | no |
| `linear.list_integrations` | List installed integrations | `read` | service, include_archived, first, after | no |
| `linear.get_integration` | Get one installed integration | `read` | integration_id* | no |
| `linear.check_integration_scopes` | Check whether an integration was granted the given scopes | `read` | integration_id*, scopes* | no |
| `linear.archive_integration` | Archive an installed integration | `admin` | integration_id* | yes |
| `linear.delete_integration` | Uninstall an integration | `admin` | integration_id*, skip_installation_deletion | yes |
| `linear.list_integration_templates` | List templates linked to integrations, such as Slack channel templates | `read` | include_archived, first, after | no |
| `linear.get_integration_template` | Get one integration template link | `read` | integration_template_id* | no |
| `linear.create_integration_template` | Link a template to an integration, optionally for one external entity | `write` | integration_id*, template_id*, foreign_entity_id | yes |
| `linear.delete_integration_template` | Unlink a template from an integration | `write` | integration_template_id* | yes |
| `linear.list_templates_for_integration` | List templates tied to an integration type | `read` | integration_type* | no |
| `linear.get_integration_settings` | Get Slack and Teams notification settings by ID | `read` | settings_id* | no |
| `linear.create_integration_settings` | Set Slack and Teams notifications for one team, project, initiative or view | `write` | team_id, project_id, initiative_id, custom_view_id, context_view_type, slack_issue_added_to_triage, slack_issue_added_to_view, slack_issue_new_comment, slack_issue_sla_breached, slack_issue_sla_high_risk, slack_issue_status_changed_all, slack_issue_status_changed_done, slack_project_comment_created, slack_project_update_created, slack_project_update_created_to_team, slack_project_update_created_to_workspace, slack_initiative_comment_created, slack_initiative_update_created, microsoft_teams_project_update_created | yes |
| `linear.update_integration_settings` | Change Slack and Teams notification settings | `write` | settings_id*, slack_issue_added_to_triage, slack_issue_added_to_view, slack_issue_new_comment, slack_issue_sla_breached, slack_issue_sla_high_risk, slack_issue_status_changed_all, slack_issue_status_changed_done, slack_project_comment_created, slack_project_update_created, slack_project_update_created_to_team, slack_project_update_created_to_workspace, slack_initiative_comment_created, slack_initiative_update_created, microsoft_teams_project_update_created | yes |
| `linear.list_agent_skills` | List agent skills, optionally by owner, team or sharing | `read` | owner_id, team_id, shared, include_archived, first, after | no |
| `linear.get_agent_skill` | Get one agent skill with its instructions | `read` | skill_id* | no |
| `linear.create_agent_skill` | Create a reusable agent skill with a title, Markdown body and optional team | `write` | title, body*, icon, color, team_id | yes |
| `linear.update_agent_skill` | Change an agent skill's title, body, icon, color or team | `write` | skill_id*, title, body, icon, color, team_id | yes |
| `linear.delete_agent_skill` | Delete an agent skill for everyone it is shared with | `write` | skill_id* | yes |
| `linear.list_agent_sessions` | Agent sessions with status, summary, issue and the app user that ran them | `read` | include_archived, first, after | no |
| `linear.get_agent_session` | Get an agent session with its plan | `read` | session_id* | no |
| `linear.list_agent_activities` | List agent activities, optionally for one session | `read` | session_id, type, include_archived, first, after | no |
| `linear.get_agent_activity` | Get one agent activity: its signal and content, such as an action or reply | `read` | activity_id* | no |
| `linear.list_all_issue_relations` | List issue relations across the whole workspace | `read` | include_archived, first, after | no |
| `linear.list_all_workflow_states` | List workflow states across all teams | `read` | team_id, type, include_archived, first, after | no |
| `linear.update_inbox_notification` | Mark an inbox notification stack read or snooze it | `write` | notification_id*, read, snoozed_until_at, unsnooze | yes |
| `linear.get_dependency_package_metadata` | Look up registry license, publish date and downloads for package versions | `read` | packages* | no |
| `linear.disconnect_external_user` | Disconnect a linked external account, such as Jira, from the viewer | `write` | service*, integration_id | yes |
| `linear.request_integration` | Ask Linear to build an integration that is not available yet | `write` | name*, email | yes |
| `linear.list_archived_integrations` | List GitHub integrations archived in the last 30 days | `read` | — | no |
| `linear.refresh_github_import` | Refresh the repository data of a GitHub import integration | `admin` | integration_id* | yes |
| `linear.remove_github_code_access` | Remove code access from a GitHub integration, keeping the basic app | `admin` | integration_id* | yes |
| `linear.test_gitlab_connection` | Test a self-hosted GitLab connection and clear its auth errors on success | `admin` | integration_id* | yes |
| `linear.set_gitlab_token_rotation` | Turn automatic GitLab token rotation on or off | `admin` | integration_id*, enabled* | yes |
| `linear.rotate_gitlab_token` | Rotate the GitLab token now, revoking the previous one | `admin` | integration_id* | yes |
| `linear.refresh_slack_team_name` | Refresh the Slack workspace name stored on a Slack or Asks integration | `admin` | integration_id* | yes |
| `linear.refresh_google_sheets` | Push fresh data to a Google Sheets export integration now | `admin` | integration_id*, export_type | yes |
| `linear.disconnect_intercom` | Remove the workspace's Intercom integration; needs admin | `admin` | — | yes |
| `linear.unlink_user_identity_provider` | Unlink a guest from their identity provider when SCIM is on | `admin` | user_id* | yes |

\* required

Resolver bindings: `view_id`/`custom_view_id` (list_custom_views), initiative `label_id` (list_initiative_labels), `template_id` (list_templates), `webhook_id` (list_webhooks), `document_id` (list_documents), `initiative_id` (list_initiatives), project `label_id` (list_project_labels), `status_id` (list_project_statuses), `milestone_id`/`project_milestone_id` (list_project_milestones, depends-on project_id); `team_id` (x-enum-from: list_teams); `project_id` (x-enum-from: list_projects); `state_id` (x-enum-from: list_workflow_states, depends-on team_id); `assignee_id` (x-enum-from: list_users); `label_ids[]` (x-enum-from: list_labels); `cycle_id` (x-enum-from: list_cycles, depends-on team_id); `issue_id`, `comment_id`, `attachment_id`, `parent_id` are runtime inputs.

## Scope options

| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `read` | Read teams, projects, issues, users, workflow states, labels, cycles, milestones, documents, initiatives, updates, comments, attachments, search, notifications, views, favorites, templates, customers, releases, schedules, triage, Git automation, email intake, links, integrations, agents, quotas | every capability with `required_scopes: [read]` | on |
| `write` | Create, update, archive and delete issues, projects, teams, cycles, labels, states, documents, initiatives, comments, reactions, attachments, notifications, views, favorites, templates, emojis, customers, releases, triage, Git automation, email intake, links, integration settings, agent skills | every capability with `required_scopes: [write]` | off |
| `timeSchedule:write` | Create, update and delete on-call time schedules | every capability with `required_scopes: [timeSchedule:write]` | off |
| `admin` | Workspace admin: webhooks, audit log, invites, member roles and suspension, workspace settings, CSV export, sessions, integration removal and maintenance | every capability with `required_scopes: [admin]` | off |

## Verify method

**Probe:** `linear.viewer` (GraphQL `query { viewer { id email name displayName admin } }` against `https://api.linear.app/graphql`) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` (for OAuth credentials) or the Personal API Key in `Authorization:` (raw, NOT `Bearer` — Linear PATs use the raw header form). Standard `FlowGenericOAuth2` refresh runs before verify for OAuth.

**Status mapping (Linear is GraphQL — must inspect `errors[]` in addition to HTTP status):**
- 200 with `data.viewer` populated and no `errors` → `verified=true`.
- 200 with `errors[].extensions.code: "AUTHENTICATION_ERROR"` → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 401 / 403 → `INVALID_TOKEN`.
- 429 → `RATE_LIMITED` (transient; Linear returns `X-RateLimit-Requests-Remaining` and a complexity-budget header).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Schema validated.** Every query and mutation the adapter sends is checked against Linear's published SDL (`packages/sdk/src/schema.graphql` in `linear/linear`).
- **Project `state` is legacy.** `ProjectCreateInput`/`ProjectUpdateInput` no longer take `state`. `create_project`/`update_project` still accept `state` and resolve it to the first project status of that type; `status_id` wins when both are set.
- **Internal API fields are not used.** Linear marks some fields `[Internal]` or `[ALPHA]` and can change them without notice. The connector does not select or send them, so there is no unread-count capability (`notificationsUnreadCount` is internal); use `list_inbox_notifications` with `unread_only=true` instead.
- **Not covered on purpose.** Agent writes (`agentActivityCreate`, `agentSessionCreateOnIssue`, `agentSessionCreateOnComment`, `agentSessionUpdate`) only work with an app actor token from an agent install, not the user tokens this connector holds. `fileUpload` returns a signed storage URL that the caller must PUT the file to directly, which the JSON contract cannot carry. `webhookRotateSecret` only returns the new signing secret, which the connector would have to scrub; set a new secret with `update_webhook` instead. `issueImport*` jobs are a one-time onboarding flow: the Asana, Jira and Shortcut variants take the source tool's API token, there is no query to read a job's status, and `issueImportProcess` takes an undocumented mapping object.
- **Search uses `searchIssues`/`searchProjects`/`searchDocuments`.** The old `issueSearch` resolver is deprecated upstream.
- **Batch operations.** `batch_update_issues` takes issue UUIDs only (Linear's `[UUID!]!`); identifiers like ENG-123 are rejected upstream. Both batch capabilities cap at 50 items.
- **Soft delete.** `delete_issue`, `delete_project`, `delete_document` and `delete_initiative` move the entity to Linear's 30 day bin, restorable with the matching `unarchive_*`. `delete_issue` with `permanently_delete=true` skips the bin and is admin-only.

- **GraphQL-only API.** Agents never construct queries. The adapter has hand-written templates per capability with strongly-typed variables — a hard security boundary.
- **Auth header switches by token shape.** OAuth bearer tokens: `Authorization: Bearer <token>`. Personal API keys: `Authorization: <key>` (raw). Adapter detects via `token_type`.
- **Priority scale is 0-4** with 0=None, 1=Urgent, 2=High, 3=Medium, 4=Low. Responses add `priority_label`, which calls 3 `normal`; parameter descriptions use the same word. Atypical — most providers use 1=urgent only.
- **Identifier-or-UUID** for `get_issue`. Linear accepts both ENG-123 (`identifier`) and UUID (`id`). The adapter resolves which via simple regex.
- **State IDs are per-team.** A state from team A cannot be used to create issues in team B; the adapter does not validate this client-side. Linear returns 400 on mismatch.
- **Resolver bindings.** `team_id`/`project_id`/`state_id`/`assignee_id`/`label_ids[]`/`cycle_id` are wired via `x-enum-from` to the corresponding list capabilities (state_id depends on team_id; cycle_id depends on team_id).
- **Comments include rich text via Markdown.** Linear renders Markdown directly — no ADF/HTML wrapping needed.
- **Rate limits are token-bucket per workspace.** GraphQL complexity also counts; long `first: N` with deep nested selections can 429. The adapter caps `limit` at 100-250 per capability.
- **`label_ids` is full-replace on update.** Passing an array replaces the set; to add a label, fetch existing and append.
- **Workflow states have types** (`backlog`, `unstarted`, `started`, `completed`, `cancelled`, `triage`). Surfaced in `list_workflow_states` results — agents can pick by type rather than name.

