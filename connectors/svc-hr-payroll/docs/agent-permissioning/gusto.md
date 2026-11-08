# Gusto — Agent Permissioning Field Catalog

- **Connector path:** `svc-hr-payroll/connector-gusto`
- **Provider docs reviewed:**
  - https://docs.gusto.com/embedded-payroll/reference/welcome
  - https://docs.gusto.com/app-integrations/reference/welcome
  - https://docs.gusto.com/app-integrations/reference/get-v1-me
  - https://docs.gusto.com/app-integrations/reference/get-v1-companies
  - https://docs.gusto.com/app-integrations/reference/get-v1-employees
  - https://docs.gusto.com/app-integrations/reference/get-v1-payrolls
  - https://docs.gusto.com/app-integrations/reference/post-v1-time-off-requests
- **Capabilities covered:** 10
- **PII status:** **HEAVY**. Most fields returned are sensitive — SSN-adjacent EINs, home addresses, comp data, payroll totals. Treat the entire connector as a PII surface; redaction rules below pin the worst offenders but auditors should assume any returned employee/payroll record contains regulated data.

## Summary

Gusto exposes a REST API at `https://api.gusto.com/v1` (production) and `https://api.gusto-demo.com/v1` (sandbox). Auth is OAuth 2.0 bearer; **one access token may administer multiple companies** under the same OAuth user. The permissioning hinge is therefore the two-level pair `company_uuid` → `employee_uuid`. `payroll_uuid` and `pay_schedule_uuid` are per-company sub-resources.

Payroll is the highest-risk surface on the platform. **This connector exposes only one mutation: `create_time_off_request`.** Payroll runs/submissions/cancellations are deliberately omitted — they require human approval workflows that the agent boundary can't model safely. Operators who want write parity must add explicit, scoped capabilities downstream.

## Capabilities

### `gusto.get_current_user` — GET /me

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `environment` | Sandbox vs. live. | `enum`, default `demo` |

Response carries `email` (operator's), and `roles.payroll_admin.companies[*]` (the allowlist seed source). `email` redacted.

---

### `gusto.list_companies` — derived from GET /me

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `environment` | Sandbox vs. live. | `enum`, default `demo` |

Source for the `company_uuid` resolver everywhere else. Response includes EINs and primary payroll admin contact — both redacted.

---

### `gusto.get_company` — GET /companies/{company_uuid}

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `company_uuid` | `string` | per-user allowlist via `gusto.list_companies` | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `company_uuid` | Connector-wide allowlist root. | `allowlist` |

---

### `gusto.list_employees` — GET /companies/{company_uuid}/employees

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `company_uuid` | `string` | per-user allowlist via `gusto.list_companies` | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `company_uuid` | Tenancy hinge. | `allowlist` |
| `terminated` | Optional filter. | bool |
| `per` | Bounded (1–100). | range |

PII redaction: `email`, `work_email`, `home_address`, comp rates.

---

### `gusto.get_employee` — GET /employees/{employee_uuid}

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `employee_uuid` | `string` | per-company allowlist via `gusto.list_employees` | — | Gusto API ref |
| `company_uuid` | `string` | per-user allowlist via `gusto.list_companies` (hint for resolver) | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `employee_uuid` | Highest-PII surface in the connector. | `allowlist` (per-company) |
| `company_uuid` | **Not used by the API call** — Gusto resolves company from employee. Accepted purely as a resolver hint. This is a permissioning gap: a company-allowlist on the connector does NOT transitively prevent reads against employees in other companies the OAuth user can see. Operators wanting full lock-down should either pin `employee_uuid` to a per-tenant allowlist or deny this capability and rely on `list_employees`. | (capability-level deny if needed) |

---

### `gusto.list_payrolls` — GET /companies/{company_uuid}/payrolls

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `company_uuid` | `string` | per-user allowlist | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `company_uuid` | Tenancy hinge. | `allowlist` |
| `start_date` / `end_date` | Bounds the data window. | date format |
| `processed` | Filter. | bool |
| `per` | Bounded (1–100). | range |

Response includes per-employee compensations and aggregate totals — redacted.

---

### `gusto.get_payroll` — GET /companies/{company_uuid}/payrolls/{payroll_uuid}

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `company_uuid` | `string` | per-user allowlist | — | Gusto API ref |
| `payroll_uuid` | `string` | per-company allowlist via `gusto.list_payrolls` | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `company_uuid` | Tenancy hinge. | `allowlist` |
| `payroll_uuid` | Pin which payroll runs an agent can read. | `allowlist` |
| `include` | Optional expansion (benefits/deductions/taxes — all sensitive). | enum-array |

This is the heaviest single read in the connector. Per-employee compensation lines are included by default.

---

### `gusto.list_pay_schedules` — GET /companies/{company_uuid}/pay_schedules

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `company_uuid` | `string` | per-user allowlist | — | Gusto API ref |

Returns schedule metadata only (frequency, anchor dates, auto_payroll flag). Lower PII risk than other capabilities.

---

### `gusto.list_time_off_requests`

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `company_uuid` | `string` | per-user allowlist | — | Gusto API ref |
| `employee_uuid` | `string` | per-company allowlist via `gusto.list_employees` | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `company_uuid` / `employee_uuid` | Either-or. Adapter raises BAD_REQUEST if both missing — JSON Schema can't express anyOf-required cleanly. | — |
| `status` | `pending` / `approved` / `denied`. | enum |
| `request_type` | `vacation` / `sick`. | enum |

---

### `gusto.create_time_off_request` — POST /employees/{employee_uuid}/time_off_requests

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `employee_uuid` | `string` | per-company allowlist | — | Gusto API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `employee_uuid` | The mutation target. Pin tightly. | `allowlist` |
| `request_type` | `vacation` / `sick`. Adapter rejects anything else. | enum |
| `days` | `{YYYY-MM-DD: hours}` — agent could exhaust an employee's accrual or post into the past. Schema cannot bound hours; operators should rate-limit this capability. | free-form object (deny by default) |
| `status` | `pending` / `approved`. Setting `approved` requires the OAuth user to be an approver — Gusto enforces server-side. | enum |
| `employee_note` | Free-text shown to the approver. | `max-length` |

This is the **only mutation** in the connector. Granting it lets an agent allocate PTO on behalf of any employee in the allowlist. Operators uneasy about that should leave this capability denied; it's gated to its own scope (`gusto_time_off_write`) for that reason.

---

## Cross-capability themes

- **Multi-tenant under one token.** A single OAuth user may administer many companies. `company_uuid` is the primary allowlist root — without it, the agent can see every company the operator administers.
- **`get_employee` has the same shape as Monday's `delete_item`**: the API doesn't require the parent ID, so a company-allowlist on the connector does not transitively constrain it. Either pin `employee_uuid` explicitly or deny the capability.
- **PII is the rule, not the exception.** Names, emails, home addresses, EINs, compensation, and tax data flow through nearly every read. Redaction rules in `capabilities.py` pin the obvious offenders, but downstream consumers should assume any field could be regulated data.
- **Payroll mutations excluded by design.** No `run_payroll` / `submit_payroll` / `cancel_payroll`. If a future capability needs them, they should ship behind their own scope and probably their own approval connector.
- **Demo environment defaults on.** Operators must explicitly pass `environment: live` to hit production; this is the safety knob for first-time testing.
