# Linear Connector — Target Schema Spec

Target `parameter_schema` for every Linear capability. Linear is **GraphQL-only**;
every adapter method builds a typed query/mutation server-side. Agents never
supply raw GraphQL strings.

## References

- Provider docs: <https://developers.linear.app/docs/graphql/working-with-the-graphql-api>
- Schema explorer: <https://studio.apollographql.com/public/Linear-API/home>
- Audit findings: [`../docs/agent-permissioning/linear.md`](../docs/agent-permissioning/linear.md)

## Design decisions

1. **`team_id` is the primary allowlist root.** Bind via `linear.list_teams`. A Linear
   workspace is partitioned by teams; everything else (projects, states, most issues)
   is naturally scoped under one.
2. **`project_id` is bound to `linear.list_projects` with `depends-on: [team_id]`.**
   Projects can be cross-team in Linear but the practical operator hinge is per-team.
3. **`state_id` (workflow state) is per-team.** Each team defines its own states.
   Bind to `linear.list_workflow_states` with `depends-on: [team_id]`.
4. **`assignee_id` is bound to `linear.list_users`.** No per-team filter — Linear
   users span the workspace.
5. **`issue_id` is runtime opaque.** `get_issue` accepts either the UUID or the
   human identifier (e.g. `ENG-123`); both flow through Linear's `issue(id:)` resolver.
6. **`priority`** is a fixed `0..4` enum: 0=None, 1=Urgent, 2=High, 3=Medium, 4=Low.
   Keep as a constrained integer.
7. **`label_ids[]` left as plain string arrays.** No per-team `labels.list` capability
   exposed today. Flag as inert follow-up if operator label allowlists are needed.

## Auth shape

Two credentials shapes are accepted:

- OAuth 2.0: `{"access_token": "<oauth_token>"}` → `Authorization: Bearer <token>`
- Personal API key: `{"api_key": "<lin_api_...>"}` → `Authorization: <key>` (no prefix)

## Per-capability schema notes

### `linear.list_teams`
- `limit`: int 1..250, default 50. Plumbing.

### `linear.list_projects`
- `team_id`: optional. When present, scopes to that team's projects.
- `limit`: int 1..250, default 50.

### `linear.list_issues`
- `team_id`, `project_id`, `state_id`, `assignee_id`: all optional filters.
- All filters combine with AND.
- `limit`: int 1..100, default 25.

### `linear.get_issue`
- `issue_id`: required. UUID or `<TEAM>-<N>` identifier.

### `linear.create_issue` (mutation)
- Required: `team_id`, `title`.
- Optional write fields: `description`, `project_id`, `assignee_id`, `state_id`,
  `priority` (0..4), `label_ids[]`, `due_date` (ISO date).
- High-risk write — pin `team_id` and `project_id` via allowlist.

### `linear.update_issue` (mutation)
- Required: `issue_id` + at least one updatable field.
- Same updatable fields as `create_issue` (minus `team_id`).

### `linear.list_workflow_states`
- Required: `team_id`.
- Result powers `state_id` enum resolution for `create_issue`, `update_issue`,
  `list_issues`.

### `linear.list_users`
- `include_archived` (alias `include_disabled`): default false (filters `active=true`).
  When true, sends `includeDisabled` and `includeArchived` and drops the filter.
- Paginated with `first` / `after`; returns `page_info`.

### `linear.create_comment` (mutation)
- Required: `issue_id`, `body` (Markdown).

### `linear.search_issues`
- Required: `term`. Optional `team_id` scope.
- Uses Linear's `issueSearch(query:)` resolver.

## Cross-capability themes

- `team_id` is the connector-wide allowlist root. Bound to `linear.list_teams`.
- `state_id` enum varies per team — always resolve through `linear.list_workflow_states`
  with `x-enum-depends-on: [team_id]`.
- `project_id` enum varies per team — bind to `linear.list_projects` with
  `x-enum-depends-on: [team_id]`.
- Linear rate limits are **cost-based** (1500 cost units/hour OAuth,
  1200/hour personal API key). Each response carries a cost field; surface it
  back to the platform if a future health/observability hook needs it.

## Canonical priority labels

