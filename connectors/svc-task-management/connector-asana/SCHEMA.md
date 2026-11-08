# Asana Connector — Target Schema Spec

Target `parameter_schema` for every Asana capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/asana.md`](../docs/agent-permissioning/asana.md)
- Provider docs: <https://developers.asana.com/reference/rest-api-reference>

## Design decisions (settled)

1. **`workspace_gid` resolver-binds to `asana.list_workspaces`.** Outermost
   permissioning hinge — operator accounts may belong to multiple workspaces.
2. **`project_gid` resolver-binds to `asana.list_projects`** with
   `x-enum-depends-on: [workspace_gid]` and
   `x-enum-from-args: {workspace_gid: $param:workspace_gid}`.
   Per-workspace enum.
3. **`section_gid` binds to `asana.list_sections`** depending on `project_gid`
   (declared but not yet consumed by any capability — kept for future
   `move_task_to_section`).
4. **`task_gid` is runtime.** No resolver binding — comes from a prior list/get.
5. **`assignee_gid`, `followers[]`, `tags[]`, `team_gid`, `parent_gid` are
   inert** — no source-list capability is exposed. Operators paste GIDs.
6. **`custom_fields` stays free-form object.** Per-project field shapes vary
   (text, number, enum, multi-enum, date, people) — schema cannot encode the
   union. Documented inline; granting `create_task` or `update_task` is
   equivalent to full task control.
7. **`due_on`, `start_on` carry `format: date`. `due_at` carries
   `format: date-time`.**
8. **`limit` clamped 1-100** (Asana's API max).

## Shared property builders

```python
def _workspace_gid_prop():
    return {
        "type": "string",
        "description": "Asana workspace GID",
        "x-enum-from": "asana.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].gid",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _project_gid_prop():
    return {
        "type": "string",
        "description": "Asana project GID (per-workspace)",
        "x-enum-from": "asana.list_projects",
        "x-enum-from-args": {"workspace_gid": "$param:workspace_gid"},
        "x-enum-value-path": "$.projects[*].gid",
        "x-enum-label-path": "$.projects[*].name",
        "x-enum-depends-on": ["workspace_gid"],
    }
```

## Per-capability target schemas

### `asana.list_workspaces`

```python
{
    "type": "object",
    "properties": {
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "offset": {"type": "string", "description": "Pagination offset token"},
    },
}
```

Source for `workspace_gid` binding.

---

### `asana.list_projects`

```python
{
    "type": "object",
    "properties": {
        "workspace_gid": _workspace_gid_prop(),
        "team_gid": {"type": "string", "description": "Optional team filter"},
        "archived": {"type": "boolean"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "offset": {"type": "string"},
    },
    "required": ["workspace_gid"],
}
```

Source for `project_gid` binding.

---

### `asana.get_project`

```python
{
    "type": "object",
    "properties": {
        "workspace_gid": _workspace_gid_prop(),
        "project_gid": _project_gid_prop(),
        "opt_fields": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["project_gid"],
}
```

---

### `asana.list_tasks`

```python
{
    "type": "object",
    "properties": {
        "workspace_gid": _workspace_gid_prop(),
        "project_gid": _project_gid_prop(),
        "completed_since": {"type": "string", "description": "ISO 8601 or 'now'"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "offset": {"type": "string"},
    },
    "required": ["project_gid"],
}
```

---

### `asana.get_task`

```python
{
    "type": "object",
    "properties": {
        "task_gid": {"type": "string", "description": "Runtime input"},
        "opt_fields": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["task_gid"],
}
```

---

### `asana.create_task`

```python
{
    "type": "object",
    "properties": {
        "workspace_gid": _workspace_gid_prop(),
        "project_gid": _project_gid_prop(),
        "project_gids": {"type": "array", "items": {"type": "string"}},
        "name": {"type": "string"},
        "notes": {"type": "string"},
        "html_notes": {"type": "string"},
        "due_on": {"type": "string", "format": "date"},
        "due_at": {"type": "string", "format": "date-time"},
        "start_on": {"type": "string", "format": "date"},
        "assignee_gid": {"type": "string"},
        "parent_gid": {"type": "string"},
        "followers": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
        "custom_fields": {"type": "object"},
    },
    "required": ["name"],
}
```

Adapter enforces `project_gid(s)` OR `workspace_gid` at runtime (one is
required, schema-level OR is awkward to express).

---

### `asana.update_task`

```python
{
    "type": "object",
    "properties": {
        "task_gid": {"type": "string", "description": "Runtime input"},
        "name": {"type": "string"},
        "notes": {"type": "string"},
        "html_notes": {"type": "string"},
        "due_on": {"type": "string", "format": "date"},
        "due_at": {"type": "string", "format": "date-time"},
        "start_on": {"type": "string", "format": "date"},
        "assignee_gid": {"type": "string"},
        "completed": {"type": "boolean"},
        "custom_fields": {"type": "object"},
    },
    "required": ["task_gid"],
}
```

---

### `asana.complete_task`

```python
{
    "type": "object",
    "properties": {
        "task_gid": {"type": "string", "description": "Runtime input"},
        "completed": {"type": "boolean", "default": True},
    },
    "required": ["task_gid"],
}
```

---

### `asana.list_sections`

```python
{
    "type": "object",
    "properties": {
        "workspace_gid": _workspace_gid_prop(),
        "project_gid": _project_gid_prop(),
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "offset": {"type": "string"},
    },
    "required": ["project_gid"],
}
```

---

### `asana.add_comment`

```python
{
    "type": "object",
    "properties": {
        "task_gid": {"type": "string", "description": "Runtime input"},
        "text": {"type": "string"},
        "html_text": {"type": "string"},
    },
    "required": ["task_gid"],
}
```

Adapter requires either `text` or `html_text` at runtime.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] No runtime-only `task_gid` carries `x-enum-from`.
- [ ] `due_on`, `start_on` carry `format: date`; `due_at` carries
      `format: date-time` and are `string`.
- [ ] Bound arrays (`project_gids`, `followers`, `tags`) declare bindings on
      `items` (none currently bound — kept inert).
- [ ] `pytest -x` clean.

## Known follow-ups

1. **`users.list` capability** — would unlock `assignee_gid` and `followers[]`
   bindings.
2. **`teams.list` capability** — would unlock `team_gid` binding.
3. **`tags.list` capability** — would unlock `tags[]` binding.
4. **`move_task_to_section` capability** — would consume `section_gid`.
5. **Search-mode for large workspaces** — `projects.list` lacks a `query`
   parameter; if/when added, can forward via `x-enum-search-param`.

## Canonical priority labels

Every task connector emits a canonical `priority_label` string alongside each
task. Labels: `urgent`, `high`, `normal`, `low`, `none`.

| Asana native priority | `priority_label` |
|---|---|
| 1 | `urgent` |
| 2 | `high` |
| 3 | `normal` |
| 4 | `low` |

Asana exposes priority through a numeric (or enum) custom field whose `name` is
`Priority`. The adapter probes `custom_fields[*]` on each task and attaches
`priority_label` when:

- a `number_value` between 1 and 4 is found, **or**
- an `enum_value.name` matches a canonical label (case-insensitive).

If no priority custom field is present the field is omitted entirely. Out-of-
range numeric values are also omitted rather than misclassified.
