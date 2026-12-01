# Jira Cloud — Agent Permissioning Field Catalog

- **Connector path:** `svc-task-management/connector-jira`
- **Provider docs reviewed:**
  - https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/
  - https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-projects/
  - https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/
  - https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/
  - https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-comments/
  - https://developer.atlassian.com/cloud/jira/platform/oauth-2-3lo-apps/
  - https://developer.atlassian.com/cloud/jira/platform/apis/document/structure/
- **Capabilities covered:** 10

## Summary

Jira Cloud's data model is **Project > Issue > Comment**, with workflow
**Transitions** layered onto Issues. Authentication has two modes:

1. **OAuth 2.0 (3LO)** — Bearer token plus an Atlassian cloud ID resolved via
   `/oauth/token/accessible-resources`. Base URL becomes
   `https://api.atlassian.com/ex/jira/{cloudId}/rest/api/3`. Scope strings
   like `read:jira-work` and `write:jira-work` exist but are coarse.
2. **API token + email** — HTTP Basic against the customer's
   `{site}.atlassian.net`. No scope concept at all; the token has the user's
   full Jira surface.

Because the basic-auth mode has no scopes, gating must happen at the
**capability + parameter allowlist** layer. The hinges, outermost first:

- **`project_id_or_key`** — connector-wide allowlist root. Used by
  `get_project`, `create_issue`, `list_issue_types`. Bind via
  `jira.list_projects`.
- **`issue_type`** — per-project. Bind via `jira.list_issue_types`
  with `x-enum-depends-on: [project_id_or_key]`.
- **`issue_id_or_key`** — runtime opaque (e.g. `PROJ-123`). No resolver
  binding.
- **`transition_id`** — per-workflow per-issue. Bind via
  `jira.list_transitions` with `x-enum-depends-on: [issue_id_or_key]`.

### Permissioning gaps to flag

1. **`update_issue`, `transition_issue`, `add_comment`, `get_issue` take only
   `issue_id_or_key`** — Jira's API resolves the project from the issue.
   A project allowlist on the connector does NOT transitively prevent
   reads or writes against issues in other projects. Lock-down options:
   deny the capability outright, or accept the gap.
2. **`search_issues` accepts free-form JQL** — a query language whose read
   surface (project filters, user filters, custom-field filters, etc.) is
   not expressible as a schema constraint. Treat as a broad read surface;
   recommend operators do not expose this capability to low-trust grants.
3. **ADF auto-wrapping is invisible to schema** — `description`,
   `transition_issue.comment`, and `add_comment.body` are declared `string`
   but the adapter also accepts a structured ADF dict (`{type: "doc", ...}`)
   and passes it through unchanged. A caller passing structured ADF bypasses
   the simple single-paragraph wrap. Document inline.
4. **`transition_id` is per-workflow per-project** — the same human-readable
   transition name (e.g. "Done") has a different numeric ID in different
   workflows. Resolver-binding to `jira.list_transitions` is the only way
   to surface valid values. Hard-coding transition IDs in permissioning
   config will break the moment a workflow is renamed or re-cloned.

## Capabilities

### `jira.list_projects` — List browsable projects

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `query` | Substring filter; not a security boundary. | none |
| `order_by` | Response shape. | none |
| `start_at`, `max_results` | Bounded pagination. | range |

Source for the `project_id_or_key` resolver binding everywhere else.

---

### `jira.get_project` — Get project details

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `project_id_or_key` | `string` | per-user allowlist via `jira.list_projects` | — | Jira API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_id_or_key` | Connector-wide allowlist root. | `allowlist` |
| `expand` | Response shape; not a security boundary. | none |

---

### `jira.search_issues` — JQL search

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `jql` | Free-form Jira Query Language. Cannot be constrained at schema level — JQL can read any issue the authenticated principal can see, scoped by `project`, `assignee`, `reporter`, custom fields, etc. **Treat as a broad read surface.** Recommend not exposing to low-trust grants. | capability-level deny |
| `fields` | Response shape. | none |
| `next_page_token`, `max_results` | Pagination. | range |

---

### `jira.get_issue` — Get an issue by ID or key

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id_or_key` | Runtime opaque. **Does not take `project_id_or_key`** — Jira resolves the project from the issue. Project allowlists do NOT transitively prevent reads of issues in other projects. | none (capability-level deny) |
| `fields`, `expand` | Response shape. | none |

---