Issue responses include a canonical `priority_label` alongside Linear's native
integer priority. Labels: `urgent`, `high`, `normal`, `low`, `none`.

| Linear native priority | `priority_label` |
|---|---|
| 0 | `none` |
| 1 | `urgent` |
| 2 | `high` |
| 3 | `normal` |
| 4 | `low` |

Linear's GraphQL API also exposes a `priorityLabel` field ("Urgent", "High",
"Medium", "Low", "No priority"). We deliberately override it with the canonical
set so the label format matches sibling task connectors.

## Coverage expansion (2026-10)

Every query and mutation is validated against Linear's published SDL
(`linear/linear` `packages/sdk/src/schema.graphql`) before release.

- **Pagination.** List capabilities accept `first` and `after` and return
  `page_info` (`hasNextPage`, `endCursor`). Pass `endCursor` back as `after`.
- **New ID bindings.** `document_id` → `linear.list_documents`,
  `initiative_id` → `linear.list_initiatives`, project `label_id` →
  `linear.list_project_labels`, `status_id` → `linear.list_project_statuses`,
  `milestone_id` / `project_milestone_id` → `linear.list_project_milestones`
  (`x-enum-depends-on: [project_id]`).
- **Runtime IDs.** `relation_id`, `membership_id`, `reaction_id`, `update_id`,
  `comment_id`, `attachment_id` and cycle IDs outside a team context are plain
  strings; their descriptions name the list capability that returns them.
- **Batches.** `linear.batch_create_issues` (`issues[]`, each with `title`,
  `team_id`) and `linear.batch_update_issues` (`issue_ids[]` UUIDs only) cap at 50.
- **Enums.** Issue relation `type`: `blocks`, `duplicate`, `related`, `similar`.
  Workflow state `type`: `triage`, `backlog`, `unstarted`, `started`,
  `completed`, `canceled`. Project status `type`: `backlog`, `planned`,
  `started`, `paused`, `completed`, `canceled`. Initiative `status`: `Proposed`,
  `Planned`, `Active`, `Completed`, `Canceled`. Update `health`: `onTrack`,
  `atRisk`, `offTrack`.
- **Reactions** need `emoji` plus exactly one of `issue_id`, `comment_id`,
  `project_update_id`, `initiative_update_id`.
- **`remove_project_from_initiative`** takes `initiative_id` + `project_id` and
  looks up the association ID itself.
- **Project `state`** is resolved to a project status of that type, since
  Linear's project inputs dropped `state`; `status_id` takes precedence.

### Notifications, views, favorites, templates, admin

- **More ID bindings.** `view_id` / `custom_view_id` → `linear.list_custom_views`,
  initiative `label_id` → `linear.list_initiative_labels`, `template_id` →
  `linear.list_templates`, `webhook_id` → `linear.list_webhooks`.
- **One-of targets.** The bulk notification capabilities
  (`archive_notifications`, `mark_notifications_read`/`_unread`,
  `snooze_notifications`, `unsnooze_notifications`) take exactly one of
  `notification_id`, `issue_id`, `project_id`, `initiative_id`,
  `project_update_id`, `initiative_update_id`. `create_favorite`,
  `create_notification_subscription` and `create_update_comment` follow the
  same rule for their targets. More than one, or none, is `BAD_REQUEST`.
- **Defaults to now.** `mark_notifications_read` without `read_at` and
  `unsnooze_notifications` send the current UTC time.
- **Document comments and history** take `document_id`; the adapter reads the
  document's `documentContentId` first, since Linear keys both on the content.
- **`update_user_settings`** reads the viewer's settings ID first, then updates.
- **Filters as objects.** `create_custom_view`/`update_custom_view` take
  `filter_data` (an `IssueFilter`) and `project_filter_data` as JSON objects;
  Linear validates them against its filter input types. `create_template` takes `template_data` the same way.
- **`admin` scope.** Webhooks, audit log, invites, `change_user_role`,
  `suspend_user` and `unsuspend_user` need the `admin` OAuth scope and a
  workspace admin. Admin reads (`list_*`, `get_*`) are not destructive.
- **Secrets stay out.** Webhook selections never include `secret`; callers may
  set one on create/update but Linear never echoes it back through this
  connector. `webhookRotateSecret` is not exposed because its only output is
  the new signing secret. User and user settings selections skip
  `calendarHash` and `inviteHash`.

