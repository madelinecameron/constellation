# Toggl Track: Agent Permissioning Field Catalog

- **Connector path:** `svc-productivity/connector-toggl`
- **Provider docs reviewed:**
  - https://engineering.toggl.com/docs/ (Track API v9, Reports API v3, Webhooks API v1)
  - https://engineering.toggl.com/assets/files/api-bdc6b9918a1df375538d8cff99611b6d.json (API v9 OpenAPI)
  - https://engineering.toggl.com/assets/files/webhooks-479d375ba167e9f885df9356e34a7c4e.json (Webhooks OpenAPI)
- **Capabilities covered:** 196 (87 destructive)

## Summary

Toggl Track uses one API token (HTTP Basic, token as username, literal
`api_token` as password). There are no OAuth scopes, so the only levers are
capability allow/deny and per-field constraints. The token carries every
right its user has: a workspace admin token can change rates, roles and
memberships; an organization admin token can remove people from the whole
organization.

The permissioning hinges are:

- **`workspace_id`**: the allowlist root for almost every capability. Bound
  to `toggl.list_workspaces`. Pin it to the workspaces the agent may touch.
- **`organization_id`**: organization-scoped admin capabilities (users,
  groups, roles, invitations, audit log, workspace creation). It spans every
  workspace in the organization, so a `workspace_id` pin does not limit
  these. Deny the organization capabilities unless the agent needs them.
- **`url_callback`**: webhook destination. Workspace events leave Toggl to
  this URL. Pin allowed hosts.
- **`emails`**: invitation targets. Toggl sends mail to any address.
- **Privilege fields**: `admin_user_ids`, `organization_admin`, `role`,
  `role_id`, `manager`. Deny or fix to safe values.
- **Money fields**: `rate`, `labor_cost`, `amount`, `default_hourly_rate`,
  `fixed_fee`, and the `*_change_mode`/`mode` fields where `override-all`
  rewrites past time.

`/me` capabilities (`list_time_entries`, `get_current_time_entry`,
`get_time_entry`, `list_my_*`) span every workspace the user belongs to and
cannot be pinned by `workspace_id`. Writes are pinnable; these reads are not.

Credential material is scrubbed in the adapter: `api_token` (user and
workspace records), `ical_url`, webhook `secret` and invitation tokens.
A 403 for a role the token lacks maps to `BAD_REQUEST`; only credential
failures map to `INVALID_TOKEN`.

## High-risk capabilities

| Area | Capabilities | Why | Suggested default |
|---|---|---|---|
| Organization membership | `update_organization_user`, `remove_organization_users`, `remove_organization_workspace_users`, `create_organization_group`, `update_organization_group`, `bulk_update_organization_group`, `delete_organization_group` | Grant or revoke admin, change roles, remove people from the organization. | deny |
| Workspace membership and roles | `update_workspace_membership`, `remove_workspace_membership`, `update_workspace`, `add_project_user`, `update_project_user`, `remove_project_user`, `add_project_group`, `remove_project_group` | Change who can see and edit what; `admin_user_ids`, `role`, `role_id` and `manager` escalate privilege. | deny |
| Invitations (send email) | `create_organization_invitation`, `resend_organization_invitation` | Email any address and grant workspace access on accept. Pin `emails` to allowed domains. | deny |
| Rates and costs | `create_rate`, `update_workspace_membership`, `add_project_user`, `update_project_user`, `create_project`, `update_project`, `update_workspace`, `create_workspace` | Change billable amounts and labor costs. `override-all` rewrites history. | deny |
| Webhooks (data leaves Toggl) | `create_webhook_subscription`, `update_webhook_subscription`, `set_webhook_subscription_enabled`, `ping_webhook_subscription`, `validate_webhook_subscription` | Send workspace events to `url_callback`. Pin allowed hosts. | deny |
| Bulk edits and deletes | `bulk_update_time_entries`, `bulk_update_projects`, `bulk_update_tasks`, `bulk_archive_clients`, `bulk_delete_clients`, `bulk_update_saved_reports`, `bulk_delete_saved_reports`, `bulk_update_timesheets` | Up to 100 records per call. Cap `max-items` or deny. | deny |
| Timesheet approval | `update_timesheet`, `bulk_update_timesheets` | Approve or reject other people's time; `force_approved` skips the approver. | deny |
| Public data | `create_saved_report`, `update_saved_report`, `create_favorite`, `update_favorite` | `public` exposes report data to anyone with the link or the whole workspace. | deny |
| Outbound messages | `create_track_reminder`, `update_track_reminder`, `create_alert`, `update_alert`, `create_scheduled_report`, `create_timesheet_setup`, `update_timesheet_setup` | Send emails or Slack messages to members on a schedule. | deny |

## Capabilities

Each entry lists the fields that matter for permissioning. Fields not listed
are filters, paging or plain record fields with no permissioning weight.
`Bound to` means the field resolves against that list capability.

### Me

#### `toggl.get_me` (read-only)

Get the authenticated user and their default workspace

_No permissioning fields._

Read-only identity probe. `api_token` is scrubbed from the response.

#### `toggl.update_me` (destructive)

Update the authenticated user's profile. Destructive: changes account settings.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `email` | Changes the login email of the target user. | deny |  |
| `default_workspace_id` | Changes the user's default workspace. | `allowlist` | `list_workspaces` |

Password fields are not exposed. `api_token` is scrubbed from the response.

#### `toggl.list_organizations` (read-only)

List organizations the authenticated user belongs to

_No permissioning fields._

#### `toggl.get_quota` (read-only)

Get the remaining hourly API quota for each of the user's organizations

_No permissioning fields._

#### `toggl.get_preferences` (read-only)

Get the authenticated user's display and tracking preferences

