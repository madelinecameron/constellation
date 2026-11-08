# Gusto Connector Spec

**Provider ID:** `gusto`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Read companies, employees, payrolls, pay schedules, and time-off requests across the user's Gusto-administered companies via Gusto's REST v1 (Admin OAuth flow). Create vacation/sick time-off requests on behalf of employees. Prepare, edit, run, and cancel payrolls behind the `payrolls:write` scope, which is off by default because it moves money.

## Provider config

```go
"gusto": {
    ID:              "gusto",
    DisplayName:     "Gusto",
    Description:     "Read company, employees, payrolls, pay schedules, and time-off requests",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://api.gusto.com/oauth/authorize",
    TokenURL:        "https://api.gusto.com/oauth/token",
    ClientIDEnv:     "GUSTO_CLIENT_ID",
    ClientSecretEnv: "GUSTO_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register an app at https://dev.gusto.com → Apps. Gusto's app review is non-trivial — read scopes ship in the demo sandbox first, production approval requires a security questionnaire.
2. Set the OAuth redirect URI to `{host}/v1/integrations/gusto/connect/callback`.
3. Populate `GUSTO_CLIENT_ID` and `GUSTO_CLIENT_SECRET`.
4. Assign the scopes the connector capabilities require in the developer console — Gusto enforces server-side. Asking for `employees:read` at authorize time without it being assigned to your app silently downscopes.
5. **Demo vs. live hosts are different.** Demo: `https://api.gusto-demo.com/v1`. Live: `https://api.gusto.com/v1`. The adapter selects from `credentials.environment` (`demo` when unset). The `environment` parameter may only narrow a live credential to demo; a demo-scoped credential can never be promoted to live. The same OAuth client cannot span environments — register one app per environment.

## Capabilities

Base URL: see above (env-switched). All requests pin `X-Gusto-API-Version: 2026-06-15`.

### `gusto.get_current_user`
- **HTTP:** `GET /me`
- **Schema:** `{environment}`
- **Returns:** `{user: {uuid, email, first_name, last_name, roles}}`

### `gusto.list_companies`
- **HTTP:** `GET /me` (extracts `roles.payroll_admin.companies[]`)
- **Schema:** `{environment}` — source for `company_uuid` resolver binding.

### `gusto.get_company`
- **HTTP:** `GET /companies/{company_uuid}`
- **Schema:** `{company_uuid*, environment}`

### `gusto.list_employees`
- **HTTP:** `GET /companies/{company_uuid}/employees`
- **Schema:** `{company_uuid*, terminated, location_uuid, payroll_uuid, search_term, sort_by, include, onboarded, onboarded_active, terminated_today, uuids, page, per (1-100, default 25), environment}`
- **Note:** Source for `employee_uuid` resolver binding (`x-enum-depends-on: [company_uuid]`). PII-heavy.

### `gusto.get_employee`
- **HTTP:** `GET /employees/{employee_uuid}`
- **Schema:** `{company_uuid*, employee_uuid*, include, environment}`
- **Note:** Returns home address, comp, termination details. Highly sensitive.

### `gusto.list_payrolls`
- **HTTP:** `GET /companies/{company_uuid}/payrolls`
- **Schema:** `{company_uuid*, start_date (date), end_date (date), processed, processing_statuses, payroll_types, include_off_cycle, include, date_filter_by, sort_order, page, per, environment}` — source for `payroll_uuid` binding.

### `gusto.get_payroll`
- **HTTP:** `GET /companies/{company_uuid}/payrolls/{payroll_uuid}?include=benefits,deductions,taxes`
- **Schema:** `{company_uuid*, payroll_uuid*, include: array<enum[benefits, deductions, taxes, payroll_status_meta, totals, risk_blockers, reversals, payroll_taxes]>, sort_by, page, per (1-100, default 25), environment}`
- **Note:** Per-employee compensations and totals. Highest-PII surface.

### `gusto.list_pay_schedules`
- **HTTP:** `GET /companies/{company_uuid}/pay_schedules`
- **Schema:** `{company_uuid*, page, per, environment}`

### `gusto.list_time_off_requests`
- **HTTP:** `GET /companies/{company_uuid}/time_off_requests` *or* `/employees/{employee_uuid}/time_off_requests`
- **Schema:** `{company_uuid, employee_uuid, status: enum[pending, approved, denied], request_type: enum[vacation, sick], start_date (date), end_date (date), environment}` — at least one of `company_uuid` / `employee_uuid` required.

### `gusto.list_pay_periods`
- **HTTP:** `GET /companies/{company_uuid}/pay_periods`
- **Schema:** `{company_uuid*, start_date (date), end_date (date), payroll_types, environment}`
- **Note:** Returns the company's historical and upcoming pay periods (used to scope payroll lookups). Less PII-dense than `list_payrolls`.

