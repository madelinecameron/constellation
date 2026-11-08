# Todoist Connector — Target Schema Spec

Target `parameter_schema` for every Todoist capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/todoist.md`](../docs/agent-permissioning/todoist.md)
- Provider docs: <https://developer.todoist.com/api/v1/>

## Design decisions (settled)

1. **`project_id` resolver-binds to `todoist.list_projects`.** Per-user enum; the
   permissioning hinge for the whole connector.
2. **`task_id`, `section_id`, `parent_id`, `assignee_id` are runtime.** No bindings.
3. **`label` resolver-binds to `todoist.list_labels`** (by name, not ID — Todoist
   identifies labels by name on tasks).
4. **REST first, typed Sync commands for the rest.** REST endpoints are used
   wherever they exist. Resources only the Sync endpoint offers (filters, view
   options, user settings, live notifications, sharing) are typed
   capabilities that each send one named command. There is no generic
   `POST /api/v1/sync` passthrough. The activity log uses the typed
   `GET /api/v1/activities` endpoint (`todoist.list_activities`).
5. **Recurring tasks**: `complete_task` advances a recurring task to its next
   occurrence rather than fully closing it — documented inline, not encoded in
   schema.
6. **Due-date trio** (`due_string` / `due_date` / `due_datetime`) is mutually
   exclusive. The REST API enforces this; schema doesn't try to.
7. **Pagination is additive.** Every paginated list capability takes optional `cursor`
   and `limit` and returns `next_cursor`; existing output keys are unchanged. The
   capabilities that existed on REST v2 and the ID-picker sources still return the
   full list when neither `cursor` nor `limit` is passed: the adapter follows
   `next_cursor` in pages of 200, up to 50 pages.
8. **New ID bindings.** `label_id` binds to `list_labels`, `workspace_id` to
   `list_workspaces`, `folder_id` to `list_folders` (depends on
   `workspace_id`), and `reminder_id` to `list_reminders` or
   `list_location_reminders`, `filter_id` to `list_filters`, and
   `workspace_filter_id` to `list_workspace_filters`. The full table lives in
   `docs/todoist.md`.

## Shared property builders

```python
def _project_id_prop():
    return {
        "type": "string",
        "description": "Todoist project ID",
        "x-enum-from": "todoist.list_projects",
        "x-enum-value-path": "$.projects[*].id",
        "x-enum-label-path": "$.projects[*].name",
    }


def _label_prop():
    return {
        "type": "string",
        "description": "Todoist label name",
        "x-enum-from": "todoist.list_labels",
        "x-enum-value-path": "$.labels[*].name",
        "x-enum-label-path": "$.labels[*].name",
    }
```

## Per-capability target schemas

### `todoist.list_projects`

```python
{
    "type": "object",
    "properties": {},
}
```

---

### `todoist.get_project`

```python
{
    "type": "object",
    "properties": {"project_id": _project_id_prop()},
    "required": ["project_id"],
}
```

---

### `todoist.list_tasks`

```python
{
    "type": "object",
    "properties": {
        "project_id": _project_id_prop(),
        "section_id": {
            "type": "string",
            "description": "Runtime input — provided from a prior call",
        },
        "label": _label_prop(),
        "filter": {
            "type": "string",
            "description": (
                "Todoist filter query (e.g. 'today', 'overdue', 'p1 & @work'). "
                "Free-form — granting this is roughly equivalent to a "
                "full read of the user's active tasks."
            ),
        },
        "ids": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
}
```

---

### `todoist.get_task`

```python
{
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "Runtime input — provided from a prior call",
        },
    },
    "required": ["task_id"],
}
```

---

### `todoist.create_task`

```python
{
    "type": "object",
    "properties": {
        "content": {"type": "string"},
        "description": {"type": "string"},
        "project_id": _project_id_prop(),
        "section_id": {"type": "string"},
        "parent_id": {"type": "string"},
        "order": {"type": "integer"},
        "labels": {
            "type": "array",
            "items": _label_prop(),
        },
        "priority": {"type": "integer", "minimum": 1, "maximum": 4},
        "due_string": {"type": "string"},
        "due_date": {"type": "string"},
        "due_datetime": {"type": "string"},
        "due_lang": {"type": "string"},
        "assignee_id": {"type": "string"},
        "duration": {"type": "integer"},
        "duration_unit": {
            "type": "string",
            "enum": ["minute", "day"],
        },
    },
    "required": ["content"],
}
```

---

### `todoist.update_task`

```python
{
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "Runtime input — provided from a prior call",
        },
        "content": {"type": "string"},
        "description": {"type": "string"},
        "labels": {
            "type": "array",
            "items": _label_prop(),
        },
        "priority": {"type": "integer", "minimum": 1, "maximum": 4},
        "due_string": {"type": "string"},
        "due_date": {"type": "string"},
        "due_datetime": {"type": "string"},
        "due_lang": {"type": "string"},
        "assignee_id": {"type": "string"},
        "duration": {"type": "integer"},
        "duration_unit": {
            "type": "string",
            "enum": ["minute", "day"],
        },
    },
    "required": ["task_id"],
}
```

---

### `todoist.complete_task`

```python
{
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": (
                "Runtime input. For recurring tasks this advances to "
                "the next occurrence rather than closing the task."
            ),
        },
        "date_completed": {
            "type": "string",
            "description": (
                "Backdated completion time, RFC 3339 UTC; refused for recurring tasks"
            ),
        },
    },
    "required": ["task_id"],
}
```

---

### `todoist.list_labels`

```python
{
    "type": "object",
    "properties": {},
}
```

## Diff vs. current `capabilities.py`

| Change | Capabilities affected | Why |
|---|---|---|
| `project_id` gains `x-enum-from` binding to `todoist.list_projects` | `get_project`, `list_tasks`, `create_task` | Drop the "type the ID" UX |
| `label` / `labels[*]` gain binding to `todoist.list_labels` | `list_tasks`, `create_task`, `update_task` | Per-user enum |
| Runtime-only descriptions added to `task_id`, `section_id` | `get_task`, `update_task`, `complete_task`, `list_tasks` | Closes off resolver questions |
| `complete_task.task_id` description notes recurring-task semantics | `complete_task` | Operator UX clarity |
| `filter` description spells out broad-read risk | `list_tasks` | Operator UX clarity |

No adapter changes required.

## Canonical priority labels

Task responses include a canonical `priority_label` alongside Todoist's native
integer priority. Labels: `urgent`, `high`, `normal`, `low`, `none`.

| Todoist native priority | Todoist UI | `priority_label` |
|---|---|---|
| 1 | `p4` (default) | `none` |
| 2 | `p3` | `low` |
| 3 | `p2` | `normal` |
| 4 | `p1` | `urgent` |

Two notes worth flagging when comparing this connector to the others:

1. **The scale is inverted.** Todoist's `1` is the lowest priority — the
   opposite of ClickUp/Asana/Linear where `1` is the most urgent. The mapping
   above bakes the flip into the canonical label.
2. **Todoist has four levels, not five.** There is no separate `high` tier
   between `normal` and `urgent`; the canonical `high` label is intentionally
   absent from Todoist responses.
