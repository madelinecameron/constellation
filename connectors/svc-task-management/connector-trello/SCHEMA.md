# Trello Connector — Target Schema Spec

Target `parameter_schema` for every Trello capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/trello.md`](../docs/agent-permissioning/trello.md)
- Provider docs: <https://developer.atlassian.com/cloud/trello/rest/>

## Design decisions (settled)

1. **`board_id` resolver-binds to `trello.list_boards`.** Per-user enum, connector-wide allowlist root.
2. **`list_id` resolver-binds to `trello.list_lists`** with `x-enum-depends-on: [board_id]`. Per-board enum.
3. **`member_id` (in `id_members`) resolver-binds to `trello.list_members`** with `x-enum-depends-on: [board_id]`. Per-board enum.
4. **`card_id` is runtime opaque.** No binding — agents pass it from a prior `list_cards` call.
5. **`board_id` is required on every card-write capability (`update_card`, `archive_card`, `add_comment`) for permissioning even though Trello's API derives the board from the card.** The connector does not forward `board_id` to the API; it exists solely to give operators a board-scoped allowlist. Documented inline.
6. **`get_card` does NOT take `board_id`.** Read-only — board-scoped reads should be enforced via the `list_cards` allowlist. Documented as a permissioning gap.
7. **No hard delete.** Trello supports `DELETE /cards/{id}` but we expose only `archive_card` (PUT closed=true) since archival is reversible and matches Trello's UX.
8. **Credentials travel in `Authorization` header.** The adapter sends `Authorization: OAuth oauth_consumer_key="<api_key>", oauth_token="<user_token>"` on every request. Trello accepts this flat shape with no OAuth1 signing required. This keeps the API key/user token out of webserver/proxy/CDN access logs that record URL query strings. No capability surface changes; the same `api_key` + `token` credentials are required.

## Priority labels

Trello has no native priority field (priority is modeled informally with labels or lists), so the `priority_label` enrichment used by sibling task connectors is **not applicable** here.

## Shared property builders

```python
def _board_id_prop():
    return {
        "type": "string",
        "description": "Trello board ID",
        "x-enum-from": "trello.list_boards",
        "x-enum-value-path": "$.boards[*].id",
        "x-enum-label-path": "$.boards[*].name",
    }


def _list_id_prop():
    return {
        "type": "string",
        "description": "Trello list ID (per-board)",
        "x-enum-from": "trello.list_lists",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.lists[*].id",
        "x-enum-label-path": "$.lists[*].name",
        "x-enum-depends-on": ["board_id"],
    }


def _member_id_prop():
    return {
        "type": "string",
        "description": "Trello member ID (per-board)",
        "x-enum-from": "trello.list_members",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.members[*].id",
        "x-enum-label-path": "$.members[*].fullName",
        "x-enum-depends-on": ["board_id"],
    }
```

## Per-capability target schemas

### `trello.list_boards`

```python
{
    "type": "object",
    "properties": {
        "filter": {
            "type": "string",
            "enum": [
                "all",
                "closed",
                "members",
                "open",
                "organization",
                "public",
                "starred",
            ],
            "default": "open",
        },
    },
}
```

---

### `trello.get_board`

```python
{
    "type": "object",
    "properties": {"board_id": _board_id_prop()},
    "required": ["board_id"],
}
```

---

### `trello.list_lists`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "filter": {
            "type": "string",
            "enum": ["all", "closed", "none", "open"],
            "default": "open",
        },
    },
    "required": ["board_id"],
}
```

---

### `trello.list_cards`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "list_id": _list_id_prop(),
        "filter": {
            "type": "string",
            "enum": ["all", "closed", "none", "open", "visible"],
            "default": "open",
        },
    },
}
```

Either `board_id` or `list_id` is required; this is enforced in the adapter.

---

### `trello.get_card`

```python
{
    "type": "object",
    "properties": {
        "card_id": {
            "type": "string",
            "description": "Runtime input. Trello resolves the board from the card.",
        },
    },
    "required": ["card_id"],
}
```

---

### `trello.create_card`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "list_id": _list_id_prop(),
        "name": {"type": "string"},
        "desc": {"type": "string"},
        "pos": {"type": "string"},
        "due": {"type": "string", "format": "date-time"},
        "id_members": {"type": "array", "items": _member_id_prop()},
        "id_labels": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["board_id", "list_id", "name"],
}
```

---

### `trello.update_card`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "card_id": {
            "type": "string",
            "description": (
                "Runtime input. board_id is for permissioning scope only "
                "and is not sent to the API."
            ),
        },
        "name": {"type": "string"},
        "desc": {"type": "string"},
        "closed": {"type": "boolean"},
        "list_id": _list_id_prop(),
        "due": {"type": "string", "format": "date-time"},
        "due_complete": {"type": "boolean"},
        "pos": {"type": "string"},
        "id_members": {"type": "array", "items": _member_id_prop()},
        "id_labels": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["board_id", "card_id"],
}
```

---

### `trello.archive_card`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "card_id": {"type": "string"},
    },
    "required": ["board_id", "card_id"],
}
```

---

### `trello.add_comment`

```python
{
    "type": "object",
    "properties": {
        "board_id": _board_id_prop(),
        "card_id": {"type": "string"},
        "text": {"type": "string"},
    },
    "required": ["board_id", "card_id", "text"],
}
```

---

### `trello.list_members`

```python
{
    "type": "object",
    "properties": {"board_id": _board_id_prop()},
    "required": ["board_id"],
}
```

## Diff vs. minimal schema

| Change | Capabilities affected | Why |
|---|---|---|
| `board_id` gains `x-enum-from` binding to `trello.list_boards` | All board-scoped capabilities | Allowlist root; drop the "type the ID" UX |
| `list_id` gains binding + `depends-on: [board_id]` | `list_cards`, `create_card`, `update_card` | Resolver fires after board chosen |
| `id_members[]` items bind to `trello.list_members` with `depends-on: [board_id]` | `create_card`, `update_card` | Per-board member enum |
| `board_id` added (required, permissioning-only) to write capabilities that hit `/cards/{id}` | `update_card`, `archive_card`, `add_comment` | Scope-allowlist anchor since Trello's API resolves board from card |
| `get_card` documents the bypass — read-allowlist must flow through `list_cards` | `get_card` | Documents the permissioning gap |
| `column_values` keystone (cf. Monday) not present | n/a | Trello has discrete typed fields, not a per-board JSON blob |