### `gusto.get_employee_compensations`
- **HTTP:** `GET /jobs/{job_uuid}/compensations`
- **Schema:** `{company_uuid*, job_uuid*, include, page, per, environment}`
- **Note:** Lists the compensation history (rate, effective date, payment unit) for a single job. Highly sensitive — pay data.

### `gusto.list_employee_jobs`
- **HTTP:** `GET /employees/{employee_uuid}/jobs`
- **Schema:** `{company_uuid*, employee_uuid*, environment}` — resolver feed for `job_uuid` (depends on `employee_uuid`).
- **Note:** An employee can hold multiple jobs (e.g. promotion); each job carries its own comp history.

### `gusto.list_locations`
- **HTTP:** `GET /companies/{company_uuid}/locations`
- **Schema:** `{company_uuid*, page, per, environment}`
- **Note:** Company work locations — drives state/local payroll tax setup.

### `gusto.list_company_benefits`
- **HTTP:** `GET /companies/{company_uuid}/company_benefits`
- **Schema:** `{company_uuid*, active, enrollment_count, benefit_type, environment}`
- **Note:** Benefit plans offered by the company (health, 401k, etc.). Distinct from per-employee enrollment.

### `gusto.list_employee_benefits`
- **HTTP:** `GET /employees/{employee_uuid}/employee_benefits`
- **Schema:** `{company_uuid*, employee_uuid*, include, page, per, environment}`
- **Note:** Per-employee benefit enrollment + contribution amounts. PII-dense.

### `gusto.run_payroll`
- **HTTP:** `PUT /companies/{company_uuid}/payrolls/{payroll_uuid}/calculate` then `PUT /companies/{company_uuid}/payrolls/{payroll_uuid}/submit`
- **Availability:** calculate, submit, and cancel are documented only in Gusto's Embedded Payroll reference (scope `payrolls:run`), not in the App Integrations reference. An App Integrations token may get 403 on them. This is not confirmed against a live app.
- **Schema:** `{company_uuid* (x-enum-from: list_companies), payroll_uuid* (x-enum-from: list_payrolls), confirm*, idempotency_key* (max 128 chars; UUID4 minted when omitted), environment}`
- **Destructive:** yes — submits payroll for processing; moves money on the scheduled pay date. Requires the OAuth user to be a payroll admin.
- **Idempotency:** both legs carry `X-Gusto-Idempotency-Key`, derived from `idempotency_key` as `{key}-calculate` / `{key}-submit`. Callers that may retry must pass a stable `idempotency_key`.
- **Returns:** `{payroll: {processed: true, processed_date, payroll_deadline, totals}}`

### `gusto.cancel_payroll`
- **HTTP:** `PUT /companies/{company_uuid}/payrolls/{payroll_uuid}/cancel`
- **Schema:** `{company_uuid* (x-enum-from: list_companies), payroll_uuid* (x-enum-from: list_payrolls), confirm*, idempotency_key* (max 128 chars; UUID4 minted when omitted), environment}`
- **Destructive:** yes — only valid before the payroll deadline; otherwise Gusto returns 422.
- **Idempotency:** sends `X-Gusto-Idempotency-Key: {key}-cancel`.
- **Returns:** `{payroll: {processed: false}}`

### `gusto.create_time_off_request`
- **HTTP:** `POST /employees/{employee_uuid}/time_off_requests`
- **Schema:** `{company_uuid*, employee_uuid*, request_type*: enum[vacation, sick], days*: object<YYYY-MM-DD, hours>, status: enum[pending, approved], employee_note, environment}`
- **Note:** Setting `status: approved` requires the OAuth user to be an approver; otherwise Gusto returns 422.

### Extended capabilities

These follow the App Integrations reference (`docs.gusto.com/app-integrations/reference`). They share one request path in the adapter (`_send`) and these rules:

