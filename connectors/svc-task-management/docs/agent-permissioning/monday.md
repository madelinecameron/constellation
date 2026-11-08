# Monday.com — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-monday`
- **Provider docs reviewed:**
  - https://developer.monday.com/api-reference/docs
  - https://developer.monday.com/api-reference/reference/boards
  - https://developer.monday.com/api-reference/reference/items
  - https://developer.monday.com/api-reference/reference/column-types-reference
- **Capabilities covered:** 9

## Summary

Monday.com is GraphQL-driven and OAuth scope-granular (`boards:read`, `boards:write`). The permissioning hinge is uniformly **`board_id`** — the operator's account may contain dozens of boards across personal, team, and shared workspaces; agents should be pinned to one. `item_id`, `group_id`, and update IDs are runtime opaque. The keystone API surface is `column_values` (used by `create_item` and `update_item`) which is a per-board-shaped JSON object — schema cannot meaningfully constrain its shape (each column has its own type: status, date, person, dropdown, etc.). Document the contract carefully.

## Capabilities

### `monday.list_boards` — List boards

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Bounded (1-100). | range |

Source for the `board_id` resolver binding everywhere else.

---

### `monday.get_board` — Get detailed board info

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `board_id` | `string` | per-user allowlist via `monday.list_boards` | — | Monday API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Connector-wide allowlist root. | `allowlist` |

---

### `monday.list_items` — List items on a board

Same shape as `get_board` plus `limit`. `board_id` is permissioning-relevant.

---

### `monday.get_item` — Get item details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `item_id` | Opaque runtime ID. Note: this capability does not take `board_id` — the Monday API resolves the board from the item. Operators wanting board-scoped read need to enforce via `list_items` allowlist. | none |

---

### `monday.create_item` — Create a new item on a board

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `board_id` | `string` | per-user allowlist via `monday.list_boards` | — | Monday API ref |
| `group_id` | `string` | per-board allowlist via `get_board.groups[*].id` | — | Monday API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | High-risk write — pin which boards. | `allowlist` |
| `group_id` | Optional. Per-board group. | `allowlist` |
| `item_name` | Free-text. | `max-length` |
| `column_values` | The keystone — a JSON object `{column_id: value}` where each value's shape depends on the column type (status / date / person / dropdown / etc.). Schema cannot encode per-board column shapes. Documented inline. | capability-level deny |

**Format hints needed**

_None._

**Plumbing / excluded**

_None._

---

### `monday.update_item` — Update column values on an item

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `board_id` | `string` | per-user allowlist via `monday.list_boards` | — | Monday API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Pin which boards may be updated. | `allowlist` |
| `item_id` | Runtime opaque. | none |
| `column_values` | Same shape and risk as `create_item.column_values`. | capability-level deny |

---

### `monday.delete_item` — Delete an item

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `item_id` | Runtime opaque. No `board_id` — Monday API resolves it. Operators wanting board-scoped delete should deny this capability entirely or rely on capability-level controls. | none (capability-level deny) |

---

### `monday.list_updates` — List updates (comments) on an item

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `item_id` | Runtime opaque. | none |
| `limit` | Bounded (1-100). | range |

---

### `monday.create_update` — Add an update (comment) to an item

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `item_id` | Runtime opaque. | none |
| `body` | Free-text (HTML supported). | `max-length` |

---

## Cross-capability themes

- `board_id` appears on `get_board`, `list_items`, `create_item`, `update_item` — connector-wide allowlist root. Bind to `monday.list_boards`.
- `group_id` is per-board and depends on `board_id`. Bind to `monday.get_board` with `x-enum-depends-on: [board_id]`.
- `item_id`, update IDs, and (when not specified) `board_id` derivation are runtime opaque.
- `column_values` cannot be schema-constrained — per-board column shapes vary. Granting `create_item` or `update_item` is equivalent to full board-row control.
- `delete_item` and `get_item` do not take `board_id` — the Monday GraphQL resolver figures it out from the item. This is a permissioning gap: a board allowlist on the connector does not transitively prevent `delete_item` against items in other boards. Operators wanting full lock-down should deny `delete_item` capability.