### `jira.create_issue` — Create a new issue

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `project_id_or_key` | `string` | per-user allowlist via `jira.list_projects` | — | Jira API ref |
| `issue_type` | `string` | per-project allowlist via `jira.list_issue_types` (depends on `project_id_or_key`) | — | Jira API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_id_or_key` | High-risk write — pin which projects. | `allowlist` |
| `issue_type` | Per-project. Bind by name or numeric ID. | `allowlist` (depends on `project_id_or_key`) |
| `summary` | Free-text. | `max-length` |
| `description` | Free-text. Auto-wrapped as ADF; structured ADF bypasses wrapping. | `max-length` |
| `assignee_account_id`, `reporter_account_id` | Atlassian accountIds. No `users.list` capability — operator-pasted allowlist. | `allowlist` (inert) |
| `priority` | Per-instance priority scheme (e.g. Highest / High / Medium / Low / Lowest). No `priorities.list` exposed — operator-pasted allowlist. | `allowlist` (inert) |
| `labels` | Free-form string array. No `labels.list` exposed — inert. | `allowlist` (inert) |
| `parent_key` | Issue key for subtask / hierarchy parent. Runtime opaque. | none |
| `due_date` | YYYY-MM-DD. | `format: date` |
| `custom_fields` | The keystone — `{customfield_XXXXX: value}` where each value's shape depends on the field type (text / number / select / multi-select / user / date / sprint / etc.). Schema cannot encode per-project field shapes. Granting `create_issue` is equivalent to full issue control. | capability-level deny |

---

### `jira.update_issue` — Update issue fields

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id_or_key` | Runtime opaque. **Does not take `project_id_or_key`** — Jira resolves the project from the issue. Project allowlists do NOT transitively constrain updates. | none (capability-level deny) |
| `summary`, `description` | Free-text. ADF auto-wrap applies to `description`. | `max-length` |
| `assignee_account_id` | Inert allowlist; empty string clears the assignee. | `allowlist` (inert) |
| `priority`, `labels` | Inert allowlists. | `allowlist` (inert) |
| `due_date` | YYYY-MM-DD. | `format: date` |
| `custom_fields` | Same shape and risk as `create_issue.custom_fields`. | capability-level deny |

---

### `jira.transition_issue` — Apply a workflow transition

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `transition_id` | `string` | per-issue allowlist via `jira.list_transitions` | — | Jira API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id_or_key` | Runtime opaque. **Same project-allowlist gap as `update_issue`.** | none (capability-level deny) |
| `transition_id` | **Per-workflow per-project — a "Done" transition has different IDs across projects.** Bind to `jira.list_transitions` for the target issue. Hard-coding IDs in permissioning config is fragile. | `allowlist` (depends on `issue_id_or_key`) |
| `comment` | Free-text comment posted with the transition. ADF auto-wrap applies. | `max-length` |
| `fields` | Optional field updates applied with the transition; same shape/risk as `update_issue` fields. | capability-level deny |

---

### `jira.list_transitions` — List available transitions for an issue

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id_or_key` | Runtime opaque. | none |

Source for the `transition_id` binding.

---

### `jira.list_issue_types` — List issue types for a project

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `project_id_or_key` | Pin to specific projects. | `allowlist` |

Source for the `issue_type` binding.

---

### `jira.add_comment` — Add a comment to an issue

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `issue_id_or_key` | Runtime opaque. **Same project-allowlist gap as `update_issue`.** | none (capability-level deny) |
| `body` | Free-text. ADF auto-wrap applies; structured ADF dict bypasses wrapping. | `max-length` |

## Cross-capability themes

- **`project_id_or_key` is the outermost hinge** — appears only on
  `get_project`, `create_issue`, `list_issue_types`. Bind to
  `jira.list_projects`.
- **`issue_type` is per-project** — bind to `jira.list_issue_types` with
  `x-enum-depends-on: [project_id_or_key]`.
- **`transition_id` is per-workflow per-project** — bind to
  `jira.list_transitions` with `x-enum-depends-on: [issue_id_or_key]`. Same
  transition name maps to different IDs in different workflows; permissioning
  by hard-coded ID is fragile.
- **`issue_id_or_key` is runtime opaque** — `get_issue`, `update_issue`,
  `transition_issue`, `add_comment` take only the issue key. None take
  `project_id_or_key`, so a project allowlist on the connector does NOT
  transitively prevent reads or writes against issues in other projects.
  Same gap as Asana's `task_gid` and Monday's `item_id`. Full lock-down
  requires capability-level deny.
- **`search_issues.jql` is unconstrainable** — JQL is a query language with
  its own filtering vocabulary. Treat as broad read; recommend not exposing
  to low-trust grants.
- **`custom_fields` cannot be schema-constrained** — per-project field
  shapes vary. Granting `create_issue` or `update_issue` is equivalent to
  full issue control.
- **ADF is auto-wrapped** — `description`, `transition_issue.comment`, and
  `add_comment.body` accept plain strings and are wrapped as a
  single-paragraph ADF doc. Callers passing structured ADF (a dict with
  `type=="doc"`) bypass this wrap. The schema advertises `string` only;
  the dict shape is undocumented but supported.
- **Two auth modes; one has no scopes** — OAuth 2.0 has coarse
  `read:jira-work` / `write:jira-work` scopes; API-token + email has none.
  All meaningful gating must happen at the Constellation capability +
  parameter-allowlist layer.
