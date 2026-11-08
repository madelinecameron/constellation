# Gusto Connector — Target Schema Spec

Target `parameter_schema` for every Gusto capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/gusto.md`](../docs/agent-permissioning/gusto.md)
- Provider docs:
  - <https://docs.gusto.com/embedded-payroll/reference/welcome>
  - <https://docs.gusto.com/app-integrations/reference/welcome>

## Design decisions (settled)

1. **`company_uuid` resolver-binds to `gusto.list_companies`.** One OAuth token
   can administer multiple companies, so this is the connector-wide allowlist
   root.
2. **`employee_uuid` resolver-binds to `gusto.list_employees`** with
   `x-enum-depends-on: [company_uuid]`. Per-company enum.
3. **`payroll_uuid` resolver-binds to `gusto.list_payrolls`** with
   `x-enum-depends-on: [company_uuid]`. Per-company enum.
4. **`environment` comes from the credential, and defaults to `demo`.** The
   host is a property of the connected credential (`credentials.environment`),
   not of the request. The `environment` parameter may only *narrow* — a live
   credential can be pointed at demo for a read-only smoke test — and a
   demo-scoped credential can never be promoted to live (BAD_REQUEST).
   `run_payroll` / `cancel_payroll` reject any environment other than the
   credential's, in either direction.
5. **Payroll mutations are destructive and default off.** `run_payroll`
   (PUT calculate, then PUT submit), `cancel_payroll`, `prepare_payroll` and
   `update_payroll` sit behind `payrolls:write`, which operators must enable.
6. **`get_employee` does not require `company_uuid`** — Gusto resolves the
   company from the employee. `company_uuid` is accepted as a hint for the
   enum resolver but not used in the API call. Documented as a permissioning
   gap (board-allowlist bypass, same shape as Monday's `delete_item`).
7. **`list_time_off_requests`** accepts EITHER `company_uuid` (company-wide
   view) OR `employee_uuid` (employee-scoped). Adapter raises BAD_REQUEST if
   neither is provided.
8. **Money-moving capabilities require an `idempotency_key`.** `run_payroll`
   and `cancel_payroll` list it in `required`; the adapter mints a UUID4 when
   a caller omits it, so a dedup token is always sent upstream
   (`X-Gusto-Idempotency-Key`, one derived token per request leg). Read
   capabilities do not carry the key.

## Shared property builders

```python
def _company_uuid_prop():
    return {
        "type": "string",
        "description": "Gusto company UUID — pin via allowlist.",
        "x-enum-from": "gusto.list_companies",
        "x-enum-value-path": "$.companies[*].uuid",
        "x-enum-label-path": "$.companies[*].name",
    }


def _employee_uuid_prop():
    return {
        "type": "string",
        "description": "Gusto employee UUID (per-company)",
        "x-enum-from": "gusto.list_employees",
        "x-enum-from-args": {"company_uuid": "$param:company_uuid"},
        "x-enum-value-path": "$.employees[*].uuid",
        "x-enum-label-path": "$.employees[*].first_name",
        "x-enum-depends-on": ["company_uuid"],
    }


def _payroll_uuid_prop():
    return {
        "type": "string",
        "description": "Gusto payroll UUID (per-company)",
        "x-enum-from": "gusto.list_payrolls",
        "x-enum-from-args": {"company_uuid": "$param:company_uuid"},
        "x-enum-value-path": "$.payrolls[*].payroll_uuid",
        "x-enum-label-path": "$.payrolls[*].check_date",
        "x-enum-depends-on": ["company_uuid"],
    }
```

## Per-capability target schemas

### `gusto.get_current_user`

```python
{"type": "object", "properties": {"environment": _env()}}
```

### `gusto.list_companies`

```python
{"type": "object", "properties": {"environment": _env()}}
```

### `gusto.get_company`

```python
{
    "type": "object",
    "properties": {"company_uuid": _company_uuid_prop(), "environment": _env()},
    "required": ["company_uuid"],
}
```

### `gusto.list_employees`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "terminated": {"type": "boolean"},
        "page": {"type": "integer", "minimum": 1},
        "per": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "environment": _env(),
    },
    "required": ["company_uuid"],
}
```

### `gusto.get_employee`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "employee_uuid": _employee_uuid_prop(),
        "environment": _env(),
    },
    "required": ["employee_uuid"],
}
```

### `gusto.list_payrolls`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "start_date": {"type": "string", "format": "date"},
        "end_date": {"type": "string", "format": "date"},
        "processed": {"type": "boolean"},
        "page": {"type": "integer", "minimum": 1},
        "per": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "environment": _env(),
    },
    "required": ["company_uuid"],
}
```

