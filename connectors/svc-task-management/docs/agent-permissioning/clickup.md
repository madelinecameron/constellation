# ClickUp — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-clickup`
- **Provider docs reviewed:**
  - https://clickup.com/api
  - https://clickup.com/api/clickupreference/operation/GetAuthorizedTeams/
  - https://clickup.com/api/clickupreference/operation/GetSpaces/
  - https://clickup.com/api/clickupreference/operation/GetFolders/
  - https://clickup.com/api/clickupreference/operation/GetLists/
  - https://clickup.com/api/clickupreference/operation/GetTasks/
  - https://clickup.com/api/clickupreference/operation/CreateTaskComment/
- **Capabilities covered:** 10

## Summary

ClickUp's data model is **Workspace (Team) > Space > Folder > List > Task**,
with comments attached to tasks. Lists can also be **folderless** — created
directly inside a space. Authentication is OAuth 2.0 (preferred) or Personal
Access Token. OAuth tokens pass as `Authorization: Bearer <token>`; PATs pass
as `Authorization: <token>` with no prefix. The connector auto-detects PATs by
the `pk_` prefix (also accepts explicit `token_type: pat`).

ClickUp OAuth scopes are coarse and read-mostly — there is no public
write-only scope. Permissioning must happen at the **capability + parameter
allowlist** layer.

Rate limit is 100 req/min on the Free plan baseline (higher tiers raise it).
429 responses carry `X-RateLimit-Reset` (Unix seconds). The shared
`HTTPClient` retries 429 with exponential backoff and surfaces `RATE_LIMITED`
when retries are exhausted.

The permissioning hinges are nested:

- **`team_id`** (outermost) — workspace. Operators may belong to several
  workspaces (personal, employer, client). Pin to one.
- **`space_id`** (per-workspace) — coarse grouping.
- **`folder_id`** (per-space) — optional grouping. Lists can live folderless.
- **`list_id`** (per-folder or per-space) — most writes hinge here.
- **`task_id`** — runtime opaque from prior list/get.

The keystone shape problem is `custom_fields` on `create_task`: an array of
`{id, value}` where each value's shape depends on the field type (text /
number / drop_down / labels / users / date / location / etc.). Schema cannot
encode per-list field shapes — granting `create_task` is equivalent to full
task control over that list.

## Capabilities

### `clickup.list_workspaces` — List workspaces (teams) the user belongs to

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(none)_ | No filtering parameters. | — |

Source for the `team_id` resolver binding everywhere else.

---

### `clickup.list_spaces` — List spaces in a workspace

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `team_id` | `string` | per-user allowlist via `clickup.list_workspaces` | — | ClickUp API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `team_id` | Connector-wide allowlist root. | `allowlist` |
| `archived` | Boolean filter. | none |

Source for the `space_id` resolver binding (per-workspace).

---

### `clickup.list_folders` — List folders in a space

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `space_id` | `string` | per-workspace allowlist via `clickup.list_spaces` | — | ClickUp API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `space_id` | Pin to specific spaces. | `allowlist` (depends on `team_id`) |
| `archived` | Boolean filter. | none |

Source for the `folder_id` resolver binding (per-space).

---

### `clickup.list_lists` — List task lists

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `folder_id` | `string` | per-space allowlist via `clickup.list_folders` | — | ClickUp API ref |
| `space_id` | `string` | per-workspace allowlist via `clickup.list_spaces` | — | ClickUp API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `folder_id` | Foldered lists. | `allowlist` |
| `space_id` | Folderless lists. | `allowlist` |
| `archived` | Boolean filter. | none |

Exactly one of `folder_id` or `space_id` is required at runtime; enforced in
the adapter (`BAD_REQUEST` otherwise). Source for the `list_id` resolver
binding.

---

### `clickup.list_tasks` — List tasks in a list

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-folder/space allowlist via `clickup.list_lists` | — | ClickUp API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Read scope. | `allowlist` (depends on `folder_id`) |
| `statuses[]` | Free-text list of status names (per-list). Not a security boundary. | none |
| `assignees[]` | User-ID filter. Inert allowlist. | `allowlist` (inert) |
| `tags[]` | Tag names. Not a security boundary. | none |
| `page` | Zero-indexed pagination. | range |
| `include_closed`, `archived`, `reverse` | Booleans. | none |
| `order_by` | Enum `id | created | updated | due_date`. | enum |

---

### `clickup.get_task` — Get task details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Runtime opaque. Note: this capability does NOT take `list_id` — ClickUp resolves the task globally by ID. A list allowlist on the connector does NOT transitively prevent reads against tasks in unallowlisted lists. Same gap as Monday's `get_item` and Asana's `get_task`. | none |
| `custom_task_ids` + `team_id` | Paired: setting `custom_task_ids=true` resolves the task ID under the workspace's custom-ID namespace. `team_id` is required when true. | `allowlist` for `team_id` |
| `include_subtasks` | Boolean — response-shape control. | none |

---

