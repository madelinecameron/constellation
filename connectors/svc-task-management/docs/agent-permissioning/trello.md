# Trello — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-trello`
- **Provider docs reviewed:**
  - https://developer.atlassian.com/cloud/trello/rest/
  - https://developer.atlassian.com/cloud/trello/rest/api-group-boards/
  - https://developer.atlassian.com/cloud/trello/rest/api-group-cards/
  - https://developer.atlassian.com/cloud/trello/rest/api-group-lists/
  - https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/
- **Capabilities covered:** 10

## Summary

Trello is REST v1, authenticated with an API key + per-user token passed as query parameters (`key=...&token=...`). There is no OAuth2-style scope vocabulary in the request — the token is minted ahead of time with `read` / `write` / `account` scopes at issuance, and from the request's perspective the token is opaque. The permissioning hinge is uniformly **`board_id`** — a Trello account routinely spans personal, team, and workspace boards, so agents must be pinned. `list_id` and `member_id` are per-board and depend on `board_id`. `card_id` is runtime opaque.

The big shape difference vs. Monday: Trello cards have **discrete typed fields** (`name`, `desc`, `due`, `idMembers`, `idLabels`, `idList`, `closed`, `pos`) — no per-board JSON blob like Monday's `column_values`. This makes the write surface meaningfully more schema-constrainable.

The big gotcha: Trello's card-write endpoints (`PUT /cards/{id}`, `POST /cards/{id}/actions/comments`) **resolve the board from the card ID** — the API does not require or accept a `board_id` in the request. The connector still declares `board_id` as required on `update_card`, `archive_card`, and `add_comment` for permissioning scope, but does **not** forward it to the API. Operators relying on a board allowlist therefore depend on the agent following the schema honestly; for hard lock-down, deny the write capabilities outright.

## Capabilities

### `trello.list_boards` — List member boards

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `filter` | Trello-defined enum. Bounded by upstream. | enum |

Source for the `board_id` resolver binding everywhere else.

---

### `trello.get_board` — Get detailed board info

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `board_id` | `string` | per-user allowlist via `trello.list_boards` | — | Trello API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Connector-wide allowlist root. | `allowlist` |

---

### `trello.list_lists` — List lists on a board

Same shape as `get_board` plus a Trello-enum `filter`. `board_id` is permissioning-relevant.

---

### `trello.list_cards` — List cards on a board or in a list

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `board_id` | `string` | per-user allowlist via `trello.list_boards` | — | Trello API ref |
| `list_id` | `string` | per-board allowlist via `trello.list_lists` | — | Trello API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Read allowlist root. | `allowlist` |
| `list_id` | Per-board list. Tighter scope. | `allowlist` |

The adapter requires at least one of `board_id` or `list_id`.

---

### `trello.get_card` — Get card details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `card_id` | Opaque runtime ID. This capability does not take `board_id` — Trello resolves the board from the card. Operators wanting board-scoped read need to enforce via `list_cards` allowlist. | none |

---

### `trello.create_card` — Create a card in a list

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `board_id` | `string` | per-user allowlist via `trello.list_boards` | — | Trello API ref |
| `list_id` | `string` | per-board allowlist via `trello.list_lists` | — | Trello API ref |
| `id_members[]` | `array<string>` | per-board allowlist via `trello.list_members` | — | Trello API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Write allowlist root. | `allowlist` |
| `list_id` | Pin destination list. | `allowlist` |
| `name` | Free-text card title. | `max-length` |
| `desc` | Free-text (Markdown). | `max-length` |
| `due` | ISO 8601 timestamp. | `format: date-time` |
| `pos` | "top" / "bottom" / numeric. Low risk. | none |
| `id_members[]` | Assignees. Per-board. | `allowlist` |
| `id_labels[]` | Label IDs. Per-board but no list-labels capability — runtime opaque for now. | none |

---

### `trello.update_card` — Update card fields

**Should-be-enum**

Same as `create_card` for `board_id` / `list_id` / `id_members[]`.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Pin which boards may be updated. **Not forwarded to the Trello API** — Trello resolves the board from the card. Exists for connector-side permissioning only; agents must obey the schema. Operators wanting hard lock-down should deny this capability. | `allowlist` |
| `card_id` | Runtime opaque. | none |
| `name`, `desc`, `pos`, `due`, `due_complete`, `closed` | Discrete typed fields. | `max-length` / `format` as applicable |
| `list_id` | Card move target. | `allowlist` |
| `id_members[]` | Full replacement set — sending an empty array unassigns everyone. | `allowlist` |
| `id_labels[]` | Full replacement set. | none |

---

### `trello.archive_card` — Archive a card

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Pin which boards may have cards archived. Same caveat as `update_card`: not forwarded to the API. | `allowlist` |
| `card_id` | Runtime opaque. | none |

Trello archive is reversible (PUT closed=false un-archives). We deliberately do not expose `DELETE /cards/{id}` (hard delete).

---

### `trello.add_comment` — Comment on a card

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Pin which boards may receive comments. Same caveat as `update_card`. | `allowlist` |
| `card_id` | Runtime opaque. | none |
| `text` | Free-text (Markdown supported). | `max-length` |

---

### `trello.list_members` — List board members

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `board_id` | Source for the per-board member enum on `create_card` / `update_card`. | `allowlist` |

---

## Cross-capability themes

- **`board_id` is the connector-wide allowlist root.** Bind to `trello.list_boards`. Required on every board-scoped capability — including writes against `/cards/{id}` where the API does not need it (`update_card`, `archive_card`, `add_comment`) — purely for permissioning scope.
- **`list_id` and `member_id` depend on `board_id`.** Bind to `trello.list_lists` / `trello.list_members` with `x-enum-depends-on: [board_id]`.
- **`card_id` and `id_labels[]` are runtime opaque.** No bindings.
- **No `column_values` keystone.** Unlike Monday, Trello's card write surface is a fixed set of typed fields — schema-constrainable end-to-end.
- **The `board_id`-not-sent gap on card-write endpoints is the headline risk.** `get_card`, `update_card`, `archive_card`, and `add_comment` all resolve the board from the card. The connector requires `board_id` on the three writes for permissioning hygiene, but it is enforced client-side (in the agent / control plane), not server-side at Trello. Operators wanting hard lock-down on board scope must rely on capability-level deny, not the field allowlist.
- **Auth is API key + per-user token in query params** (`key=` + `token=`). The token's scope (`read` / `write` / `account`) is set at issuance time and is opaque to the connector; `required_scopes` in capabilities is informational.
- **Rate limits:** 300 req/10s per API key; 100 req/10s per token. `429` is retryable via `RATE_LIMITED`.
