# Monday.com Connector — Target Schema Spec

Target `parameter_schema` for every Monday.com capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/monday.md`](../docs/agent-permissioning/monday.md)
- Provider docs: <https://developer.monday.com/api-reference/docs>

## Design decisions (settled)

1. **`board_id` resolver-binds to `monday.list_boards`.** Per-user enum.
2. **`group_id` resolver-binds to `monday.get_board`** with `x-enum-depends-on: [board_id]` and `x-enum-from-args: {board_id: $param:board_id}`. Per-board enum.
3. **`item_id`, update IDs are runtime.** No bindings.
4. **`column_values` stays free-form object.** Per-board column shapes vary widely; schema cannot encode the union. Documented inline.
5. **`get_item` / `delete_item` do NOT take `board_id`** — Monday's GraphQL API does not require it for item lookups. Documented as a permissioning gap.

## Shared property builders

```python
def _board_id_prop():
    return {
        "type": "string",
        "description": "Monday.com board ID",
        "x-enum-from": "monday.list_boards",
        "x-enum-value-path": "$.boards[*].id",
        "x-enum-label-path": "$.boards[*].name",
    }


def _group_id_prop():
    return {
        "type": "string",
        "description": "Monday.com group ID (per-board)",
        "x-enum-from": "monday.get_board",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.board.groups[*].id",
        "x-enum-label-path": "$.board.groups[*].title",
        "x-enum-depends-on": ["board_id"],
    }
```

## Resolver bindings for expanded coverage

Capabilities added beyond the original nine reuse the builders above and add
these, all in `capabilities.py`:

| Builder | Binds to | Value path |
|---|---|---|
| `_team_id_prop` | `monday.list_teams` | `$.teams[*].id` |
| `_folder_id_prop` | `monday.list_folders` | `$.folders[*].id` |
| `_doc_id_prop` | `monday.list_docs` | `$.docs[*].id` |
| `_column_id_prop` | `monday.list_columns` (depends on `board_id`) | `$.columns[*].id` |
| `_view_id_prop` | `monday.list_views` (depends on `board_id`) | `$.views[*].id` |
| `_department_id_prop` | `monday.list_departments` | `$.departments[*].id` |

`get_doc_version_history.object_id` binds to `monday.list_docs` at
`$.docs[*].object_id`. The full capability table lives in
[`../docs/monday.md`](../docs/monday.md).

## Per-capability target schemas

### `monday.list_boards`

```python
{
    "type": "object",
    "properties": {
        "limit": {
            "type": "integer",
            "minimum": 1,
            "maximum": 100,
            "default": 25,
        },
    },
}
```

---

### `monday.get_board`

```python
{
    "type": "object",
    "properties": {"board_id": _board_id_prop()},
    "required": ["board_id"],
}
```

---

### `monday.list_items`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "limit": {
            "type": "integer",
            "minimum": 1,
            "maximum": 500,
            "default": 25,
        },
    },
    "required": ["board_id"],
}
```

---

### `monday.get_item`

```python
{
    "type": "object",
    "properties": {
        "item_id": {
            "type": "string",
            "description": "Runtime input — provided by the agent from a prior call",
        },
    },
    "required": ["item_id"],
}
```

---

### `monday.create_item`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "item_name": {"type": "string"},
        "group_id": _group_id_prop(),
        "column_values": {
            "type": "object",
            "description": (
                "Column values as {column_id: value}. Each value shape "
                "depends on the column type (status / date / person / "
                "dropdown / etc.) — schema does not encode the union. "
                "Granting this capability is equivalent to full board-row "
                "control."
            ),
        },
    },
    "required": ["board_id", "item_name"],
}
```

---

### `monday.update_item`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "item_id": {
            "type": "string",
            "description": "Runtime input — provided by the agent from a prior call",
        },
        "column_values": {
            "type": "object",
            "description": (
                "Column values to update as {column_id: value}. Same "
                "unconstrained shape as create_item.column_values."
            ),
        },
    },
    "required": ["board_id", "item_id"],
}
```

---

### `monday.delete_item`

```python
{
    "type": "object",
    "properties": {
        "item_id": {
            "type": "string",
            "description": (
                "Runtime input. Note: Monday's GraphQL resolves the board "
                "from the item, so a board-scoped allowlist does NOT "
                "transitively constrain this capability. Operators wanting "
                "full lock-down should deny this capability."
            ),
        },
    },
    "required": ["item_id"],
}
```

---

### `monday.list_updates`

```python
{
    "type": "object",
    "properties": {
        "item_id": {
            "type": "string",
            "description": "Runtime input — provided by the agent from a prior call",
        },
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
    },
    "required": ["item_id"],
}
```

---

### `monday.create_update`

```python
{
    "type": "object",
    "properties": {
        "item_id": {
            "type": "string",
            "description": "Runtime input — provided by the agent from a prior call",
        },
        "body": {
            "type": "string",
            "description": "Update text content (supports HTML)",
        },
    },
    "required": ["item_id", "body"],
}
```

## Diff vs. current `capabilities.py`

| Change | Capabilities affected | Why |
|---|---|---|
| `board_id` gains `x-enum-from` binding to `monday.list_boards` | `get_board`, `list_items`, `create_item`, `update_item` | Drop the "type the ID" UX |
| `group_id` gains binding + `depends-on: [board_id]` | `create_item` | Resolver fires after board chosen |
| `column_values` description spells out unconstrained-shape risk | `create_item`, `update_item` | Operator UX clarity |
| Runtime-only `item_id` descriptions added | `get_item`, `update_item`, `delete_item`, `list_updates`, `create_update` | Closes off resolver questions |
| `delete_item.item_id` description warns about board-allowlist bypass | `delete_item` | Documents the permissioning gap |

No adapter changes required.

## Canonical priority labels — judgment call

Monday has no top-level priority field. Priority is just one of many
status-style columns whose ids and labels are defined per board. Two
consequences:

1. **Detection is heuristic.** The adapter scans an item's `column_values` for
   a column whose `id` is exactly `priority` (Monday's default template) or
   whose `id` contains `priority` and whose `type` is `color`/`status`. When a
   match is found, we map its `text` to a canonical label.

   This is a deliberate trade-off: false positives (some other column the user
   named "priority") leak a label, false negatives (a renamed priority column)
   skip it. We err toward false negatives — if we can't be confident, we omit
   the label rather than guess.

2. **Only standard labels normalise.** We map the labels Monday's default
   template ships with (`Critical`, `High`, `Medium`, `Low`, `None`, plus the
   sibling synonyms `Urgent` and `Normal`). Boards that customise their
   priority options to something like `Blocker` / `Urgent-ish` / `Eventually`
   keep their raw value in `column_values` but get **no** `priority_label`.

| Monday column label | `priority_label` |
|---|---|
| `Critical`, `Urgent` | `urgent` |
| `High` | `high` |
| `Medium`, `Normal` | `normal` |
| `Low` | `low` |
| `None`, empty string | `none` |

The raw column is always preserved on `column_values` — `priority_label` is
purely additive.
