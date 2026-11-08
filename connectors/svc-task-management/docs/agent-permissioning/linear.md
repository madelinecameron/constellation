# Linear — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-linear`
- **Provider docs reviewed:**
  - https://developers.linear.app/docs/graphql/working-with-the-graphql-api
  - https://developers.linear.app/docs/oauth/authentication
  - https://developers.linear.app/docs/graphql/rate-limiting
- **Capabilities covered:** 10

## Summary

Linear is **GraphQL-only** (single endpoint `https://api.linear.app/graphql`). The
natural permissioning hinge is **`team_id`**: a Linear workspace is partitioned by
teams, and projects, workflow states, and most issues live under one. The two
secondary hinges are **`project_id`** (per-team) and **`state_id`** (per-team
workflow states — every team defines its own).

Rate limiting is **cost-based**, not request-count-based: OAuth tokens get ~1500
cost units/hour, personal API keys get ~1200/hour. Each response carries a cost
field — heavy `list_issues` queries with deep fragments cost more than a simple
`list_teams`. The connector does not currently surface cost; if operators need
quota dashboards, expose `extensions.cost` as a follow-up.

Auth is dual: OAuth 2.0 bearer (`Authorization: Bearer <token>`) **or** personal
API key (`Authorization: <key>` — no `Bearer` prefix). The adapter chooses by
credential shape: `access_token` → OAuth, `api_key` → personal.

## Capabilities

### `linear.list_teams` — List teams

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Bounded (1-250). | range |

Source for the `team_id` resolver binding everywhere else.

---

### `linear.list_projects` — List projects (optionally per-team)

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `team_id` | `string` | per-user allowlist via `linear.list_teams` | — | Linear GraphQL |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `team_id` | Connector-wide allowlist root. Optional here (workspace-wide list otherwise). | `allowlist` |

---

### `linear.list_issues` — List issues with filters

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `team_id` | `string` | per-user allowlist via `linear.list_teams` | — | Linear GraphQL |
| `project_id` | `string` | per-team allowlist via `linear.list_projects` | — | Linear GraphQL |
| `state_id` | `string` | **per-team** allowlist via `linear.list_workflow_states` | — | Linear GraphQL |
| `assignee_id` | `string` | per-workspace allowlist via `linear.list_users` | — | Linear GraphQL |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `team_id` | Primary scope. | `allowlist` |
| `state_id` | **Per-team enum** — every team defines its own workflow states. The resolver MUST depend on `team_id`. | `allowlist (depends-on: team_id)` |
| `project_id` | Per-team scope. | `allowlist (depends-on: team_id)` |
| `limit` | Bounded (1-100). | range |

---

### `linear.get_issue` — Get a single issue

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id` | Runtime opaque. Linear accepts either the UUID or the human identifier (`ENG-123`). Note: this capability does not take `team_id` — Linear resolves it from the issue. A team allowlist applied to `list_issues` does NOT transitively restrict `get_issue`. | none |

---

### `linear.create_issue` — Create a new issue (mutation)

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `team_id` | `string` | per-user allowlist via `linear.list_teams` | — | Linear GraphQL |
| `project_id` | `string` | per-team allowlist via `linear.list_projects` | — | Linear GraphQL |
| `state_id` | `string` | **per-team** allowlist via `linear.list_workflow_states` | — | Linear GraphQL |
| `assignee_id` | `string` | per-workspace allowlist via `linear.list_users` | — | Linear GraphQL |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `team_id` | High-risk write — pin which teams. Required. | `allowlist` |
| `project_id` | Per-team. | `allowlist (depends-on: team_id)` |
| `state_id` | Per-team workflow state. | `allowlist (depends-on: team_id)` |
| `title` | Free-text. | `max-length` |
| `description` | Free-text Markdown. | `max-length` |
| `priority` | Closed enum 0..4 (0=None, 1=Urgent, 2=High, 3=Medium, 4=Low). | already-enum |
| `label_ids` | Per-team label IDs (no `labels.list` capability today — inert binding follow-up). | none |
| `due_date` | ISO date. | format |

---

### `linear.update_issue` — Update issue fields (mutation)

**Should-be-enum**

Same enum shape as `create_issue` for `state_id`, `assignee_id`, `project_id`.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id` | Runtime opaque, no `team_id` — Linear resolves it. Same gap as `get_issue`. | none |
| `state_id` | Per-team. | `allowlist (depends-on: team_id)` — but `team_id` isn't in the call, so binding is only meaningful if the operator pre-pins a team at the capability layer. |

---

### `linear.list_workflow_states` — List workflow states for a team

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `team_id` | Required. Source-of-truth for `state_id` resolver enums everywhere else. | `allowlist` |
| `limit` | Bounded. | range |

---

### `linear.list_users` — List workspace users

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `include_disabled` | Default false (active only). | boolean |
| `limit` | Bounded (1-250). | range |

Source for the `assignee_id` resolver everywhere else.

---

### `linear.create_comment` — Add a comment to an issue (mutation)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id` | Runtime opaque. No `team_id` — Linear resolves it. | none |
| `body` | Free-text Markdown. | `max-length` |

---

### `linear.search_issues` — Full-text search

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `term` | Free-text. | `max-length` |
| `team_id` | Optional scope. Use to restrict search universe. | `allowlist` |
| `limit` | Bounded. | range |

---

## Cross-capability themes

- **`team_id` is the primary allowlist root.** It appears on `list_projects`,
  `list_issues`, `create_issue`, `list_workflow_states`, `search_issues`. Bind to
  `linear.list_teams`.
- **`state_id` is per-team.** Every team defines its own workflow states.
  Operators must use `linear.list_workflow_states` as the enum resolver with
  `x-enum-depends-on: [team_id]`. This is the central gotcha.
- **`project_id` is per-team.** Bind to `linear.list_projects` with
  `x-enum-depends-on: [team_id]`.
- **`assignee_id` is workspace-scoped.** Bind to `linear.list_users`.
- **`issue_id`-only mutations are a permissioning gap.** `get_issue`,
  `update_issue`, `create_comment` accept just the issue ID; Linear resolves the
  team from it. A `team_id` allowlist on the connector does NOT transitively
  prevent these from acting on issues in other teams. Operators wanting full
  lock-down should rely on capability-level denies in addition to field
  allowlists.
- **Rate limiting is cost-based.** Heavy queries are more expensive than
  request count would suggest. Surface `extensions.cost` upstream if quota
  observability is needed.
- **Auth dual-mode.** OAuth (`Bearer <token>`) vs personal API key (raw value,
  no prefix). The connector picks by credential shape; permissioning logic
  doesn't change between them, but rate limit budgets differ (OAuth ~1500/hr,
  personal ~1200/hr).
