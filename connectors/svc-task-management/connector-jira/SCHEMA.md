# Jira Cloud Connector — Target Schema Spec

Target `parameter_schema` for every Jira capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/jira.md`](../docs/agent-permissioning/jira.md)
- Provider docs: <https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/>

## Design decisions (settled)

1. **`project_id_or_key` resolver-binds to `jira.list_projects`.** Outermost
   permissioning hinge. Adapter accepts either numeric ID or project key
   (e.g. `PROJ`) and forms the `{id}` or `{key}` request body accordingly.
2. **`issue_type` resolver-binds to `jira.list_issue_types`** with
   `x-enum-depends-on: [project_id_or_key]`. Issue type names are
   per-project. Adapter accepts a name or numeric ID.
3. **`transition_id` resolver-binds to `jira.list_transitions`** with
   `x-enum-depends-on: [issue_id_or_key]`. Workflow transitions are
   per-issue (workflow + current state).
4. **`issue_id_or_key` is runtime.** No resolver binding — comes from a prior
   search/get. Crucially, `update_issue` / `transition_issue` / `add_comment` /
   `get_issue` do **not** take `project_id_or_key`. A project allowlist on the
   connector therefore does NOT transitively prevent reads or writes against
   issues in other projects. See permissioning doc for the lock-down options.
5. **`jql` stays free-text.** JQL is a query language — its read surface
   cannot be expressed as a schema constraint. Document inline as a broad
   read surface.
6. **`custom_fields` stays free-form object.** Per-project field shapes vary
   (text, number, select, user, date, sprint, etc.) — schema cannot encode
   the union. Granting `create_issue` or `update_issue` is equivalent to full
   issue control.
7. **`description` and comment `body` accept plain strings.** The adapter
   auto-wraps them as a single-paragraph Atlassian Document Format (ADF) doc.
   Callers that pass a structured ADF object (`{type: "doc", ...}`) bypass
   wrapping. Schema advertises `string`; the dict shape is undocumented but
   supported.
8. **`due_date` carries `format: date`.**
9. **`max_results` clamped 1-100** (Jira's API max for most endpoints).

## Per-capability target schemas

### `jira.list_projects`

```python
{
    "type": "object",
    "properties": {
        "query": {"type": "string"},
        "order_by": {"type": "string"},
        "start_at": {"type": "integer", "minimum": 0, "default": 0},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
    },
}
```

Source for `project_id_or_key` binding.

---

### `jira.get_project`

```python
{
    "type": "object",
    "properties": {
        "project_id_or_key": _project_id_or_key_prop(),
        "expand": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["project_id_or_key"],
}
```

---

### `jira.search_issues`

```python
{
    "type": "object",
    "properties": {
        "jql": {"type": "string"},
        "fields": {"type": "array", "items": {"type": "string"}},
        "expand": {"type": "array", "items": {"type": "string"}},
        "next_page_token": {"type": "string"},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
    },
    "required": ["jql"],
}
```

`jql` is unconstrainable — recommend not exposing this capability to
low-trust grants.

---

### `jira.get_issue`

```python
{
    "type": "object",
    "properties": {
        "issue_id_or_key": {"type": "string", "description": "Runtime input"},
        "fields": {"type": "array", "items": {"type": "string"}},
        "expand": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["issue_id_or_key"],
}
```

---

### `jira.create_issue`

```python
{
    "type": "object",
    "properties": {
        "project_id_or_key": _project_id_or_key_prop(),
        "issue_type": _issue_type_prop(),
        "summary": {"type": "string"},
        "description": {"type": "string"},
        "assignee_account_id": {"type": "string"},
        "reporter_account_id": {"type": "string"},
        "priority": {"type": "string"},
        "labels": {"type": "array", "items": {"type": "string"}},
        "parent_key": {"type": "string"},
        "due_date": {"type": "string", "format": "date"},
        "custom_fields": {"type": "object"},
    },
    "required": ["project_id_or_key", "summary", "issue_type"],
}
```

---

### `jira.update_issue`

```python
{
    "type": "object",
    "properties": {
        "issue_id_or_key": {"type": "string", "description": "Runtime input"},
        "summary": {"type": "string"},
        "description": {"type": "string"},
        "assignee_account_id": {"type": "string"},
        "priority": {"type": "string"},
        "labels": {"type": "array", "items": {"type": "string"}},
        "due_date": {"type": "string", "format": "date"},
        "custom_fields": {"type": "object"},
    },
    "required": ["issue_id_or_key"],
}
```

Adapter requires at least one mutable field at runtime.

---

### `jira.transition_issue`

```python
{
    "type": "object",
    "properties": {
        "issue_id_or_key": {"type": "string", "description": "Runtime input"},
        "transition_id": _transition_id_prop(),
        "comment": {"type": "string"},
        "fields": {"type": "object"},
    },
    "required": ["issue_id_or_key", "transition_id"],
}
```

---

### `jira.list_transitions`

```python
{
    "type": "object",
    "properties": {
        "issue_id_or_key": {"type": "string", "description": "Runtime input"},
    },
    "required": ["issue_id_or_key"],
}
```

Source for the `transition_id` binding.

---

### `jira.list_issue_types`

```python
{
    "type": "object",
    "properties": {
        "project_id_or_key": _project_id_or_key_prop(),
    },
    "required": ["project_id_or_key"],
}
```

Source for the `issue_type` binding.

---

### `jira.add_comment`

```python
{
    "type": "object",
    "properties": {
        "issue_id_or_key": {"type": "string", "description": "Runtime input"},
        "body": {"type": "string"},
    },
    "required": ["issue_id_or_key", "body"],
}
```

## Validation checklist

- [ ] `transition_id` and `issue_type` bindings declare `x-enum-depends-on`.
- [ ] No runtime-only `issue_id_or_key` carries `x-enum-from`.
- [ ] `due_date` carries `format: date`.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **`users.search` capability** — would unlock `assignee_account_id` /
   `reporter_account_id` bindings.
2. **`priorities.list` capability** — would unlock `priority` enum.
3. **`labels.list` capability** — would unlock `labels[]` bindings.
4. **`list_statuses` / `list_workflows`** — would let permissioning gate
   transitions by *target* state instead of opaque transition IDs.

## Canonical priority labels

Issue responses include a canonical `priority_label` alongside Jira's native
`fields.priority.name`. Labels: `urgent`, `high`, `normal`, `low`, `none`.

| Jira priority name | `priority_label` |
|---|---|
| `Highest` | `urgent` |
| `High` | `high` |
| `Medium` | `normal` |
| `Low` | `low` |
| `Lowest` | `none` |

Comparison is case-insensitive. If a Jira project uses a non-default priority
scheme whose names don't match the standard five, `priority_label` is omitted
rather than guessed (no `Critical`/`Blocker`/etc. mapping).
