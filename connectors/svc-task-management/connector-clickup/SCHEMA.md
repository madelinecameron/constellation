# ClickUp Connector — Target Schema Spec

Target `parameter_schema` for every ClickUp capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/clickup.md`](../docs/agent-permissioning/clickup.md)
- Provider docs: <https://clickup.com/api>

## Design decisions (settled)

1. **`team_id` resolver-binds to `clickup.list_workspaces`.** Outermost
   permissioning hinge. ClickUp's API calls the workspace concept "team", but
   the product surface uses "workspace" — the connector preserves the API
   naming on the wire and surfaces it as `team_id` to match docs.
2. **`space_id` resolver-binds to `clickup.list_spaces`** with
   `x-enum-depends-on: [team_id]`. Per-workspace enum.
3. **`folder_id` resolver-binds to `clickup.list_folders`** depending on
   `space_id`. Per-space enum.
4. **`list_id` resolver-binds to `clickup.list_lists`** depending on
   `folder_id`. Lists can also be folderless (created directly in a space) —
   the resolver passes both `folder_id` and `space_id` so the source
   capability can fan out either way. Declared dependency is on `folder_id`
   for the common case.
5. **`task_id` is runtime.** No resolver binding — comes from a prior
   list/get.
6. **`assignees` are integer user IDs.** No `users.list` capability is
   exposed; operators paste user IDs. Update uses a `{add: [...], rem: [...]}`
   shape — the connector translates separate `add_assignees` and
   `remove_assignees` params into that shape.
7. **`custom_fields` on create is an array of `{id, value}`.** Value shape
   depends on the field type — schema cannot constrain it.
8. **`status` is a free-form string.** Status names are per-list — no
   `list_statuses` capability is exposed.
9. **`due_date` / `start_date` are Unix epoch milliseconds (integer).** Paired
   with boolean `*_time` flags. This matches ClickUp's wire format directly;
   no ISO conversion in the adapter.
10. **`priority` is constrained to `[1, 2, 3, 4]`** (urgent / high / normal /
    low). `null` to clear is not exposed.
11. **Pagination uses zero-indexed `page`.** `list_tasks` returns `last_page`
    boolean; no offset cursor.

## Shared property builders

```python
def _team_id_prop():
    return {
        "type": "string",
        "description": "ClickUp workspace (team) ID",
        "x-enum-from": "clickup.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _space_id_prop():
    return {
        "type": "string",
        "description": "ClickUp space ID (per-workspace)",
        "x-enum-from": "clickup.list_spaces",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.spaces[*].id",
        "x-enum-label-path": "$.spaces[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _folder_id_prop():
    return {
        "type": "string",
        "description": "ClickUp folder ID (per-space)",
        "x-enum-from": "clickup.list_folders",
        "x-enum-from-args": {"space_id": "$param:space_id"},
        "x-enum-value-path": "$.folders[*].id",
        "x-enum-label-path": "$.folders[*].name",
        "x-enum-depends-on": ["space_id"],
    }


def _list_id_prop():
    return {
        "type": "string",
        "description": "ClickUp list ID",
        "x-enum-from": "clickup.list_lists",
        "x-enum-from-args": {
            "folder_id": "$param:folder_id",
            "space_id": "$param:space_id",
        },
        "x-enum-value-path": "$.lists[*].id",
        "x-enum-label-path": "$.lists[*].name",
        "x-enum-depends-on": ["folder_id"],
    }
```

## Per-capability target schemas

### `clickup.list_workspaces`

```python
{"type": "object", "properties": {}}
```

Source for the `team_id` binding everywhere else.

---

### `clickup.list_spaces`

```python
{
    "type": "object",
    "properties": {
        "team_id": _team_id_prop(),
        "archived": {"type": "boolean"},
    },
    "required": ["team_id"],
}
```

Source for the `space_id` binding.

---

### `clickup.list_folders`

```python
{
    "type": "object",
    "properties": {
        "team_id": _team_id_prop(),
        "space_id": _space_id_prop(),
        "archived": {"type": "boolean"},
    },
    "required": ["space_id"],
}
```

Source for the `folder_id` binding.

---

### `clickup.list_lists`

```python
{
    "type": "object",
    "properties": {
        "team_id": _team_id_prop(),
        "space_id": _space_id_prop(),
        "folder_id": _folder_id_prop(),
        "archived": {"type": "boolean"},
    },
}
```

Exactly one of `folder_id` or `space_id` is required at runtime — JSON Schema
`oneOf` is awkward across resolvers, so this is enforced in the adapter and
documented inline.

Source for the `list_id` binding.

---

### `clickup.list_tasks`

Adds `list_id`, `page`, `include_closed`, `order_by` enum, `reverse`,
`statuses[]`, `assignees[]`, `tags[]`. `list_id` is permissioning-relevant.

---

### `clickup.get_task`

`task_id` is runtime. `custom_task_ids` + `team_id` are paired — `team_id` is
required when `custom_task_ids=true`.

---

### `clickup.create_task`

Heaviest write surface. Permissioning hinges on `list_id`. Status is
free-form. `priority` is enum 1-4. `assignees` are integer user IDs.
`custom_fields` is `[{id, value}]` — per-field-type value shapes cannot be
schema-constrained.

---

### `clickup.update_task`

`task_id` is runtime — does NOT take `list_id`. ClickUp resolves the task
globally by ID, so a `list_id` allowlist on the connector does NOT
transitively prevent updates against tasks in other lists. Same gap as
Monday's `get_item` / Asana's `update_task`.

Assignees use `add_assignees` / `remove_assignees` arrays which the adapter
translates into ClickUp's `{assignees: {add: [...], rem: [...]}}` wire shape.

---

### `clickup.delete_task`

`task_id` is runtime. Same global-resolution gap as `update_task`.

---

### `clickup.add_comment`

`task_id` is runtime. `comment_text` is free-text. `assignee` is an integer
user ID (optional — assigns the comment as an actionable item).

---

### Secondary resolver bindings

Workspace-scoped IDs bind to their list capability with
`x-enum-depends-on: [team_id]`, so capabilities that take them also declare
`team_id`:

| Param | Source | Value path |
|---|---|---|
| `goal_id` | `clickup.list_goals` | `$.goals[*].id` |
| `timer_id` | `clickup.list_time_entries` | `$.time_entries[*].id` |
| `group_id` | `clickup.list_user_groups` | `$.groups[*].id` |
| `custom_role_id` | `clickup.list_custom_roles` | `$.custom_roles[*].id` |
| `webhook_id` | `clickup.list_webhooks` | `$.webhooks[*].id` |
| `template_id` | `clickup.list_{task,list,folder}_templates` | `$.templates[*].id` |
| `channel_id` | `clickup.list_chat_channels` | `$.channels[*].id` |
| `doc_id` | `clickup.search_docs` | `$.docs[*].id` |
| `page_id`, `parent_page_id` | `clickup.get_doc_page_listing` (depends on `doc_id`) | `$.pages[*].id` |

Hierarchy pickers need their parents in the same schema: `space_id` needs
`team_id`, `folder_id` needs `space_id`, and `list_id` needs `folder_id` (or
`space_id` for folderless lists). The get, move, template, member, guest and
v3 task capabilities declare those parents as optional params so each picker
can fill.

`view_id`, `comment_id`, `key_result_id`, `guest_id` and chat `message_id` stay runtime: their
list sources need a second parent parameter (or none exists).

## Canonical priority labels

Task responses include a canonical `priority_label` alongside ClickUp's native
priority. Labels: `urgent`, `high`, `normal`, `low`, `none`.

| ClickUp native priority | `priority_label` |
|---|---|
| 1 | `urgent` |
| 2 | `high` |
| 3 | `normal` |
| 4 | `low` |

ClickUp returns priority either as a bare integer or as an object
`{"id": "1", "priority": "urgent", "color": "#..."}`. The adapter accepts both
shapes. When priority is unset (or outside the 1-4 range) `priority_label` is
omitted rather than guessed.
