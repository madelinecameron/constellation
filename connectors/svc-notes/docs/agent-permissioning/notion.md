# Notion — Agent Permissioning Field Catalog

- **Connector path:** `svc-notes/connector-notion`
- **Provider docs reviewed:**
  - https://developers.notion.com/reference/intro
  - https://developers.notion.com/reference/post-search
  - https://developers.notion.com/reference/retrieve-a-database
  - https://developers.notion.com/reference/post-database-query
  - https://developers.notion.com/reference/post-page
  - https://developers.notion.com/reference/patch-page
  - https://developers.notion.com/reference/get-block-children
  - https://developers.notion.com/reference/patch-block-children
  - https://developers.notion.com/reference/property-object
- **API version pin:** `Notion-Version: 2022-06-28`
- **Capabilities covered:** 10

## Summary

Notion is REST-based, version-pinned via the `Notion-Version` header, and
auth-flexible (internal integration token or OAuth 2.0). The permissioning
hinge is uniformly **`database_id`** — workspaces typically hold many
databases, each with its own properties schema. An agent allowlist mixing
databases across schemas is nonsense: a property name like `Status` means
different things (different option sets, different types) in different
databases. Operators should pin one database per agent (or a small set
sharing a schema).

`page_id` and `block_id` are runtime opaque. The keystone API surfaces are:

1. `query_database.filter` — recursive AND/OR composition with per-property
   filter shapes. Broad read surface.
2. `create_page.properties` and `update_page_properties.properties` — shape
   is per-database, schema cannot encode the union.
3. Block content (`children` arrays, rich_text) — free-text write surface.

## Capabilities

### `notion.search` — Global search across pages and databases

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `query` | Free-text. | `max-length` |
| `filter_value` | Bounded enum (`page` / `database`). | enum |
| `page_size` | Bounded (1-100). | range |

Search is integration-scoped — it only returns objects the integration was
explicitly granted access to via the Notion UI. There is no API-level
allowlist; the operator's grant defines the surface.

---

### `notion.list_databases` — List databases

Same shape as `search` but pre-filtered to databases. Source for the
`database_id` resolver binding everywhere else.

---

### `notion.get_database` — Get database schema

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `database_id` | `string` | per-integration allowlist via `notion.list_databases` | — | Notion API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `database_id` | Connector-wide allowlist root. | `allowlist` |

---

### `notion.query_database` — Query pages in a database

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `database_id` | `string` | per-integration allowlist via `notion.list_databases` | — | Notion API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `database_id` | High-volume read root. | `allowlist` |
| `filter` | Recursive object — `{and: [...]}` / `{or: [...]}` of per-property filters (text contains, select equals, date before/after, multi_select contains, etc.). Each property type has its own filter shape. Schema cannot encode the union; granting this capability is equivalent to full read access to the database. | capability-level deny if sensitive |
| `sorts` | Array of `{property, direction}` or `{timestamp, direction}`. Low risk. | none |
| `page_size` | Bounded (1-100). | range |

---

### `notion.get_page` — Get page properties

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page_id` | Opaque runtime ID. The API does not require `database_id`, so this capability is not transitively constrained by a `database_id` allowlist — an agent that gets a `page_id` from any source can read it. Operators wanting database-scoped read should rely on the search/query surface to enumerate IDs. | none |

Properties only — does not include block content. Use `get_block_children`
for content.

---

### `notion.create_page` — Create a new page

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `parent.database_id` (inside `parent`) | `string` | per-integration allowlist via `notion.list_databases` | — | Notion API ref |

The `database_id` constraint applies inside the nested `parent` object —
expressing this in capability schema requires path-aware allowlist
enforcement.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `parent` | `{database_id}` or `{page_id}`. High-risk write — pin which database (or page tree) accepts writes. | `allowlist` on `parent.database_id` |
| `properties` | The keystone — `{property_name_or_id: value}` where each value's shape depends on the property type in the parent database (title / rich_text / select / multi_select / date / relation / people / number / checkbox / url / email / phone_number / files / formula(ro) / rollup(ro) / etc.). Schema cannot encode per-database property shapes. Granting `create_page` is equivalent to full row-creation control over the parent database. | capability-level deny if sensitive |
| `children` | Optional initial blocks. Rich-text array — free-text write. | capability-level deny for sensitive workspaces |

---

### `notion.update_page_properties` — Update page properties

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page_id` | Runtime opaque. Note: this endpoint does NOT take `database_id` — Notion resolves the parent from the page. A `database_id` allowlist on `create_page` does NOT transitively constrain updates. Operators wanting full lock-down should deny this capability. | none (capability-level deny) |
| `properties` | Same per-database union shape as `create_page.properties`. Same risk. | capability-level deny if sensitive |

---

### `notion.archive_page` — Archive (or restore) a page

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page_id` | Runtime opaque. No `database_id` — same gap as `update_page_properties`. | none (capability-level deny) |
| `archived` | Boolean. | none |

Notion archiving is reversible (set `archived: false` to restore) but
still removes pages from views — operationally disruptive.

---

### `notion.get_block_children` — List block / page children

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `block_id` | A `page_id` is a valid `block_id`. Runtime opaque. | none |
| `page_size` | Bounded (1-100). | range |

This is the read path for page content (paragraphs, headings, lists,
images, etc.).

---

### `notion.append_block_children` — Append blocks

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `block_id` | Runtime opaque. No `database_id` — content writes against any page the integration sees. | none (capability-level deny) |
| `children` | Block array with rich_text content + annotations. Free-text write surface. | capability-level deny for sensitive workspaces |
| `after` | Optional block_id to insert after. Runtime opaque. | none |

---

## Cross-capability themes

- **`database_id` is the keystone allowlist.** Each database has its own
  properties schema; mixing databases across one allowlist is nonsense.
  Bind to `notion.list_databases`. Applies to `get_database`,
  `query_database`, and (inside `parent`) `create_page`.
- **`query_database.filter` is recursive** (AND/OR + per-property filter
  shapes). Broad read surface — document but not constrainable in
  schema.
- **`create_page.properties` shape varies per database.** Schema cannot
  encode the union. Same applies to `update_page_properties.properties`.
- **`update_page_properties`, `archive_page`, `append_block_children`,
  and `get_page` do NOT take `database_id`.** The page determines its
  own parent. A `database_id` allowlist does NOT transitively constrain
  these calls — operators wanting full database-scoped lock-down must
  deny these capabilities at the capability level.
- **Block content (`children`, rich_text arrays)** is a free-text
  read/write surface. Recommend per-capability deny patterns for
  sensitive workspaces (legal docs, HR data, etc.).
- **Integration access is operator-gated in Notion's UI** — the
  integration only sees pages/databases explicitly shared with it.
  This is the first line of defense; capability-level controls are the
  second.
- **Strict 3 req/sec rate limit.** The shell should throttle if running
  hot; 429s are mapped to RATE_LIMITED (retryable).