_No permissioning fields._

#### `toggl.list_my_projects` (read-only)

List projects across all workspaces that the authenticated user can track to

_No permissioning fields._

#### `toggl.list_my_tasks` (read-only)

List tasks from projects the authenticated user takes part in

_No permissioning fields._

#### `toggl.list_my_tags` (read-only)

List tags across all of the authenticated user's workspaces

_No permissioning fields._

#### `toggl.list_my_clients` (read-only)

List clients across all of the authenticated user's workspaces

_No permissioning fields._

### Workspaces and organizations

#### `toggl.list_workspaces` (read-only)

List workspaces the authenticated user belongs to

_No permissioning fields._

Source for the `workspace_id` binding. `api_token` and `ical_url` are scrubbed.

#### `toggl.get_workspace` (read-only)

Get settings and plan details for one workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

`api_token` and `ical_url` are scrubbed.

#### `toggl.list_workspace_users` (read-only)

List users who belong to a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_organization` (read-only)

Get one organization's details and plan

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |

#### `toggl.list_organization_users` (read-only)

List users in an organization, with their roles and workspaces

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `workspace_ids` | Workspaces affected or granted. | `allowlist` |  |

### Projects and project members

#### `toggl.list_projects` (read-only)

List projects in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_project` (read-only)

Get one project in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |

#### `toggl.create_project` (destructive)

Create a project in a workspace. Destructive: adds a project visible to the workspace.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |
| `client_id` | Per-workspace client. | `allowlist` (depends on workspace_id) | `list_clients` |
| `rate` | Billable rate. Changes invoiced amounts. | `max` |  |
| `fixed_fee` | Project fixed fee. | `max` |  |
| `start_date` | Bounds the date range. | `regex` (date) |  |
| `end_date` | Bounds the date range. | `regex` (date) |  |

#### `toggl.update_project` (destructive)

Update a project's name, client, rates or status. Destructive: changes a shared project.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `name` | Free-text name. | `max-length` |  |
| `client_id` | Per-workspace client. | `allowlist` (depends on workspace_id) | `list_clients` |
| `rate` | Billable rate. Changes invoiced amounts. | `max` |  |
| `fixed_fee` | Project fixed fee. | `max` |  |
| `start_date` | Bounds the date range. | `regex` (date) |  |
| `end_date` | Bounds the date range. | `regex` (date) |  |

#### `toggl.delete_project` (destructive)

Delete a project. Destructive: permanent, and can delete its time entries too.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `time_entry_deletion_mode` | delete also removes the project's time entries. | `enum` [unassign] |  |

Permanent. `time_entry_deletion_mode=delete` also deletes tracked time.

#### `toggl.pin_project` (destructive)

Pin or unpin a project at the top of the user's project list. Destructive: changes list order.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |

#### `toggl.list_project_users` (read-only)

List project memberships in a workspace, with manager flags and rates

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |
| `user_id` | Targets another member, not just the token owner. | none | `list_workspace_users` |

#### `toggl.add_project_user` (destructive)

Add a workspace user to a project. Destructive: grants project access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `user_id` | Targets another member, not just the token owner. | `allowlist` for writes | `list_workspace_users` |
| `manager` | Makes the user a project manager. | `const` false |  |
| `rate` | Billable rate. Changes invoiced amounts. | `max` |  |
| `rate_change_mode` | override-all rewrites rates on past time. | `enum` [start-today] |  |
| `labor_cost` | Labor cost. Changes cost reporting. | `max` |  |
| `labor_cost_change_mode` | override-all rewrites costs on past time. | `enum` [start-today] |  |

#### `toggl.update_project_user` (destructive)

Change a project member's manager flag, rate or labor cost. Destructive: affects billing.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_user_id` | Targets one project membership. | none | `list_project_users` |
| `manager` | Makes the user a project manager. | `const` false |  |
| `rate` | Billable rate. Changes invoiced amounts. | `max` |  |
| `rate_change_mode` | override-all rewrites rates on past time. | `enum` [start-today] |  |
| `labor_cost` | Labor cost. Changes cost reporting. | `max` |  |
| `labor_cost_change_mode` | override-all rewrites costs on past time. | `enum` [start-today] |  |

#### `toggl.remove_project_user` (destructive)

Remove a user from a project. Destructive: revokes project access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_user_id` | Targets one project membership. | none | `list_project_users` |

### Tasks

#### `toggl.list_tasks` (read-only)

List tasks across all projects in a workspace, with paging and search

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |

#### `toggl.list_project_tasks` (read-only)

List tasks in one project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |

#### `toggl.get_task` (read-only)

Get one task in a project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |
| `task_id` | Per-project task. | none | `list_project_tasks` |

#### `toggl.create_task` (destructive)

Create a task in a project (paid plans). Destructive: adds a task to a shared project.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `name` | Free-text name. | `max-length` |  |
| `user_id` | Targets another member, not just the token owner. | `allowlist` for writes | `list_workspace_users` |

#### `toggl.update_task` (destructive)

Rename, reassign, re-estimate or close a task. Destructive: changes a shared task.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `task_id` | Per-project task. | none | `list_project_tasks` |
| `name` | Free-text name. | `max-length` |  |
| `user_id` | Targets another member, not just the token owner. | `allowlist` for writes | `list_workspace_users` |

#### `toggl.delete_task` (destructive)

Delete a task from a project. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `task_id` | Per-project task. | none | `list_project_tasks` |

### Clients and tags

#### `toggl.list_clients` (read-only)

List clients in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `status` | Approves or rejects timesheets. | none |  |
| `name` | Free-text name. | none |  |

#### `toggl.list_tags` (read-only)

List tags in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_client` (read-only)