- Path identifiers must match `[A-Za-z0-9_-]{1,128}`; anything else is `BAD_REQUEST` before a request is sent. The original capabilities above follow the same rule.
- Responses are passed through under one top-level key (shown by the capability name, e.g. `{departments: [...]}`), not stripped to an allowlist.
- Updates take Gusto's optimistic-lock `version` from the matching get/list call. A stale version comes back as 409, mapped to `BAD_REQUEST`.
- Deletes return `{deleted: true, <id>: ...}`; `deactivate_earning_type` returns `{deactivated: true, earning_type_uuid}`.
- Every write is `destructive` and sits behind a `:write` or `:manage` scope that is off by default.
- Writes take no `environment` parameter. They always run on the credential's host, and a stray `environment` that differs from it is `BAD_REQUEST`. Reads accept `environment: demo` to narrow a live credential.
- `create_time_sheets_batch` requires Gusto's own `idempotency_key` body field so a retried batch is not applied twice.
- `create_garnishment` and `create_recurring_reimbursement` change what every later payroll deducts or pays. Gusto has no dedup mechanism for these creates, so the adapter sends each one exactly once (no automatic retry on 5xx or network errors). After a timeout or 5xx, call `list_employee_garnishments` or `list_recurring_reimbursements` before trying again. The optional `idempotency_key` (max 128 chars, UUID4 when omitted) goes out as `X-Gusto-Idempotency-Key` like the payroll mutations, but Gusto ignores it.
- `prepare_payroll` returns the per-employee `version` values that `update_payroll` needs. Neither one submits the payroll; `run_payroll` does that. `update_payroll` takes at most 100 `employee_compensations` per call. `prepare_payroll` needs `employees:read` as well as `payrolls:write`.
- `update_earning_type` sends only `name` and `included_in_overtime_pay`. Gusto fixes the category at creation and rejects a different one with 422.
- `create_general_ledger_report` rejects `integration_type` unless `aggregation` is `integration`, matching Gusto's rule.
- `update_company` only accepts `contractor_only: false`. Gusto allows no other change through this endpoint.
- `create_contractor` checks the fields Gusto requires for the contractor and wage type (names or business name, hourly rate, email for self-onboarding, work state for a new hire report) before sending.
- Employee responses from `create_employee` and `update_employee` go through the same allowlist as `get_employee`, so the `ssn` field Gusto returns is dropped.

