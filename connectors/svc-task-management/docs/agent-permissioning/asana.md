# Asana — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-asana`
- **Provider docs reviewed:**
  - https://developers.asana.com/reference/rest-api-reference
  - https://developers.asana.com/reference/workspaces
  - https://developers.asana.com/reference/projects
  - https://developers.asana.com/reference/tasks
  - https://developers.asana.com/reference/sections
  - https://developers.asana.com/reference/stories
- **Capabilities covered:** 10

## Summary

Asana's data model is **Workspaces > Teams > Projects > Sections > Tasks**, with
Stories (comments) attached to Tasks. Authentication is OAuth 2.0 (preferred)
or Personal Access Token — both pass as `Authorization: Bearer <token>`. OAuth
apps can request granular `<resource>:<action>` scopes (for example
`tasks:read`, `projects:write`); endpoints without a granular scope need the
`default` scope, which grants the full surface the user has access to. PATs
always carry full access. Scopes narrow what a token can reach, but finer
gating still happens at the **capability + parameter allowlist** layer.

The permissioning hinges are nested:

- **`workspace_gid`** (outermost) — an operator's account may belong to several
  workspaces (personal, employer, client). Pin to one.
- **`project_gid`** (per-workspace) — most write capabilities live here.
- **`task_gid`** — runtime opaque from prior list/get.

The keystone shape problem is `custom_fields` (used by `create_task` and
`update_task`): a JSON object `{custom_field_gid: value}` where each value's
shape depends on the field type (text / number / enum / multi-enum / date /
people). Schema cannot encode per-project field shapes — document inline.

## Capabilities

### `asana.list_workspaces` — List workspaces the user belongs to

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Bounded (1-100). | range |
| `offset` | Opaque pagination cursor. | none |

Source for the `workspace_gid` resolver binding everywhere else.

---

### `asana.list_projects` — List projects in a workspace

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `workspace_gid` | `string` | per-user allowlist via `asana.list_workspaces` | — | Asana API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `workspace_gid` | Connector-wide allowlist root. | `allowlist` |
| `team_gid` | Optional filter. No team-list capability — operator-supplied. | `allowlist` (operator-pasted) |
| `archived` | Boolean filter. | none |

Source for the `project_gid` resolver binding (per-workspace).

---

### `asana.get_project` — Get project details

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `project_gid` | `string` | per-workspace allowlist via `asana.list_projects` | — | Asana API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_gid` | Pin to specific projects. | `allowlist` (depends on `workspace_gid`) |
| `opt_fields` | Response-shape control; not a security boundary. | none |

---

### `asana.list_tasks` — List tasks in a project

Same shape as `get_project` plus `completed_since` and pagination. `project_gid`
is permissioning-relevant.

---

### `asana.get_task` — Get task details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_gid` | Runtime opaque. Note: this capability does NOT take `project_gid` — Asana resolves the task globally by GID. A project allowlist on the connector does not transitively prevent `get_task` against tasks in unallowlisted projects (same gap as Monday's `get_item`). Operators wanting full lock-down should deny this capability or rely on capability-level controls. | none |

---

### `asana.create_task` — Create a task

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `workspace_gid` | `string` | per-user allowlist via `asana.list_workspaces` | — | Asana API ref |
| `project_gid` | `string` | per-workspace allowlist via `asana.list_projects` | — | Asana API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_gid` / `project_gids` | High-risk write — pin which projects. Note: at least one of `project_gid(s)` OR `workspace_gid` is required (enforced at runtime, not schema). | `allowlist` |
| `workspace_gid` | Allowed for top-level tasks (no project). | `allowlist` |
| `name` | Free-text. | `max-length` |
| `notes` / `html_notes` | Free-text body. | `max-length` |
| `assignee_gid` | User GID. No `users.list` capability — operator-pasted allowlist. | `allowlist` (inert) |
| `parent_gid` | Subtask parent. Runtime opaque. | none |
| `followers` | User GID array. Inert allowlist. | `allowlist` (inert) |
| `tags` | Tag GID array. No `tags.list` — inert. | `allowlist` (inert) |
| `custom_fields` | The keystone — `{custom_field_gid: value}` where value shape depends on the field type. Schema cannot encode per-project field shapes. Granting `create_task` is equivalent to full task control. | capability-level deny |
| `due_on`, `start_on`, `due_at` | Dates / timestamps; carry `format: date` or `format: date-time`. | format |

**Format hints needed**

- `due_on`, `start_on`: `format: date` (YYYY-MM-DD).
- `due_at`: `format: date-time` (ISO 8601).

**Plumbing / excluded**

_None._

---

### `asana.update_task` — Update task fields

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_gid` | Runtime opaque. No `project_gid` — Asana resolves the task globally. Project allowlists do NOT transitively constrain updates. | none (capability-level deny) |
| `name`, `notes`, `html_notes` | Free-text. | `max-length` |
| `assignee_gid` | Inert allowlist. | `allowlist` (inert) |
| `completed` | Boolean. | none |
| `custom_fields` | Same shape and risk as `create_task.custom_fields`. | capability-level deny |
| `due_on`, `start_on`, `due_at` | Same format hints as `create_task`. | format |

---

### `asana.complete_task` — Mark task complete/incomplete

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_gid` | Runtime opaque. Same project-allowlist gap as `update_task`. | none (capability-level deny) |
| `completed` | Boolean. | none |

Convenience capability — strict subset of `update_task`. Useful for separately
gating "can mark done" vs "can edit fields."

---

### `asana.list_sections` — List sections in a project

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_gid` | Pin to specific projects. | `allowlist` (depends on `workspace_gid`) |
| `limit` | Bounded. | range |

Source for a (currently-unexposed) `section_gid` binding — kept in `SCHEMA.md`
for future `move_task_to_section`.

---

### `asana.add_comment` — Add a story (comment) to a task

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_gid` | Runtime opaque. Same project-allowlist gap as `update_task`. | none |
| `text` / `html_text` | Free-text body (HTML supported). At least one is required at runtime. | `max-length` |

## Cross-capability themes

- `workspace_gid` is the **outermost** permissioning hinge — appears on
  `list_projects`, `get_project`, `list_tasks`, `create_task`, `list_sections`.
  Bind to `asana.list_workspaces`.
- `project_gid` is per-workspace — appears on `get_project`, `list_tasks`,
  `create_task`, `list_sections`. Bind to `asana.list_projects` with
  `x-enum-depends-on: [workspace_gid]`.
- `task_gid` is runtime opaque — used by `get_task`, `update_task`,
  `complete_task`, `add_comment`. **None of these take `project_gid`**, so a
  project allowlist on the connector does NOT transitively prevent reads or
  writes against tasks in other projects. This is a permissioning gap; the only
  full-lockdown option is to deny the capability or rely on capability-level
  controls.
- `assignee_gid`, `followers[]`, `tags[]`, `team_gid` are inert allowlists — no
  source-list capability exposed. Operators paste GIDs from the Asana UI.
- `custom_fields` cannot be schema-constrained — per-project field shapes vary.
  Granting `create_task` or `update_task` is equivalent to full task control.
- Asana OAuth scopes are granular per resource (`tasks:read`,
  `projects:write`, `custom_fields:read`, ...) and each capability declares the
  one it needs. Capabilities on endpoints without a granular scope need
  `default`, which is full access; PATs are always full access. Treat scopes
  as a coarse upstream limit and keep the capability + parameter allowlist as
  the main gate.