Get one client in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_id` | Per-workspace client. | none | `list_clients` |

#### `toggl.create_client` (destructive)

Create a client in a workspace. Destructive: adds a client visible to the workspace.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.update_client` (destructive)

Rename a client or change its notes. Destructive: changes a shared client.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_id` | Per-workspace client. | `allowlist` (depends on workspace_id) | `list_clients` |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.delete_client` (destructive)

Delete a client. Destructive: permanent, and its projects lose the client.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_id` | Per-workspace client. | `allowlist` (depends on workspace_id) | `list_clients` |

#### `toggl.archive_client` (destructive)

Archive a client and its projects (paid plans). Destructive: hides them from tracking.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_id` | Per-workspace client. | `allowlist` (depends on workspace_id) | `list_clients` |

#### `toggl.restore_client` (destructive)

Restore an archived client and some or all of its projects. Destructive: reactivates them.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_id` | Per-workspace client. | `allowlist` (depends on workspace_id) | `list_clients` |
| `restore_all_projects` | Restores every archived project of the client. | none |  |
| `project_ids` | Bulk or filter target. | `max-items` on writes |  |

#### `toggl.create_tag` (destructive)

Create a tag in a workspace. Destructive: adds a tag visible to the workspace.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.update_tag` (destructive)

Rename a tag. Destructive: renames it on every tagged time entry.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `tag_id` | Per-workspace tag. | none | `list_tags` |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.delete_tag` (destructive)

Delete a tag. Destructive: permanent, and removes it from every time entry.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `tag_id` | Per-workspace tag. | none | `list_tags` |

### Time entries

#### `toggl.list_time_entries` (read-only)

List time entries for the authenticated user, optionally filtered by date range

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |

`/me` endpoint: spans every workspace the user belongs to. No server-side workspace filter.

#### `toggl.get_current_time_entry` (read-only)

Get the currently running time entry (or null if no timer is running)

_No permissioning fields._

`/me` endpoint: surfaces a running timer in any workspace.

#### `toggl.start_time_entry` (destructive)

Start a new running timer in a workspace. Destructive: mutates the user's tracked-time ledger.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `start` | Timestamp or paging cursor. | `regex` (date-time) on writes |  |
| `task_id` | Per-project task. | none |  |

`duration` is fixed to -1 and `created_with` to `constellation-connector`. Neither is exposed.

#### `toggl.stop_time_entry` (destructive)

Stop a running time entry. Destructive: closes the currently-running ledger entry.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `time_entry_id` | Opaque runtime ID from list_time_entries. | none |  |

#### `toggl.create_time_entry` (destructive)

Log a finished time entry with a stop time or duration. Destructive: writes tracked time.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `start` | Timestamp or paging cursor. | `regex` (date-time) on writes |  |
| `stop` | End timestamp. | `regex` (date-time) |  |
| `duration` | Seconds tracked. | `max` |  |
| `task_id` | Per-project task. | none |  |

`created_with` is fixed to `constellation-connector`. Needs `stop` or `duration`; the adapter enforces it.

#### `toggl.get_time_entry` (read-only)

Get one time entry the authenticated user can access

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `time_entry_id` | Opaque runtime ID from list_time_entries. | none |  |

`/me` endpoint: no workspace pin.

#### `toggl.update_time_entry` (destructive)

Edit a time entry's times, description, project or tags. Destructive: rewrites tracked time.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `time_entry_id` | Opaque runtime ID from list_time_entries. | none |  |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `task_id` | Per-project task. | none |  |
| `start` | Timestamp or paging cursor. | `regex` (date-time) on writes |  |
| `stop` | End timestamp. | `regex` (date-time) |  |
| `duration` | Seconds tracked. | `max` |  |
| `user_id` | Targets another member, not just the token owner. | `allowlist` for writes | `list_workspace_users` |

#### `toggl.bulk_update_time_entries` (destructive)

Apply the same field changes to up to 100 time entries. Destructive: rewrites tracked time.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `time_entry_ids` | Bulk target, up to 100 entries. | `max-items` |  |
| `operations` | JSON Patch applied to every listed record. Paths are enums. | `enum` on path |  |

#### `toggl.delete_time_entry` (destructive)

Delete a time entry. Destructive: permanently removes tracked time.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `time_entry_id` | Opaque runtime ID from list_time_entries. | none |  |

### Reports (v3)

#### `toggl.get_detailed_report` (read-only)

Run a detailed report: every matching time entry in a workspace, paged

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `time_entry_ids` | Bulk target, up to 100 entries. | none |  |
| `description` | Free text the agent writes or searches. | none |  |
| `hide_amounts` | Hides money columns in report output. | none |  |

#### `toggl.get_detailed_report_totals` (read-only)

Get total tracked and billable time for a detailed report's filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `time_entry_ids` | Bulk target, up to 100 entries. | none |  |
| `description` | Free text the agent writes or searches. | none |  |

#### `toggl.get_summary_report` (read-only)

Run a summary report: tracked time grouped by project, client or user

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `time_entry_ids` | Bulk target, up to 100 entries. | none |  |
| `description` | Free text the agent writes or searches. | none |  |

#### `toggl.get_weekly_report` (read-only)

Run a weekly report: tracked time per day for each user and project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `time_entry_ids` | Bulk target, up to 100 entries. | none |  |
| `description` | Free text the agent writes or searches. | none |  |

#### `toggl.get_project_summary_report` (read-only)

Get tracked time and billable amounts for one project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |

### Webhooks (v1)

#### `toggl.list_webhook_event_filters` (read-only)

List the entity and action pairs webhooks can subscribe to

_No permissioning fields._

#### `toggl.get_webhook_limits` (read-only)

Get the webhook subscription limits for a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.list_webhook_subscriptions` (read-only)