### `gusto.get_payroll`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "payroll_uuid": _payroll_uuid_prop(),
        "include": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["benefits", "deductions", "taxes"],
            },
        },
        "environment": _env(),
    },
    "required": ["company_uuid", "payroll_uuid"],
}
```

### `gusto.list_pay_schedules`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "environment": _env(),
    },
    "required": ["company_uuid"],
}
```

### `gusto.list_time_off_requests`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "employee_uuid": _employee_uuid_prop(),
        "status": {"type": "string", "enum": ["pending", "approved", "denied"]},
        "request_type": {"type": "string", "enum": ["vacation", "sick"]},
        "start_date": {"type": "string", "format": "date"},
        "end_date": {"type": "string", "format": "date"},
        "environment": _env(),
    },
    # At least one of company_uuid / employee_uuid required; enforced in the
    # adapter (JSON Schema cannot express anyOf-required cleanly here).
}
```

### `gusto.create_time_off_request`

```python
{
    "type": "object",
    "properties": {
        "company_uuid": _company_uuid_prop(),
        "employee_uuid": _employee_uuid_prop(),
        "request_type": {"type": "string", "enum": ["vacation", "sick"]},
        "days": {
            "type": "object",
            "description": "{YYYY-MM-DD: hours} — must match accrual policy.",
        },
        "status": {"type": "string", "enum": ["pending", "approved"]},
        "employee_note": {"type": "string"},
        "environment": _env(),
    },
    "required": ["employee_uuid", "request_type", "days"],
}
```

## Cross-capability themes

| Theme | Where it applies |
|---|---|
| Multi-tenancy via `company_uuid` allowlist | every capability except `get_current_user` / `list_companies` |
| PII redaction on employee fields | `list_employees`, `get_employee` |
| PII redaction on payroll totals + comp | `list_payrolls`, `get_payroll` |
| `demo` default environment | every capability |
| Single mutation (lowest-risk) | only `create_time_off_request` |

## Extended capabilities

The capabilities in `EXTENDED_CAPABILITIES` (see the table in
[`../docs/gusto.md`](../docs/gusto.md#extended-capabilities)) are built with
`_cap(...)` and these resolver builders, so every ID parameter that has a list
capability carries `x-enum-from`:

| Parameter | Resolver | Depends on |
|---|---|---|
| `location_uuid`, `work_location_uuid` | `gusto.list_locations` | `company_uuid` |
| `department_uuid` | `gusto.list_departments` | `company_uuid` |
| `pay_schedule_uuid` | `gusto.list_pay_schedules` | `company_uuid` |
| `earning_type_uuid` | `gusto.list_earning_types` (custom only) | `company_uuid` |
| `contractor_uuid` | `gusto.list_contractors` | `company_uuid` |
| `company_benefit_uuid` | `gusto.list_company_benefits` | `company_uuid` |
| `time_off_policy_uuid` | `gusto.list_time_off_policies` | `company_uuid` |
| `time_sheet_uuid` | `gusto.list_time_sheets` | `company_uuid` |
| `home_address_uuid` | `gusto.list_employee_home_addresses` | `employee_uuid` |
| `work_address_uuid` | `gusto.list_employee_work_addresses` | `employee_uuid` |
| `employee_benefit_uuid` | `gusto.list_employee_benefits` | `employee_uuid` |
| `garnishment_uuid` | `gusto.list_employee_garnishments` | `employee_uuid` |
| `recurring_reimbursement_uuid` | `gusto.list_recurring_reimbursements` | `employee_uuid` |
| `compensation_uuid` | `gusto.get_employee_compensations` | `job_uuid` |
| `job_uuid`, `employee_job_uuid` | `gusto.list_employee_jobs` | `employee_uuid` |
| `benefit_type` | `gusto.list_supported_benefits` | - |

IDs that only come back from a create call (`contractor_payment_uuid`,
`salary_estimate_uuid`, `time_sheets_batch_uuid`, `payroll_sync_uuid`,
`request_uuid`) are plain strings whose description names that call.

Update capabilities require `version`, taken from the matching get or list
response. Every write is `destructive: true` and maps to a `:write` or
`:manage` scope. `prepare_payroll` lists a second scope (`employees:read`)
in `required_scopes`; the first entry is always the scope option it is
granted under.

`create_garnishment` and `create_recurring_reimbursement` accept an optional
`idempotency_key` (string, max 128, UUID4 when omitted) that the adapter sends
as `X-Gusto-Idempotency-Key`. Gusto does not dedupe on it, so the adapter
never retries these creates; callers list existing records before retrying.

The original capabilities (`list_employees`, `get_employee`, `list_payrolls`,
`list_pay_periods`, `list_pay_schedules`, `list_locations`,
`get_employee_compensations`, `list_company_benefits`,
`list_employee_benefits`) also carry the optional filter, include, and
paging params from the App Integrations reference. They are added with
`_add_props` so the original declarations stay unchanged.
