# Toggl Track Connector Spec

**Provider ID:** `toggl`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Track time in Toggl Track. Read and manage time entries, projects, tasks, clients, tags and project memberships; read workspaces, organizations and their users; run detailed, summary, weekly and project reports (Reports API v3); manage webhook subscriptions (Webhooks API v1). Also covers favorites, goals, tracking reminders, project alerts, approval timesheets, saved and scheduled reports, rates, user groups, workspace and organization administration, time entry sharing, and reference data. Authenticated user metadata via `get_me`.

## Provider config

```go
"toggl": {
    ID:          "toggl",
    DisplayName: "Toggl Track",
    Description: "Track time, projects, and clients in Toggl Track",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "api_token",
            HelpText: "Scroll to the API Token section at the bottom of your profile page.",
            DocURL:   "https://track.toggl.com/profile",
        },
    },
},
```

## Auth setup (operator notes)

No platform OAuth. The user retrieves their API token from <https://track.toggl.com/profile>:

1. Scroll to the bottom of the profile page.
2. Click "Reveal" and copy the API Token.
3. Paste it into the Connect modal.

The token authenticates over HTTP Basic with `username=<api_token>` and `password="api_token"` (literal string). Email/password Basic is supported by Toggl but intentionally not exposed by this connector.

## Capabilities

API bases: `https://api.track.toggl.com/api/v9` (core), `https://api.track.toggl.com/reports/api/v3` (reports), `https://api.track.toggl.com/webhooks/api/v1` (webhooks). All use the same Basic auth.

### Me

| Capability | Destructive | Description |
|---|---|---|
| `toggl.get_me` | | Authenticated user and default workspace (`api_token` scrubbed) |
| `toggl.update_me` | yes | Update name, email, timezone, week start, default workspace, country (`api_token` scrubbed) |
| `toggl.list_organizations` | | Organizations the user belongs to |
| `toggl.get_quota` | | Remaining hourly API quota per organization |
| `toggl.get_preferences` | | User display and tracking preferences |
| `toggl.list_my_projects` | | Projects across all workspaces (`include_archived`, `since`) |
| `toggl.list_my_tasks` | | Tasks from the user's projects (`offset`/`per_page` paging) |
| `toggl.list_my_tags` | | Tags across all workspaces (`since`) |
| `toggl.list_my_clients` | | Clients across all workspaces (`since`) |

### Workspaces and organizations

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_workspaces` | | Workspaces the user belongs to, from `GET /me/workspaces` (`api_token`, `ical_url` scrubbed) |
| `toggl.get_workspace` | | One workspace (`api_token`, `ical_url` scrubbed) |
| `toggl.list_workspace_users` | | Users in a workspace |
| `toggl.get_organization` | | One organization |
| `toggl.list_organization_users` | | Users in an organization (filter, status, admins, workspaces, page/per_page) |

### Projects and project members

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_projects` | | Projects in a workspace (filter by active, paginate with page/per_page) |
| `toggl.get_project` | | One project |
| `toggl.create_project` | yes | Create a project |
| `toggl.update_project` | yes | Update a project (partial) |
| `toggl.delete_project` | yes | Delete a project; `time_entry_deletion_mode` deletes or unassigns its entries |
| `toggl.pin_project` | yes | Pin or unpin a project for the user |
| `toggl.list_project_users` | | Project memberships (filter by project IDs, user) |
| `toggl.add_project_user` | yes | Add a user to a project |
| `toggl.update_project_user` | yes | Change manager flag, rate, labor cost |
| `toggl.remove_project_user` | yes | Remove a user from a project |

### Tasks

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_tasks` | | Tasks across a workspace (search, sort, page/per_page) |
| `toggl.list_project_tasks` | | Tasks in one project |
| `toggl.get_task` | | One task |
| `toggl.create_task` | yes | Create a task (paid plans) |
| `toggl.update_task` | yes | Update a task (partial) |
| `toggl.delete_task` | yes | Delete a task |

### Clients and tags

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_clients` | | Clients in a workspace (optional `status`, `name`) |
| `toggl.get_client` | | One client |
| `toggl.create_client` | yes | Create a client |
| `toggl.update_client` | yes | Update a client |
| `toggl.delete_client` | yes | Delete a client |
| `toggl.archive_client` | yes | Archive a client and its projects |
| `toggl.restore_client` | yes | Restore a client and all or some of its projects |
| `toggl.list_tags` | | Tags in a workspace |
| `toggl.create_tag` | yes | Create a tag |
| `toggl.update_tag` | yes | Rename a tag |
| `toggl.delete_tag` | yes | Delete a tag |