List webhook subscriptions in a workspace (signing secrets are removed)

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

`secret` is scrubbed.

#### `toggl.create_webhook_subscription` (destructive)

Create a webhook that sends workspace events to a URL. Destructive: sends data off-platform.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `url_callback` | Destination for workspace event data. Data leaves Toggl. | `regex` (allowed hosts) |  |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `event_filters` | Which entities and actions are sent off-platform. | `allowlist` |  |
| `enabled` | Turns event delivery on or off. | none |  |
| `secret` | Webhook signing secret chosen by the caller. | none |  |

`secret` is scrubbed from the response. `enabled` defaults to true.

#### `toggl.update_webhook_subscription` (destructive)

Replace a webhook's URL, label and event filters. Destructive: redirects event data.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `url_callback` | Destination for workspace event data. Data leaves Toggl. | `regex` (allowed hosts) |  |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `event_filters` | Which entities and actions are sent off-platform. | `allowlist` |  |
| `enabled` | Turns event delivery on or off. | none |  |
| `secret` | Webhook signing secret chosen by the caller. | none |  |
| `subscription_id` | Webhook subscription in the workspace. | none | `list_webhook_subscriptions` |

Full replace. Keeps the current `enabled` value unless the caller passes one. `secret` is scrubbed.

#### `toggl.set_webhook_subscription_enabled` (destructive)

Enable or disable a webhook subscription. Destructive: starts or stops event delivery.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `subscription_id` | Webhook subscription in the workspace. | none | `list_webhook_subscriptions` |
| `enabled` | Turns event delivery on or off. | none |  |

#### `toggl.delete_webhook_subscription` (destructive)

Delete a webhook subscription. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `subscription_id` | Webhook subscription in the workspace. | none | `list_webhook_subscriptions` |

#### `toggl.ping_webhook_subscription` (destructive)

Send a test event to a webhook's URL. Destructive: makes an outbound request.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `subscription_id` | Webhook subscription in the workspace. | none | `list_webhook_subscriptions` |

Makes Toggl send a request to the stored callback URL.

### Reference data

#### `toggl.list_countries` (read-only)

List countries Toggl knows, with IDs for profile and billing fields

_No permissioning fields._

#### `toggl.list_country_subdivisions` (read-only)

List states or regions of a country

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `country_id` | Bound ID. | none | `list_countries` |

#### `toggl.list_currencies` (read-only)

List currencies Toggl supports

_No permissioning fields._

#### `toggl.list_timezones` (read-only)

List timezone names Toggl accepts

_No permissioning fields._

#### `toggl.list_timezone_offsets` (read-only)

List timezones with their UTC offsets

_No permissioning fields._

### Me (extended)

#### `toggl.list_my_workspaces` (read-only)

List the user's workspaces with roles and settings (tokens scrubbed)

_No permissioning fields._

`api_token` and `ical_url` are scrubbed.

#### `toggl.list_my_projects_paginated` (read-only)

List the user's projects across workspaces with cursor paging

_No permissioning fields._

#### `toggl.list_my_timesheets` (read-only)

List the user's own approval timesheets

_No permissioning fields._

#### `toggl.list_my_track_reminders` (read-only)

List tracking reminders that apply to the user across workspaces

_No permissioning fields._

#### `toggl.update_preferences` (destructive)

Update the user's display and notification preferences. Destructive: changes account settings.

_No permissioning fields._

#### `toggl.list_time_entry_sharing` (read-only)

Show who each of the given time entries is shared with

_No permissioning fields._

#### `toggl.get_invitation` (read-only)

Look up an organization invitation by its code (signup token scrubbed)

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `invitation_code` | Invitation code from an email link. | none |  |

Invitation token is scrubbed.

### Favorites

#### `toggl.list_favorites` (read-only)

List saved time entry favorites, for one workspace or all

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.create_favorite` (destructive)

Save a time entry favorite. Destructive: adds a record.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `task_id` | Per-project task. | none |  |
| `public` | Makes the report or favorite visible to the workspace or anyone with the link. | `const` false |  |

#### `toggl.update_favorite` (destructive)

Edit a time entry favorite. Destructive: overwrites fields.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `favorite_id` | Bound ID. | none | `list_favorites` |
| `description` | Free text the agent writes or searches. | `max-length` |  |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `task_id` | Per-project task. | none |  |
| `public` | Makes the report or favorite visible to the workspace or anyone with the link. | `const` false |  |

#### `toggl.delete_favorite` (destructive)

Delete a time entry favorite. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `favorite_id` | Bound ID. | none | `list_favorites` |

#### `toggl.create_suggested_favorites` (destructive)

Create three favorites from the user's recent entries. Destructive: adds records.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

### Organizations (extended)

#### `toggl.create_organization` (destructive)

Create an organization with one workspace, owned by the user. Destructive: adds an organization.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `name` | Free-text name. | `max-length` |  |

Creates a new organization and workspace owned by the token user.

#### `toggl.update_organization` (destructive)

Rename an organization. Destructive: changes organization settings.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.accept_organization_invitation` (destructive)

Accept an invitation to join an organization. Destructive: joins the organization.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `invitation_code` | Invitation code from an email link. | none |  |

Joins the token user to another organization.

#### `toggl.reject_organization_invitation` (destructive)

Decline an invitation to join an organization. Destructive: discards the invitation.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `invitation_code` | Invitation code from an email link. | none |  |

#### `toggl.get_organization_owner` (read-only)

Get the owner of an organization

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |

#### `toggl.list_organization_roles` (read-only)

List roles available in an organization

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |

#### `toggl.list_audit_logs` (read-only)