### Customers and customer requests

- **Bindings.** `customer_id` → `linear.list_customers`, customer `status_id` →
  `linear.list_customer_statuses`, `tier_id` → `linear.list_customer_tiers`.
  `get_customer` also accepts the customer's slug.
- **Customer needs** are Linear's customer requests. `create_customer_need`
  needs `issue_id` or `attachment_id`, and takes `customer_id` or
  `customer_external_id`, not both. `priority` is 0 (normal) or 1 (important).
- **`upsert_customer`** matches on `customer_id` (a UUID) or `external_id`;
  `tier_id` and `tier_name` are mutually exclusive.
- **`merge_customers`** moves every request to the target and deletes the
  source; the two IDs must differ.
- Status and tier creation needs `color` plus `name` or `display_name`.

### Releases

- **Bindings.** `pipeline_id` → `linear.list_release_pipelines`, `stage_id` →
  `linear.list_release_stages`, `release_id` → `linear.list_releases`.
  `get_release_pipeline`, `get_release` and `get_release_note` also take slugs.
- **Stages per pipeline.** `list_release_stages` with `pipeline_id` reads the
  pipeline's stages; `type` is then applied to that page client-side, since
  Linear's stage filter has no pipeline field.
- **Pipeline-addressed writes.** `complete_release` and
  `update_release_by_pipeline` pick the release by `version`, or the latest
  started release when `version` is left out. `sync_release` is the CI path:
  it takes a commit SHA plus issue and pull request references.
- **Release note coverage.** `create_release_note` needs `release_ids` or both
  `range_from_release_id` and `range_to_release_id`, never both forms.
- **`remove_issue_from_release`** takes `link_id`, or `issue_id` with
  `release_id`.
- The `*ByAccessKey` release mutations and queries are not exposed: they
  authenticate with a pipeline access key, not the OAuth token.

### Team operations: schedules, triage, Git automation, email intake, links

- **`timeSchedule:write` scope.** Linear gates time schedule writes behind
  their own OAuth scope. `create_time_schedule`, `update_time_schedule`,
  `upsert_external_time_schedule`, `refresh_time_schedule` and
  `delete_time_schedule` require it; schedule reads use `read`.
- **Shifts.** `entries` items take `starts_at`, `ends_at` and either
  `user_id` or `user_email` (for people who are not Linear users). On update,
  `entries` replaces every shift.
- **Triage duty.** `action` is `assign` or `notify`. `user_ids` becomes the
  manual rotation; `time_schedule_id` binds to `linear.list_time_schedules`.
- **Git automation** rules are listed per team (`team.gitAutomationStates`);
  each node carries its `targetBranch`, which is where `target_branch_id`
  comes from. `event` is one of `start`, `draft`, `review`, `mergeable`,
  `merge`. A rule without `state_id` turns the default transition off.
- **Email intake.** `create_email_intake_address` needs `team_id` or
  `template_id`. `rotate_email_intake_address` returns the new address; the
  old one stops accepting mail. The address is a routing address, not a
  credential, so it is returned as is.
- **External links** (`entityExternalLink`) hang off exactly one of
  `project_id`, `initiative_id` or `release_id`; more than one, or none, is
  `BAD_REQUEST`.
- **`list_all_team_memberships`** is the workspace-wide `teamMemberships`
  list; `list_team_memberships` stays per team.

### Integration attachment links and workspace extras

- **Typed link capabilities.** `link_github_pr_to_issue`,
  `link_github_issue_to_issue`, `link_gitlab_mr_to_issue`,
  `link_jira_issue_to_issue`, `link_slack_message_to_issue`,
  `link_discord_message_to_issue`, `link_front_conversation_to_issue`,
  `link_intercom_conversation_to_issue`, `link_zendesk_ticket_to_issue` and
  `link_salesforce_case_to_issue` each map to the matching
  `attachmentLink*` mutation and take only that service's fields. The
  workspace must have the integration installed. `createAsUser` and
  `displayIconUrl` are not exposed; they apply only to app actor tokens.