### Time entries

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_time_entries` | | Entries for the user; filter by `start_date`/`end_date`, cursor via `since`/`before`, optional `meta` |
| `toggl.get_time_entry` | | One entry by ID |
| `toggl.get_current_time_entry` | | Currently running timer (null if none) |
| `toggl.start_time_entry` | yes | Start a new running timer; workspace + optional project/description/start/task_id/billable/tags/tag_ids |
| `toggl.stop_time_entry` | yes | Stop a running entry by workspace_id + time_entry_id |
| `toggl.create_time_entry` | yes | Create historical entry (provide `stop` OR `duration` in seconds) |
| `toggl.update_time_entry` | yes | Edit an entry (partial PUT); `tag_action` adds or removes tags |
| `toggl.bulk_update_time_entries` | yes | JSON Patch up to 100 entries; ops and paths are allow-listed |
| `toggl.delete_time_entry` | yes | Delete an entry |

### Reports (v3)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.get_detailed_report` | | Detailed report rows; returns `next_id`/`next_row_number`/`next_timestamp` cursors from `X-Next-*` headers |
| `toggl.get_detailed_report_totals` | | Totals for the detailed report filters, optional graph |
| `toggl.get_summary_report` | | Summary grouped by projects/clients/users with sub-grouping |
| `toggl.get_weekly_report` | | Weekly report rows |
| `toggl.get_project_summary_report` | | Totals for one project |

Report endpoints are POSTs but read-only. All share the filter set: dates, user/project/client/tag/task/group/time entry IDs, description, billable, rounding, duration bounds.

### Webhooks (v1)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_webhook_event_filters` | | Entity/action pairs available for subscriptions |
| `toggl.get_webhook_limits` | | Max subscriptions and events per subscription |
| `toggl.list_webhook_subscriptions` | | Subscriptions in a workspace (`secret` scrubbed) |
| `toggl.create_webhook_subscription` | yes | Create a subscription (`secret` scrubbed from response) |
| `toggl.update_webhook_subscription` | yes | Replace URL, description and filters. Keeps the current enabled flag unless `enabled` is passed |
| `toggl.set_webhook_subscription_enabled` | yes | Enable or disable a subscription |
| `toggl.delete_webhook_subscription` | yes | Delete a subscription |
| `toggl.ping_webhook_subscription` | yes | Send a test event to the callback URL |

### Reference data

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_countries` |  | List countries Toggl knows, with IDs for profile and billing fields |
| `toggl.list_country_subdivisions` |  | List states or regions of a country |
| `toggl.list_currencies` |  | List currencies Toggl supports |
| `toggl.list_timezones` |  | List timezone names Toggl accepts |
| `toggl.list_timezone_offsets` |  | List timezones with their UTC offsets |

### Me (extended)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_my_workspaces` |  | List the user's workspaces with roles and settings (tokens scrubbed) |
| `toggl.list_my_projects_paginated` |  | List the user's projects across workspaces with cursor paging |
| `toggl.list_my_timesheets` |  | List the user's own approval timesheets |
| `toggl.list_my_track_reminders` |  | Tracking reminders that apply to the user across workspaces (`GET /me/track_reminders`) |
| `toggl.update_preferences` | yes | Update the user's display and notification preferences (`remember_last_project` is sent as the string Toggl expects) |
| `toggl.list_time_entry_sharing` |  | Show who each of the given time entries is shared with |
| `toggl.get_invitation` |  | Look up an organization invitation by its code (signup token scrubbed) |