List audit log events for an organization in a time range. Enterprise plans.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `from` | Start of audit range, RFC 3339. | none |  |
| `to` | End of audit range, RFC 3339. | none |  |
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `user_id` | Targets another member, not just the token owner. | none |  |

Enterprise plans only. Other plans get a 403 role denial (`BAD_REQUEST`).

#### `toggl.list_organization_groups` (read-only)

List user groups in an organization with their members and workspaces

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `name` | Free-text name. | none |  |
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.create_organization_group` (destructive)

Create a user group in an organization. Destructive: adds a group.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `name` | Free-text name. | `max-length` |  |
| `user_ids` | Targets other members. | `allowlist` for writes |  |
| `workspace_ids` | Workspaces affected or granted. | `allowlist` |  |

#### `toggl.update_organization_group` (destructive)

Replace a group's name, members and workspaces. Destructive: overwrites membership.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `group_id` | User group; grants project or workspace access to its members. | `allowlist` | `list_organization_groups` |
| `name` | Free-text name. | `max-length` |  |
| `user_ids` | Targets other members. | `allowlist` for writes |  |
| `workspace_ids` | Workspaces affected or granted. | `allowlist` |  |

#### `toggl.bulk_update_organization_group` (destructive)

Add or remove group members or workspaces with JSON Patch. Destructive: changes membership.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `group_id` | User group; grants project or workspace access to its members. | `allowlist` | `list_organization_groups` |
| `operations` | JSON Patch applied to every listed record. Paths are enums. | `enum` on path |  |

#### `toggl.delete_organization_group` (destructive)

Delete a user group. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `group_id` | User group; grants project or workspace access to its members. | `allowlist` | `list_organization_groups` |

#### `toggl.create_organization_invitation` (destructive)

Invite people to an organization by email. Destructive: sends invitation emails.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `emails` | Sends invitation emails to any address. | `regex` (allowed domain) |  |
| `workspaces` | Workspace access granted to a user or invitee. | `allowlist` |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `skip_email` | Invite without notifying the invitee. | none |  |

#### `toggl.resend_organization_invitation` (destructive)

Resend an organization invitation email. Destructive: sends an email.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `invitation_id` | Pending invitation ID. | none |  |

#### `toggl.list_organization_users_detailed` (read-only)

List organization users with groups, workspaces and invite state

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `workspace_ids` | Workspaces affected or granted. | `allowlist` |  |

#### `toggl.update_organization_user` (destructive)

Change a user's details, role, groups or workspaces in an organization. Destructive: changes access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `organization_user_id` | Targets one organization member. | `allowlist` | `list_organization_users` |
| `email` | Changes the login email of the target user. | deny |  |
| `name` | Free-text name. | `max-length` |  |
| `inactive` | Deactivates a member. | none |  |
| `organization_admin` | Grants or revokes organization admin. | deny or `const` false |  |
| `role_id` | Organization role; can grant admin. | `allowlist` | `list_organization_roles` |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `workspaces` | Workspace access granted to a user or invitee. | `allowlist` |  |

#### `toggl.remove_organization_users` (destructive)

Remove users from an organization. Destructive: revokes their access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `organization_user_ids` | Removes many organization members at once. | `max-items` |  |

Removes users from the whole organization and all its workspaces.

#### `toggl.create_workspace` (destructive)

Create a workspace in an organization (tokens scrubbed). Destructive: adds a workspace.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `name` | Free-text name. | `max-length` |  |
| `admin_user_ids` | Grants workspace admin. | deny or `allowlist` |  |
| `default_hourly_rate` | Workspace default rate. | `max` |  |
| `rate_change_mode` | override-all rewrites rates on past time. | `enum` [start-today] |  |

#### `toggl.get_organization_workspace_statistics` (read-only)

Get admins, member counts and group counts for every workspace in an organization

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |

#### `toggl.list_organization_workspace_groups` (read-only)

List user groups assigned to a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.list_organization_workspace_users` (read-only)

List users in a workspace directly or through groups

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |

#### `toggl.remove_organization_workspace_users` (destructive)

Remove users from a workspace. Destructive: revokes their access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `organization_id` | Organization-wide admin scope; spans every workspace in it. | `allowlist` | `list_organizations` |
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `workspace_user_ids` | Removes many workspace members at once. | `max-items` |  |

### Workspace settings

#### `toggl.update_workspace` (destructive)

Update workspace name, defaults and admin rules (tokens scrubbed). Destructive: changes settings.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |
| `admin_user_ids` | Grants workspace admin. | deny or `allowlist` |  |
| `default_hourly_rate` | Workspace default rate. | `max` |  |
| `rate_change_mode` | override-all rewrites rates on past time. | `enum` [start-today] |  |

#### `toggl.get_workspace_preferences` (read-only)

Get feature switches for a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.update_workspace_preferences` (destructive)

Turn workspace features such as approvals and expenses on or off. Destructive: changes settings.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_workspace_statistics` (read-only)

Get a workspace's admins, member count and group count

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.list_workspace_currencies` (read-only)

List currencies used in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_time_entry_constraints` (read-only)

Get the fields a workspace requires on every time entry

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.update_time_entry_constraints` (destructive)

Set the fields a workspace requires on every time entry. Destructive: changes settings.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.list_expenses` (read-only)

List work expenses in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_dashboard_all_activity` (read-only)

Get the latest activity of every workspace member

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_dashboard_most_active` (read-only)

Get the workspace members who tracked the most time

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_dashboard_top_activity` (read-only)

Get the longest recent activities in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

### Workspace users and groups

#### `toggl.list_workspace_users_by_ids` (read-only)

Get basic details for specific workspace users

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `user_ids` | Targets other members. | none |  |

#### `toggl.list_workspace_memberships` (read-only)

List workspace memberships with roles, rates and working hours

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.update_workspace_membership` (destructive)

