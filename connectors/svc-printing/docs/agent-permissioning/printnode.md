# PrintNode — Agent Permissioning Field Catalog

- **Connector path:** `svc-printing/connector-printnode`
- **Provider docs reviewed:**
  - https://www.printnode.com/en/docs/api
  - https://www.printnode.com/en/docs/api/curl
  - https://www.printnode.com/en/docs/api/curl#print-job-create
- **Capabilities covered:** 10

## Summary

PrintNode is a REST cloud-print gateway: a desktop client on each workstation
("computer") publishes attached printers, and the API submits print jobs to
them. Auth is HTTP Basic with a static API key as username, empty password.
The permissioning hinges are **`printer_id`** (account-wide allowlist root) and
**`computer_id`** (workstation grouping). `create_print_job` is the keystone
and money-mover analog — every submitted job is metered against the
account's credit balance and is billed. Recommend capability-level deny by
default; grant only when the agent's flow demands it. `content` accepts
unbounded base64 or a URL — treat it as an arbitrary file write surface.
Partner accounts can elevate via `X-Child-Account-By-Id` /
`X-Child-Account-By-Email` headers; flag any agent that uses these.

## Capabilities

### `printnode.list_computers` — List workstations

Source for the `computer_id` resolver binding. No permissioning-relevant
inputs beyond the optional child-account headers.

---

### `printnode.list_printers` — List printers

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `computer_id` | `string` | per-account allowlist via `printnode.list_computers` | — | PrintNode API ref |

Source for the `printer_id` resolver binding.

---

### `printnode.get_printer` — Get printer details

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `printer_id` | `string` | per-account allowlist via `printnode.list_printers` | — | PrintNode API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `printer_id` | Connector-wide allowlist root. | `allowlist` |

---

### `printnode.list_print_jobs` — List recent print jobs

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Bounded (1-500). | range |
| `dir` | Enum `asc`/`desc`. | enum |
| `after` | Cursor (opaque job id). | none |

---

### `printnode.get_print_job` — Get a single print job

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `job_id` | Opaque runtime ID. PrintNode resolves the printer/computer from the job — a printer allowlist on the connector does NOT transitively prevent reading jobs against other printers. Operators wanting full lock-down should deny this capability or rely on capability-level controls. | none |

---

### `printnode.create_print_job` — KEYSTONE — Submit a print job

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `printer_id` | `string` | per-account allowlist via `printnode.list_printers` | — | PrintNode API ref |
| `content_type` | `string` | `pdf_uri` \| `pdf_base64` \| `raw_uri` \| `raw_base64` | enum (schema-enforced) | PrintNode API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `printer_id` | High-risk write — pin which printers. | `allowlist` |
| `title` | Free-text shown in queue. | `max-length` |
| `content_type` | Determines whether `content` is treated as a URL fetch or inline binary. Schema-enforced enum. | enum |
| `content` | **The arbitrary-content surface.** Either a URL the PrintNode server will fetch (SSRF-adjacent — could probe internal hosts if the operator's account is shared) or an inline base64-encoded PDF / raw printer stream. Unbounded. | capability-level deny; document inline |
| `qty` | Number of copies — direct cost multiplier. | range |
| `expire_after` | Job TTL in queue. | range |
| `options` | Per-printer free-form blob (paper, tray, duplex, color, etc.). Shape depends on the target printer's capabilities; cannot be schema-constrained. | capability-level deny |

**THIS IS THE MONEY-MOVER ANALOG.** Every accepted print job decrements the
account's credit balance and produces a billable record in the PrintNode
dashboard. Default to deny at the capability level; require explicit operator
opt-in for any agent that needs to print.

---

### `printnode.cancel_print_job` — Cancel a queued/in-flight job

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `job_id` | Runtime opaque. Same printer-allowlist-bypass gap as `get_print_job`. | none (capability-level deny if locking down) |

---

### `printnode.list_scales` — List USB scales

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `computer_id` | `string` | per-account allowlist via `printnode.list_computers` | — | PrintNode API ref |

Read-only; returns current weight readings from USB scales attached to the
PrintNode client.

---

### `printnode.get_account` — Whoami / credits / plan

Read-only — surfaces credit balance and account identity. No
permissioning-relevant inputs beyond the optional child-account headers.

---

### `printnode.list_child_accounts` — Partner sub-accounts

Read-only; returns the sub-account roster visible to a partner-tier API key.
Result is the source for the `child_account_id` enum binding used by every
other capability's child-account headers.

---

## Cross-capability themes

- **`printer_id` appears on `get_printer`, `create_print_job`** — connector-wide
  allowlist root. Bind to `printnode.list_printers`.
- **`computer_id` is per-account** and appears on `list_printers`,
  `list_scales`. Bind to `printnode.list_computers`.
- **`job_id` is runtime opaque** and the API resolves printer/computer from
  the job. `get_print_job` and `cancel_print_job` are NOT transitively pinned
  by a `printer_id` allowlist — capability-level deny is the only hard
  guarantee.
- **`content_type` is the only schema-enforced enum** in `create_print_job`.
  The adapter re-validates at runtime.
- **`content` is unbounded.** Either a URL (server-side fetch) or base64
  payload. Treat as an arbitrary read-write surface; flag any agent that
  authors this field.
- **Child-account headers (`X-Child-Account-By-Id`,
  `X-Child-Account-By-Email`) elevate blast radius.** A partner API key can
  pivot to any of its sub-accounts on every call. Either deny child-account
  parameters or require explicit per-sub-account scoping at the operator
  layer.
- **`options` cannot be schema-constrained.** Per-printer capabilities vary
  (paper sizes, trays, duplex, color, copies). Granting `create_print_job` is
  equivalent to full control over how the target printer is driven.
- **`create_print_job` is the keystone money-mover.** Default deny; metered
  per submission.