### Favorites

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_favorites` |  | List saved time entry favorites, for one workspace or all |
| `toggl.create_favorite` | yes | Save a time entry favorite |
| `toggl.update_favorite` | yes | Edit a time entry favorite |
| `toggl.delete_favorite` | yes | Delete a time entry favorite |
| `toggl.create_suggested_favorites` | yes | Create three favorites from the user's recent entries |

### Organizations (extended)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.create_organization` | yes | Create an organization with one workspace, owned by the user |
| `toggl.update_organization` | yes | Rename an organization |
| `toggl.accept_organization_invitation` | yes | Accept an invitation to join an organization |
| `toggl.reject_organization_invitation` | yes | Decline an invitation to join an organization |
| `toggl.get_organization_owner` |  | Get the owner of an organization |
| `toggl.list_organization_roles` |  | List roles available in an organization |
| `toggl.list_audit_logs` |  | Audit log events for an organization between two RFC 3339 date-times, filterable by workspace, entity, action and user. Enterprise plans; other plans get a 403 role denial |
| `toggl.list_organization_groups` |  | List user groups in an organization with their members and workspaces |
| `toggl.create_organization_group` | yes | Create a user group in an organization |
| `toggl.update_organization_group` | yes | Replace a group's name, members and workspaces |
| `toggl.bulk_update_organization_group` | yes | Add or remove group members or workspaces with JSON Patch (`add`/`remove` on `/users` or `/workspaces`, up to 100 each) |
| `toggl.delete_organization_group` | yes | Delete a user group |
| `toggl.create_organization_invitation` | yes | Invite people to an organization by email |
| `toggl.resend_organization_invitation` | yes | Resend an organization invitation email |
| `toggl.list_organization_users_detailed` |  | List organization users with groups, workspaces and invite state |
| `toggl.update_organization_user` | yes | Change a user's details, role, groups or workspaces in an organization |
| `toggl.remove_organization_users` | yes | Remove users from an organization |
| `toggl.create_workspace` | yes | Create a workspace in an organization (tokens scrubbed) |
| `toggl.get_organization_workspace_statistics` |  | Get admins, member counts and group counts for every workspace in an organization |
| `toggl.list_organization_workspace_groups` |  | List user groups assigned to a workspace |
| `toggl.list_organization_workspace_users` |  | List users in a workspace directly or through groups |
| `toggl.remove_organization_workspace_users` | yes | Remove users from a workspace |

### Workspace settings

| Capability | Destructive | Description |
|---|---|---|
| `toggl.update_workspace` | yes | Update workspace name, defaults and admin rules (tokens scrubbed) |
| `toggl.get_workspace_preferences` |  | Get feature switches for a workspace |
| `toggl.update_workspace_preferences` | yes | Turn workspace features such as approvals and expenses on or off |
| `toggl.get_workspace_statistics` |  | Get a workspace's admins, member count and group count |
| `toggl.list_workspace_currencies` |  | List currencies used in a workspace |
| `toggl.get_time_entry_constraints` |  | Get the fields a workspace requires on every time entry |
| `toggl.update_time_entry_constraints` | yes | Set the fields a workspace requires on every time entry |
| `toggl.list_expenses` |  | List work expenses in a workspace |
| `toggl.get_dashboard_all_activity` |  | Get the latest activity of every workspace member |
| `toggl.get_dashboard_most_active` |  | Get the workspace members who tracked the most time |
| `toggl.get_dashboard_top_activity` |  | Get the longest recent activities in a workspace |

### Workspace users and groups

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_workspace_users_by_ids` |  | Get basic details for specific workspace users |
| `toggl.list_workspace_memberships` |  | List workspace memberships with roles, rates and working hours |
| `toggl.update_workspace_membership` | yes | Change a member's role, rates or status in a workspace |
| `toggl.remove_workspace_membership` | yes | Remove a member from a workspace |
| `toggl.create_group` | yes | Create a user group in a workspace |
| `toggl.update_group` | yes | Rename a workspace user group |
| `toggl.delete_group` | yes | Delete a workspace user group |

### Projects (extended)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.get_projects_billable_amounts` |  | Get billable amounts for specific projects |
| `toggl.get_projects_task_count` |  | Count tasks in specific projects |
| `toggl.get_projects_user_count` |  | Count members of specific projects |
| `toggl.list_project_templates` |  | List project templates in a workspace |
| `toggl.bulk_update_projects` | yes | Edit up to 100 projects at once with JSON Patch |
| `toggl.list_project_periods` |  | List recurring periods of a recurring project |
| `toggl.get_project_statistics` |  | Get the first and last time entry dates of a project |
| `toggl.bulk_update_tasks` | yes | Edit up to 100 tasks of a project with JSON Patch |
| `toggl.list_project_users_paginated` |  | List members of specific projects, page by page |
| `toggl.list_project_groups` |  | List user groups attached to specific projects |
| `toggl.add_project_group` | yes | Give a user group access to a project |
| `toggl.remove_project_group` | yes | Remove a user group from a project |