Change a member's role, rates or status in a workspace. Destructive: changes access and rates.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `workspace_user_id` | Targets one workspace membership. | `allowlist` | `list_workspace_memberships` |
| `inactive` | Deactivates a member. | none |  |
| `role` | Workspace role; can grant admin. | `enum` subset |  |
| `role_id` | Organization role; can grant admin. | `allowlist` |  |
| `rate` | Billable rate. Changes invoiced amounts. | `max` |  |
| `rate_change_mode` | override-all rewrites rates on past time. | `enum` [start-today] |  |
| `labor_cost` | Labor cost. Changes cost reporting. | `max` |  |
| `labor_cost_change_mode` | override-all rewrites costs on past time. | `enum` [start-today] |  |

#### `toggl.remove_workspace_membership` (destructive)

Remove a member from a workspace. Destructive: revokes their access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `workspace_user_id` | Targets one workspace membership. | `allowlist` | `list_workspace_memberships` |

#### `toggl.create_group` (destructive)

Create a user group in a workspace. Destructive: adds a group.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.update_group` (destructive)

Rename a workspace user group. Destructive: overwrites the name.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `group_id` | User group; grants project or workspace access to its members. | `allowlist` |  |
| `name` | Free-text name. | `max-length` |  |

#### `toggl.delete_group` (destructive)

Delete a workspace user group. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `group_id` | User group; grants project or workspace access to its members. | `allowlist` |  |

### Projects (extended)

#### `toggl.get_projects_billable_amounts` (read-only)

Get billable amounts for specific projects

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.get_projects_task_count` (read-only)

Count tasks in specific projects

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.get_projects_user_count` (read-only)

Count members of specific projects

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.list_project_templates` (read-only)

List project templates in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.bulk_update_projects` (destructive)

Edit up to 100 projects at once with JSON Patch. Destructive: changes many records.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | `max-items` on writes |  |
| `operations` | JSON Patch applied to every listed record. Paths are enums. | `enum` on path |  |

#### `toggl.list_project_periods` (read-only)

List recurring periods of a recurring project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |

#### `toggl.get_project_statistics` (read-only)

Get the first and last time entry dates of a project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |

#### `toggl.bulk_update_tasks` (destructive)

Edit up to 100 tasks of a project with JSON Patch. Destructive: changes many records.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `task_ids` | Bulk or filter target. | `max-items` on writes |  |
| `operations` | JSON Patch applied to every listed record. Paths are enums. | `enum` on path |  |

#### `toggl.list_project_users_paginated` (read-only)

List members of specific projects, page by page

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.list_project_groups` (read-only)

List user groups attached to specific projects

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.add_project_group` (destructive)

Give a user group access to a project. Destructive: grants access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `group_id` | User group; grants project or workspace access to its members. | `allowlist` |  |

#### `toggl.remove_project_group` (destructive)

Remove a user group from a project. Destructive: revokes access.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

### Clients and tasks (bulk)

#### `toggl.list_clients_by_ids` (read-only)

Get specific clients by ID

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_ids` | Bulk or filter target. | none |  |

#### `toggl.bulk_archive_clients` (destructive)

Archive several clients and their projects. Paid plans. Destructive: archives records.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_ids` | Bulk or filter target. | `max-items` on writes |  |

#### `toggl.bulk_delete_clients` (destructive)

Delete several clients. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `client_ids` | Bulk or filter target. | `max-items` on writes |  |

Permanent.

#### `toggl.list_basic_tasks` (read-only)

Search tasks across a workspace with project and client filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | none | `list_projects` |
| `project_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |

#### `toggl.list_tasks_by_ids` (read-only)

Get tasks for specific projects or task IDs

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |

### Rates

#### `toggl.create_rate` (destructive)

Set a billable rate or labor cost on a workspace, member, project or task. Destructive: sets rates.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `level` | Which entity the rate applies to. | `enum` subset |  |
| `level_id` | Runtime ID of the rated entity. | none |  |
| `amount` | Rate amount. Changes invoiced amounts or costs. | `max` |  |
| `mode` | override-all rewrites rates on past time. | `enum` [start-today] |  |
| `start` | Timestamp or paging cursor. | `regex` (date-time) on writes |  |

#### `toggl.list_rates` (read-only)

List rate history for a workspace, project, task or user

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `level` | Which entity the rate applies to. | none |  |
| `level_id` | Runtime ID of the rated entity. | none |  |

### Alerts

#### `toggl.list_alerts` (read-only)

List project budget alerts in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.create_alert` (destructive)

Create a project budget alert. Destructive: adds an alert that emails people.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `receiver_user_ids` | Who gets alert notifications. | `allowlist` |  |

#### `toggl.update_alert` (destructive)

Replace a project budget alert. Destructive: overwrites the alert.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_id` | Per-workspace project. Server checks it belongs to the workspace. | `allowlist` (depends on workspace_id) | `list_projects` |
| `receiver_user_ids` | Who gets alert notifications. | `allowlist` |  |
| `alert_id` | Bound ID. | none | `list_alerts` |

#### `toggl.delete_alert` (destructive)

Delete a project budget alert. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `alert_id` | Bound ID. | none | `list_alerts` |

#### `toggl.list_alert_deliveries` (read-only)

List when a project alert fired, oldest first, up to 151 per page

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `alert_id` | Bound ID. | none | `list_alerts` |

### Goals

#### `toggl.list_goals` (read-only)