| Capability | HTTP | Scope | Destructive | Required params |
|---|---|---|---|---|
| `gusto.get_token_info` | `GET /token_info` | `companies:read` | no | - |
| `gusto.list_company_admins` | `GET /companies/{company_uuid}/admins` | `company_admin:read` | no | `company_uuid` |
| `gusto.list_company_custom_fields` | `GET /companies/{company_uuid}/custom_fields` | `companies:read` | no | `company_uuid` |
| `gusto.list_company_notifications` | `GET /companies/{company_uuid}/notifications` | `notifications:read` | no | `company_uuid` |
| `gusto.get_location` | `GET /locations/{location_uuid}` | `companies:read` | no | `location_uuid` |
| `gusto.list_location_minimum_wages` | `GET /locations/{location_uuid}/minimum_wages` | `companies:read` | no | `location_uuid` |
| `gusto.create_location` | `POST /companies/{company_uuid}/locations` | `companies:write` | yes | `company_uuid`, `street_1`, `city`, `state`, `zip`, `phone_number` |
| `gusto.update_location` | `PUT /locations/{location_uuid}` | `companies:write` | yes | `location_uuid`, `version` |
| `gusto.list_departments` | `GET /companies/{company_uuid}/departments` | `departments:read` | no | `company_uuid` |
| `gusto.get_department` | `GET /departments/{department_uuid}` | `departments:read` | no | `department_uuid` |
| `gusto.create_department` | `POST /companies/{company_uuid}/departments` | `departments:write` | yes | `company_uuid`, `title` |
| `gusto.update_department` | `PUT /departments/{department_uuid}` | `departments:write` | yes | `department_uuid`, `version`, `title` |
| `gusto.delete_department` | `DELETE /departments/{department_uuid}` | `departments:write` | yes | `department_uuid` |
| `gusto.add_department_people` | `PUT /departments/{department_uuid}/add` | `departments:write` | yes | `department_uuid`, `version` |
| `gusto.remove_department_people` | `PUT /departments/{department_uuid}/remove` | `departments:write` | yes | `department_uuid`, `version` |
| `gusto.get_pay_schedule` | `GET /companies/{company_uuid}/pay_schedules/{pay_schedule_uuid}` | `pay_schedules:read` | no | `company_uuid`, `pay_schedule_uuid` |
| `gusto.get_pay_schedule_assignments` | `GET /companies/{company_uuid}/pay_schedules/assignments` | `pay_schedules:read` | no | `company_uuid` |
| `gusto.list_termination_pay_periods` | `GET /companies/{company_uuid}/pay_periods/unprocessed_termination_pay_periods` | `payrolls:read` | no | `company_uuid` |
| `gusto.list_earning_types` | `GET /companies/{company_uuid}/earning_types` | `payrolls:read` | no | `company_uuid` |
| `gusto.create_earning_type` | `POST /companies/{company_uuid}/earning_types` | `payrolls:write` | yes | `company_uuid`, `name` |
| `gusto.update_earning_type` | `PUT /companies/{company_uuid}/earning_types/{earning_type_uuid}` | `payrolls:write` | yes | `company_uuid`, `earning_type_uuid` |
| `gusto.deactivate_earning_type` | `DELETE /companies/{company_uuid}/earning_types/{earning_type_uuid}` | `payrolls:write` | yes | `company_uuid`, `earning_type_uuid` |
| `gusto.list_contractor_payments` | `GET /companies/{company_uuid}/contractor_payments` | `payrolls:read` | no | `company_uuid`, `start_date`, `end_date` |
| `gusto.get_contractor_payment` | `GET /companies/{company_uuid}/contractor_payments/{contractor_payment_uuid}` | `payrolls:read` | no | `company_uuid`, `contractor_payment_uuid` |
| `gusto.calculate_accruing_time_off_hours` | `POST /payrolls/{payroll_uuid}/employees/{employee_uuid}/calculate_accruing_time_off_hours` | `payrolls:read` | no | `payroll_uuid`, `employee_uuid` |
| `gusto.list_employee_custom_fields` | `GET /employees/{employee_uuid}/custom_fields` | `employees:read` | no | `employee_uuid` |
| `gusto.list_employee_home_addresses` | `GET /employees/{employee_uuid}/home_addresses` | `employees:read` | no | `employee_uuid` |
| `gusto.get_home_address` | `GET /home_addresses/{home_address_uuid}` | `employees:read` | no | `home_address_uuid` |
| `gusto.list_employee_work_addresses` | `GET /employees/{employee_uuid}/work_addresses` | `employees:read` | no | `employee_uuid` |
| `gusto.get_work_address` | `GET /work_addresses/{work_address_uuid}` | `employees:read` | no | `work_address_uuid` |
| `gusto.list_employee_terminations` | `GET /employees/{employee_uuid}/terminations` | `employments:read` | no | `employee_uuid` |
| `gusto.get_employee_termination` | `GET /terminations/{employee_uuid}` | `employments:read` | no | `employee_uuid` |
| `gusto.create_employee_termination` | `POST /employees/{employee_uuid}/terminations` | `employments:write` | yes | `employee_uuid`, `effective_date` |
| `gusto.update_employee_termination` | `PUT /terminations/{employee_uuid}` | `employments:write` | yes | `employee_uuid`, `version`, `effective_date` |
| `gusto.delete_employee_termination` | `DELETE /employees/{employee_uuid}/terminations` | `employments:write` | yes | `employee_uuid` |
| `gusto.get_employee_rehire` | `GET /employees/{employee_uuid}/rehire` | `employments:read` | no | `employee_uuid` |
| `gusto.create_employee_rehire` | `POST /employees/{employee_uuid}/rehire` | `employments:write` | yes | `employee_uuid`, `effective_date`, `file_new_hire_report`, `work_location_uuid` |
| `gusto.update_employee_rehire` | `PUT /employees/{employee_uuid}/rehire` | `employments:write` | yes | `employee_uuid`, `version`, `effective_date`, `file_new_hire_report`, `work_location_uuid` |
| `gusto.delete_employee_rehire` | `DELETE /employees/{employee_uuid}/rehire` | `employments:write` | yes | `employee_uuid` |
| `gusto.get_employment_history` | `GET /employees/{employee_uuid}/employment_history` | `employments:read` | no | `employee_uuid` |
| `gusto.get_compensation` | `GET /compensations/{compensation_uuid}` | `compensations:read` | no | `compensation_uuid` |
| `gusto.list_supported_benefits` | `GET /benefits` | `benefits:read` | no | - |
| `gusto.get_supported_benefit` | `GET /benefits/{benefit_type}` | `benefits:read` | no | `benefit_type` |
| `gusto.get_benefit_requirements` | `GET /benefits/{benefit_type}/requirements` | `benefits:read` | no | `benefit_type` |
| `gusto.get_company_benefit` | `GET /company_benefits/{company_benefit_uuid}` | `company_benefits:read` | no | `company_benefit_uuid` |
| `gusto.get_company_benefit_summary` | `GET /company_benefits/{company_benefit_uuid}/summary` | `company_benefits:read` | no | `company_benefit_uuid` |
| `gusto.list_contribution_exclusions` | `GET /company_benefits/{company_benefit_uuid}/contribution_exclusions` | `company_benefits:read` | no | `company_benefit_uuid` |
| `gusto.list_company_benefit_employee_benefits` | `GET /company_benefits/{company_benefit_uuid}/employee_benefits` | `employee_benefits:read` | no | `company_benefit_uuid` |
| `gusto.get_employee_benefit` | `GET /employee_benefits/{employee_benefit_uuid}` | `employee_benefits:read` | no | `employee_benefit_uuid` |
| `gusto.list_employee_ytd_benefit_amounts` | `GET /employees/{employee_uuid}/ytd_benefit_amounts_from_different_company` | `employee_benefits:read` | no | `employee_uuid` |
| `gusto.list_section603_statuses` | `GET /employees/{employee_uuid}/section603_high_earner_statuses` | `employee_benefits:read` | no | `employee_uuid` |
| `gusto.get_section603_status` | `GET /employees/{employee_uuid}/section603_high_earner_statuses/{effective_year}` | `employee_benefits:read` | no | `employee_uuid`, `effective_year` |
| `gusto.list_employee_garnishments` | `GET /employees/{employee_uuid}/garnishments` | `garnishments:read` | no | `employee_uuid` |
| `gusto.get_garnishment` | `GET /garnishments/{garnishment_uuid}` | `garnishments:read` | no | `garnishment_uuid` |
| `gusto.get_child_support_data` | `GET /garnishments/child_support` | `garnishments:read` | no | - |
| `gusto.get_salary_estimate` | `GET /salary_estimates/{salary_estimate_uuid}` | `salary_estimates:read` | no | `salary_estimate_uuid` |
| `gusto.list_recurring_reimbursements` | `GET /employees/{employee_uuid}/recurring_reimbursements` | `reimbursements:read` | no | `employee_uuid` |
| `gusto.get_recurring_reimbursement` | `GET /recurring_reimbursements/{recurring_reimbursement_uuid}` | `reimbursements:read` | no | `recurring_reimbursement_uuid` |
| `gusto.list_contractors` | `GET /companies/{company_uuid}/contractors` | `contractors:read` | no | `company_uuid` |
| `gusto.get_contractor` | `GET /contractors/{contractor_uuid}` | `contractors:read` | no | `contractor_uuid` |
| `gusto.list_time_off_policies` | `GET /companies/{company_uuid}/time_off_policies` | `time_off_policies:read` | no | `company_uuid` |
| `gusto.get_time_off_policy` | `GET /time_off_policies/{time_off_policy_uuid}` | `time_off_policies:read` | no | `time_off_policy_uuid` |
| `gusto.add_time_off_policy_employees` | `PUT /time_off_policies/{time_off_policy_uuid}/add_employees` | `time_off_policies:write` | yes | `time_off_policy_uuid`, `employees` |
| `gusto.list_employee_time_off_activities` | `GET /employees/{employee_uuid}/time_off_activities` | `employee_time_off_activities:read` | no | `employee_uuid`, `time_off_type` |
| `gusto.list_time_sheets` | `GET /companies/{company_uuid}/time_tracking/time_sheets` | `time_sheet:read` | no | `company_uuid` |
| `gusto.get_time_sheet` | `GET /time_tracking/time_sheets/{time_sheet_uuid}` | `time_sheet:read` | no | `time_sheet_uuid` |
| `gusto.create_time_sheet` | `POST /companies/{company_uuid}/time_tracking/time_sheets` | `time_sheet:write` | yes | `company_uuid`, `entity_uuid`, `entity_type`, `time_zone`, `shift_started_at` |
| `gusto.update_time_sheet` | `PUT /time_tracking/time_sheets/{time_sheet_uuid}` | `time_sheet:write` | yes | `time_sheet_uuid`, `version` |
| `gusto.delete_time_sheet` | `DELETE /time_tracking/time_sheets/{time_sheet_uuid}` | `time_sheet:write` | yes | `time_sheet_uuid`, `version` |
| `gusto.create_time_sheets_batch` | `POST /companies/{company_uuid}/time_tracking/time_sheets_batches` | `time_sheet:write` | yes | `company_uuid`, `idempotency_key`, `time_sheets` |
| `gusto.get_time_sheets_batch` | `GET /time_tracking/time_sheets_batches/{time_sheets_batch_uuid}` | `time_sheet:read` | no | `time_sheets_batch_uuid` |
| `gusto.create_payroll_sync` | `POST /companies/{company_uuid}/time_tracking/payroll_syncs` | `payroll_syncs:write` | yes | `company_uuid`, `pay_schedule_uuid`, `pay_period_start_date`, `pay_period_end_date` |
| `gusto.get_payroll_sync` | `GET /time_tracking/payroll_syncs/{payroll_sync_uuid}` | `payroll_syncs:read` | no | `payroll_sync_uuid` |
| `gusto.create_general_ledger_report` | `POST /payrolls/{payroll_uuid}/reports/general_ledger` | `company_reports:write` | yes | `payroll_uuid`, `aggregation` |
| `gusto.get_report` | `GET /reports/{request_uuid}` | `company_reports:read` | no | `request_uuid` |
| `gusto.create_employee` | `POST /companies/{company_uuid}/employees` | `employees:manage` | yes | `company_uuid`, `first_name`, `last_name` |
| `gusto.update_employee` | `PUT /employees/{employee_uuid}` | `employees:write` | yes | `employee_uuid`, `version` |
| `gusto.delete_employee` | `DELETE /employees/{employee_uuid}` | `employees:manage` | yes | `employee_uuid` |
| `gusto.create_home_address` | `POST /employees/{employee_uuid}/home_addresses` | `employees:write` | yes | `employee_uuid`, `street_1`, `city`, `state`, `zip` |
| `gusto.update_home_address` | `PUT /home_addresses/{home_address_uuid}` | `employees:write` | yes | `home_address_uuid`, `version` |
| `gusto.delete_home_address` | `DELETE /home_addresses/{home_address_uuid}` | `employees:write` | yes | `home_address_uuid` |
| `gusto.create_work_address` | `POST /employees/{employee_uuid}/work_addresses` | `employees:manage` | yes | `employee_uuid`, `location_uuid` |
| `gusto.update_work_address` | `PUT /work_addresses/{work_address_uuid}` | `employees:manage` | yes | `work_address_uuid`, `version` |
| `gusto.delete_work_address` | `DELETE /work_addresses/{work_address_uuid}` | `employees:manage` | yes | `work_address_uuid` |
| `gusto.create_compensation` | `POST /jobs/{job_uuid}/compensations` | `compensations:write` | yes | `job_uuid`, `rate`, `payment_unit`, `flsa_status` |
| `gusto.update_compensation` | `PUT /compensations/{compensation_uuid}` | `compensations:write` | yes | `compensation_uuid`, `version` |
| `gusto.delete_compensation` | `DELETE /compensations/{compensation_uuid}` | `compensations:write` | yes | `compensation_uuid` |
| `gusto.create_company_benefit` | `POST /companies/{company_uuid}/company_benefits` | `company_benefits:write` | yes | `company_uuid`, `description` |
| `gusto.update_company_benefit` | `PUT /company_benefits/{company_benefit_uuid}` | `company_benefits:write` | yes | `company_benefit_uuid`, `version` |
| `gusto.delete_company_benefit` | `DELETE /company_benefits/{company_benefit_uuid}` | `company_benefits:write` | yes | `company_benefit_uuid` |
| `gusto.update_contribution_exclusions` | `PUT /company_benefits/{company_benefit_uuid}/contribution_exclusions` | `company_benefits:write` | yes | `company_benefit_uuid`, `contribution_exclusions` |
| `gusto.update_company_benefit_employee_benefits` | `PUT /company_benefits/{company_benefit_uuid}/employee_benefits` | `employee_benefits:write` | yes | `company_benefit_uuid`, `employee_benefits` |
| `gusto.create_employee_benefit` | `POST /employees/{employee_uuid}/employee_benefits` | `employee_benefits:write` | yes | `employee_uuid`, `company_benefit_uuid` |
| `gusto.update_employee_benefit` | `PUT /employee_benefits/{employee_benefit_uuid}` | `employee_benefits:write` | yes | `employee_benefit_uuid`, `version` |
| `gusto.delete_employee_benefit` | `DELETE /employee_benefits/{employee_benefit_uuid}` | `employee_benefits:write` | yes | `employee_benefit_uuid` |
| `gusto.create_employee_ytd_benefit_amount` | `POST /employees/{employee_uuid}/ytd_benefit_amounts_from_different_company` | `employee_benefits:write` | yes | `employee_uuid`, `benefit_type`, `tax_year`, `ytd_employee_deduction_amount`, `ytd_company_contribution_amount` |
| `gusto.create_section603_status` | `POST /employees/{employee_uuid}/section603_high_earner_statuses` | `employee_benefits:write` | yes | `employee_uuid`, `effective_year`, `is_high_earner` |
| `gusto.update_section603_status` | `PATCH /employees/{employee_uuid}/section603_high_earner_statuses/{effective_year}` | `employee_benefits:write` | yes | `employee_uuid`, `effective_year`, `is_high_earner` |
| `gusto.create_garnishment` | `POST /employees/{employee_uuid}/garnishments` | `garnishments:write` | yes | `employee_uuid`, `amount`, `court_ordered` |
| `gusto.update_garnishment` | `PUT /garnishments/{garnishment_uuid}` | `garnishments:write` | yes | `garnishment_uuid`, `version` |
| `gusto.create_recurring_reimbursement` | `POST /employees/{employee_uuid}/recurring_reimbursements` | `reimbursements:write` | yes | `employee_uuid`, `description`, `amount` |
| `gusto.update_recurring_reimbursement` | `PUT /recurring_reimbursements/{recurring_reimbursement_uuid}` | `reimbursements:write` | yes | `recurring_reimbursement_uuid`, `version` |
| `gusto.delete_recurring_reimbursement` | `DELETE /recurring_reimbursements/{recurring_reimbursement_uuid}` | `reimbursements:write` | yes | `recurring_reimbursement_uuid` |
| `gusto.create_salary_estimate` | `POST /employees/{employee_uuid}/salary_estimates` | `salary_estimates:write` | yes | `employee_uuid`, `zip_code`, `occupations` |
| `gusto.update_salary_estimate` | `PUT /salary_estimates/{salary_estimate_uuid}` | `salary_estimates:write` | yes | `salary_estimate_uuid`, `zip_code`, `occupations` |
| `gusto.accept_salary_estimate` | `POST /salary_estimates/{salary_estimate_uuid}/accept` | `salary_estimates:write` | yes | `salary_estimate_uuid`, `employee_job_uuid` |
| `gusto.create_contractor` | `POST /companies/{company_uuid}/contractors` | `contractors:manage` | yes | `company_uuid`, `type`, `wage_type`, `start_date` |
| `gusto.update_contractor` | `PUT /contractors/{contractor_uuid}` | `contractors:write` | yes | `contractor_uuid`, `version` |
| `gusto.update_company` | `PUT /companies/{company_uuid}` | `companies:write` | yes | `company_uuid`, `contractor_only` |
| `gusto.prepare_payroll` | `PUT /companies/{company_uuid}/payrolls/{payroll_uuid}/prepare` | `payrolls:write`, `employees:read` | yes | `company_uuid`, `payroll_uuid` |
| `gusto.update_payroll` | `PUT /companies/{company_uuid}/payrolls/{payroll_uuid}` | `payrolls:write` | yes | `company_uuid`, `payroll_uuid`, `employee_compensations` |

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `companies:read` | ✓ | `get_current_user`, `list_companies`, `get_company`, `get_token_info`, `list_company_custom_fields`, `list_locations`, `get_location`, `list_location_minimum_wages` |
| `employees:read` | ✓ | `list_employees`, `get_employee`, `list_employee_jobs`, `list_employee_custom_fields`, `list_employee_home_addresses`, `get_home_address`, `list_employee_work_addresses`, `get_work_address` |
| `payrolls:read` | ✓ | `list_payrolls`, `get_payroll`, `list_pay_periods`, `list_termination_pay_periods`, `list_earning_types`, `list_contractor_payments`, `get_contractor_payment`, `calculate_accruing_time_off_hours` |
| `payrolls:write` | off | `run_payroll`, `cancel_payroll`, `create_earning_type`, `update_earning_type`, `deactivate_earning_type`, `prepare_payroll`, `update_payroll` |
| `pay_schedules:read` | ✓ | `list_pay_schedules`, `get_pay_schedule`, `get_pay_schedule_assignments` |
| `benefits:read` | off | `list_supported_benefits`, `get_supported_benefit`, `get_benefit_requirements` |
| `time_off_requests:read` | ✓ | `list_time_off_requests` |
| `time_off_requests:write` | off | `create_time_off_request` |
| `companies:write` | off | `create_location`, `update_location`, `update_company` |
| `company_admin:read` | ✓ | `list_company_admins` |
| `notifications:read` | ✓ | `list_company_notifications` |
| `departments:read` | ✓ | `list_departments`, `get_department` |
| `departments:write` | off | `create_department`, `update_department`, `delete_department`, `add_department_people`, `remove_department_people` |
| `employments:read` | ✓ | `list_employee_terminations`, `get_employee_termination`, `get_employee_rehire`, `get_employment_history` |
| `employments:write` | off | `create_employee_termination`, `update_employee_termination`, `delete_employee_termination`, `create_employee_rehire`, `update_employee_rehire`, `delete_employee_rehire` |
| `compensations:read` | off | `get_employee_compensations`, `get_compensation` |
| `company_benefits:read` | off | `list_company_benefits`, `get_company_benefit`, `get_company_benefit_summary`, `list_contribution_exclusions` |
| `employee_benefits:read` | off | `list_employee_benefits`, `list_company_benefit_employee_benefits`, `get_employee_benefit`, `list_employee_ytd_benefit_amounts`, `list_section603_statuses`, `get_section603_status` |
| `garnishments:read` | off | `list_employee_garnishments`, `get_garnishment`, `get_child_support_data` |
| `salary_estimates:read` | off | `get_salary_estimate` |
| `reimbursements:read` | off | `list_recurring_reimbursements`, `get_recurring_reimbursement` |
| `contractors:read` | ✓ | `list_contractors`, `get_contractor` |
| `time_off_policies:read` | ✓ | `list_time_off_policies`, `get_time_off_policy` |
| `time_off_policies:write` | off | `add_time_off_policy_employees` |
| `employee_time_off_activities:read` | ✓ | `list_employee_time_off_activities` |
| `time_sheet:read` | ✓ | `list_time_sheets`, `get_time_sheet`, `get_time_sheets_batch` |
| `time_sheet:write` | off | `create_time_sheet`, `update_time_sheet`, `delete_time_sheet`, `create_time_sheets_batch` |
| `payroll_syncs:read` | ✓ | `get_payroll_sync` |
| `payroll_syncs:write` | off | `create_payroll_sync` |
| `company_reports:read` | ✓ | `get_report` |
| `company_reports:write` | off | `create_general_ledger_report` |
| `employees:write` | off | `update_employee`, `create_home_address`, `update_home_address`, `delete_home_address` |
| `employees:manage` | off | `create_employee`, `delete_employee`, `create_work_address`, `update_work_address`, `delete_work_address` |
| `compensations:write` | off | `create_compensation`, `update_compensation`, `delete_compensation` |
| `company_benefits:write` | off | `create_company_benefit`, `update_company_benefit`, `delete_company_benefit`, `update_contribution_exclusions` |
| `employee_benefits:write` | off | `update_company_benefit_employee_benefits`, `create_employee_benefit`, `update_employee_benefit`, `delete_employee_benefit`, `create_employee_ytd_benefit_amount`, `create_section603_status`, `update_section603_status` |
| `garnishments:write` | off | `create_garnishment`, `update_garnishment` |
| `reimbursements:write` | off | `create_recurring_reimbursement`, `update_recurring_reimbursement`, `delete_recurring_reimbursement` |
| `salary_estimates:write` | off | `create_salary_estimate`, `update_salary_estimate`, `accept_salary_estimate` |
| `contractors:write` | off | `update_contractor` |
| `contractors:manage` | off | `create_contractor` |