### Clients and tasks (bulk)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_clients_by_ids` |  | Get specific clients by ID |
| `toggl.bulk_archive_clients` | yes | Archive several clients and their projects. Paid plans |
| `toggl.bulk_delete_clients` | yes | Delete several clients |
| `toggl.list_basic_tasks` |  | Search tasks across a workspace with project and client filters |
| `toggl.list_tasks_by_ids` |  | Get tasks for specific projects or task IDs |

### Rates

| Capability | Destructive | Description |
|---|---|---|
| `toggl.create_rate` | yes | Set a billable rate or labor cost on a workspace, member, project or task |
| `toggl.list_rates` |  | List rate history for a workspace, project, task or user |

### Alerts

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_alerts` |  | List project budget alerts in a workspace |
| `toggl.create_alert` | yes | Create a project budget alert |
| `toggl.update_alert` | yes | Replace a project budget alert |
| `toggl.delete_alert` | yes | Delete a project budget alert |
| `toggl.list_alert_deliveries` |  | List when a project alert fired, oldest first, up to 151 per page |

### Goals

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_goals` |  | List time tracking goals in a workspace |
| `toggl.get_goal` |  | Get one goal |
| `toggl.create_goal` | yes | Create a time tracking goal |
| `toggl.update_goal` | yes | Edit a goal's name, target, end date or active flag |
| `toggl.delete_goal` | yes | Delete a goal the user created |

### Track reminders

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_track_reminders` |  | List tracking reminders in a workspace |
| `toggl.create_track_reminder` | yes | Remind people who track too little time |
| `toggl.update_track_reminder` | yes | Replace a tracking reminder |
| `toggl.delete_track_reminder` | yes | Delete a tracking reminder |

### Time entry invitations

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_time_entry_invitations` |  | List time entries other members shared with the user |
| `toggl.respond_time_entry_invitation` | yes | Accept or reject a shared time entry |

### Timesheets

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_timesheet_setups` |  | List approval timesheet setups in a workspace |
| `toggl.create_timesheet_setup` | yes | Set up approval timesheets for members |
| `toggl.update_timesheet_setup` | yes | Change approvers, reminders or end date of a timesheet setup |
| `toggl.delete_timesheet_setup` | yes | Delete a timesheet setup |
| `toggl.list_timesheets` |  | List approval timesheets in a workspace |
| `toggl.update_timesheet` | yes | Approve, reject or reopen one timesheet |
| `toggl.bulk_update_timesheets` | yes | Approve, reject or reopen several timesheets |
| `toggl.get_timesheet_hours` |  | Get expected and tracked hours for several timesheets |
| `toggl.get_timesheet_history` |  | Get the change history of a timesheet |
| `toggl.list_timesheet_time_entries` |  | List the time entries inside a timesheet period |

### Saved and scheduled reports

| Capability | Destructive | Description |
|---|---|---|
| `toggl.list_saved_reports` |  | List saved reports in a workspace |
| `toggl.get_saved_report` |  | Get one saved report |
| `toggl.create_saved_report` | yes | Save report filters under a name |
| `toggl.update_saved_report` | yes | Edit a saved report |
| `toggl.bulk_update_saved_reports` | yes | Edit several saved reports |
| `toggl.delete_saved_report` | yes | Delete a saved report |
| `toggl.bulk_delete_saved_reports` | yes | Delete several saved reports |
| `toggl.list_scheduled_reports` |  | List saved reports that are emailed on a schedule |
| `toggl.create_scheduled_report` | yes | Email a saved report on a schedule |
| `toggl.delete_scheduled_report` | yes | Stop emailing a scheduled report |

### Reports (v3, extended)

Report filter and search helpers are POSTs but read-only. `get_project_trends_insights` uses the Insights API base `https://api.track.toggl.com/insights/api/v1`.

