# Todoist — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-todoist`
- **Provider docs reviewed:**
  - https://developer.todoist.com/rest/v2/
  - https://developer.todoist.com/guides/#authorization
  - https://todoist.com/help/articles/introduction-to-filters
- **Capabilities covered:** 8

## Summary

Todoist is REST v2-driven and OAuth scope-coarse (`data:read`, `data:read_write`,
`data:delete`). The permissioning hinge is uniformly **`project_id`** — every
operator's account has a single Inbox plus an arbitrary number of personal and
shared projects; agents should be pinned to one or a small set. `task_id`,
`section_id`, `parent_id`, `assignee_id`, and label IDs are runtime opaque.

Two soft spots in the model that schema cannot fully constrain:

1. **`list_tasks.filter`** accepts the full Todoist filter query language
   (`today`, `overdue`, `p1 & @work`, etc.) — granting this with no `project_id`
   is effectively a full read of the user's active task list.
2. **`complete_task` on recurring tasks** advances to the next occurrence
   instead of fully closing — operators expecting "destructive" semantics may be
   surprised. There is no separate "skip" capability in the REST API.

## Capabilities

### `todoist.list_projects` — List projects

**Permissioning-relevant**

_None (no input parameters)._

Source for the `project_id` resolver binding everywhere else.

---

### `todoist.get_project` — Get project details

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `project_id` | `string` | per-user allowlist via `todoist.list_projects` | — | Todoist REST v2 |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_id` | Connector-wide allowlist root. | `allowlist` |

---

### `todoist.list_tasks` — List active tasks

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `project_id` | `string` | per-user allowlist via `todoist.list_projects` | — | Todoist REST v2 |
| `label` | `string` | per-user enum via `todoist.list_labels` (by name) | — | Todoist REST v2 |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_id` | Scope reads. Without it the API returns all active tasks. | `allowlist` |
| `section_id` | Runtime opaque. | none |
| `label` | Filter by label name. | `allowlist` |
| `filter` | Full filter-query language. Granting with no `project_id` is effectively a full read of active tasks. | capability-level deny or `allowlist` of approved filter strings |
| `ids` | Targeted fetch by ID. Runtime opaque. | none |

---

### `todoist.get_task` — Get task details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Opaque runtime ID. Note: this capability does not take `project_id` — Todoist resolves the project from the task. A project allowlist on the connector does NOT transitively constrain this. Operators wanting project-scoped read should rely on `list_tasks` plus capability-level controls. | none |

---

### `todoist.create_task` — Create a new task

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `project_id` | `string` | per-user allowlist via `todoist.list_projects` | — | Todoist REST v2 |
| `labels[*]` | `string` | per-user enum via `todoist.list_labels` | — | Todoist REST v2 |
| `duration_unit` | `string` | `minute`, `day` | enum (already encoded) | Todoist REST v2 |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_id` | High-risk write — pin which projects. Defaults to Inbox when omitted. | `allowlist` |
| `section_id` | Runtime opaque. Per-project sections. | none |
| `parent_id` | Runtime opaque. Subtasks. | none |
| `content` | Free-text. Supports Markdown. | `max-length` |
| `description` | Free-text. | `max-length` |
| `labels` | Per-user label names. | `allowlist` |
| `priority` | 1-4. | range (already encoded) |
| `due_string` | Free-text natural-language date. Mutually exclusive with `due_date`/`due_datetime` (API-enforced). | none |
| `assignee_id` | Runtime opaque. Shared projects only. | none |

**Format hints needed**

| Field | Format |
|-------|--------|
| `due_date` | `YYYY-MM-DD` |
| `due_datetime` | RFC3339 |
| `due_lang` | 2-letter ISO 639-1 code |

**Plumbing / excluded**

_None._

---

### `todoist.update_task` — Update task fields

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `labels[*]` | `string` | per-user enum via `todoist.list_labels` | — | Todoist REST v2 |
| `duration_unit` | `string` | `minute`, `day` | enum (already encoded) | Todoist REST v2 |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Runtime opaque. No `project_id` parameter — see `get_task` note. | none |
| `content` / `description` | Free-text. | `max-length` |
| `labels` | Per-user label names. Replaces (not merges) existing labels. | `allowlist` |
| `priority` | 1-4. | range (already encoded) |

`labels` replacement semantics are an easy footgun: agents passing a partial
list will silently clear unmentioned labels. Worth flagging in operator UX.

---

### `todoist.complete_task` — Mark a task complete

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `task_id` | Runtime opaque. **For recurring tasks this advances to the next occurrence rather than closing the task** — semantics differ from typical "delete/complete". Operators wanting full lock-down should deny this capability. | none (capability-level deny) |

---

### `todoist.list_labels` — List user's personal labels

**Permissioning-relevant**

_None (no input parameters)._

Source for the `label` / `labels[*]` resolver bindings.

---

## Cross-capability themes

- `project_id` appears on `get_project`, `list_tasks`, `create_task` —
  connector-wide allowlist root. Bind to `todoist.list_projects`.
- `label` / `labels[*]` are per-user, identified by name (not ID) on tasks.
  Bind to `todoist.list_labels`.
- `task_id`, `section_id`, `parent_id`, `assignee_id` are runtime opaque.
- `get_task`, `update_task`, `complete_task` do NOT take `project_id` —
  Todoist's REST API resolves the project from the task. This is a permissioning
  gap: a project allowlist on the connector does not transitively prevent
  reads/writes against tasks in other projects. Operators wanting full lock-down
  should deny these capabilities or enforce via `list_tasks` allowlist.
- `list_tasks.filter` is the broadest read surface. Without `project_id`,
  filter strings like `all` or `today` return every active task in the account.
- Todoist OAuth scopes are coarse: `data:read`, `data:read_write`, `data:delete`.
  There is no project-level OAuth scope — every constraint must be enforced at
  the connector/operator layer.