## Verify method

**Probe:** `gusto.get_current_user` (`GET https://api.gusto.com/v1/me`, or the demo host for demo credentials) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (token scope reduced to zero companies).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Demo vs. live.** Two separate hosts, two separate OAuth clients required. The credential decides which host is reachable; default is `demo` when `credentials.environment` is unset. `environment` stays exposed as a parameter so a connector instance with prod credentials can still do read-only smoke tests against demo without re-OAuthing — but it can only narrow (live → demo). A caller asking for `live` against a demo-scoped credential gets `BAD_REQUEST`, and payroll mutations reject any environment other than the credential's in either direction.
- **`X-Gusto-API-Version` is mandatory.** Pinned to `2026-06-15`, the current stable version and the only value the App Integrations reference accepts. Gusto silently changes default-version behavior; pinning avoids the drift. A version past its sunset date returns `406 Not Acceptable` on every call, so bump the pin before each sunset (see Gusto's version upgrade guide).
- **Changes picked up from the 2026-06-15 pin.** Pay schedules return `auto_payroll` (was `auto_pilot`). Payroll compensation money fields are strings. `list_payrolls` paginates by default, and `get_payroll` / `prepare_payroll` page `employee_compensations` (25 per page). `get_employee_rehire` returns `{rehire: null}` when the employee has no rehire.
- **Scopes are app-config-enforced, not just authorize-time.** Asking for a scope in the OAuth `scope` param that the Gusto app isn't approved for results in a silent downscope. Operators must request scopes in the Gusto developer console *before* relying on them.
- **Embedded Payroll is a different product.** Uses a partner-token flow distinct from Admin OAuth — out of scope here.
- **Payroll mutations move money.** `run_payroll` (calculate + submit) and `cancel_payroll` are marked Destructive with `confirm` and gated behind the `payrolls:write` scope (default off). Treat as the keystone privileged surface; operators should default-deny.
- **`idempotency_key` is required on payroll mutations.** Gusto does not document a general idempotency header, so the token goes out as `X-Gusto-Idempotency-Key` — a Gusto-namespaced name deliberately outside the SDK's recognised `IDEMPOTENCY_KEY_HEADERS` set, so the shared `HTTPClient` keeps treating the submit POST as unsafe to auto-retry rather than assuming the provider dedupes. **Unconfirmed against current Gusto API docs** — if Gusto names its header differently, switch the constant; if Gusto confirms it dedupes, retries can be re-enabled deliberately.
- **`days` in `create_time_off_request` must match the employee's accrual policy.** E.g. an employee accruing 8h/day can't book 10h on a single date — 422.
- **Response payloads are aggressively stripped** by `_strip_*` helpers to a documented allowlist. Adding new fields to the returned shape requires updating the helper.
- **Pagination is `page` + `per` (1-100, default 25).** Not cursor-based.
- **Scope options follow the App Integrations reference.** `list_locations` sits under `companies:read`, `list_company_benefits` under `company_benefits:read`, `list_employee_benefits` under `employee_benefits:read`, and `get_employee_compensations` under `compensations:read` (default off, since it returns pay rates). `benefits:read` covers only the `/benefits` catalog. There is no `locations:read` option.
- **Out of scope for this connector:** endpoints that need a system access token (webhook subscriptions, `GET /v1/events`, `POST /v1/provision`, `disconnect_app_integration`, BLS occupation search), the OAuth token and revoke endpoints the platform handles itself, and every Embedded Payroll partner endpoint.