| Capability | Destructive | Description |
|---|---|---|
| `toggl.get_comparative_report` |  | Compare tracked time across periods as a graph |
| `toggl.get_client_trends` |  | Get tracked time trends per client |
| `toggl.get_project_trends` |  | Get tracked time trends per project |
| `toggl.get_user_trends` |  | Get tracked time trends per user |
| `toggl.get_project_trends_insights` |  | Compare project time with a previous period (Insights API) |
| `toggl.get_profitability_report` |  | Get revenue, labor cost and profit per project |
| `toggl.get_projects_summary_report` |  | Get tracked and billable seconds per project and user |
| `toggl.get_shared_report` |  | Load a saved report by its share token |
| `toggl.list_report_clients` |  | List client IDs and names for report filters |
| `toggl.search_report_clients` |  | Search clients with full details for reports |
| `toggl.list_report_projects` |  | List projects for report filters |
| `toggl.search_report_projects` |  | Search projects with full details for reports |
| `toggl.list_report_users` |  | List user IDs and names for report filters |
| `toggl.search_report_users` |  | Search users with email and status for reports |
| `toggl.list_report_tasks` |  | List tasks for report filters |
| `toggl.search_report_tasks` |  | Search tasks with full details for reports |
| `toggl.list_report_project_groups` |  | List user groups linked to projects for report filters |
| `toggl.list_report_project_users` |  | List project members with rates for report filters |
| `toggl.get_report_project_statuses` |  | Get tracked, billable and estimated time for specific projects |
| `toggl.get_report_task_statuses` |  | Get tracked, billable and estimated time for specific tasks |

### Webhooks (extended)

| Capability | Destructive | Description |
|---|---|---|
| `toggl.validate_webhook_subscription` | yes | Confirm a webhook with the code Toggl sent to its URL |

Resolver bindings: `workspace_id` <- list_workspaces; `project_id` <- list_projects; `client_id` <- list_clients; `tag_id` <- list_tags; `task_id` <- list_project_tasks; `user_id` <- list_workspace_users; `project_user_id` <- list_project_users; `organization_id` <- list_organizations; `subscription_id` <- list_webhook_subscriptions; `favorite_id` <- list_favorites; `alert_id` <- list_alerts; `goal_id` <- list_goals; `reminder_id` <- list_track_reminders; `setup_id` <- list_timesheet_setups; `report_id` <- list_saved_reports; `scheduled_report_id` <- list_scheduled_reports; `time_entry_invitation_id` <- list_time_entry_invitations; `workspace_user_id` <- list_workspace_memberships (all depend on `workspace_id`); `group_id` (organization groups) <- list_organization_groups, `organization_user_id` <- list_organization_users and `role_id` <- list_organization_roles (depend on `organization_id`); `country_id` <- list_countries. `time_entry_id`, workspace `group_id`, `project_group_id`, rate `level_id` and invitation codes stay runtime inputs.

## Scope options

