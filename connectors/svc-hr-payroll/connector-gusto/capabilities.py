"""Gusto connector capability declarations.

Permissioning is keyed on ``company_uuid`` (operators may have multiple
companies under one OAuth token) and ``employee_uuid``. Most response
payloads are PII-heavy — names, addresses, emails, EINs, comp data.

Destructive surface (the adapter refuses unless ``confirm`` is true):
    - ``gusto.run_payroll``      — calculates + submits a payroll (moves money)
    - ``gusto.cancel_payroll``   — cancels a submitted payroll (deadline-bounded)

Both sit behind the ``payrolls:write`` scope (default off) so operators
must explicitly opt in, and both require an ``idempotency_key`` so a
replayed request cannot move the same money twice. ``create_time_off_request``
stays ungated and key-free — it's a bounded mutation tied to one employee
that moves no money.
"""

from constellation_connector import annotations as _annotations

from annotations import ANNOTATIONS


def _company_uuid_prop():
    return {
        "type": "string",
        "description": ("Gusto company UUID. Get one from gusto.list_companies."),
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


def _job_uuid_prop():
    return {
        "type": "string",
        "description": "Gusto job UUID (per-employee)",
        "x-enum-from": "gusto.list_employee_jobs",
        "x-enum-from-args": {
            "company_uuid": "$param:company_uuid",
            "employee_uuid": "$param:employee_uuid",
        },
        "x-enum-value-path": "$.jobs[*].uuid",
        "x-enum-label-path": "$.jobs[*].title",
        "x-enum-depends-on": ["employee_uuid"],
    }


def _env():
    return {
        "type": "string",
        "enum": ["demo", "live"],
        "default": "demo",
        "description": (
            "Leave unset to use the credential's host. Only narrows a live "
            "credential to demo for reads."
        ),
    }


def _mutation_env():
    """Environment on a money-moving capability — must match the credential."""
    return {
        "type": "string",
        "enum": ["demo", "live"],
        "default": "demo",
        "description": (
            "Must match the connected credential's environment; payroll "
            "mutations run where the credential lives or not at all."
        ),
    }


def _idempotency_key_prop():
    return {
        "type": "string",
        "maxLength": 128,
        "description": (
            "Dedup token for this payroll operation. Reuse the same value when "
            "retrying so a lost response cannot run the payroll twice. A UUID4 "
            "is generated when omitted, but callers that may retry should "
            "supply their own stable value."
        ),
    }


# Gusto's documented OAuth scopes follow ``<resource>:<action>`` (e.g.
# employees:read). Apps must have these assigned in the Gusto developer
# console before they take effect, so the values below assume the app has
# been approved for at least the read scopes.
SCOPE_COMPANIES_READ = "companies:read"
SCOPE_EMPLOYEES_READ = "employees:read"
SCOPE_PAYROLLS_READ = "payrolls:read"
SCOPE_PAYROLLS_WRITE = "payrolls:write"
SCOPE_PAY_SCHEDULES_READ = "pay_schedules:read"
SCOPE_BENEFITS_READ = "benefits:read"
SCOPE_TIME_OFF_READ = "time_off_requests:read"
SCOPE_TIME_OFF_WRITE = "time_off_requests:write"
SCOPE_COMPANIES_WRITE = "companies:write"
SCOPE_COMPANY_ADMIN_READ = "company_admin:read"
SCOPE_NOTIFICATIONS_READ = "notifications:read"
SCOPE_DEPARTMENTS_READ = "departments:read"
SCOPE_DEPARTMENTS_WRITE = "departments:write"
SCOPE_EMPLOYMENTS_READ = "employments:read"
SCOPE_EMPLOYMENTS_WRITE = "employments:write"
SCOPE_COMPENSATIONS_READ = "compensations:read"
SCOPE_COMPANY_BENEFITS_READ = "company_benefits:read"
SCOPE_EMPLOYEE_BENEFITS_READ = "employee_benefits:read"
SCOPE_GARNISHMENTS_READ = "garnishments:read"
SCOPE_SALARY_ESTIMATES_READ = "salary_estimates:read"
SCOPE_REIMBURSEMENTS_READ = "reimbursements:read"
SCOPE_CONTRACTORS_READ = "contractors:read"
SCOPE_TIME_OFF_POLICIES_READ = "time_off_policies:read"
SCOPE_TIME_OFF_POLICIES_WRITE = "time_off_policies:write"
SCOPE_EMPLOYEE_TIME_OFF_ACTIVITIES_READ = "employee_time_off_activities:read"
SCOPE_TIME_SHEET_READ = "time_sheet:read"
SCOPE_TIME_SHEET_WRITE = "time_sheet:write"
SCOPE_PAYROLL_SYNCS_READ = "payroll_syncs:read"
SCOPE_PAYROLL_SYNCS_WRITE = "payroll_syncs:write"
SCOPE_COMPANY_REPORTS_READ = "company_reports:read"
SCOPE_COMPANY_REPORTS_WRITE = "company_reports:write"
SCOPE_EMPLOYEES_WRITE = "employees:write"
SCOPE_EMPLOYEES_MANAGE = "employees:manage"
SCOPE_COMPENSATIONS_WRITE = "compensations:write"
SCOPE_COMPANY_BENEFITS_WRITE = "company_benefits:write"
SCOPE_EMPLOYEE_BENEFITS_WRITE = "employee_benefits:write"
SCOPE_GARNISHMENTS_WRITE = "garnishments:write"
SCOPE_REIMBURSEMENTS_WRITE = "reimbursements:write"
SCOPE_SALARY_ESTIMATES_WRITE = "salary_estimates:write"
SCOPE_CONTRACTORS_WRITE = "contractors:write"
SCOPE_CONTRACTORS_MANAGE = "contractors:manage"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_COMPANIES_READ,
        "label": "Read Gusto companies and your user profile",
        "capabilities": [
            "gusto.get_current_user",
            "gusto.list_companies",
            "gusto.get_company",
            "gusto.get_token_info",
            "gusto.list_company_custom_fields",
            "gusto.list_locations",
            "gusto.get_location",
            "gusto.list_location_minimum_wages",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_EMPLOYEES_READ,
        "label": "Read Gusto employees",
        "capabilities": [
            "gusto.list_employees",
            "gusto.get_employee",
            "gusto.list_employee_jobs",
            "gusto.list_employee_custom_fields",
            "gusto.list_employee_home_addresses",
            "gusto.get_home_address",
            "gusto.list_employee_work_addresses",
            "gusto.get_work_address",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PAYROLLS_READ,
        "label": "Read Gusto payrolls",
        "capabilities": [
            "gusto.list_payrolls",
            "gusto.get_payroll",
            "gusto.list_pay_periods",
            "gusto.list_termination_pay_periods",
            "gusto.list_earning_types",
            "gusto.list_contractor_payments",
            "gusto.get_contractor_payment",
            "gusto.calculate_accruing_time_off_hours",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PAYROLLS_WRITE,
        "label": "Edit, run, and cancel payrolls and earning types (moves money)",
        "capabilities": [
            "gusto.run_payroll",
            "gusto.cancel_payroll",
            "gusto.create_earning_type",
            "gusto.update_earning_type",
            "gusto.deactivate_earning_type",
            "gusto.prepare_payroll",
            "gusto.update_payroll",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PAY_SCHEDULES_READ,
        "label": "Read Gusto pay schedules",
        "capabilities": [
            "gusto.list_pay_schedules",
            "gusto.get_pay_schedule",
            "gusto.get_pay_schedule_assignments",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_BENEFITS_READ,
        "label": "Read Gusto's catalog of supported benefit types",
        "capabilities": [
            "gusto.list_supported_benefits",
            "gusto.get_supported_benefit",
            "gusto.get_benefit_requirements",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TIME_OFF_READ,
        "label": "Read Gusto time-off requests",
        "capabilities": ["gusto.list_time_off_requests"],
        "default": True,
    },
    {
        "scope": SCOPE_TIME_OFF_WRITE,
        "label": "Create time-off requests on behalf of employees",
        "capabilities": ["gusto.create_time_off_request"],
        "default": False,
    },
    {
        "scope": SCOPE_COMPANIES_WRITE,
        "label": "Create and update company locations and company settings",
        "capabilities": [
            "gusto.create_location",
            "gusto.update_location",
            "gusto.update_company",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_COMPANY_ADMIN_READ,
        "label": "Read company payroll admins",
        "capabilities": [
            "gusto.list_company_admins",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_NOTIFICATIONS_READ,
        "label": "Read company notifications",
        "capabilities": [
            "gusto.list_company_notifications",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_DEPARTMENTS_READ,
        "label": "Read departments",
        "capabilities": [
            "gusto.list_departments",
            "gusto.get_department",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_DEPARTMENTS_WRITE,
        "label": "Create, rename, delete, and staff departments",
        "capabilities": [
            "gusto.create_department",
            "gusto.update_department",
            "gusto.delete_department",
            "gusto.add_department_people",
            "gusto.remove_department_people",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYMENTS_READ,
        "label": "Read terminations, rehires, and employment history",
        "capabilities": [
            "gusto.list_employee_terminations",
            "gusto.get_employee_termination",
            "gusto.get_employee_rehire",
            "gusto.get_employment_history",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_EMPLOYMENTS_WRITE,
        "label": "Terminate and rehire employees",
        "capabilities": [
            "gusto.create_employee_termination",
            "gusto.update_employee_termination",
            "gusto.delete_employee_termination",
            "gusto.create_employee_rehire",
            "gusto.update_employee_rehire",
            "gusto.delete_employee_rehire",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_COMPENSATIONS_READ,
        "label": "Read individual compensation records (pay data)",
        "capabilities": [
            "gusto.get_employee_compensations",
            "gusto.get_compensation",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_COMPANY_BENEFITS_READ,
        "label": "Read company benefit details and summaries",
        "capabilities": [
            "gusto.list_company_benefits",
            "gusto.get_company_benefit",
            "gusto.get_company_benefit_summary",
            "gusto.list_contribution_exclusions",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYEE_BENEFITS_READ,
        "label": "Read employee benefit enrollments and Section 603 statuses",
        "capabilities": [
            "gusto.list_employee_benefits",
            "gusto.list_company_benefit_employee_benefits",
            "gusto.get_employee_benefit",
            "gusto.list_employee_ytd_benefit_amounts",
            "gusto.list_section603_statuses",
            "gusto.get_section603_status",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GARNISHMENTS_READ,
        "label": "Read employee garnishments and child support agencies",
        "capabilities": [
            "gusto.list_employee_garnishments",
            "gusto.get_garnishment",
            "gusto.get_child_support_data",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_SALARY_ESTIMATES_READ,
        "label": "Read S-Corp owner salary estimates",
        "capabilities": [
            "gusto.get_salary_estimate",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REIMBURSEMENTS_READ,
        "label": "Read recurring reimbursements",
        "capabilities": [
            "gusto.list_recurring_reimbursements",
            "gusto.get_recurring_reimbursement",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CONTRACTORS_READ,
        "label": "Read contractors",
        "capabilities": [
            "gusto.list_contractors",
            "gusto.get_contractor",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_TIME_OFF_POLICIES_READ,
        "label": "Read time off policies",
        "capabilities": [
            "gusto.list_time_off_policies",
            "gusto.get_time_off_policy",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_TIME_OFF_POLICIES_WRITE,
        "label": "Enroll employees in time off policies",
        "capabilities": [
            "gusto.add_time_off_policy_employees",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYEE_TIME_OFF_ACTIVITIES_READ,
        "label": "Read employee time off balance history",
        "capabilities": [
            "gusto.list_employee_time_off_activities",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_TIME_SHEET_READ,
        "label": "Read time sheets and time sheet batches",
        "capabilities": [
            "gusto.list_time_sheets",
            "gusto.get_time_sheet",
            "gusto.get_time_sheets_batch",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_TIME_SHEET_WRITE,
        "label": "Create, update, and delete time sheets",
        "capabilities": [
            "gusto.create_time_sheet",
            "gusto.update_time_sheet",
            "gusto.delete_time_sheet",
            "gusto.create_time_sheets_batch",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PAYROLL_SYNCS_READ,
        "label": "Read time-tracking payroll syncs",
        "capabilities": [
            "gusto.get_payroll_sync",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PAYROLL_SYNCS_WRITE,
        "label": "Sync time sheets into payroll",
        "capabilities": [
            "gusto.create_payroll_sync",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_COMPANY_REPORTS_READ,
        "label": "Read generated reports",
        "capabilities": [
            "gusto.get_report",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_COMPANY_REPORTS_WRITE,
        "label": "Request general ledger reports",
        "capabilities": [
            "gusto.create_general_ledger_report",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYEES_WRITE,
        "label": "Update employee profiles and home addresses (high PII)",
        "capabilities": [
            "gusto.update_employee",
            "gusto.create_home_address",
            "gusto.update_home_address",
            "gusto.delete_home_address",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYEES_MANAGE,
        "label": "Add and delete employees and change their work addresses",
        "capabilities": [
            "gusto.create_employee",
            "gusto.delete_employee",
            "gusto.create_work_address",
            "gusto.update_work_address",
            "gusto.delete_work_address",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_COMPENSATIONS_WRITE,
        "label": "Change pay rates on employee jobs",
        "capabilities": [
            "gusto.create_compensation",
            "gusto.update_compensation",
            "gusto.delete_compensation",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_COMPANY_BENEFITS_WRITE,
        "label": "Create, change, and delete company benefit plans",
        "capabilities": [
            "gusto.create_company_benefit",
            "gusto.update_company_benefit",
            "gusto.delete_company_benefit",
            "gusto.update_contribution_exclusions",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYEE_BENEFITS_WRITE,
        "label": "Enroll employees in benefits and change their deductions",
        "capabilities": [
            "gusto.update_company_benefit_employee_benefits",
            "gusto.create_employee_benefit",
            "gusto.update_employee_benefit",
            "gusto.delete_employee_benefit",
            "gusto.create_employee_ytd_benefit_amount",
            "gusto.create_section603_status",
            "gusto.update_section603_status",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GARNISHMENTS_WRITE,
        "label": "Create and change wage garnishments (deducts pay)",
        "capabilities": [
            "gusto.create_garnishment",
            "gusto.update_garnishment",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REIMBURSEMENTS_WRITE,
        "label": "Create, change, and delete recurring reimbursements (moves money)",
        "capabilities": [
            "gusto.create_recurring_reimbursement",
            "gusto.update_recurring_reimbursement",
            "gusto.delete_recurring_reimbursement",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_SALARY_ESTIMATES_WRITE,
        "label": "Create, revise, and accept S-Corp owner salary estimates",
        "capabilities": [
            "gusto.create_salary_estimate",
            "gusto.update_salary_estimate",
            "gusto.accept_salary_estimate",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CONTRACTORS_WRITE,
        "label": "Update contractor profiles and pay rates",
        "capabilities": [
            "gusto.update_contractor",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CONTRACTORS_MANAGE,
        "label": "Add contractors to a company",
        "capabilities": [
            "gusto.create_contractor",
        ],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "gusto.get_current_user",
        "provider": "gusto",
        "description": "Get the authenticated Gusto user (and the companies they administer)",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gusto.list_companies",
        "provider": "gusto",
        "description": "List companies the authenticated user administers (allowlist root)",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.get_company",
        "provider": "gusto",
        "description": "Get a specific Gusto company by UUID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_employees",
        "provider": "gusto",
        "description": "List employees at a company (PII-heavy)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "terminated": {
                    "type": "boolean",
                    "description": "If true, include terminated employees only",
                },
                "page": {"type": "integer", "minimum": 1},
                "per": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.get_employee",
        "provider": "gusto",
        "description": (
            "Get a single employee by UUID. Returns home address, comp, and "
            "termination details (high PII)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "employee_uuid": _employee_uuid_prop(),
                "environment": _env(),
            },
            "required": ["employee_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_payrolls",
        "provider": "gusto",
        "description": "List payrolls for a company over a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "ISO date (YYYY-MM-DD). Inclusive lower bound.",
                },
                "end_date": {
                    "type": "string",
                    "format": "date",
                    "description": "ISO date (YYYY-MM-DD). Inclusive upper bound.",
                },
                "processed": {
                    "type": "boolean",
                    "description": "If true, return only processed payrolls",
                },
                "page": {"type": "integer", "minimum": 1},
                "per": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.get_payroll",
        "provider": "gusto",
        "description": (
            "Get a specific payroll with per-employee compensations and totals "
            "(highly sensitive)"
        ),
        "parameter_schema": {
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
                    "description": "Optional related sub-resources to expand",
                },
                "environment": _env(),
            },
            "required": ["company_uuid", "payroll_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_pay_schedules",
        "provider": "gusto",
        "description": "List pay schedules configured at the company",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_time_off_requests",
        "provider": "gusto",
        "description": (
            "List time-off requests. Pass company_uuid for the full company "
            "view, or employee_uuid to scope to one employee."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "employee_uuid": _employee_uuid_prop(),
                "status": {
                    "type": "string",
                    "enum": ["pending", "approved", "denied"],
                    "description": "Filter by request status",
                },
                "request_type": {
                    "type": "string",
                    "enum": ["vacation", "sick"],
                    "description": "Filter by time-off type",
                },
                "start_date": {"type": "string", "format": "date"},
                "end_date": {"type": "string", "format": "date"},
                "environment": _env(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.create_time_off_request",
        "provider": "gusto",
        "description": (
            "Create a vacation or sick time-off request for an employee. "
            "Payroll runs and submissions are not exposed."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "employee_uuid": _employee_uuid_prop(),
                "request_type": {
                    "type": "string",
                    "enum": ["vacation", "sick"],
                    "description": "Type of leave",
                },
                "days": {
                    "type": "object",
                    "description": (
                        "Object mapping ISO date (YYYY-MM-DD) to hours as a "
                        'number or decimal string, e.g. {"2026-06-01": 8}. '
                        "Hours must match employee's accrual policy."
                    ),
                },
                "status": {
                    "type": "string",
                    "enum": ["pending", "approved"],
                    "description": (
                        "Initial status. Defaults to pending; setting "
                        "approved requires the OAuth user to be an approver."
                    ),
                },
                "employee_note": {
                    "type": "string",
                    "description": "Optional note from the employee",
                },
                "environment": _env(),
            },
            "required": ["employee_uuid", "request_type", "days"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_pay_periods",
        "provider": "gusto",
        "description": (
            "List a company's historical and upcoming pay periods. Less PII-"
            "dense than list_payrolls — useful for scoping payroll lookups."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "start_date": {"type": "string", "format": "date"},
                "end_date": {"type": "string", "format": "date"},
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_employee_jobs",
        "provider": "gusto",
        "description": (
            "List the jobs held by an employee. An employee can hold multiple "
            "jobs (e.g. after a promotion); each job carries its own comp "
            "history."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "employee_uuid": _employee_uuid_prop(),
                "environment": _env(),
            },
            "required": ["employee_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.get_employee_compensations",
        "provider": "gusto",
        "description": (
            "List the compensation history (rate, effective date, payment "
            "unit) for a single job. Highly sensitive — pay data."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "job_uuid": _job_uuid_prop(),
                "environment": _env(),
            },
            "required": ["job_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_locations",
        "provider": "gusto",
        "description": (
            "List company work locations. Drives state/local payroll tax setup."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_company_benefits",
        "provider": "gusto",
        "description": (
            "List the benefit plans (health, 401k, etc.) the company offers. "
            "Distinct from per-employee enrollment."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "environment": _env(),
            },
            "required": ["company_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.list_employee_benefits",
        "provider": "gusto",
        "description": (
            "List an employee's benefit enrollments and contribution amounts. "
            "PII-dense."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "employee_uuid": _employee_uuid_prop(),
                "environment": _env(),
            },
            "required": ["employee_uuid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "gusto.run_payroll",
        "provider": "gusto",
        "description": (
            "Calculate and submit a payroll. Submits money for processing on "
            "the scheduled pay date; requires the OAuth user to be a payroll "
            "admin."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "payroll_uuid": _payroll_uuid_prop(),
                "confirm": {
                    "type": "boolean",
                    "enum": [True, False],
                    "description": (
                        "Required true gate — submits payroll for "
                        "processing and moves money."
                    ),
                },
                "idempotency_key": _idempotency_key_prop(),
                "environment": _mutation_env(),
            },
            "required": [
                "company_uuid",
                "payroll_uuid",
                "confirm",
                "idempotency_key",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "gusto.cancel_payroll",
        "provider": "gusto",
        "description": (
            "Cancel a previously submitted payroll. Only valid before the "
            "payroll deadline; otherwise Gusto returns 422."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_uuid": _company_uuid_prop(),
                "payroll_uuid": _payroll_uuid_prop(),
                "confirm": {
                    "type": "boolean",
                    "enum": [True, False],
                    "description": (
                        "Required true gate — cancels a submitted payroll."
                    ),
                },
                "idempotency_key": _idempotency_key_prop(),
                "environment": _mutation_env(),
            },
            "required": [
                "company_uuid",
                "payroll_uuid",
                "confirm",
                "idempotency_key",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
]


def _string(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _boolean(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _date(description: str) -> dict:
    return {"type": "string", "format": "date", "description": description}


def _page() -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "description": "Page number, starting at 1.",
    }


def _per() -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": 25,
        "description": "Results per page, 1 to 100.",
    }


def _version_prop(source: str) -> dict:
    return _string(
        f"Current object version, from the version field returned by {source}."
    )


def _resolver(
    description: str,
    source: str,
    value_path: str,
    label_path: str,
    args: dict | None = None,
) -> dict:
    prop = {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }
    if args:
        prop["x-enum-from-args"] = args
        prop["x-enum-depends-on"] = [k for k in args if k != "company_uuid"] or [
            "company_uuid"
        ]
    return prop


_BY_COMPANY = {"company_uuid": "$param:company_uuid"}
_BY_EMPLOYEE = {
    "company_uuid": "$param:company_uuid",
    "employee_uuid": "$param:employee_uuid",
}


def _location_uuid_prop():
    return _resolver(
        "Company location UUID. Get one from gusto.list_locations.",
        "gusto.list_locations",
        "$.locations[*].uuid",
        "$.locations[*].street_1",
        _BY_COMPANY,
    )


def _department_uuid_prop():
    return _resolver(
        "Department UUID. Get one from gusto.list_departments.",
        "gusto.list_departments",
        "$.departments[*].uuid",
        "$.departments[*].title",
        _BY_COMPANY,
    )


def _pay_schedule_uuid_prop():
    return _resolver(
        "Pay schedule UUID. Get one from gusto.list_pay_schedules.",
        "gusto.list_pay_schedules",
        "$.pay_schedules[*].uuid",
        "$.pay_schedules[*].name",
        _BY_COMPANY,
    )


def _earning_type_uuid_prop():
    return _resolver(
        "Custom earning type UUID. Get one from gusto.list_earning_types.",
        "gusto.list_earning_types",
        "$.earning_types.custom[*].uuid",
        "$.earning_types.custom[*].name",
        _BY_COMPANY,
    )


def _contractor_uuid_prop():
    return _resolver(
        "Contractor UUID. Get one from gusto.list_contractors.",
        "gusto.list_contractors",
        "$.contractors[*].uuid",
        "$.contractors[*].first_name",
        _BY_COMPANY,
    )


def _company_benefit_uuid_prop():
    return _resolver(
        "Company benefit UUID. Get one from gusto.list_company_benefits.",
        "gusto.list_company_benefits",
        "$.company_benefits[*].uuid",
        "$.company_benefits[*].description",
        _BY_COMPANY,
    )


def _time_off_policy_uuid_prop():
    return _resolver(
        "Time off policy UUID. Get one from gusto.list_time_off_policies.",
        "gusto.list_time_off_policies",
        "$.time_off_policies[*].uuid",
        "$.time_off_policies[*].name",
        _BY_COMPANY,
    )


def _time_sheet_uuid_prop():
    return _resolver(
        "Time sheet UUID. Get one from gusto.list_time_sheets.",
        "gusto.list_time_sheets",
        "$.time_sheets[*].uuid",
        "$.time_sheets[*].shift_started_at",
        _BY_COMPANY,
    )


def _benefit_type_prop():
    return {
        "type": "integer",
        "description": "Gusto benefit type ID. Get one from gusto.list_supported_benefits.",
        "x-enum-from": "gusto.list_supported_benefits",
        "x-enum-value-path": "$.benefits[*].benefit_type",
        "x-enum-label-path": "$.benefits[*].name",
    }


def _per_employee(source: str, key: str, label: str, noun: str) -> dict:
    return _resolver(
        f"{noun} UUID. Get one from {source}.",
        source,
        f"$.{key}[*].uuid",
        f"$.{key}[*].{label}",
        _BY_EMPLOYEE,
    )


def _home_address_uuid_prop():
    return _per_employee(
        "gusto.list_employee_home_addresses",
        "home_addresses",
        "street_1",
        "Home address",
    )


def _work_address_uuid_prop():
    return _per_employee(
        "gusto.list_employee_work_addresses",
        "work_addresses",
        "street_1",
        "Work address",
    )


def _employee_benefit_uuid_prop():
    return _per_employee(
        "gusto.list_employee_benefits",
        "employee_benefits",
        "company_benefit_uuid",
        "Employee benefit",
    )


def _garnishment_uuid_prop():
    return _per_employee(
        "gusto.list_employee_garnishments", "garnishments", "description", "Garnishment"
    )


def _recurring_reimbursement_uuid_prop():
    return _per_employee(
        "gusto.list_recurring_reimbursements",
        "recurring_reimbursements",
        "description",
        "Recurring reimbursement",
    )


def _compensation_uuid_prop():
    return _resolver(
        "Compensation UUID. Get one from gusto.get_employee_compensations.",
        "gusto.get_employee_compensations",
        "$.compensations[*].uuid",
        "$.compensations[*].effective_date",
        {
            "company_uuid": "$param:company_uuid",
            "job_uuid": "$param:job_uuid",
        },
    )


def _cap(
    capability_id: str,
    description: str,
    scope: str,
    properties: dict,
    required: list[str] = (),
    destructive: bool = False,
    extra_scopes: list[str] = (),
    mutates: bool = False,
) -> dict:
    props = (
        dict(properties)
        if mutates or destructive
        else {**properties, "environment": _env()}
    )
    schema = {"type": "object", "properties": props}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "gusto",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope, *extra_scopes],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _co() -> dict:
    return {"company_uuid": _company_uuid_prop()}


def _emp() -> dict:
    return {
        "company_uuid": _company_uuid_prop(),
        "employee_uuid": _employee_uuid_prop(),
    }


_LOCATION_PROPS = {
    "street_1": _string("Street address line 1."),
    "street_2": _string("Street address line 2."),
    "city": _string("City name."),
    "state": _string("Two-letter US state code, for example CA."),
    "zip": _string("US ZIP code, for example 94107 or 94107-1234."),
    "country": _string("Country code. Gusto defaults to USA."),
    "phone_number": _string("Ten-digit phone number for the location."),
    "mailing_address": _boolean("Whether this is the company mailing address."),
    "filing_address": _boolean("Whether this is the company filing address."),
}

_EARNING_CATEGORIES = [
    "Commission",
    "DiscretionaryBonus",
    "ServiceCharges",
    "OnCallPay",
    "Other",
]

_TIME_SHEET_ENTRIES = {
    "type": "array",
    "description": "Hours by pay classification, for example Regular or Overtime.",
    "items": {
        "type": "object",
        "properties": {
            "uuid": _string("Existing entry UUID, only when updating that entry."),
            "hours_worked": {
                "type": "number",
                "description": "Hours worked, up to 3 decimal places.",
            },
            "pay_classification": {
                "type": "string",
                "enum": ["Regular", "Overtime", "Double overtime"],
                "description": "Pay classification for these hours.",
            },
        },
        "required": ["hours_worked", "pay_classification"],
    },
}


def _time_sheet_props() -> dict:
    return {
        "entity_uuid": _string(
            "Employee or contractor UUID the time sheet belongs to."
        ),
        "entity_type": {
            "type": "string",
            "enum": ["Employee", "Contractor"],
            "description": "Whether entity_uuid is an employee or a contractor.",
        },
        "job_uuid": _string("Employee job UUID, from gusto.list_employee_jobs."),
        "time_zone": _string(
            "IANA time zone of the shift, for example America/New_York."
        ),
        "shift_started_at": _string("ISO 8601 timestamp when the shift started."),
        "shift_ended_at": _string(
            "ISO 8601 timestamp when the shift ended. Omit if ongoing."
        ),
        "metadata": {
            "type": "object",
            "description": "Optional string key-value pairs stored with the time sheet.",
        },
        "entries": _TIME_SHEET_ENTRIES,
    }


_TERMINATION_PROPS = {
    "effective_date": _date("Employee's last day of work (YYYY-MM-DD)."),
    "run_termination_payroll": _boolean(
        "If true, pay final wages in an off-cycle payroll instead of the next regular one."
    ),
}

_REHIRE_PROPS = {
    "effective_date": _date("Day the employee returns to work (YYYY-MM-DD)."),
    "file_new_hire_report": _boolean("Whether Gusto files a new hire report."),
    "work_location_uuid": _location_uuid_prop(),
    "employment_status": {
        "type": "string",
        "enum": [
            "part_time",
            "full_time",
            "part_time_eligible",
            "variable",
            "seasonal",
            "not_set",
        ],
        "description": "Employment status after the rehire.",
    },
    "two_percent_shareholder": _boolean(
        "Whether the employee is a 2% shareholder (S-Corp companies only)."
    ),
}

_HOURS = {
    "regular_hours_worked": _string(
        "Regular hours worked this pay period, as a decimal."
    ),
    "overtime_hours_worked": _string("Overtime hours worked this pay period."),
    "double_overtime_hours_worked": _string(
        "Double overtime hours worked this pay period."
    ),
    "pto_hours_used": _string("Paid time off hours used this pay period."),
    "sick_hours_used": _string("Sick hours used this pay period."),
}

_PEOPLE = {
    "employee_uuids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Employee UUIDs, from gusto.list_employees.",
    },
    "contractor_uuids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Contractor UUIDs, from gusto.list_contractors.",
    },
}


EXTENDED_CAPABILITIES = [
    # -- Company profile ----------------------------------------------------
    _cap(
        "gusto.get_token_info",
        "Show the scopes and resource the current Gusto access token is bound to",
        SCOPE_COMPANIES_READ,
        {},
    ),
    _cap(
        "gusto.list_company_admins",
        "Payroll admins of a company with name, email, and UUID",
        SCOPE_COMPANY_ADMIN_READ,
        {**_co(), "page": _page(), "per": _per()},
        ["company_uuid"],
    ),
    _cap(
        "gusto.list_company_custom_fields",
        "Custom field definitions for a company: name, type, and selection options",
        SCOPE_COMPANIES_READ,
        {**_co(), "page": _page(), "per": _per()},
        ["company_uuid"],
    ),
    _cap(
        "gusto.list_company_notifications",
        "List notifications for a company, such as actions blocking payroll",
        SCOPE_NOTIFICATIONS_READ,
        {
            **_co(),
            "status": {
                "type": "string",
                "enum": ["open", "expired", "resolved"],
                "description": "Only return notifications with this status.",
            },
            "page": _page(),
            "per": _per(),
        },
        ["company_uuid"],
    ),
    _cap(
        "gusto.get_location",
        "One location's address, phone, and mailing or filing flags, plus its version",
        SCOPE_COMPANIES_READ,
        {**_co(), "location_uuid": _location_uuid_prop()},
        ["location_uuid"],
    ),
    _cap(
        "gusto.list_location_minimum_wages",
        "List the minimum wage rates that apply at a location",
        SCOPE_COMPANIES_READ,
        {
            **_co(),
            "location_uuid": _location_uuid_prop(),
            "effective_date": _date("Only rates effective on this date (YYYY-MM-DD)."),
        },
        ["location_uuid"],
    ),
    _cap(
        "gusto.create_location",
        "Create a company location (mailing, filing, or work address)",
        SCOPE_COMPANIES_WRITE,
        {**_co(), **_LOCATION_PROPS},
        ["company_uuid", "street_1", "city", "state", "zip", "phone_number"],
        mutates=True,
    ),
    _cap(
        "gusto.update_location",
        "Change a location's address or phone. Needs the current version from get_location",
        SCOPE_COMPANIES_WRITE,
        {
            **_co(),
            "location_uuid": _location_uuid_prop(),
            "version": _version_prop("gusto.get_location"),
            **_LOCATION_PROPS,
        },
        ["location_uuid", "version"],
        mutates=True,
    ),
    # -- Departments --------------------------------------------------------
    _cap(
        "gusto.list_departments",
        "Departments of a company with the employees and contractors in each",
        SCOPE_DEPARTMENTS_READ,
        _co(),
        ["company_uuid"],
    ),
    _cap(
        "gusto.get_department",
        "Get a department with its employees and contractors",
        SCOPE_DEPARTMENTS_READ,
        {**_co(), "department_uuid": _department_uuid_prop()},
        ["department_uuid"],
    ),
    _cap(
        "gusto.create_department",
        "Add a department with a title. Assign people with add_department_people",
        SCOPE_DEPARTMENTS_WRITE,
        {**_co(), "title": _string("Department name.")},
        ["company_uuid", "title"],
        mutates=True,
    ),
    _cap(
        "gusto.update_department",
        "Change a department's title. Needs the current version",
        SCOPE_DEPARTMENTS_WRITE,
        {
            **_co(),
            "department_uuid": _department_uuid_prop(),
            "version": _version_prop("gusto.get_department"),
            "title": _string("New department name."),
        },
        ["department_uuid", "version", "title"],
        mutates=True,
    ),
    _cap(
        "gusto.delete_department",
        "Delete a department. It must have no employees or contractors",
        SCOPE_DEPARTMENTS_WRITE,
        {**_co(), "department_uuid": _department_uuid_prop()},
        ["department_uuid"],
        destructive=True,
    ),
    _cap(
        "gusto.add_department_people",
        "Assign employees or contractors to a department by UUID. Needs the current version",
        SCOPE_DEPARTMENTS_WRITE,
        {
            **_co(),
            "department_uuid": _department_uuid_prop(),
            "version": _version_prop("gusto.get_department"),
            **_PEOPLE,
        },
        ["department_uuid", "version"],
        mutates=True,
    ),
    _cap(
        "gusto.remove_department_people",
        "Remove employees or contractors from a department",
        SCOPE_DEPARTMENTS_WRITE,
        {
            **_co(),
            "department_uuid": _department_uuid_prop(),
            "version": _version_prop("gusto.get_department"),
            **_PEOPLE,
        },
        ["department_uuid", "version"],
        destructive=True,
    ),
    # -- Pay schedules and pay periods --------------------------------------
    _cap(
        "gusto.get_pay_schedule",
        "One pay schedule's frequency, anchor dates, name, and auto_payroll flag",
        SCOPE_PAY_SCHEDULES_READ,
        {**_co(), "pay_schedule_uuid": _pay_schedule_uuid_prop()},
        ["company_uuid", "pay_schedule_uuid"],
    ),
    _cap(
        "gusto.get_pay_schedule_assignments",
        "Show how employees are assigned to pay schedules at a company",
        SCOPE_PAY_SCHEDULES_READ,
        _co(),
        ["company_uuid"],
    ),
    _cap(
        "gusto.list_termination_pay_periods",
        "List unprocessed pay periods available for termination payrolls",
        SCOPE_PAYROLLS_READ,
        _co(),
        ["company_uuid"],
    ),
    # -- Earning types ------------------------------------------------------
    _cap(
        "gusto.list_earning_types",
        "List default and custom earning types for a company",
        SCOPE_PAYROLLS_READ,
        _co(),
        ["company_uuid"],
    ),
    _cap(
        "gusto.create_earning_type",
        "Create a custom earning type used on payrolls",
        SCOPE_PAYROLLS_WRITE,
        {
            **_co(),
            "name": _string("Name of the custom earning type."),
            "category": {
                "type": "string",
                "enum": _EARNING_CATEGORIES,
                "description": "Earning category, if the company has categorized earnings.",
            },
            "included_in_overtime_pay": _boolean(
                "Whether these earnings count toward the regular rate for overtime."
            ),
        },
        ["company_uuid", "name"],
        mutates=True,
    ),
    _cap(
        "gusto.update_earning_type",
        "Rename a custom earning type or change its overtime flag. Category is fixed at creation",
        SCOPE_PAYROLLS_WRITE,
        {
            **_co(),
            "earning_type_uuid": _earning_type_uuid_prop(),
            "name": _string("New name for the custom earning type."),
            "included_in_overtime_pay": _boolean(
                "Whether these earnings count toward the regular rate for overtime."
            ),
        },
        ["company_uuid", "earning_type_uuid"],
        mutates=True,
    ),
    _cap(
        "gusto.deactivate_earning_type",
        "Deactivate a custom earning type so it can no longer be used",
        SCOPE_PAYROLLS_WRITE,
        {**_co(), "earning_type_uuid": _earning_type_uuid_prop()},
        ["company_uuid", "earning_type_uuid"],
        destructive=True,
    ),
    # -- Contractor payments and payroll helpers ----------------------------
    _cap(
        "gusto.list_contractor_payments",
        "List contractor payments for a company over a date range",
        SCOPE_PAYROLLS_READ,
        {
            **_co(),
            "start_date": _date("Start of the date range (YYYY-MM-DD)."),
            "end_date": _date("End of the date range (YYYY-MM-DD)."),
            "contractor_uuid": _contractor_uuid_prop(),
            "group_by_date": _boolean("If true, group payments by check date."),
            "page": _page(),
            "per": _per(),
        },
        ["company_uuid", "start_date", "end_date"],
    ),
    _cap(
        "gusto.get_contractor_payment",
        "One contractor payment's wage, bonus, reimbursement, hours, and payment method",
        SCOPE_PAYROLLS_READ,
        {
            **_co(),
            "contractor_payment_uuid": _string(
                "Contractor payment UUID, from gusto.list_contractor_payments."
            ),
        },
        ["company_uuid", "contractor_payment_uuid"],
    ),
    _cap(
        "gusto.calculate_accruing_time_off_hours",
        "Preview the time off hours an employee accrues on a payroll. Changes nothing",
        SCOPE_PAYROLLS_READ,
        {**_emp(), "payroll_uuid": _payroll_uuid_prop(), **_HOURS},
        ["payroll_uuid", "employee_uuid"],
    ),
    # -- Employee profile ---------------------------------------------------
    _cap(
        "gusto.list_employee_custom_fields",
        "Custom field values set on an employee, with each field's name and type",
        SCOPE_EMPLOYEES_READ,
        {**_emp(), "page": _page(), "per": _per()},
        ["employee_uuid"],
    ),
    _cap(
        "gusto.list_employee_home_addresses",
        "List an employee's current and past home addresses (high PII)",
        SCOPE_EMPLOYEES_READ,
        _emp(),
        ["employee_uuid"],
    ),
    _cap(
        "gusto.get_home_address",
        "Get a single employee home address (high PII)",
        SCOPE_EMPLOYEES_READ,
        {**_emp(), "home_address_uuid": _home_address_uuid_prop()},
        ["home_address_uuid"],
    ),
    _cap(
        "gusto.list_employee_work_addresses",
        "Work location history for an employee, with effective dates",
        SCOPE_EMPLOYEES_READ,
        _emp(),
        ["employee_uuid"],
    ),
    _cap(
        "gusto.get_work_address",
        "One work address assignment: location, effective date, and version",
        SCOPE_EMPLOYEES_READ,
        {**_emp(), "work_address_uuid": _work_address_uuid_prop()},
        ["work_address_uuid"],
    ),
    # -- Employment ---------------------------------------------------------
    _cap(
        "gusto.list_employee_terminations",
        "Termination records for an employee, with effective date and termination payroll choice",
        SCOPE_EMPLOYMENTS_READ,
        _emp(),
        ["employee_uuid"],
    ),
    _cap(
        "gusto.get_employee_termination",
        "The employee's current termination with its version, for update or delete",
        SCOPE_EMPLOYMENTS_READ,
        _emp(),
        ["employee_uuid"],
    ),
    _cap(
        "gusto.create_employee_termination",
        "Terminate an employee as of their last day of work",
        SCOPE_EMPLOYMENTS_WRITE,
        {**_emp(), **_TERMINATION_PROPS},
        ["employee_uuid", "effective_date"],
        destructive=True,
    ),
    _cap(
        "gusto.update_employee_termination",
        "Change the last day of work or final pay option of a termination",
        SCOPE_EMPLOYMENTS_WRITE,
        {
            **_emp(),
            "version": _version_prop("gusto.get_employee_termination"),
            **_TERMINATION_PROPS,
        },
        ["employee_uuid", "version", "effective_date"],
        mutates=True,
    ),
    _cap(
        "gusto.delete_employee_termination",
        "Cancel an employee's pending termination",
        SCOPE_EMPLOYMENTS_WRITE,
        _emp(),
        ["employee_uuid"],
        destructive=True,
    ),
    _cap(
        "gusto.get_employee_rehire",
        "Get an employee's scheduled rehire, if any",
        SCOPE_EMPLOYMENTS_READ,
        _emp(),
        ["employee_uuid"],
    ),
    _cap(
        "gusto.create_employee_rehire",
        "Schedule a terminated employee's return with a start date and work location",
        SCOPE_EMPLOYMENTS_WRITE,
        {**_emp(), **_REHIRE_PROPS},
        [
            "employee_uuid",
            "effective_date",
            "file_new_hire_report",
            "work_location_uuid",
        ],
        mutates=True,
    ),
    _cap(
        "gusto.update_employee_rehire",
        "Change a scheduled rehire's start date or work location. Needs the current version",
        SCOPE_EMPLOYMENTS_WRITE,
        {
            **_emp(),
            "version": _version_prop("gusto.get_employee_rehire"),
            **_REHIRE_PROPS,
        },
        [
            "employee_uuid",
            "version",
            "effective_date",
            "file_new_hire_report",
            "work_location_uuid",
        ],
        mutates=True,
    ),
    _cap(
        "gusto.delete_employee_rehire",
        "Cancel an employee's scheduled rehire",
        SCOPE_EMPLOYMENTS_WRITE,
        _emp(),
        ["employee_uuid"],
        destructive=True,
    ),
    _cap(
        "gusto.get_employment_history",
        "List an employee's hire and termination history",
        SCOPE_EMPLOYMENTS_READ,
        _emp(),
        ["employee_uuid"],
    ),
    # -- Compensations ------------------------------------------------------
    _cap(
        "gusto.get_compensation",
        "Get a single compensation record (pay data)",
        SCOPE_COMPENSATIONS_READ,
        {
            **_emp(),
            "job_uuid": _job_uuid_prop(),
            "compensation_uuid": _compensation_uuid_prop(),
        },
        ["compensation_uuid"],
    ),
    # -- Benefits catalog ---------------------------------------------------
    _cap(
        "gusto.list_supported_benefits",
        "List the benefit types Gusto supports",
        SCOPE_BENEFITS_READ,
        {},
    ),
    _cap(
        "gusto.get_supported_benefit",
        "Tax treatment and yearly limit for one benefit type in Gusto's catalog",
        SCOPE_BENEFITS_READ,
        {"benefit_type": _benefit_type_prop()},
        ["benefit_type"],
    ),
    _cap(
        "gusto.get_benefit_requirements",
        "Get which fields are required to enroll in a benefit type",
        SCOPE_BENEFITS_READ,
        {"benefit_type": _benefit_type_prop()},
        ["benefit_type"],
    ),
    # -- Company benefits ---------------------------------------------------
    _cap(
        "gusto.get_company_benefit",
        "Get a company benefit, optionally with its employee enrollments",
        SCOPE_COMPANY_BENEFITS_READ,
        {
            **_co(),
            "company_benefit_uuid": _company_benefit_uuid_prop(),
            "with_employee_benefits": _boolean(
                "If true, include employee enrollments."
            ),
            "include": {
                "type": "string",
                "enum": ["all_benefits"],
                "description": "Set all_benefits to include past and future enrollments too.",
            },
        },
        ["company_benefit_uuid"],
    ),
    _cap(
        "gusto.get_company_benefit_summary",
        "Summarize deductions and contributions for a company benefit over a period",
        SCOPE_COMPANY_BENEFITS_READ,
        {
            **_co(),
            "company_benefit_uuid": _company_benefit_uuid_prop(),
            "start_date": _date("Start of the period (YYYY-MM-DD)."),
            "end_date": _date(
                "End of the period (YYYY-MM-DD). Gusto defaults to today."
            ),
            "detailed": _boolean("If true, include per-employee payroll items."),
        },
        ["company_benefit_uuid"],
    ),
    _cap(
        "gusto.list_contribution_exclusions",
        "List which earnings are excluded from a company benefit's contributions",
        SCOPE_COMPANY_BENEFITS_READ,
        {**_co(), "company_benefit_uuid": _company_benefit_uuid_prop()},
        ["company_benefit_uuid"],
    ),
    # -- Employee benefits --------------------------------------------------
    _cap(
        "gusto.list_company_benefit_employee_benefits",
        "List every employee enrollment in one company benefit (PII-dense)",
        SCOPE_EMPLOYEE_BENEFITS_READ,
        {
            **_co(),
            "company_benefit_uuid": _company_benefit_uuid_prop(),
            "page": _page(),
            "per": _per(),
        },
        ["company_benefit_uuid"],
    ),
    _cap(
        "gusto.get_employee_benefit",
        "One enrollment's deduction, company contribution, and limits, plus its version",
        SCOPE_EMPLOYEE_BENEFITS_READ,
        {**_emp(), "employee_benefit_uuid": _employee_benefit_uuid_prop()},
        ["employee_benefit_uuid"],
    ),
    _cap(
        "gusto.list_employee_ytd_benefit_amounts",
        "List year-to-date benefit amounts an employee had at a previous company",
        SCOPE_EMPLOYEE_BENEFITS_READ,
        {
            **_emp(),
            "tax_year": {
                "type": "integer",
                "description": "Tax year to read. Gusto defaults to the current year.",
            },
        },
        ["employee_uuid"],
    ),
    _cap(
        "gusto.list_section603_statuses",
        "List an employee's Section 603 high earner statuses by year",
        SCOPE_EMPLOYEE_BENEFITS_READ,
        _emp(),
        ["employee_uuid"],
    ),
    _cap(
        "gusto.get_section603_status",
        "Get an employee's Section 603 high earner status for one year",
        SCOPE_EMPLOYEE_BENEFITS_READ,
        {
            **_emp(),
            "effective_year": {
                "type": "integer",
                "description": "Year of the status, for example 2026.",
            },
        },
        ["employee_uuid", "effective_year"],
    ),
    # -- Garnishments -------------------------------------------------------
    _cap(
        "gusto.list_employee_garnishments",
        "List an employee's garnishments (court-ordered deductions)",
        SCOPE_GARNISHMENTS_READ,
        {**_emp(), "page": _page(), "per": _per()},
        ["employee_uuid"],
    ),
    _cap(
        "gusto.get_garnishment",
        "One garnishment's amount, type, recurrence, and annual cap, plus its version",
        SCOPE_GARNISHMENTS_READ,
        {**_emp(), "garnishment_uuid": _garnishment_uuid_prop()},
        ["garnishment_uuid"],
    ),
    _cap(
        "gusto.get_child_support_data",
        "List child support agencies and the fields each requires for a garnishment",
        SCOPE_GARNISHMENTS_READ,
        {},
    ),
    # -- Salary estimates ---------------------------------------------------
    _cap(
        "gusto.get_salary_estimate",
        "Get a reasonable salary estimate for an S-Corp owner",
        SCOPE_SALARY_ESTIMATES_READ,
        {
            "salary_estimate_uuid": _string(
                "Salary estimate UUID, returned when the estimate was created."
            ),
        },
        ["salary_estimate_uuid"],
    ),
    # -- Recurring reimbursements -------------------------------------------
    _cap(
        "gusto.list_recurring_reimbursements",
        "Reimbursements paid to an employee on every payroll, with amounts and versions",
        SCOPE_REIMBURSEMENTS_READ,
        {**_emp(), "page": _page(), "per": _per()},
        ["employee_uuid"],
    ),
    _cap(
        "gusto.get_recurring_reimbursement",
        "One recurring reimbursement's description and amount, plus its version",
        SCOPE_REIMBURSEMENTS_READ,
        {
            **_emp(),
            "recurring_reimbursement_uuid": _recurring_reimbursement_uuid_prop(),
        },
        ["recurring_reimbursement_uuid"],
    ),
    # -- Contractors --------------------------------------------------------
    _cap(
        "gusto.list_contractors",
        "List contractors at a company (PII-heavy)",
        SCOPE_CONTRACTORS_READ,
        {
            **_co(),
            "search_term": _string("Only contractors whose name matches this text."),
            "sort_by": _string(
                "Sort fields: created_at, type, onboarding_status, name. Add :desc to reverse."
            ),
            "onboarded": _boolean("If set, filter by completed onboarding."),
            "onboarded_active": _boolean(
                "If true, only contractors ready to work today."
            ),
            "terminated": _boolean("If set, filter by dismissed or scheduled to be."),
            "terminated_today": _boolean(
                "If true, only contractors dismissed as of today."
            ),
            "include": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["company_name", "portal_invitations"],
                },
                "description": "Extra attributes to include on each contractor.",
            },
            "page": _page(),
            "per": _per(),
        },
        ["company_uuid"],
    ),
    _cap(
        "gusto.get_contractor",
        "One contractor's profile, wage type, and rate (PII-heavy)",
        SCOPE_CONTRACTORS_READ,
        {
            **_co(),
            "contractor_uuid": _contractor_uuid_prop(),
            "include": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["company_name", "portal_invitations"],
                },
                "description": "Extra attributes to include on the contractor.",
            },
        },
        ["contractor_uuid"],
    ),
    # -- Time off policies and activity -------------------------------------
    _cap(
        "gusto.list_time_off_policies",
        "Time off policies for a company with accrual method, rate, and enrolled employees",
        SCOPE_TIME_OFF_POLICIES_READ,
        _co(),
        ["company_uuid"],
    ),
    _cap(
        "gusto.get_time_off_policy",
        "Get a time off policy with its enrolled employees and balances",
        SCOPE_TIME_OFF_POLICIES_READ,
        {**_co(), "time_off_policy_uuid": _time_off_policy_uuid_prop()},
        ["time_off_policy_uuid"],
    ),
    _cap(
        "gusto.add_time_off_policy_employees",
        "Enroll employees in a time off policy, optionally with starting balances",
        SCOPE_TIME_OFF_POLICIES_WRITE,
        {
            **_co(),
            "time_off_policy_uuid": _time_off_policy_uuid_prop(),
            "employees": {
                "type": "array",
                "description": "Employees to enroll. Each needs a uuid from gusto.list_employees.",
                "items": {
                    "type": "object",
                    "properties": {
                        "uuid": _string("Employee UUID, from gusto.list_employees."),
                        "balance": _string("Starting balance in hours, as a decimal."),
                    },
                    "required": ["uuid"],
                },
            },
        },
        ["time_off_policy_uuid", "employees"],
        mutates=True,
    ),
    _cap(
        "gusto.list_employee_time_off_activities",
        "List accruals and usage that changed an employee's time off balance",
        SCOPE_EMPLOYEE_TIME_OFF_ACTIVITIES_READ,
        {
            **_emp(),
            "time_off_type": _string(
                "Time off type to read, for example vacation or sick."
            ),
        },
        ["employee_uuid", "time_off_type"],
    ),
    # -- Time tracking ------------------------------------------------------
    _cap(
        "gusto.list_time_sheets",
        "Time sheets for a company, filtered by worker, status, and date window",
        SCOPE_TIME_SHEET_READ,
        {
            **_co(),
            "entity_uuids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only time sheets of these employee or contractor UUIDs.",
            },
            "entity_type": {
                "type": "string",
                "enum": ["Employee", "Contractor"],
                "description": "Only time sheets of this kind of worker.",
            },
            "status": {
                "type": "string",
                "enum": ["approved", "pending", "rejected"],
                "description": "Only time sheets with this status.",
            },
            "sort_by": {
                "type": "string",
                "enum": [
                    "created_at",
                    "updated_at",
                    "shift_started_at",
                    "shift_ended_at",
                ],
                "description": "Field to sort by.",
            },
            "sort_order": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction.",
            },
            "before": _string(
                "Only time sheets created before this ISO 8601 timestamp."
            ),
            "after": _string("Only time sheets created after this ISO 8601 timestamp."),
            "page": _page(),
            "per": _per(),
        },
        ["company_uuid"],
    ),
    _cap(
        "gusto.get_time_sheet",
        "One time sheet's entries, status, and version",
        SCOPE_TIME_SHEET_READ,
        {**_co(), "time_sheet_uuid": _time_sheet_uuid_prop()},
        ["time_sheet_uuid"],
    ),
    _cap(
        "gusto.create_time_sheet",
        "Record a shift on a time sheet for an employee or contractor",
        SCOPE_TIME_SHEET_WRITE,
        {**_co(), **_time_sheet_props()},
        ["company_uuid", "entity_uuid", "entity_type", "time_zone", "shift_started_at"],
        mutates=True,
    ),
    _cap(
        "gusto.update_time_sheet",
        "Update a time sheet's shift times or hours",
        SCOPE_TIME_SHEET_WRITE,
        {
            **_co(),
            "time_sheet_uuid": _time_sheet_uuid_prop(),
            "version": _version_prop("gusto.get_time_sheet"),
            **_time_sheet_props(),
        },
        ["time_sheet_uuid", "version"],
        mutates=True,
    ),
    _cap(
        "gusto.delete_time_sheet",
        "Permanently remove a time sheet and its entries",
        SCOPE_TIME_SHEET_WRITE,
        {
            **_co(),
            "time_sheet_uuid": _time_sheet_uuid_prop(),
            "version": _version_prop("gusto.get_time_sheet"),
        },
        ["time_sheet_uuid", "version"],
        destructive=True,
    ),
    _cap(
        "gusto.create_time_sheets_batch",
        "Create or update many time sheets at once. Processed asynchronously",
        SCOPE_TIME_SHEET_WRITE,
        {
            **_co(),
            "idempotency_key": _string(
                "Unique key for this batch. Reuse it when retrying so Gusto skips duplicates.",
                maxLength=255,
            ),
            "batch_action": {
                "type": "string",
                "enum": ["create", "update"],
                "description": "Whether every time sheet in the batch is created or updated.",
            },
            "time_sheets": {
                "type": "array",
                "description": "Time sheets, each with a unique external_id plus shift fields.",
                "items": {"type": "object"},
            },
        },
        ["company_uuid", "idempotency_key", "time_sheets"],
        mutates=True,
    ),
    _cap(
        "gusto.get_time_sheets_batch",
        "Get the status and per-item results of a time sheets batch",
        SCOPE_TIME_SHEET_READ,
        {
            "time_sheets_batch_uuid": _string(
                "Batch UUID, returned by gusto.create_time_sheets_batch."
            ),
        },
        ["time_sheets_batch_uuid"],
    ),
    _cap(
        "gusto.create_payroll_sync",
        "Sync approved time sheets into the payroll for one pay period",
        SCOPE_PAYROLL_SYNCS_WRITE,
        {
            **_co(),
            "pay_schedule_uuid": _pay_schedule_uuid_prop(),
            "pay_period_start_date": _date(
                "Pay period start date, from gusto.list_pay_periods."
            ),
            "pay_period_end_date": _date(
                "Pay period end date, from gusto.list_pay_periods."
            ),
        },
        [
            "company_uuid",
            "pay_schedule_uuid",
            "pay_period_start_date",
            "pay_period_end_date",
        ],
        mutates=True,
    ),
    _cap(
        "gusto.get_payroll_sync",
        "Get the status, errors, and warnings of a payroll sync",
        SCOPE_PAYROLL_SYNCS_READ,
        {
            "payroll_sync_uuid": _string(
                "Payroll sync UUID, returned by gusto.create_payroll_sync."
            ),
        },
        ["payroll_sync_uuid"],
    ),
    # -- Reports ------------------------------------------------------------
    _cap(
        "gusto.create_general_ledger_report",
        "Request a general ledger report for a processed payroll",
        SCOPE_COMPANY_REPORTS_WRITE,
        {
            **_co(),
            "payroll_uuid": _payroll_uuid_prop(),
            "aggregation": {
                "type": "string",
                "enum": ["default", "job", "department", "integration"],
                "description": "How to split the report. Use default for no split.",
            },
            "integration_type": {
                "type": "string",
                "enum": ["xero", "qbo"],
                "description": "Accounting integration. Only allowed when aggregation is integration.",
            },
        },
        ["payroll_uuid", "aggregation"],
        mutates=True,
    ),
    _cap(
        "gusto.get_report",
        "Get a report's status and download links once it is ready",
        SCOPE_COMPANY_REPORTS_READ,
        {
            "request_uuid": _string(
                "Report request UUID, returned by gusto.create_general_ledger_report."
            ),
        },
        ["request_uuid"],
    ),
]

_EMPLOYEE_INCLUDES = [
    "all_compensations",
    "all_home_addresses",
    "company_name",
    "current_home_address",
    "custom_fields",
    "portal_invitations",
]


def _include(options: list[str], description: str) -> dict:
    return {
        "type": "array",
        "items": {"type": "string", "enum": options},
        "description": description,
    }


_EMPLOYEE_PROFILE_PROPS = {
    "first_name": _string("Legal first name."),
    "middle_initial": _string("Middle initial."),
    "last_name": _string("Legal last name."),
    "preferred_first_name": _string("Name the employee goes by, if different."),
    "email": _string("Personal email address. Gusto sends onboarding invites here."),
    "work_email": _string("Work email address."),
    "date_of_birth": _date("Date of birth (YYYY-MM-DD)."),
    "ssn": _string("Social Security number, 9 digits with no dashes."),
}

_HOME_ADDRESS_PROPS = {
    "street_1": _string("Street address line 1."),
    "street_2": _string("Street address line 2."),
    "city": _string("City name."),
    "state": _string("Two-letter US state code, for example CA."),
    "zip": _string("US ZIP code, for example 94107."),
    "effective_date": _date("Date the employee started living here (YYYY-MM-DD)."),
    "courtesy_withholding": _boolean(
        "Whether to withhold local taxes as a courtesy for this address."
    ),
}

_WORK_ADDRESS_PROPS = {
    "location_uuid": _location_uuid_prop(),
    "effective_date": _date("Date the employee started at this location (YYYY-MM-DD)."),
}

_COMPENSATION_PROPS = {
    "rate": _string("Dollar amount paid per payment unit, for example 70000.00."),
    "payment_unit": {
        "type": "string",
        "enum": ["Hour", "Week", "Month", "Year", "Paycheck"],
        "description": "Unit the rate is paid in. Owners are paid per Paycheck.",
    },
    "flsa_status": {
        "type": "string",
        "enum": [
            "Exempt",
            "Salaried Nonexempt",
            "Nonexempt",
            "Owner",
            "Commission Only Exempt",
            "Commission Only Nonexempt",
        ],
        "description": "FLSA classification for overtime eligibility.",
    },
    "effective_date": _date("Date the new rate takes effect (YYYY-MM-DD)."),
    "title": _string("Job title for this compensation."),
    "adjust_for_minimum_wage": _boolean(
        "Whether payroll raises the rate to the local minimum wage."
    ),
    "minimum_wage_uuids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Minimum wage UUIDs, from gusto.list_location_minimum_wages.",
    },
}

EXTENDED_CAPABILITIES.extend(
    [
        # -- Employee writes ------------------------------------------------
        _cap(
            "gusto.create_employee",
            "Add an employee to a company. Onboarding continues in Gusto",
            SCOPE_EMPLOYEES_MANAGE,
            {
                **_co(),
                **_EMPLOYEE_PROFILE_PROPS,
                "self_onboarding": _boolean(
                    "If true, the employee enters their own details. Needs email."
                ),
            },
            ["company_uuid", "first_name", "last_name"],
            mutates=True,
        ),
        _cap(
            "gusto.update_employee",
            "Update an employee's name, contact details, or SSN (high PII)",
            SCOPE_EMPLOYEES_WRITE,
            {
                **_emp(),
                "version": _version_prop("gusto.get_employee"),
                **_EMPLOYEE_PROFILE_PROPS,
                "two_percent_shareholder": _boolean(
                    "Whether the employee is a 2% shareholder (S-Corp companies only)."
                ),
            },
            ["employee_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_employee",
            "Delete an employee who has not finished onboarding. Cannot be undone",
            SCOPE_EMPLOYEES_MANAGE,
            _emp(),
            ["employee_uuid"],
            destructive=True,
        ),
        _cap(
            "gusto.create_home_address",
            "Add a home address for an employee (high PII)",
            SCOPE_EMPLOYEES_WRITE,
            {**_emp(), **_HOME_ADDRESS_PROPS},
            ["employee_uuid", "street_1", "city", "state", "zip"],
            mutates=True,
        ),
        _cap(
            "gusto.update_home_address",
            "Update an employee home address (high PII)",
            SCOPE_EMPLOYEES_WRITE,
            {
                **_emp(),
                "home_address_uuid": _home_address_uuid_prop(),
                "version": _version_prop("gusto.get_home_address"),
                **_HOME_ADDRESS_PROPS,
            },
            ["home_address_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_home_address",
            "Delete an employee home address. The active address cannot be deleted",
            SCOPE_EMPLOYEES_WRITE,
            {**_emp(), "home_address_uuid": _home_address_uuid_prop()},
            ["home_address_uuid"],
            destructive=True,
        ),
        _cap(
            "gusto.create_work_address",
            "Assign an employee to a company work location from a date",
            SCOPE_EMPLOYEES_MANAGE,
            {**_emp(), **_WORK_ADDRESS_PROPS},
            ["employee_uuid", "location_uuid"],
            mutates=True,
        ),
        _cap(
            "gusto.update_work_address",
            "Change the location or start date of an employee work address",
            SCOPE_EMPLOYEES_MANAGE,
            {
                **_emp(),
                "work_address_uuid": _work_address_uuid_prop(),
                "version": _version_prop("gusto.get_work_address"),
                **_WORK_ADDRESS_PROPS,
            },
            ["work_address_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_work_address",
            "Delete an employee work address. The active address cannot be deleted",
            SCOPE_EMPLOYEES_MANAGE,
            {**_emp(), "work_address_uuid": _work_address_uuid_prop()},
            ["work_address_uuid"],
            destructive=True,
        ),
        # -- Compensation writes --------------------------------------------
        _cap(
            "gusto.create_compensation",
            "Add a compensation (pay rate) to an employee job",
            SCOPE_COMPENSATIONS_WRITE,
            {**_emp(), "job_uuid": _job_uuid_prop(), **_COMPENSATION_PROPS},
            ["job_uuid", "rate", "payment_unit", "flsa_status"],
            mutates=True,
        ),
        _cap(
            "gusto.update_compensation",
            "Change the rate, unit, or FLSA status of a compensation",
            SCOPE_COMPENSATIONS_WRITE,
            {
                **_emp(),
                "job_uuid": _job_uuid_prop(),
                "compensation_uuid": _compensation_uuid_prop(),
                "version": _version_prop("gusto.get_compensation"),
                **_COMPENSATION_PROPS,
            },
            ["compensation_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_compensation",
            "Delete a compensation that has not been used on a processed payroll",
            SCOPE_COMPENSATIONS_WRITE,
            {
                **_emp(),
                "job_uuid": _job_uuid_prop(),
                "compensation_uuid": _compensation_uuid_prop(),
            },
            ["compensation_uuid"],
            destructive=True,
        ),
    ]
)


_COMPANY_BENEFIT_PROPS = {
    "active": _boolean("Whether employees can participate in the benefit."),
    "responsible_for_employer_taxes": _boolean(
        "Whether the employer pays employer taxes on third-party sick pay."
    ),
    "responsible_for_employee_w2": _boolean(
        "Whether the employer files W-2s for third-party sick pay."
    ),
    "catch_up_type": {
        "type": "string",
        "enum": ["elective", "deemed"],
        "description": "Section 603 catch-up type. Pre-tax 401(k) and 403(b) only.",
    },
}

_EMPLOYEE_BENEFIT_PROPS = {
    "active": _boolean("Whether the enrollment is active."),
    "employee_deduction": _string("Amount deducted from the employee each pay period."),
    "deduct_as_percentage": _boolean(
        "If true, employee_deduction is a percentage of pay."
    ),
    "employee_deduction_annual_maximum": _string(
        "Yearly cap on the employee deduction. Omit for no limit."
    ),
    "contribution": {
        "type": "object",
        "description": "Company contribution as {type, value}. Type is amount, percentage, or tiered.",
        "properties": {
            "type": {
                "type": "string",
                "enum": ["amount", "percentage", "tiered"],
                "description": "Company contribution scheme.",
            },
            "value": {
                "description": "Amount or percentage as a string, or a list of tiers for tiered.",
            },
        },
    },
    "elective": _boolean("Whether the company contribution matches the employee's."),
    "company_contribution": _string("Amount the company pays each pay period."),
    "contribute_as_percentage": _boolean(
        "If true, company_contribution is a percentage of pay."
    ),
    "company_contribution_annual_maximum": _string(
        "Yearly cap on the company contribution. Omit for no limit."
    ),
    "limit_option": {
        "type": "string",
        "enum": [
            "Family",
            "Individual",
            "Joint Filing or Single",
            "Married and Filing Separately",
        ],
        "description": "Limit tier. HSA uses Family or Individual; dependent care FSA the others.",
    },
    "catch_up": _boolean(
        "Whether to use the catch-up rate. 401(k) and Roth 401(k) only."
    ),
    "coverage_amount": _string("Amount the employee is insured for."),
    "coverage_salary_multiplier": _string(
        "Coverage as a multiple of salary. Group term life only."
    ),
    "deduction_reduces_taxable_income": {
        "type": "string",
        "enum": ["unset", "reduces_taxable_income", "does_not_reduce_taxable_income"],
        "description": "Tax treatment of the deduction. Group term life only.",
    },
    "effective_date": _date("Date the enrollment starts (YYYY-MM-DD)."),
    "expiration_date": _date(
        "Date the enrollment ends (YYYY-MM-DD). Omit to keep it open."
    ),
}

_EFFECTIVE_YEAR = {
    "type": "integer",
    "description": "Year the status applies to, for example 2026.",
}

EXTENDED_CAPABILITIES.extend(
    [
        # -- Company benefit writes -----------------------------------------
        _cap(
            "gusto.create_company_benefit",
            "Add a benefit plan that employees can enroll in",
            SCOPE_COMPANY_BENEFITS_WRITE,
            {
                **_co(),
                "benefit_type": _benefit_type_prop(),
                "description": _string(
                    "Plan name shown to employees, for example Kaiser Gold."
                ),
                **_COMPANY_BENEFIT_PROPS,
            },
            ["company_uuid", "description"],
            mutates=True,
        ),
        _cap(
            "gusto.update_company_benefit",
            "Rename, activate, or deactivate a company benefit plan",
            SCOPE_COMPANY_BENEFITS_WRITE,
            {
                **_co(),
                "company_benefit_uuid": _company_benefit_uuid_prop(),
                "version": _version_prop("gusto.get_company_benefit"),
                "description": _string("New plan name shown to employees."),
                **_COMPANY_BENEFIT_PROPS,
            },
            ["company_benefit_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_company_benefit",
            "Delete a company benefit with no enrollments or payroll items",
            SCOPE_COMPANY_BENEFITS_WRITE,
            {**_co(), "company_benefit_uuid": _company_benefit_uuid_prop()},
            ["company_benefit_uuid"],
            destructive=True,
        ),
        _cap(
            "gusto.update_contribution_exclusions",
            "Choose which earnings are excluded from a benefit's contributions",
            SCOPE_COMPANY_BENEFITS_WRITE,
            {
                **_co(),
                "company_benefit_uuid": _company_benefit_uuid_prop(),
                "contribution_exclusions": {
                    "type": "array",
                    "description": "Exclusions, from gusto.list_contribution_exclusions, with excluded set.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "contribution_uuid": _string(
                                "Contribution type UUID, from gusto.list_contribution_exclusions."
                            ),
                            "contribution_type": _string(
                                "Contribution type name, from gusto.list_contribution_exclusions."
                            ),
                            "excluded": _boolean(
                                "Whether these earnings are excluded from the benefit."
                            ),
                        },
                        "required": [
                            "contribution_uuid",
                            "contribution_type",
                            "excluded",
                        ],
                    },
                },
            },
            ["company_benefit_uuid", "contribution_exclusions"],
            mutates=True,
        ),
        # -- Employee benefit writes ----------------------------------------
        _cap(
            "gusto.update_company_benefit_employee_benefits",
            "Enroll or update many employees in one company benefit at once",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {
                **_co(),
                "company_benefit_uuid": _company_benefit_uuid_prop(),
                "employee_benefits": {
                    "type": "array",
                    "description": "Enrollments. Each needs employee_uuid plus the employee benefit fields.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "employee_uuid": _string(
                                "Employee UUID, from gusto.list_employees."
                            ),
                            "uuid": _string(
                                "Existing employee benefit UUID, to update a dated enrollment."
                            ),
                            "version": _string(
                                "Current version of the existing employee benefit."
                            ),
                            "action": {
                                "type": "string",
                                "enum": ["create", "update"],
                                "description": "Whether to create or update a dated enrollment.",
                            },
                            **_EMPLOYEE_BENEFIT_PROPS,
                        },
                        "required": ["employee_uuid"],
                    },
                },
            },
            ["company_benefit_uuid", "employee_benefits"],
            mutates=True,
        ),
        _cap(
            "gusto.create_employee_benefit",
            "Enroll an employee in a company benefit with deduction amounts",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {
                **_emp(),
                "company_benefit_uuid": _company_benefit_uuid_prop(),
                **_EMPLOYEE_BENEFIT_PROPS,
            },
            ["employee_uuid", "company_benefit_uuid"],
            mutates=True,
        ),
        _cap(
            "gusto.update_employee_benefit",
            "Change an employee's benefit deduction or company contribution",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {
                **_emp(),
                "employee_benefit_uuid": _employee_benefit_uuid_prop(),
                "version": _version_prop("gusto.get_employee_benefit"),
                **_EMPLOYEE_BENEFIT_PROPS,
            },
            ["employee_benefit_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_employee_benefit",
            "Remove an employee's enrollment in a benefit",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {**_emp(), "employee_benefit_uuid": _employee_benefit_uuid_prop()},
            ["employee_benefit_uuid"],
            destructive=True,
        ),
        _cap(
            "gusto.create_employee_ytd_benefit_amount",
            "Record year-to-date benefit amounts an employee had at a previous company",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {
                **_emp(),
                "benefit_type": _benefit_type_prop(),
                "tax_year": {
                    "type": "integer",
                    "description": "Tax year the amounts apply to, for example 2026.",
                },
                "ytd_employee_deduction_amount": _string(
                    "Employee deductions made at the other company this year."
                ),
                "ytd_company_contribution_amount": _string(
                    "Company contributions made at the other company this year."
                ),
            },
            [
                "employee_uuid",
                "benefit_type",
                "tax_year",
                "ytd_employee_deduction_amount",
                "ytd_company_contribution_amount",
            ],
            mutates=True,
        ),
        _cap(
            "gusto.create_section603_status",
            "Set whether an employee is a Section 603 high earner for a year",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {
                **_emp(),
                "effective_year": _EFFECTIVE_YEAR,
                "is_high_earner": _boolean(
                    "Whether the employee is a high earner for Section 603."
                ),
            },
            ["employee_uuid", "effective_year", "is_high_earner"],
            mutates=True,
        ),
        _cap(
            "gusto.update_section603_status",
            "Change an employee's Section 603 high earner status for a year",
            SCOPE_EMPLOYEE_BENEFITS_WRITE,
            {
                **_emp(),
                "effective_year": _EFFECTIVE_YEAR,
                "is_high_earner": _boolean(
                    "Whether the employee is a high earner for Section 603."
                ),
            },
            ["employee_uuid", "effective_year", "is_high_earner"],
            mutates=True,
        ),
    ]
)


def _create_key_prop() -> dict:
    return _string(
        "Optional tag you choose. Gusto does not dedupe on it; list first before retrying.",
        maxLength=128,
    )


_GARNISHMENT_PROPS = {
    "amount": _string(
        "Amount per pay period, in dollars or percent, for example 8.00."
    ),
    "court_ordered": _boolean("Whether a court ordered the garnishment."),
    "garnishment_type": {
        "type": "string",
        "enum": [
            "child_support",
            "federal_tax_lien",
            "state_tax_lien",
            "student_loan",
            "creditor_garnishment",
            "federal_loan",
            "other_garnishment",
        ],
        "description": "Kind of court-ordered garnishment.",
    },
    "description": _string("Description shown on the employee's paystub."),
    "active": _boolean("Whether the garnishment is deducted on payrolls."),
    "recurring": _boolean("If true, deduct every payroll until deactivated."),
    "times": {
        "type": "integer",
        "minimum": 1,
        "description": "Number of payrolls to deduct on. Ignored when recurring is true.",
    },
    "deduct_as_percentage": _boolean("If true, amount is a percentage of pay."),
    "annual_maximum": _string("Most that can be deducted per year. Omit for no limit."),
    "pay_period_maximum": _string(
        "Most that can be deducted per pay period. Omit for no limit."
    ),
    "total_amount": _string(
        "Most that can be deducted over the garnishment's life. Omit for no limit."
    ),
    "child_support": {
        "type": "object",
        "description": "Child support order details. Agencies come from gusto.get_child_support_data.",
        "properties": {
            "state": _string("Two-letter state code of the issuing agency."),
            "payment_period": {
                "type": "string",
                "enum": [
                    "Every week",
                    "Every other week",
                    "Twice per month",
                    "Monthly",
                ],
                "description": "How often the agency collects the amount.",
            },
            "fips_code": _string("FIPS code of the issuing agency."),
            "case_number": _string(
                "Child support case number, if the agency needs one."
            ),
            "order_number": _string(
                "Child support order number, if the agency needs one."
            ),
            "remittance_number": _string("Remittance ID, if the agency needs one."),
        },
    },
}

_REIMBURSEMENT_PROPS = {
    "description": _string("Description shown on the employee's paystub."),
    "amount": {
        "type": "number",
        "exclusiveMinimum": 0,
        "description": "Dollar amount reimbursed on every payroll.",
    },
}

EXTENDED_CAPABILITIES.extend(
    [
        # -- Garnishment writes ---------------------------------------------
        _cap(
            "gusto.create_garnishment",
            "Start deducting a garnishment from an employee's pay",
            SCOPE_GARNISHMENTS_WRITE,
            {
                **_emp(),
                "idempotency_key": _create_key_prop(),
                **_GARNISHMENT_PROPS,
            },
            ["employee_uuid", "amount", "court_ordered"],
            mutates=True,
        ),
        _cap(
            "gusto.update_garnishment",
            "Change or deactivate an employee garnishment",
            SCOPE_GARNISHMENTS_WRITE,
            {
                **_emp(),
                "garnishment_uuid": _garnishment_uuid_prop(),
                "version": _version_prop("gusto.get_garnishment"),
                **_GARNISHMENT_PROPS,
            },
            ["garnishment_uuid", "version"],
            mutates=True,
        ),
        # -- Recurring reimbursement writes ---------------------------------
        _cap(
            "gusto.create_recurring_reimbursement",
            "Add a reimbursement paid to an employee on every payroll",
            SCOPE_REIMBURSEMENTS_WRITE,
            {
                **_emp(),
                "idempotency_key": _create_key_prop(),
                **_REIMBURSEMENT_PROPS,
            },
            ["employee_uuid", "description", "amount"],
            mutates=True,
        ),
        _cap(
            "gusto.update_recurring_reimbursement",
            "Change the amount or description of a recurring reimbursement",
            SCOPE_REIMBURSEMENTS_WRITE,
            {
                **_emp(),
                "recurring_reimbursement_uuid": _recurring_reimbursement_uuid_prop(),
                "version": _version_prop("gusto.get_recurring_reimbursement"),
                **_REIMBURSEMENT_PROPS,
            },
            ["recurring_reimbursement_uuid", "version"],
            mutates=True,
        ),
        _cap(
            "gusto.delete_recurring_reimbursement",
            "Stop paying a recurring reimbursement on future payrolls",
            SCOPE_REIMBURSEMENTS_WRITE,
            {
                **_emp(),
                "recurring_reimbursement_uuid": _recurring_reimbursement_uuid_prop(),
            },
            ["recurring_reimbursement_uuid"],
            destructive=True,
        ),
    ]
)


_SALARY_ESTIMATE_PROPS = {
    "zip_code": _string("ZIP code where the owner works, for local pay data."),
    "annual_net_revenue": {
        "type": "number",
        "exclusiveMinimum": 0,
        "description": "Business annual net revenue in dollars.",
    },
    "occupations": {
        "type": "array",
        "description": "Occupations the owner performs. Time percentages must sum to 1.0.",
        "items": {
            "type": "object",
            "properties": {
                "code": _string("Bureau of Labor Statistics occupation code."),
                "experience_level": {
                    "type": "string",
                    "enum": ["novice", "intermediate", "average", "skilled", "expert"],
                    "description": "Owner's experience level in this occupation.",
                },
                "time_percentage": _string(
                    "Share of time in this occupation as a decimal, for example 0.5."
                ),
                "primary": _boolean("Whether this is the primary occupation."),
            },
            "required": ["code", "experience_level", "time_percentage"],
        },
    },
}

_SALARY_ESTIMATE_UUID = _string(
    "Salary estimate UUID, returned by gusto.create_salary_estimate."
)

_CONTRACTOR_PROPS = {
    "type": {
        "type": "string",
        "enum": ["Individual", "Business"],
        "description": "Whether the contractor is a person or a business.",
    },
    "wage_type": {
        "type": "string",
        "enum": ["Fixed", "Hourly"],
        "description": "Whether the contractor is paid fixed amounts or by the hour.",
    },
    "start_date": _date("Day the contractor starts working (YYYY-MM-DD)."),
    "hourly_rate": _string(
        "Hourly rate in dollars. Required when wage_type is Hourly."
    ),
    "self_onboarding": _boolean(
        "If true, the contractor enters their own details. Needs email."
    ),
    "email": _string(
        "Contractor's email address. Gusto sends onboarding invites here."
    ),
    "work_email": _string("Contractor's work email address."),
    "first_name": _string("First name. Required for Individual contractors."),
    "middle_initial": _string("Middle initial, for Individual contractors."),
    "last_name": _string("Last name. Required for Individual contractors."),
    "business_name": _string("Business name. Required for Business contractors."),
    "ein": _string("Business EIN, 9 digits. Business contractors only."),
    "ssn": _string("Social Security number, 9 digits. Individual contractors only."),
    "file_new_hire_report": _boolean("Whether Gusto files a new hire report."),
    "work_state": _string(
        "Two-letter state where most work happens. Needed for a new hire report."
    ),
    "is_active": _boolean("Whether the contractor is active. True starts them today."),
}

EXTENDED_CAPABILITIES.extend(
    [
        # -- Salary estimate writes -----------------------------------------
        _cap(
            "gusto.create_salary_estimate",
            "Estimate a reasonable salary for an S-Corp owner from occupation data",
            SCOPE_SALARY_ESTIMATES_WRITE,
            {**_emp(), **_SALARY_ESTIMATE_PROPS},
            ["employee_uuid", "zip_code", "occupations"],
            mutates=True,
        ),
        _cap(
            "gusto.update_salary_estimate",
            "Revise an S-Corp owner salary estimate that is not yet accepted",
            SCOPE_SALARY_ESTIMATES_WRITE,
            {"salary_estimate_uuid": _SALARY_ESTIMATE_UUID, **_SALARY_ESTIMATE_PROPS},
            ["salary_estimate_uuid", "zip_code", "occupations"],
            mutates=True,
        ),
        _cap(
            "gusto.accept_salary_estimate",
            "Accept a salary estimate for an employee job. It becomes read-only",
            SCOPE_SALARY_ESTIMATES_WRITE,
            {
                **_emp(),
                "salary_estimate_uuid": _SALARY_ESTIMATE_UUID,
                "employee_job_uuid": {
                    **_job_uuid_prop(),
                    "description": "Employee job UUID. Get one from gusto.list_employee_jobs.",
                },
            },
            ["salary_estimate_uuid", "employee_job_uuid"],
            destructive=True,
        ),
        # -- Contractor writes ----------------------------------------------
        _cap(
            "gusto.create_contractor",
            "Add an individual or business contractor to a company (PII-heavy)",
            SCOPE_CONTRACTORS_MANAGE,
            {**_co(), **_CONTRACTOR_PROPS},
            ["company_uuid", "type", "wage_type", "start_date"],
            mutates=True,
        ),
        _cap(
            "gusto.update_contractor",
            "Update a contractor's profile, wage type, or rate (PII-heavy)",
            SCOPE_CONTRACTORS_WRITE,
            {
                **_co(),
                "contractor_uuid": _contractor_uuid_prop(),
                "version": _version_prop("gusto.get_contractor"),
                **_CONTRACTOR_PROPS,
            },
            ["contractor_uuid", "version"],
            mutates=True,
        ),
    ]
)


_PAYROLL_HOURS = {
    "type": "array",
    "description": "Hourly earnings to set, by compensation name such as Regular Hours.",
    "items": {
        "type": "object",
        "properties": {
            "name": _string("Compensation name, from gusto.prepare_payroll."),
            "hours": _string("Hours for the pay period, as a decimal."),
            "job_uuid": _string("Job UUID, from gusto.prepare_payroll."),
        },
    },
}

_PAYROLL_FIXED = {
    "type": "array",
    "description": "Fixed earnings to set, by compensation name such as Bonus.",
    "items": {
        "type": "object",
        "properties": {
            "name": _string("Compensation name, from gusto.prepare_payroll."),
            "amount": _string("Dollar amount for the pay period."),
            "job_uuid": _string("Job UUID, from gusto.prepare_payroll."),
        },
    },
}

_EMPLOYEE_COMPENSATIONS = {
    "type": "array",
    "maxItems": 100,
    "description": "Up to 100 employee entries, from gusto.prepare_payroll, with changed values.",
    "items": {
        "type": "object",
        "properties": {
            "employee_uuid": _string("Employee UUID, from gusto.prepare_payroll."),
            "version": _string("Entry version, from gusto.prepare_payroll."),
            "excluded": _boolean("If true, the employee is not paid on this payroll."),
            "payment_method": {
                "type": "string",
                "enum": ["Direct Deposit", "Check"],
                "description": "How the employee is paid on this payroll.",
            },
            "memo": _string("Personal note printed on the paystub."),
            "fixed_compensations": _PAYROLL_FIXED,
            "hourly_compensations": _PAYROLL_HOURS,
            "paid_time_off": {
                "type": "array",
                "description": "Paid time off taken, each with name or policy_uuid and hours.",
                "items": {"type": "object"},
            },
            "reimbursements": {
                "type": "array",
                "description": "One-time reimbursements, each with amount and description.",
                "items": {"type": "object"},
            },
            "deductions": {
                "type": "array",
                "description": "One-time deductions, each with name, amount, and amount_type.",
                "items": {"type": "object"},
            },
        },
        "required": ["employee_uuid"],
    },
}

EXTENDED_CAPABILITIES.extend(
    [
        # -- Company and payroll writes -------------------------------------
        _cap(
            "gusto.update_company",
            "Let a contractor-only company start onboarding W-2 employees",
            SCOPE_COMPANIES_WRITE,
            {
                **_co(),
                "contractor_only": {
                    "type": "boolean",
                    "enum": [False],
                    "description": "Must be false. Gusto only allows turning contractor-only off.",
                },
            },
            ["company_uuid", "contractor_only"],
            destructive=True,
        ),
        _cap(
            "gusto.prepare_payroll",
            "Prepare an unprocessed payroll for editing and return entry versions",
            SCOPE_PAYROLLS_WRITE,
            {
                **_co(),
                "payroll_uuid": _payroll_uuid_prop(),
                "employee_uuids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only prepare these employees, from gusto.list_employees.",
                },
                "sort_by": _string(
                    "Sort entries by first_name or last_name. Add :desc to reverse."
                ),
                "page": _page(),
                "per": _per(),
            },
            ["company_uuid", "payroll_uuid"],
            mutates=True,
            extra_scopes=[SCOPE_EMPLOYEES_READ],
        ),
        _cap(
            "gusto.update_payroll",
            "Set hours, earnings, and deductions on an unprocessed payroll",
            SCOPE_PAYROLLS_WRITE,
            {
                **_co(),
                "payroll_uuid": _payroll_uuid_prop(),
                "employee_compensations": _EMPLOYEE_COMPENSATIONS,
                "withholding_pay_period": {
                    "type": "string",
                    "enum": [
                        "Every week",
                        "Every other week",
                        "Twice per month",
                        "Monthly",
                        "Quarterly",
                        "Semiannually",
                        "Annually",
                    ],
                    "description": "Tax rate schedule for an off-cycle payroll.",
                },
                "skip_regular_deductions": _boolean(
                    "If true, skip regular deductions. Off-cycle payrolls only."
                ),
                "fixed_withholding_rate": _boolean(
                    "If true, withhold federal income tax at the flat 22% rate."
                ),
            },
            ["company_uuid", "payroll_uuid", "employee_compensations"],
            mutates=True,
        ),
    ]
)


def _add_props(capability_id: str, props: dict) -> None:
    cap = next(c for c in CAPABILITIES if c["capability_id"] == capability_id)
    cap["parameter_schema"]["properties"].update(props)


_add_props(
    "gusto.list_employees",
    {
        "location_uuid": _location_uuid_prop(),
        "payroll_uuid": _payroll_uuid_prop(),
        "search_term": _string("Only employees whose name matches this text."),
        "sort_by": _string(
            "Sort fields: created_at, name, onboarding_status. Add :desc to reverse."
        ),
        "include": _include(
            _EMPLOYEE_INCLUDES, "Extra attributes to include on each employee."
        ),
        "onboarded": _boolean("If set, filter by completed onboarding."),
        "onboarded_active": _boolean("If true, only employees ready to work today."),
        "terminated_today": _boolean(
            "If true, only employees whose termination is in effect today."
        ),
        "uuids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Only these employee UUIDs, from gusto.list_employees.",
        },
    },
)
_add_props(
    "gusto.list_payrolls",
    {
        "processing_statuses": {
            "type": "array",
            "items": {"type": "string", "enum": ["processed", "unprocessed"]},
            "description": "Which processing states to return. Gusto defaults to processed.",
        },
        "payroll_types": {
            "type": "array",
            "items": {"type": "string", "enum": ["regular", "off_cycle", "external"]},
            "description": "Which payroll types to return. Gusto defaults to regular.",
        },
        "include_off_cycle": _boolean("If true, include off-cycle payrolls."),
        "include": _include(
            ["taxes", "payroll_status_meta", "totals", "risk_blockers", "reversals"],
            "Extra attributes to include on each payroll.",
        ),
        "date_filter_by": {
            "type": "string",
            "enum": ["check_date"],
            "description": "Filter start_date and end_date by check date, not pay period.",
        },
        "sort_order": {
            "type": "string",
            "enum": ["asc", "desc"],
            "description": "Sort direction by date.",
        },
    },
)
_add_props(
    "gusto.list_pay_periods",
    {
        "payroll_types": {
            "type": "array",
            "items": {"type": "string", "enum": ["regular", "transition"]},
            "description": "Which pay period types to return. Gusto defaults to regular.",
        },
    },
)
_add_props("gusto.list_pay_schedules", {"page": _page(), "per": _per()})
_add_props("gusto.list_locations", {"page": _page(), "per": _per()})
_add_props(
    "gusto.get_employee_compensations",
    {
        "include": {
            "type": "string",
            "enum": ["all_compensations"],
            "description": "Set all_compensations to include past and future rates too.",
        },
        "page": _page(),
        "per": _per(),
    },
)
_add_props(
    "gusto.list_company_benefits",
    {
        "active": _boolean("If set, filter by whether the benefit is active."),
        "enrollment_count": _boolean(
            "If true, include the number of enrolled employees."
        ),
        "benefit_type": {
            "type": "array",
            "items": {"type": "integer"},
            "description": "Only these benefit type IDs, from gusto.list_supported_benefits.",
        },
    },
)
_add_props(
    "gusto.list_employee_benefits",
    {
        "include": {
            "type": "string",
            "enum": ["all_benefits"],
            "description": "Set all_benefits to include past and future enrollments too.",
        },
        "page": _page(),
        "per": _per(),
    },
)
_add_props(
    "gusto.get_payroll",
    {
        "include": _include(
            [
                "benefits",
                "deductions",
                "taxes",
                "payroll_status_meta",
                "totals",
                "risk_blockers",
                "reversals",
                "payroll_taxes",
            ],
            "Extra attributes to include on the payroll.",
        ),
        "sort_by": _string(
            "Sort employee compensations by first_name or last_name. Add :desc to reverse."
        ),
        "page": _page(),
        "per": _per(),
    },
)
_add_props(
    "gusto.get_employee",
    {
        "include": _include(
            _EMPLOYEE_INCLUDES, "Extra attributes to include on the employee."
        ),
    },
)

CAPABILITIES.extend(EXTENDED_CAPABILITIES)

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