### `clickup.create_task` — Create a task in a list

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-folder/space allowlist via `clickup.list_lists` | — | ClickUp API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | High-risk write — pin which lists. | `allowlist` |
| `name`, `description`, `markdown_description` | Free-text. | `max-length` |
| `status` | Per-list status name. Free-form string — no `list_statuses` source. | `allowlist` (operator-pasted) |
| `priority` | Enum 1-4 (urgent/high/normal/low). | enum |
| `assignees[]` | Integer user IDs. No `users.list` capability — inert allowlist. | `allowlist` (inert) |
| `tags[]` | Tag names; must already exist on the space. | `allowlist` (operator-pasted) |
| `parent` | Subtask parent task ID. Must live in the same list. Runtime opaque. | none |
| `notify_all` | Boolean. | none |
| `due_date`, `start_date` | Unix epoch milliseconds (integer). Paired with `*_time` booleans. | format (int) |
| `time_estimate` | Milliseconds. | range |
| `custom_fields` | Array of `{id, value}` where value shape depends on the field type. Schema cannot encode per-list field shapes. Granting `create_task` is equivalent to full task control over the list. | capability-level deny |

**Format hints needed**

- `due_date`, `start_date`: `type: integer` (epoch ms). ClickUp does not
  accept ISO strings on these fields.

**Plumbing / excluded**

_None._

---

### `clickup.update_task` — Update task fields

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Runtime opaque. No `list_id` — ClickUp resolves the task globally. List allowlists do NOT transitively constrain updates. | none (capability-level deny) |
| `name`, `description`, `markdown_description` | Free-text. | `max-length` |
| `status` | Per-list status name. | `allowlist` (operator-pasted) |
| `priority` | Enum 1-4. | enum |
| `add_assignees[]`, `remove_assignees[]` | Integer user IDs. Translated by the adapter into ClickUp's `{assignees: {add, rem}}` wire shape. Inert allowlists. | `allowlist` (inert) |
| `archived`, `due_date_time`, `start_date_time` | Booleans. | none |
| `due_date`, `start_date`, `time_estimate` | Epoch ms / ms integers. | format (int) |
| `parent` | Re-parent task. Runtime opaque. | none |
| `custom_task_ids` + `team_id` | Paired with `team_id` required when true. | `allowlist` for `team_id` |

Convenience-wise, ClickUp does not expose a separate "complete task" endpoint
— marking a task done is done by setting `status` to a status in the
"closed" category. There is no `complete_task` capability in this connector.

---

### `clickup.delete_task` — Delete a task

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Runtime opaque. Same global-resolution gap as `update_task`. | none (capability-level deny) |
| `custom_task_ids` + `team_id` | Paired. | `allowlist` for `team_id` |

Highest-risk capability. Operators wanting full lock-down should deny by
default and grant per-deployment.

---

### `clickup.add_comment` — Add a comment to a task

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Runtime opaque. Same global-resolution gap. | none |
| `comment_text` | Free-text body (markdown supported). | `max-length` |
| `assignee` | User ID for actionable comment. Inert allowlist. | `allowlist` (inert) |
| `notify_all` | Boolean. | none |
| `custom_task_ids` + `team_id` | Paired. | `allowlist` for `team_id` |

## Cross-capability themes

- `team_id` is the **outermost** permissioning hinge — appears on
  `list_spaces`, every capability with `custom_task_ids`, and is the source
  for `clickup.list_workspaces`. Bind to `clickup.list_workspaces`.
- `space_id` is per-workspace — appears on `list_folders`, `list_lists`. Bind
  to `clickup.list_spaces` with `x-enum-depends-on: [team_id]`.
- `folder_id` is per-space — appears on `list_lists`. Bind to
  `clickup.list_folders` with `x-enum-depends-on: [space_id]`.
- `list_id` is per-folder-or-space — appears on `list_tasks`, `create_task`.
  Bind to `clickup.list_lists` with `x-enum-depends-on: [folder_id]`. The
  resolver also passes `space_id` so folderless lists resolve cleanly.
- `task_id` is runtime opaque — used by `get_task`, `update_task`,
  `delete_task`, `add_comment`. **None of these take `list_id`**, so a list
  allowlist on the connector does NOT transitively prevent reads or writes
  against tasks in other lists. The only full-lockdown option is to deny the
  capability or rely on capability-level controls.
- `assignees`, `add_assignees`, `remove_assignees`, `assignee` (on comments)
  are inert allowlists — no source-list capability exposed. Operators paste
  integer user IDs from the ClickUp UI.
- `status` is per-list and free-form — no `list_statuses` source capability.
  Granting `create_task` or `update_task` implicitly trusts the operator to
  paste valid status names.
- `custom_fields` cannot be schema-constrained — per-list field shapes vary.
  Granting `create_task` is equivalent to full task control over that list.
- `custom_task_ids` + `team_id` are paired across `get_task`, `update_task`,
  `delete_task`, `add_comment`. The connector enforces the pairing — passing
  `custom_task_ids=true` without `team_id` simply ignores both.
- ClickUp rate-limits at 100 req/min (Free plan baseline). The shared
  `HTTPClient` honours 429 with exponential backoff; the adapter surfaces
  `RATE_LIMITED` when retries are exhausted.