N/A — `FlowAPIKey`. `required_scopes` and `scope_options` are empty everywhere. Permissioning lever is capability-level deny, particularly on the capabilities marked destructive above. Admin-only calls (project members, organization users, webhooks, other users' entries) fail with `BAD_REQUEST` carrying Toggl's `forbidden: ...` message when the token's user lacks the role. The credential stays valid.

## Verify method

**Probe:** `toggl.get_me` (`GET https://api.track.toggl.com/api/v9/me`), run once through `probe_verify`. No other capability is tried. Returns the user record with default workspace.

**Credentials exercised:** the stored API token via HTTP Basic Auth with the token as the username and the literal string `api_token` as the password (NOT a Bearer scheme — Toggl uses this idiosyncratic Basic-with-magic-password form).

**Status mapping:**
- 200 → `verified=true` (cache `default_workspace_id` — most write capabilities need it).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` only when the body names a credential failure (incorrect username or password, API token, authentication) or is empty. Any other 403 is a role denial and maps to `BAD_REQUEST` with Toggl's message (`TogglHTTPClient._classify_response`).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** document the `api_token` magic password clearly — it's the kind of detail that gets dropped on adapter rewrites.

## Provider notes

- **HTTP Basic with literal password.** `Authorization: Basic base64(<api_token>:api_token)`. The string `"api_token"` is the literal Toggl convention.
- **IDs are integers.** Workspace, project, client, task, time_entry, tag IDs are all integers — distinct from most providers' UUIDs/strings. The schema declares them as `integer`.
- **Workspace-scoped writes.** Every write capability requires `workspace_id` in the URL path (`/workspaces/{id}/time_entries`).
- **Running-timer negative duration convention.** Toggl uses `duration = -start_time_unix` as the in-progress marker. The adapter handles this when constructing/parsing entries.
- **`created_with` field is set to `constellation-connector`** on create/start — Toggl requires a non-empty `created_with` string on time-entry mutations.
- **`stop_time_entry` requires both workspace_id and time_entry_id.** PATCH `/workspaces/{wid}/time_entries/{tid}/stop`.
- **`create_time_entry` historical mode** needs either `stop` (ISO) or `duration` (seconds). Schema can't express XOR; the adapter enforces.
- **Pagination on `list_projects` is 1-indexed `page`** with `per_page` 1-200. No offset cursor.
- **`list_time_entries` mixes date-range and cursor pagination.** `start_date`/`end_date` for date range, `since` (epoch) and `before` (ISO) for cursor-style "modified since". Distinct from a single-strategy pager.
- **`meta: true`** enriches each entry with denormalized project/client/tag names — useful for read-only flows.
- **Credential scrubbing.** `api_token` is dropped from `/me` and workspace objects, `ical_url` (embeds the calendar-feed token) from workspace objects, `secret` from webhook subscriptions, and the signup `token` from invitation lookups. Workspace records from `list_my_workspaces`, `create_workspace` and `update_workspace` get the same workspace scrub.
- **Path IDs are validated** as positive integers before they reach a URL; bulk paths join validated IDs with commas.
- **String path segments are validated.** Invitation codes, report share tokens and webhook validation codes must match `[A-Za-z0-9_-]`; timesheet `start_date` must be `YYYY-MM-DD`; rate `level` and invitation `action` are enum-checked.
- **JSON Patch bulk edits** (`bulk_update_projects`, `bulk_update_tasks`, `bulk_update_organization_group`, `bulk_update_time_entries`) allow-list `op` and `path` and cap IDs at 100 where the URL carries them. The allowed paths are enums in each schema. Group patches accept only `add`/`remove`, at most 100 operations of at most 100 IDs.
- **Favorites** are written through the workspace-scoped endpoints; `list_favorites` reads `/me/favorites` when no `workspace_id` is given.
- **Reports and webhooks** live on separate bases on the same host; the adapter builds absolute URLs from fixed constants.
- **API quota.** Toggl caps requests per hour per organization and returns 402 when exhausted (mapped to `BAD_REQUEST`). `toggl.get_quota` shows what is left.

## Not covered

Out of scope, by reason:

- **Billing and subscriptions** (plans, invoices, payment records, promo codes, trials): money-moving and owner-only.
- **Credential minting** (`/keys`, `/me/reset_token`, desktop login tokens): would leak or rotate the stored token.
- **Account and ownership changes** (`/me/close_account`, `DELETE /organizations/{id}/users/leave`, owner transfer): irreversible for the token owner.
- **SSO/SAML** login and linked SSO profiles: need a different auth context.
- **Binary transfers**: avatars, workspace logos, data exports, expense receipt upload, PDF/CSV/XLSX report exports.
- **Internal app plumbing**: feature flags, push services, timeline, product email codes, calendar integrations, client-specific (`/me/preferences/{client}`) UI preferences, iCal feed tokens.
- **Undocumented request bodies**: `PATCH /workspaces/{id}/tags` (bulk tag delete), `PATCH /workspaces/{id}/project_users/{ids}` and `PUT /workspaces/{id}/users/{user_id}`; `delete_tag`, `update_project_user` and `update_workspace_membership` cover the same changes.
- **Deprecated**: `GET /workspaces/{id}/groups` (use `list_organization_workspace_groups`). The workspace-scoped `create_group`, `update_group` and `delete_group` keep `group_id` as a runtime input for this reason.
- **Unpaginated audit log export** (`export=true` on `/audit_logs`): returns every event in one response; `list_audit_logs` pages instead.