- **Project relations.** `type`, `anchor_type` and `related_anchor_type` are
  free strings in Linear's schema with no published value list; copy them
  from an existing relation in `linear.list_project_relations`.
- **`set_notification_channel`** flips one notification category for one
  delivery channel (`desktop`, `email`, `mobile`, `slack`).
- **`resend_organization_invite_by_email`** is admin-only, like
  `resend_organization_invite`.

### Workspace admin, integrations and agents

- **Admin scope.** `update_organization`, `export_workspace_csv`,
  `list_user_sessions`, `revoke_user_session`, `revoke_all_user_sessions`,
  `archive_integration` and `delete_integration` need `admin`.
  `list_user_sessions` is an admin read and is not destructive.
- **`update_organization`** takes plain workspace settings plus the nested
  `auth_settings` (sign-in rules) and `security_settings` (minimum role per
  action) objects; only the keys you pass are sent. `ipRestrictions` is not
  exposed: it replaces the whole allow list, its `type` values are not
  documented, and a wrong list can lock every member out. Fields Linear marks
  `[INTERNAL]` or `[ALPHA]` are left out.
- **`export_workspace_csv`** queues the export; Linear emails the CSV to the
  caller, so the capability returns only `export_requested`.
- **Sessions** include IP, location and user agent as Linear reports them.
  `list_sessions` is the viewer's own; `list_user_sessions` is any member's.
- **Integrations.** Reads (`list_integrations`, `get_integration`,
  `check_integration_scopes`) select no settings or tokens. `service` on
  `list_integrations` filters the fetched page client-side.
- **Integration settings** (Slack and Teams notification switches) are
  created for exactly one of `team_id`, `project_id`, `initiative_id` or
  `custom_view_id`. Their IDs come from `integrationsSettings` on those
  entities.
- **Agents.** Skills have full CRUD. Agent sessions and activities are read
  only; writing them needs an app actor token.

### Workspace-wide lists and account extras

- **`list_all_issue_relations`** and **`list_all_workflow_states`** page the
  root `issueRelations` and `workflowStates` connections. The per-issue
  `list_issue_relations` and per-team `list_workflow_states` are unchanged.
- **`update_inbox_notification`** acts on the whole inbox stack the
  notification belongs to, as the Linear inbox does. `unsnooze` sends
  `snoozedUntilAt: null`; it cannot be combined with `snoozed_until_at`.
  `updated_notifications` lists every notification the stack update changed.
- **`get_dependency_package_metadata`** takes up to 500 package versions.
  Only `npm` is supported upstream; packages the registry has no data for are
  left out of the result.
- **`disconnect_external_user`** removes the viewer's own link to an external
  account. For Jira, `integration_id` picks one workspace Jira integration;
  without it every Jira mapping without a personal connection is removed.

### Integration maintenance

- **Admin scope.** Every write in this group needs `admin`.
  `list_archived_integrations` is a read and returns only GitHub
  integrations archived in the last 30 days.
- **`remove_github_code_access`** returns `next_action`: `Done`, or
  `InstallBasicApp` when the workspace must install the basic GitHub app on
  GitHub to finish the downgrade.
- **`test_gitlab_connection`** returns `connected: false` with Linear's error
  text instead of failing when GitLab is unreachable. The upstream
  `errorResponseHeaders` field is never selected because it can carry
  GitLab session cookies.
- **`rotate_gitlab_token`** returns the integration record only; the new
  token stays inside Linear.
- **Not exposed.** `integrationGithubCommitCreate` (its only output is a new
  webhook signing secret), `integrationSlackImportEmojis` (needs a Slack
  OAuth code from an interactive install) and `teamKeyDelete` (no public
  query returns team key IDs).

- **Internal inputs stay hidden.** Linear marks some input fields `[Internal]`
  or `[ALPHA]`: document `teamId`/`initiativeId`/`parentDocumentId`/`cycleId`,
  favorite `initiativeId`/`initiativeLabelId`, custom view
  `initiativeFilterData` and update-only `projectId`/`initiativeId`,
  `priorityInboxEnabled`, `TeamCreateInput.private` and team membership
  `owner`. The schemas do not expose them. `update_team` keeps `private`,
  which is public on `TeamUpdateInput`.