List time tracking goals in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.get_goal` (read-only)

Get one goal

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `goal_id` | Bound ID. | none | `list_goals` |

#### `toggl.create_goal` (destructive)

Create a time tracking goal. Destructive: adds a goal.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |
| `end_date` | Bounds the date range. | `regex` (date) |  |
| `start_date` | Bounds the date range. | `regex` (date) |  |
| `project_ids` | Bulk or filter target. | `max-items` on writes |  |
| `task_ids` | Bulk or filter target. | `max-items` on writes |  |
| `user_id` | Targets another member, not just the token owner. | `allowlist` for writes | `list_workspace_users` |

#### `toggl.update_goal` (destructive)

Edit a goal's name, target, end date or active flag. Destructive: overwrites fields.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `goal_id` | Bound ID. | none | `list_goals` |
| `name` | Free-text name. | `max-length` |  |
| `end_date` | Bounds the date range. | `regex` (date) |  |

#### `toggl.delete_goal` (destructive)

Delete a goal the user created. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `goal_id` | Bound ID. | none | `list_goals` |

### Track reminders

#### `toggl.list_track_reminders` (read-only)

List tracking reminders in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.create_track_reminder` (destructive)

Remind people who track too little time. Destructive: adds a reminder that sends messages.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `frequency` | How often reminders or scheduled reports go out. | none |  |
| `user_ids` | Targets other members. | `allowlist` for writes |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `email_reminder_enabled` | Sends emails to members. | none |  |
| `slack_reminder_enabled` | Sends Slack messages to members. | none |  |

#### `toggl.update_track_reminder` (destructive)

Replace a tracking reminder. Destructive: overwrites the reminder.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `reminder_id` | Bound ID. | none | `list_track_reminders` |
| `frequency` | How often reminders or scheduled reports go out. | none |  |
| `user_ids` | Targets other members. | `allowlist` for writes |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `email_reminder_enabled` | Sends emails to members. | none |  |
| `slack_reminder_enabled` | Sends Slack messages to members. | none |  |

#### `toggl.delete_track_reminder` (destructive)

Delete a tracking reminder. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `reminder_id` | Bound ID. | none | `list_track_reminders` |

### Time entry invitations

#### `toggl.list_time_entry_invitations` (read-only)

List time entries other members shared with the user

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.respond_time_entry_invitation` (destructive)

Accept or reject a shared time entry. Destructive: accepting copies it to your timeline.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `time_entry_invitation_id` | Bound ID. | none | `list_time_entry_invitations` |

### Timesheets

#### `toggl.list_timesheet_setups` (read-only)

List approval timesheet setups in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `member_ids` | Targets other members' timesheets. | `allowlist` |  |
| `approver_ids` | Who approves timesheets. | `allowlist` |  |

#### `toggl.create_timesheet_setup` (destructive)

Set up approval timesheets for members. Destructive: adds setups that send reminders.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `member_ids` | Targets other members' timesheets. | `allowlist` |  |
| `start_date` | Bounds the date range. | `regex` (date) |  |
| `approver_id` | Who approves timesheets. | `allowlist` |  |
| `approver_ids` | Who approves timesheets. | `allowlist` |  |
| `email_reminder_enabled` | Sends emails to members. | none |  |
| `slack_reminder_enabled` | Sends Slack messages to members. | none |  |

#### `toggl.update_timesheet_setup` (destructive)

Change approvers, reminders or end date of a timesheet setup. Destructive: overwrites fields.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `setup_id` | Bound ID. | none | `list_timesheet_setups` |
| `end_date` | Bounds the date range. | `regex` (date) |  |
| `approver_id` | Who approves timesheets. | `allowlist` |  |
| `approver_ids` | Who approves timesheets. | `allowlist` |  |
| `email_reminder_enabled` | Sends emails to members. | none |  |
| `slack_reminder_enabled` | Sends Slack messages to members. | none |  |

#### `toggl.delete_timesheet_setup` (destructive)

Delete a timesheet setup. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `setup_id` | Bound ID. | none | `list_timesheet_setups` |

#### `toggl.list_timesheets` (read-only)

List approval timesheets in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `member_ids` | Targets other members' timesheets. | `allowlist` |  |
| `approver_ids` | Who approves timesheets. | `allowlist` |  |

#### `toggl.update_timesheet` (destructive)

Approve, reject or reopen one timesheet. Destructive: changes approval state.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `setup_id` | Bound ID. | none | `list_timesheet_setups` |
| `start_date` | Bounds the date range. | `regex` (date) |  |
| `status` | Approves or rejects timesheets. | `enum` subset |  |
| `force_approved` | Approves without the normal approver. | `const` false |  |

#### `toggl.bulk_update_timesheets` (destructive)

Approve, reject or reopen several timesheets. Destructive: changes approval state.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `timesheets` | Batch of timesheets to approve or reject. | `max-items` |  |

#### `toggl.get_timesheet_hours` (read-only)

Get expected and tracked hours for several timesheets

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `timesheets` | Batch of timesheets to approve or reject. | none |  |

#### `toggl.get_timesheet_history` (read-only)

Get the change history of a timesheet

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `setup_id` | Bound ID. | none | `list_timesheet_setups` |
| `start_date` | Bounds the date range. | none |  |

#### `toggl.list_timesheet_time_entries` (read-only)

List the time entries inside a timesheet period

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `setup_id` | Bound ID. | none | `list_timesheet_setups` |
| `start_date` | Bounds the date range. | none |  |

### Saved and scheduled reports

#### `toggl.list_saved_reports` (read-only)

List saved reports in a workspace

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `public` | Makes the report or favorite visible to the workspace or anyone with the link. | none |  |

#### `toggl.get_saved_report` (read-only)

Get one saved report

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `report_id` | Bound ID. | none | `list_saved_reports` |

#### `toggl.create_saved_report` (destructive)

Save report filters under a name. Destructive: adds a report, public ones get a share link.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | `max-length` |  |
| `params` | Stored report filters. | none |  |
| `public` | Makes the report or favorite visible to the workspace or anyone with the link. | `const` false |  |

#### `toggl.update_saved_report` (destructive)

Edit a saved report. Destructive: overwrites fields and can change its share link.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `report_id` | Bound ID. | none | `list_saved_reports` |
| `name` | Free-text name. | `max-length` |  |
| `params` | Stored report filters. | none |  |
| `public` | Makes the report or favorite visible to the workspace or anyone with the link. | `const` false |  |
| `regenerate_token` | Invalidates the existing public report link. | none |  |

#### `toggl.bulk_update_saved_reports` (destructive)

Edit several saved reports. Destructive: overwrites fields.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `reports` | Batch of saved reports to change. | `max-items` |  |

#### `toggl.delete_saved_report` (destructive)

Delete a saved report. Destructive: permanent and breaks its share link.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `report_id` | Bound ID. | none | `list_saved_reports` |

#### `toggl.bulk_delete_saved_reports` (destructive)

Delete several saved reports. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `report_ids` | Bulk delete target. | `max-items` |  |

Permanent.

#### `toggl.list_scheduled_reports` (read-only)

List saved reports that are emailed on a schedule

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |

#### `toggl.create_scheduled_report` (destructive)

Email a saved report on a schedule. Destructive: sends recurring emails.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `report_id` | Bound ID. | none | `list_saved_reports` |
| `frequency` | How often reminders or scheduled reports go out. | none |  |
| `user_ids` | Targets other members. | `allowlist` for writes |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |

#### `toggl.delete_scheduled_report` (destructive)

Stop emailing a scheduled report. Destructive: permanent.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `scheduled_report_id` | Bound ID. | none | `list_scheduled_reports` |

### Reports (v3, extended)

#### `toggl.get_comparative_report` (read-only)

Compare tracked time across periods as a graph

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |

#### `toggl.get_client_trends` (read-only)

Get tracked time trends per client

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `client_ids` | Bulk or filter target. | none |  |

#### `toggl.get_project_trends` (read-only)

Get tracked time trends per project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.get_user_trends` (read-only)

Get tracked time trends per user

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |

#### `toggl.get_project_trends_insights` (read-only)

Compare project time with a previous period (Insights API)

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.get_profitability_report` (read-only)

Get revenue, labor cost and profit per project

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.get_projects_summary_report` (read-only)

Get tracked and billable seconds per project and user

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |

#### `toggl.get_shared_report` (read-only)

Load a saved report by its share token

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `report_token` | Public report token. Anyone holding it can read the report. | none |  |
| `start_date` | Bounds the date range. | none |  |
| `end_date` | Bounds the date range. | none |  |
| `user_ids` | Targets other members. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `task_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |
| `description` | Free text the agent writes or searches. | none |  |

No workspace pin: the token alone selects the report.

#### `toggl.list_report_clients` (read-only)

List client IDs and names for report filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.search_report_clients` (read-only)

Search clients with full details for reports

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.list_report_projects` (read-only)

List projects for report filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.search_report_projects` (read-only)

Search projects with full details for reports

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `client_ids` | Bulk or filter target. | none |  |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.list_report_users` (read-only)

List user IDs and names for report filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.search_report_users` (read-only)

Search users with email and status for reports

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.list_report_tasks` (read-only)

List tasks for report filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `user_ids` | Targets other members. | none |  |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.search_report_tasks` (read-only)

Search tasks with full details for reports

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `name` | Free-text name. | none |  |
| `project_ids` | Bulk or filter target. | none |  |
| `user_ids` | Targets other members. | none |  |
| `start` | Timestamp or paging cursor. | none |  |

#### `toggl.list_report_project_groups` (read-only)

List user groups linked to projects for report filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |
| `group_ids` | User groups; widen who is affected. | `allowlist` |  |

#### `toggl.list_report_project_users` (read-only)

List project members with rates for report filters

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |
| `client_ids` | Bulk or filter target. | none |  |

#### `toggl.get_report_project_statuses` (read-only)

Get tracked, billable and estimated time for specific projects

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `project_ids` | Bulk or filter target. | none |  |

#### `toggl.get_report_task_statuses` (read-only)

Get tracked, billable and estimated time for specific tasks

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `task_ids` | Bulk or filter target. | none |  |

### Webhooks (extended)

#### `toggl.validate_webhook_subscription` (destructive)

Confirm a webhook with the code Toggl sent to its URL. Destructive: starts event delivery.

| Field | Why it matters | Suggested constraint | Bound to |
|---|---|---|---|
| `workspace_id` | Allowlist root. Every workspace-scoped call is pinned by it. | `allowlist` | `list_workspaces` |
| `subscription_id` | Webhook subscription in the workspace. | none | `list_webhook_subscriptions` |
| `validation_code` | Code Toggl posted to the callback URL. | none |  |

## Cross-capability themes

- Pin `workspace_id` on every grant. Organization capabilities ignore that
  pin, so deny them separately.
- Writes that change other people (`user_id`, `user_ids`, `member_ids`,
  `organization_user_id`, `workspace_user_id`) deserve a tighter grant than
  writes on the token owner's own time.
- `description` and `name` are free text written by the agent. Treat them as
  low-trust strings and cap length.
- Bulk capabilities take up to 100 IDs. `operations` paths are enums in the
  schema, so a policy can allow only safe paths (for example `/tags` on time
  entries).
- Report capabilities are read-only POSTs, but they expose billable amounts
  unless `hide_amounts` is set.
- The adapter fixes Toggl's `created_with` on time entry writes. It is not
  in any schema.
