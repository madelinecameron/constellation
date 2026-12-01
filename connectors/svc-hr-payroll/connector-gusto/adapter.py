"""Gusto payroll connector adapter — pure business logic, no gRPC/proto.

Capability map (Gusto REST v1):
    gusto.get_current_user           -> GET /me
    gusto.list_companies             -> GET /me (extracts companies)
    gusto.get_company                -> GET /companies/{company_uuid}
    gusto.list_employees             -> GET /companies/{company_uuid}/employees
    gusto.get_employee               -> GET /employees/{employee_uuid}
    gusto.list_payrolls              -> GET /companies/{company_uuid}/payrolls
    gusto.get_payroll                -> GET /companies/{company_uuid}/payrolls/{payroll_uuid}
    gusto.list_pay_periods           -> GET /companies/{company_uuid}/pay_periods
    gusto.list_pay_schedules         -> GET /companies/{company_uuid}/pay_schedules
    gusto.list_locations             -> GET /companies/{company_uuid}/locations
    gusto.list_employee_jobs         -> GET /employees/{employee_uuid}/jobs
    gusto.get_employee_compensations -> GET /jobs/{job_uuid}/compensations
    gusto.list_company_benefits      -> GET /companies/{company_uuid}/company_benefits
    gusto.list_employee_benefits     -> GET /employees/{employee_uuid}/employee_benefits
    gusto.list_time_off_requests     -> GET /companies/{company_uuid}/time_off_requests
                                        or  /employees/{employee_uuid}/time_off_requests
    gusto.create_time_off_request    -> POST /employees/{employee_uuid}/time_off_requests
    gusto.run_payroll                -> PUT /companies/{c}/payrolls/{p}/calculate
                                        then PUT /companies/{c}/payrolls/{p}/submit
    gusto.cancel_payroll             -> PUT /companies/{c}/payrolls/{p}/cancel
    Extended capabilities (departments, time tracking, employment,
    contractors, garnishments, reimbursements, reports and more) are listed
    with their HTTP mapping in docs/gusto.md.

Notes:
    - Auth: OAuth 2.0 bearer (Admin OAuth flow). Embedded Payroll uses a
      separate partner-token flow — out of scope here.
    - The environment is a property of the credential, not of the request.
      ``credentials["environment"]`` decides the host (default ``demo``); a
      caller-supplied ``environment`` parameter may only narrow live -> demo
      (the documented read-only smoke-test path). demo -> live is rejected.
    - X-Gusto-API-Version header pinned to 2026-06-15.
    - ``run_payroll`` and ``cancel_payroll`` are destructive in
      annotations.py, and the adapter requires ``confirm=true`` before
      dispatch. They sit behind the ``payrolls:write`` scope (default
      off) so operators must explicitly opt in. Both also require an
      ``idempotency_key`` and refuse any environment other than the
      credential's.
"""

import re
import uuid
from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

LIVE_BASE = "https://api.gusto.com/v1"
DEMO_BASE = "https://api.gusto-demo.com/v1"
API_VERSION = "2026-06-15"

DEMO = "demo"
LIVE = "live"
ENVIRONMENTS = (DEMO, LIVE)

# Dedup token sent on every money-moving request. Gusto does not document a
# general idempotency header, so this is a Gusto-namespaced name rather than
# the generic ``Idempotency-Key`` — deliberately outside the SDK's
# IDEMPOTENCY_KEY_HEADERS allowlist, so the shared HTTPClient keeps treating
# these POSTs as unsafe to auto-retry instead of assuming the provider dedupes.
IDEMPOTENCY_HEADER = "X-Gusto-Idempotency-Key"
IDEMPOTENCY_KEY_MAX = 128

_SEGMENT_RE = re.compile(r"[A-Za-z0-9_-]{1,128}")


class GustoAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "gusto.get_current_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "gusto.get_current_user": self._get_current_user,
            "gusto.list_companies": self._list_companies,
            "gusto.get_company": self._get_company,
            "gusto.list_employees": self._list_employees,
            "gusto.get_employee": self._get_employee,
            "gusto.list_payrolls": self._list_payrolls,
            "gusto.get_payroll": self._get_payroll,
            "gusto.list_pay_schedules": self._list_pay_schedules,
            "gusto.list_time_off_requests": self._list_time_off_requests,
            "gusto.create_time_off_request": self._create_time_off_request,
            "gusto.list_pay_periods": self._list_pay_periods,
            "gusto.list_employee_jobs": self._list_employee_jobs,
            "gusto.get_employee_compensations": self._get_employee_compensations,
            "gusto.list_locations": self._list_locations,
            "gusto.list_company_benefits": self._list_company_benefits,
            "gusto.list_employee_benefits": self._list_employee_benefits,
            "gusto.run_payroll": self._run_payroll,
            "gusto.cancel_payroll": self._cancel_payroll,
            "gusto.get_token_info": self._get_token_info,
            "gusto.list_company_admins": self._list_company_admins,
            "gusto.list_company_custom_fields": self._list_company_custom_fields,
            "gusto.list_company_notifications": self._list_company_notifications,
            "gusto.get_location": self._get_location,
            "gusto.list_location_minimum_wages": self._list_location_minimum_wages,
            "gusto.create_location": self._create_location,
            "gusto.update_location": self._update_location,
            "gusto.list_departments": self._list_departments,
            "gusto.get_department": self._get_department,
            "gusto.create_department": self._create_department,
            "gusto.update_department": self._update_department,
            "gusto.delete_department": self._delete_department,
            "gusto.add_department_people": self._add_department_people,
            "gusto.remove_department_people": self._remove_department_people,
            "gusto.get_pay_schedule": self._get_pay_schedule,
            "gusto.get_pay_schedule_assignments": self._get_pay_schedule_assignments,
            "gusto.list_termination_pay_periods": self._list_termination_pay_periods,
            "gusto.list_earning_types": self._list_earning_types,
            "gusto.create_earning_type": self._create_earning_type,
            "gusto.update_earning_type": self._update_earning_type,
            "gusto.deactivate_earning_type": self._deactivate_earning_type,
            "gusto.list_contractor_payments": self._list_contractor_payments,
            "gusto.get_contractor_payment": self._get_contractor_payment,
            "gusto.calculate_accruing_time_off_hours": self._calculate_accruing_time_off_hours,
            "gusto.list_employee_custom_fields": self._list_employee_custom_fields,
            "gusto.list_employee_home_addresses": self._list_employee_home_addresses,
            "gusto.get_home_address": self._get_home_address,
            "gusto.list_employee_work_addresses": self._list_employee_work_addresses,
            "gusto.get_work_address": self._get_work_address,
            "gusto.list_employee_terminations": self._list_employee_terminations,
            "gusto.get_employee_termination": self._get_employee_termination,
            "gusto.create_employee_termination": self._create_employee_termination,
            "gusto.update_employee_termination": self._update_employee_termination,
            "gusto.delete_employee_termination": self._delete_employee_termination,
            "gusto.get_employee_rehire": self._get_employee_rehire,
            "gusto.create_employee_rehire": self._create_employee_rehire,
            "gusto.update_employee_rehire": self._update_employee_rehire,
            "gusto.delete_employee_rehire": self._delete_employee_rehire,
            "gusto.get_employment_history": self._get_employment_history,
            "gusto.get_compensation": self._get_compensation,
            "gusto.list_supported_benefits": self._list_supported_benefits,
            "gusto.get_supported_benefit": self._get_supported_benefit,
            "gusto.get_benefit_requirements": self._get_benefit_requirements,
            "gusto.get_company_benefit": self._get_company_benefit,
            "gusto.get_company_benefit_summary": self._get_company_benefit_summary,
            "gusto.list_contribution_exclusions": self._list_contribution_exclusions,
            "gusto.list_company_benefit_employee_benefits": self._list_company_benefit_employee_benefits,
            "gusto.get_employee_benefit": self._get_employee_benefit,
            "gusto.list_employee_ytd_benefit_amounts": self._list_employee_ytd_benefit_amounts,
            "gusto.list_section603_statuses": self._list_section603_statuses,
            "gusto.get_section603_status": self._get_section603_status,
            "gusto.list_employee_garnishments": self._list_employee_garnishments,
            "gusto.get_garnishment": self._get_garnishment,
            "gusto.get_child_support_data": self._get_child_support_data,
            "gusto.get_salary_estimate": self._get_salary_estimate,
            "gusto.list_recurring_reimbursements": self._list_recurring_reimbursements,
            "gusto.get_recurring_reimbursement": self._get_recurring_reimbursement,
            "gusto.list_contractors": self._list_contractors,
            "gusto.get_contractor": self._get_contractor,
            "gusto.list_time_off_policies": self._list_time_off_policies,
            "gusto.get_time_off_policy": self._get_time_off_policy,
            "gusto.add_time_off_policy_employees": self._add_time_off_policy_employees,
            "gusto.list_employee_time_off_activities": self._list_employee_time_off_activities,
            "gusto.list_time_sheets": self._list_time_sheets,
            "gusto.get_time_sheet": self._get_time_sheet,
            "gusto.create_time_sheet": self._create_time_sheet,
            "gusto.update_time_sheet": self._update_time_sheet,
            "gusto.delete_time_sheet": self._delete_time_sheet,
            "gusto.create_time_sheets_batch": self._create_time_sheets_batch,
            "gusto.get_time_sheets_batch": self._get_time_sheets_batch,
            "gusto.create_payroll_sync": self._create_payroll_sync,
            "gusto.get_payroll_sync": self._get_payroll_sync,
            "gusto.create_general_ledger_report": self._create_general_ledger_report,
            "gusto.get_report": self._get_report,
            "gusto.create_employee": self._create_employee,
            "gusto.update_employee": self._update_employee,
            "gusto.delete_employee": self._delete_employee,
            "gusto.create_home_address": self._create_home_address,
            "gusto.update_home_address": self._update_home_address,
            "gusto.delete_home_address": self._delete_home_address,
            "gusto.create_work_address": self._create_work_address,
            "gusto.update_work_address": self._update_work_address,
            "gusto.delete_work_address": self._delete_work_address,
            "gusto.create_compensation": self._create_compensation,
            "gusto.update_compensation": self._update_compensation,
            "gusto.delete_compensation": self._delete_compensation,
            "gusto.create_company_benefit": self._create_company_benefit,
            "gusto.update_company_benefit": self._update_company_benefit,
            "gusto.delete_company_benefit": self._delete_company_benefit,
            "gusto.update_contribution_exclusions": self._update_contribution_exclusions,
            "gusto.update_company_benefit_employee_benefits": (
                self._update_company_benefit_employee_benefits
            ),
            "gusto.create_employee_benefit": self._create_employee_benefit,
            "gusto.update_employee_benefit": self._update_employee_benefit,
            "gusto.delete_employee_benefit": self._delete_employee_benefit,
            "gusto.create_employee_ytd_benefit_amount": (
                self._create_employee_ytd_benefit_amount
            ),
            "gusto.create_section603_status": self._create_section603_status,
            "gusto.update_section603_status": self._update_section603_status,
            "gusto.create_garnishment": self._create_garnishment,
            "gusto.update_garnishment": self._update_garnishment,
            "gusto.create_recurring_reimbursement": self._create_recurring_reimbursement,
            "gusto.update_recurring_reimbursement": self._update_recurring_reimbursement,
            "gusto.delete_recurring_reimbursement": self._delete_recurring_reimbursement,
            "gusto.create_salary_estimate": self._create_salary_estimate,
            "gusto.update_salary_estimate": self._update_salary_estimate,
            "gusto.accept_salary_estimate": self._accept_salary_estimate,
            "gusto.create_contractor": self._create_contractor,
            "gusto.update_contractor": self._update_contractor,
            "gusto.update_company": self._update_company,
            "gusto.prepare_payroll": self._prepare_payroll,
            "gusto.update_payroll": self._update_payroll,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self,
        params: dict,
        credentials: dict,
        allow_env_narrowing: bool = True,
    ) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        env = _resolve_environment(params, credentials, allow_env_narrowing)
        base = LIVE_BASE if env == LIVE else DEMO_BASE
        http = self._http_factory(base)
        return http, {
            "Authorization": f"Bearer {token}",
            "X-Gusto-API-Version": API_VERSION,
            "Accept": "application/json",
        }

    # -- Me / companies -------------------------------------------------------

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        me = http.get_json("/me", headers=h)
        return {"user": _strip_user(me)}

    def _list_companies(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        me = http.get_json("/me", headers=h)
        roles = me.get("roles", {}) or {}
        payroll_admin = roles.get("payroll_admin", {}) or {}
        companies = payroll_admin.get("companies", []) or []
        return {"companies": [_strip_company(c) for c in companies]}

    def _get_company(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        c = http.get_json(f"/companies/{company_uuid}", headers=h)
        return {"company": _strip_company(c)}

    # -- Employees ------------------------------------------------------------

    def _list_employees(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("terminated") is not None:
            query["terminated"] = "true" if params["terminated"] else "false"
        if params.get("page"):
            query["page"] = str(params["page"])
        if params.get("per"):
            query["per"] = str(_clamp(params["per"], 1, 100))
        query.update(_query(params, _EMPLOYEE_FILTERS))
        employees = http.get_json(
            f"/companies/{company_uuid}/employees", params=query, headers=h
        )
        return {"employees": [_strip_employee(e) for e in employees]}

    def _get_employee(self, params: dict, credentials: dict) -> dict:
        employee_uuid = _seg(params, "employee_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["include"])
        e = http.get_json(f"/employees/{employee_uuid}", params=query, headers=h)
        return {"employee": _strip_employee(e)}

    # -- Payrolls -------------------------------------------------------------

    def _list_payrolls(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("start_date"):
            query["start_date"] = params["start_date"]
        if params.get("end_date"):
            query["end_date"] = params["end_date"]
        if params.get("processed") is not None:
            query["processed"] = "true" if params["processed"] else "false"
        if params.get("page"):
            query["page"] = str(params["page"])
        if params.get("per"):
            query["per"] = str(_clamp(params["per"], 1, 100))
        query.update(_query(params, _PAYROLL_FILTERS))
        payrolls = http.get_json(
            f"/companies/{company_uuid}/payrolls", params=query, headers=h
        )
        return {"payrolls": [_strip_payroll(p) for p in payrolls]}

    def _get_payroll(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        payroll_uuid = _seg(params, "payroll_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["include", "sort_by", "page", "per"])
        p = http.get_json(
            f"/companies/{company_uuid}/payrolls/{payroll_uuid}",
            params=query,
            headers=h,
        )
        return {"payroll": _strip_payroll(p)}

    # -- Pay schedules --------------------------------------------------------

    def _list_pay_schedules(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["page", "per"])
        schedules = http.get_json(
            f"/companies/{company_uuid}/pay_schedules", params=query, headers=h
        )
        return {"pay_schedules": [_strip_pay_schedule(s) for s in schedules]}

    # -- Time off -------------------------------------------------------------

    def _list_time_off_requests(self, params: dict, credentials: dict) -> dict:
        company_uuid = _optional_seg(params, "company_uuid")
        employee_uuid = _optional_seg(params, "employee_uuid")
        if not company_uuid and not employee_uuid:
            raise ExecutionError(
                BAD_REQUEST, "company_uuid or employee_uuid is required"
            )
        http, h = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("status"):
            query["status"] = params["status"]
        if params.get("request_type"):
            query["request_type"] = params["request_type"]
        if params.get("start_date"):
            query["start_date"] = params["start_date"]
        if params.get("end_date"):
            query["end_date"] = params["end_date"]
        path = (
            f"/employees/{employee_uuid}/time_off_requests"
            if employee_uuid
            else f"/companies/{company_uuid}/time_off_requests"
        )
        requests_ = http.get_json(path, params=query, headers=h)
        return {
            "time_off_requests": [_strip_time_off(r) for r in requests_],
        }

    def _create_time_off_request(self, params: dict, credentials: dict) -> dict:
        employee_uuid = _seg(params, "employee_uuid")
        request_type = _required(params, "request_type")  # vacation | sick
        if request_type not in ("vacation", "sick"):
            raise ExecutionError(
                BAD_REQUEST, "request_type must be 'vacation' or 'sick'"
            )
        days = _required(params, "days")
        if not isinstance(days, dict) or not days:
            raise ExecutionError(
                BAD_REQUEST,
                "days must be a non-empty object mapping YYYY-MM-DD to hours",
            )

        body: dict[str, Any] = {
            "request_type": request_type,
            "days": {date: str(hours) for date, hours in days.items()},
        }
        if params.get("status"):
            body["status"] = params["status"]
        if params.get("employee_note"):
            body["employee_note"] = params["employee_note"]

        http, h = self._http(params, credentials)
        resp = http.post(
            f"/employees/{employee_uuid}/time_off_requests",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"time_off_request": _strip_time_off(resp)}

    # -- Pay periods ----------------------------------------------------------

    def _list_pay_periods(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("start_date"):
            query["start_date"] = params["start_date"]
        if params.get("end_date"):
            query["end_date"] = params["end_date"]
        query.update(_query(params, ["payroll_types"]))
        periods = http.get_json(
            f"/companies/{company_uuid}/pay_periods", params=query, headers=h
        )
        return {"pay_periods": [_strip_pay_period(p) for p in periods]}

    # -- Jobs / compensations -------------------------------------------------

    def _list_employee_jobs(self, params: dict, credentials: dict) -> dict:
        employee_uuid = _seg(params, "employee_uuid")
        http, h = self._http(params, credentials)
        jobs = http.get_json(f"/employees/{employee_uuid}/jobs", headers=h)
        return {"jobs": [_strip_job(j) for j in jobs]}

    def _get_employee_compensations(self, params: dict, credentials: dict) -> dict:
        job_uuid = _seg(params, "job_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["include", "page", "per"])
        comps = http.get_json(
            f"/jobs/{job_uuid}/compensations", params=query, headers=h
        )
        return {"compensations": [_strip_compensation(c) for c in comps]}

    # -- Locations ------------------------------------------------------------

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["page", "per"])
        locations = http.get_json(
            f"/companies/{company_uuid}/locations", params=query, headers=h
        )
        return {"locations": [_strip_location(loc) for loc in locations]}

    # -- Benefits -------------------------------------------------------------

    def _list_company_benefits(self, params: dict, credentials: dict) -> dict:
        company_uuid = _seg(params, "company_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["active", "enrollment_count", "benefit_type"])
        benefits = http.get_json(
            f"/companies/{company_uuid}/company_benefits", params=query, headers=h
        )
        return {"company_benefits": [_strip_company_benefit(b) for b in benefits]}

    def _list_employee_benefits(self, params: dict, credentials: dict) -> dict:
        employee_uuid = _seg(params, "employee_uuid")
        http, h = self._http(params, credentials)
        query = _query(params, ["include", "page", "per"])
        benefits = http.get_json(
            f"/employees/{employee_uuid}/employee_benefits", params=query, headers=h
        )
        return {"employee_benefits": [_strip_employee_benefit(b) for b in benefits]}

    # -- Payroll mutations ----------------------------------------------------

    def _run_payroll(self, params: dict, credentials: dict) -> dict:
        """Calculate then submit a payroll.

        Gusto requires two sequential PUTs: ``:calculate`` followed by
        ``:submit``. We surface the submit response (which carries the
        processed flag and totals) — calculate failures still abort.

        Every leg carries a dedup token so a replayed request cannot run the
        payroll twice. The two legs derive distinct keys from the same caller
        token: reusing one key across both would let a provider that dedupes
        by key alone collapse the submit into the calculate.
        """
        _require_confirm(params)
        company_uuid = _seg(params, "company_uuid")
        payroll_uuid = _seg(params, "payroll_uuid")
        key = _idempotency_key(params)
        http, h = self._http(params, credentials, allow_env_narrowing=False)
        post_headers = {**h, "Content-Type": "application/json"}
        # Calculate first; Gusto returns 200/202 with the calculated payroll
        # body. We don't inspect it — the submit call is the keystone.
        http.request(
            "PUT",
            f"/companies/{company_uuid}/payrolls/{payroll_uuid}/calculate",
            json={},
            headers={**post_headers, IDEMPOTENCY_HEADER: f"{key}-calculate"},
        )
        resp = http.request(
            "PUT",
            f"/companies/{company_uuid}/payrolls/{payroll_uuid}/submit",
            json={},
            headers={**post_headers, IDEMPOTENCY_HEADER: f"{key}-submit"},
        ).json()
        return {"payroll": _strip_payroll(resp)}

    def _cancel_payroll(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params)
        company_uuid = _seg(params, "company_uuid")
        payroll_uuid = _seg(params, "payroll_uuid")
        key = _idempotency_key(params)
        http, h = self._http(params, credentials, allow_env_narrowing=False)
        resp = http.request(
            "PUT",
            f"/companies/{company_uuid}/payrolls/{payroll_uuid}/cancel",
            json={},
            headers={
                **h,
                "Content-Type": "application/json",
                IDEMPOTENCY_HEADER: f"{key}-cancel",
            },
        ).json()
        return {"payroll": _strip_payroll(resp)}

    def _prepare_payroll(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        p = _seg(params, "payroll_uuid")
        body: dict[str, Any] = {}
        employees = _uuid_list(params, "employee_uuids")
        if employees:
            body["employee_uuids"] = employees
        payroll = self._send(
            "PUT",
            f"/companies/{c}/payrolls/{p}/prepare",
            params,
            credentials,
            _query(params, ["sort_by", "page", "per"]),
            body=body,
        )
        return {"payroll": _strip_payroll(payroll or {})}

    def _update_payroll(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        p = _seg(params, "payroll_uuid")
        compensations = _object_list(
            params, "employee_compensations", ["employee_uuid"]
        )
        if len(compensations) > _MAX_PAYROLL_COMPENSATIONS:
            raise ExecutionError(
                BAD_REQUEST,
                f"at most {_MAX_PAYROLL_COMPENSATIONS} employee_compensations per update",
            )
        body = {
            "employee_compensations": compensations,
            **_body(params, _PAYROLL_UPDATE_FIELDS),
        }
        payroll = self._send(
            "PUT", f"/companies/{c}/payrolls/{p}", params, credentials, body=body
        )
        return {"payroll": _strip_payroll(payroll or {})}

    # -- Request plumbing for path-addressed resources ---------------------------

    def _send(
        self,
        method: str,
        path: str,
        params: dict,
        credentials: dict,
        query: dict | None = None,
        body: dict | None = None,
        idempotency_key: str | None = None,
        allow_env_narrowing: bool | None = None,
        retry: bool = True,
    ) -> Any:
        if allow_env_narrowing is None:
            allow_env_narrowing = method == "GET"
        http, h = self._http(params, credentials, allow_env_narrowing)
        if not retry:
            http.max_retries = 0
        if idempotency_key:
            h = {**h, IDEMPOTENCY_HEADER: idempotency_key}
        kwargs: dict[str, Any] = {"headers": h}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**h, "Content-Type": "application/json"}
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else None

    # -- Company profile ------------------------------------------------------

    def _get_token_info(self, params: dict, credentials: dict) -> dict:
        return {"token_info": self._send("GET", "/token_info", params, credentials)}

    def _list_company_admins(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        query = _query(params, ["page", "per"])
        admins = self._send("GET", f"/companies/{c}/admins", params, credentials, query)
        return {"admins": admins or []}

    def _list_company_custom_fields(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        query = _query(params, ["page", "per"])
        resp = self._send(
            "GET", f"/companies/{c}/custom_fields", params, credentials, query
        )
        return {"custom_fields": (resp or {}).get("custom_fields", [])}

    def _list_company_notifications(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        query = _query(params, ["status", "page", "per"])
        notifications = self._send(
            "GET", f"/companies/{c}/notifications", params, credentials, query
        )
        return {"notifications": notifications or []}

    def _update_company(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        contractor_only = _required(params, "contractor_only")
        if contractor_only is not False:
            raise ExecutionError(
                BAD_REQUEST, "contractor_only can only be changed from true to false"
            )
        company = self._send(
            "PUT",
            f"/companies/{c}",
            params,
            credentials,
            body={"contractor_only": False},
        )
        return {"company": _strip_company(company or {})}

    def _get_location(self, params: dict, credentials: dict) -> dict:
        loc = _seg(params, "location_uuid")
        return {"location": self._send("GET", f"/locations/{loc}", params, credentials)}

    def _list_location_minimum_wages(self, params: dict, credentials: dict) -> dict:
        loc = _seg(params, "location_uuid")
        query = _query(params, ["effective_date"])
        wages = self._send(
            "GET", f"/locations/{loc}/minimum_wages", params, credentials, query
        )
        return {"minimum_wages": wages or []}

    def _create_location(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(params, _LOCATION_FIELDS, required=_LOCATION_REQUIRED)
        location = self._send(
            "POST", f"/companies/{c}/locations", params, credentials, body=body
        )
        return {"location": location}

    def _update_location(self, params: dict, credentials: dict) -> dict:
        loc = _seg(params, "location_uuid")
        body = _body(params, ["version", *_LOCATION_FIELDS], required=["version"])
        location = self._send(
            "PUT", f"/locations/{loc}", params, credentials, body=body
        )
        return {"location": location}

    # -- Departments ----------------------------------------------------------

    def _list_departments(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        departments = self._send(
            "GET", f"/companies/{c}/departments", params, credentials
        )
        return {"departments": departments or []}

    def _get_department(self, params: dict, credentials: dict) -> dict:
        d = _seg(params, "department_uuid")
        department = self._send("GET", f"/departments/{d}", params, credentials)
        return {"department": department}

    def _create_department(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(params, ["title"], required=["title"])
        department = self._send(
            "POST", f"/companies/{c}/departments", params, credentials, body=body
        )
        return {"department": department}

    def _update_department(self, params: dict, credentials: dict) -> dict:
        d = _seg(params, "department_uuid")
        body = _body(params, ["version", "title"], required=["version", "title"])
        department = self._send(
            "PUT", f"/departments/{d}", params, credentials, body=body
        )
        return {"department": department}

    def _delete_department(self, params: dict, credentials: dict) -> dict:
        d = _seg(params, "department_uuid")
        self._send("DELETE", f"/departments/{d}", params, credentials)
        return {"deleted": True, "department_uuid": params["department_uuid"]}

    def _add_department_people(self, params: dict, credentials: dict) -> dict:
        return self._change_department_people("add", params, credentials)

    def _remove_department_people(self, params: dict, credentials: dict) -> dict:
        return self._change_department_people("remove", params, credentials)

    def _change_department_people(
        self, action: str, params: dict, credentials: dict
    ) -> dict:
        d = _seg(params, "department_uuid")
        body: dict[str, Any] = {"version": _required(params, "version")}
        employees = _uuid_list(params, "employee_uuids")
        contractors = _uuid_list(params, "contractor_uuids")
        if not employees and not contractors:
            raise ExecutionError(
                BAD_REQUEST, "employee_uuids or contractor_uuids is required"
            )
        if employees:
            body["employees"] = [{"uuid": u} for u in employees]
        if contractors:
            body["contractors"] = [{"uuid": u} for u in contractors]
        department = self._send(
            "PUT", f"/departments/{d}/{action}", params, credentials, body=body
        )
        return {"department": department}

    # -- Pay schedules (extended) ---------------------------------------------

    def _get_pay_schedule(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        s = _seg(params, "pay_schedule_uuid")
        schedule = self._send(
            "GET", f"/companies/{c}/pay_schedules/{s}", params, credentials
        )
        return {"pay_schedule": schedule}

    def _get_pay_schedule_assignments(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        assignments = self._send(
            "GET", f"/companies/{c}/pay_schedules/assignments", params, credentials
        )
        return {"assignments": assignments}

    def _list_termination_pay_periods(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        periods = self._send(
            "GET",
            f"/companies/{c}/pay_periods/unprocessed_termination_pay_periods",
            params,
            credentials,
        )
        return {"pay_periods": periods or []}

    # -- Earning types --------------------------------------------------------

    def _list_earning_types(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        resp = self._send("GET", f"/companies/{c}/earning_types", params, credentials)
        resp = resp or {}
        return {
            "earning_types": {
                "default": resp.get("default", []),
                "custom": resp.get("custom", []),
            }
        }

    def _create_earning_type(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(params, _EARNING_TYPE_FIELDS, required=["name"])
        earning_type = self._send(
            "POST", f"/companies/{c}/earning_types", params, credentials, body=body
        )
        return {"earning_type": earning_type}

    def _update_earning_type(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        e = _seg(params, "earning_type_uuid")
        body = _body(params, ["name", "included_in_overtime_pay"])
        earning_type = self._send(
            "PUT", f"/companies/{c}/earning_types/{e}", params, credentials, body=body
        )
        return {"earning_type": earning_type}

    def _deactivate_earning_type(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        e = _seg(params, "earning_type_uuid")
        self._send("DELETE", f"/companies/{c}/earning_types/{e}", params, credentials)
        return {"deactivated": True, "earning_type_uuid": params["earning_type_uuid"]}

    # -- Contractor payments / payroll helpers --------------------------------

    def _list_contractor_payments(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        _required(params, "start_date")
        _required(params, "end_date")
        query = _query(
            params,
            [
                "start_date",
                "end_date",
                "contractor_uuid",
                "group_by_date",
                "page",
                "per",
            ],
        )
        payments = self._send(
            "GET", f"/companies/{c}/contractor_payments", params, credentials, query
        )
        return {"contractor_payments": payments}

    def _get_contractor_payment(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        p = _seg(params, "contractor_payment_uuid")
        payment = self._send(
            "GET", f"/companies/{c}/contractor_payments/{p}", params, credentials
        )
        return {"contractor_payment": payment}

    def _calculate_accruing_time_off_hours(
        self, params: dict, credentials: dict
    ) -> dict:
        p = _seg(params, "payroll_uuid")
        e = _seg(params, "employee_uuid")
        body = {
            k: str(params[k]) for k in _ACCRUAL_HOUR_FIELDS if params.get(k) is not None
        }
        accruals = self._send(
            "POST",
            f"/payrolls/{p}/employees/{e}/calculate_accruing_time_off_hours",
            params,
            credentials,
            body=body,
            allow_env_narrowing=True,
        )
        return {"accruing_time_off_hours": accruals}

    # -- Employee profile (extended) ------------------------------------------

    def _list_employee_custom_fields(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        query = _query(params, ["page", "per"])
        resp = self._send(
            "GET", f"/employees/{e}/custom_fields", params, credentials, query
        )
        return {"custom_fields": (resp or {}).get("custom_fields", [])}

    def _list_employee_home_addresses(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        addresses = self._send(
            "GET", f"/employees/{e}/home_addresses", params, credentials
        )
        return {"home_addresses": addresses or []}

    def _get_home_address(self, params: dict, credentials: dict) -> dict:
        a = _seg(params, "home_address_uuid")
        address = self._send("GET", f"/home_addresses/{a}", params, credentials)
        return {"home_address": address}

    def _list_employee_work_addresses(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        addresses = self._send(
            "GET", f"/employees/{e}/work_addresses", params, credentials
        )
        return {"work_addresses": addresses or []}

    def _get_work_address(self, params: dict, credentials: dict) -> dict:
        a = _seg(params, "work_address_uuid")
        address = self._send("GET", f"/work_addresses/{a}", params, credentials)
        return {"work_address": address}

    # -- Employee writes ------------------------------------------------------

    def _create_employee(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(params, _NEW_EMPLOYEE_FIELDS, required=["first_name", "last_name"])
        if body.get("self_onboarding") and not body.get("email"):
            raise ExecutionError(BAD_REQUEST, "email is required when self_onboarding")
        employee = self._send(
            "POST", f"/companies/{c}/employees", params, credentials, body=body
        )
        return {"employee": _strip_employee(employee or {})}

    def _update_employee(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(params, ["version", *_EMPLOYEE_FIELDS], required=["version"])
        employee = self._send("PUT", f"/employees/{e}", params, credentials, body=body)
        return {"employee": _strip_employee(employee or {})}

    def _delete_employee(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        self._send("DELETE", f"/employees/{e}", params, credentials)
        return {"deleted": True, "employee_uuid": params["employee_uuid"]}

    def _create_home_address(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(params, _HOME_ADDRESS_FIELDS, required=_HOME_ADDRESS_REQUIRED)
        address = self._send(
            "POST", f"/employees/{e}/home_addresses", params, credentials, body=body
        )
        return {"home_address": address}

    def _update_home_address(self, params: dict, credentials: dict) -> dict:
        a = _seg(params, "home_address_uuid")
        body = _body(params, ["version", *_HOME_ADDRESS_FIELDS], required=["version"])
        address = self._send(
            "PUT", f"/home_addresses/{a}", params, credentials, body=body
        )
        return {"home_address": address}

    def _delete_home_address(self, params: dict, credentials: dict) -> dict:
        a = _seg(params, "home_address_uuid")
        self._send("DELETE", f"/home_addresses/{a}", params, credentials)
        return {"deleted": True, "home_address_uuid": params["home_address_uuid"]}

    def _create_work_address(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(params, _WORK_ADDRESS_FIELDS, required=["location_uuid"])
        address = self._send(
            "POST", f"/employees/{e}/work_addresses", params, credentials, body=body
        )
        return {"work_address": address}

    def _update_work_address(self, params: dict, credentials: dict) -> dict:
        a = _seg(params, "work_address_uuid")
        body = _body(params, ["version", *_WORK_ADDRESS_FIELDS], required=["version"])
        address = self._send(
            "PUT", f"/work_addresses/{a}", params, credentials, body=body
        )
        return {"work_address": address}

    def _delete_work_address(self, params: dict, credentials: dict) -> dict:
        a = _seg(params, "work_address_uuid")
        self._send("DELETE", f"/work_addresses/{a}", params, credentials)
        return {"deleted": True, "work_address_uuid": params["work_address_uuid"]}

    # -- Employment: terminations, rehires, history ---------------------------

    def _list_employee_terminations(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        terminations = self._send(
            "GET", f"/employees/{e}/terminations", params, credentials
        )
        return {"terminations": terminations or []}

    def _get_employee_termination(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        termination = self._send("GET", f"/terminations/{e}", params, credentials)
        return {"termination": termination}

    def _create_employee_termination(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(params, _TERMINATION_FIELDS, required=["effective_date"])
        termination = self._send(
            "POST", f"/employees/{e}/terminations", params, credentials, body=body
        )
        return {"termination": termination}

    def _update_employee_termination(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(
            params,
            ["version", *_TERMINATION_FIELDS],
            required=["version", "effective_date"],
        )
        termination = self._send(
            "PUT", f"/terminations/{e}", params, credentials, body=body
        )
        return {"termination": termination}

    def _delete_employee_termination(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        self._send("DELETE", f"/employees/{e}/terminations", params, credentials)
        return {"deleted": True, "employee_uuid": params["employee_uuid"]}

    def _get_employee_rehire(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        return {
            "rehire": self._send("GET", f"/employees/{e}/rehire", params, credentials)
        }

    def _create_employee_rehire(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(params, _REHIRE_FIELDS, required=_REHIRE_REQUIRED)
        rehire = self._send(
            "POST", f"/employees/{e}/rehire", params, credentials, body=body
        )
        return {"rehire": rehire}

    def _update_employee_rehire(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(
            params,
            ["version", *_REHIRE_FIELDS],
            required=["version", *_REHIRE_REQUIRED],
        )
        rehire = self._send(
            "PUT", f"/employees/{e}/rehire", params, credentials, body=body
        )
        return {"rehire": rehire}

    def _delete_employee_rehire(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        self._send("DELETE", f"/employees/{e}/rehire", params, credentials)
        return {"deleted": True, "employee_uuid": params["employee_uuid"]}

    def _get_employment_history(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        history = self._send(
            "GET", f"/employees/{e}/employment_history", params, credentials
        )
        return {"employment_history": history or []}

    # -- Compensations (extended) ---------------------------------------------

    def _get_compensation(self, params: dict, credentials: dict) -> dict:
        comp = _seg(params, "compensation_uuid")
        compensation = self._send("GET", f"/compensations/{comp}", params, credentials)
        return {"compensation": compensation}

    def _create_compensation(self, params: dict, credentials: dict) -> dict:
        j = _seg(params, "job_uuid")
        body = _compensation_body(params, _COMPENSATION_REQUIRED)
        compensation = self._send(
            "POST", f"/jobs/{j}/compensations", params, credentials, body=body
        )
        return {"compensation": compensation}

    def _update_compensation(self, params: dict, credentials: dict) -> dict:
        comp = _seg(params, "compensation_uuid")
        body = {
            "version": _required(params, "version"),
            **_compensation_body(params, []),
        }
        compensation = self._send(
            "PUT", f"/compensations/{comp}", params, credentials, body=body
        )
        return {"compensation": compensation}

    def _delete_compensation(self, params: dict, credentials: dict) -> dict:
        comp = _seg(params, "compensation_uuid")
        self._send("DELETE", f"/compensations/{comp}", params, credentials)
        return {"deleted": True, "compensation_uuid": params["compensation_uuid"]}

    # -- Benefits catalog -----------------------------------------------------

    def _list_supported_benefits(self, params: dict, credentials: dict) -> dict:
        return {"benefits": self._send("GET", "/benefits", params, credentials) or []}

    def _get_supported_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "benefit_type")
        return {"benefit": self._send("GET", f"/benefits/{b}", params, credentials)}

    def _get_benefit_requirements(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "benefit_type")
        requirements = self._send(
            "GET", f"/benefits/{b}/requirements", params, credentials
        )
        return {"requirements": requirements}

    # -- Company benefits (extended) ------------------------------------------

    def _get_company_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "company_benefit_uuid")
        query = _query(params, ["with_employee_benefits", "include"])
        benefit = self._send(
            "GET", f"/company_benefits/{b}", params, credentials, query
        )
        return {"company_benefit": benefit}

    def _get_company_benefit_summary(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "company_benefit_uuid")
        query = _query(params, ["start_date", "end_date", "detailed"])
        summary = self._send(
            "GET", f"/company_benefits/{b}/summary", params, credentials, query
        )
        return {"summary": summary}

    def _list_contribution_exclusions(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "company_benefit_uuid")
        exclusions = self._send(
            "GET", f"/company_benefits/{b}/contribution_exclusions", params, credentials
        )
        return {"contribution_exclusions": exclusions or []}

    def _create_company_benefit(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(
            params, ["benefit_type", *_COMPANY_BENEFIT_FIELDS], required=["description"]
        )
        benefit = self._send(
            "POST", f"/companies/{c}/company_benefits", params, credentials, body=body
        )
        return {"company_benefit": benefit}

    def _update_company_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "company_benefit_uuid")
        body = _body(
            params, ["version", *_COMPANY_BENEFIT_FIELDS], required=["version"]
        )
        benefit = self._send(
            "PUT", f"/company_benefits/{b}", params, credentials, body=body
        )
        return {"company_benefit": benefit}

    def _delete_company_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "company_benefit_uuid")
        self._send("DELETE", f"/company_benefits/{b}", params, credentials)
        return {
            "deleted": True,
            "company_benefit_uuid": params["company_benefit_uuid"],
        }

    def _update_contribution_exclusions(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "company_benefit_uuid")
        exclusions = _object_list(
            params,
            "contribution_exclusions",
            ["contribution_uuid", "contribution_type", "excluded"],
        )
        body = {
            "contribution_exclusions": [
                {
                    "contribution_uuid": x["contribution_uuid"],
                    "contribution_type": x["contribution_type"],
                    "excluded": x["excluded"],
                }
                for x in exclusions
            ]
        }
        updated = self._send(
            "PUT",
            f"/company_benefits/{b}/contribution_exclusions",
            params,
            credentials,
            body=body,
        )
        return {"contribution_exclusions": updated or []}

    def _update_company_benefit_employee_benefits(
        self, params: dict, credentials: dict
    ) -> dict:
        b = _seg(params, "company_benefit_uuid")
        enrollments = _object_list(params, "employee_benefits", ["employee_uuid"])
        benefits = self._send(
            "PUT",
            f"/company_benefits/{b}/employee_benefits",
            params,
            credentials,
            body={"employee_benefits": enrollments},
        )
        return {"employee_benefits": benefits or []}

    # -- Employee benefits (extended) -----------------------------------------

    def _list_company_benefit_employee_benefits(
        self, params: dict, credentials: dict
    ) -> dict:
        b = _seg(params, "company_benefit_uuid")
        query = _query(params, ["page", "per"])
        benefits = self._send(
            "GET",
            f"/company_benefits/{b}/employee_benefits",
            params,
            credentials,
            query,
        )
        return {"employee_benefits": benefits or []}

    def _get_employee_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "employee_benefit_uuid")
        benefit = self._send("GET", f"/employee_benefits/{b}", params, credentials)
        return {"employee_benefit": benefit}

    def _list_employee_ytd_benefit_amounts(
        self, params: dict, credentials: dict
    ) -> dict:
        e = _seg(params, "employee_uuid")
        query = _query(params, ["tax_year"])
        amounts = self._send(
            "GET",
            f"/employees/{e}/ytd_benefit_amounts_from_different_company",
            params,
            credentials,
            query,
        )
        return {"ytd_benefit_amounts": amounts or []}

    def _create_employee_benefit(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(
            params,
            ["company_benefit_uuid", *_EMPLOYEE_BENEFIT_FIELDS],
            required=["company_benefit_uuid"],
        )
        benefit = self._send(
            "POST", f"/employees/{e}/employee_benefits", params, credentials, body=body
        )
        return {"employee_benefit": benefit}

    def _update_employee_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "employee_benefit_uuid")
        body = _body(
            params, ["version", *_EMPLOYEE_BENEFIT_FIELDS], required=["version"]
        )
        benefit = self._send(
            "PUT", f"/employee_benefits/{b}", params, credentials, body=body
        )
        return {"employee_benefit": benefit}

    def _delete_employee_benefit(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "employee_benefit_uuid")
        self._send("DELETE", f"/employee_benefits/{b}", params, credentials)
        return {
            "deleted": True,
            "employee_benefit_uuid": params["employee_benefit_uuid"],
        }

    def _create_employee_ytd_benefit_amount(
        self, params: dict, credentials: dict
    ) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(params, _YTD_BENEFIT_FIELDS, required=_YTD_BENEFIT_FIELDS)
        self._send(
            "POST",
            f"/employees/{e}/ytd_benefit_amounts_from_different_company",
            params,
            credentials,
            body=body,
        )
        return {"saved": True, "employee_uuid": params["employee_uuid"], **body}

    def _create_section603_status(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        body = _body(
            params,
            ["effective_year", "is_high_earner"],
            required=["effective_year", "is_high_earner"],
        )
        status = self._send(
            "POST",
            f"/employees/{e}/section603_high_earner_statuses",
            params,
            credentials,
            body=body,
        )
        return {"section603_status": status}

    def _update_section603_status(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        year = _seg(params, "effective_year")
        body = _body(params, ["is_high_earner"], required=["is_high_earner"])
        status = self._send(
            "PATCH",
            f"/employees/{e}/section603_high_earner_statuses/{year}",
            params,
            credentials,
            body=body,
        )
        return {"section603_status": status}

    def _list_section603_statuses(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        statuses = self._send(
            "GET",
            f"/employees/{e}/section603_high_earner_statuses",
            params,
            credentials,
        )
        return {"section603_statuses": statuses or []}

    def _get_section603_status(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        year = _seg(params, "effective_year")
        status = self._send(
            "GET",
            f"/employees/{e}/section603_high_earner_statuses/{year}",
            params,
            credentials,
        )
        return {"section603_status": status}

    # -- Garnishments ---------------------------------------------------------

    def _list_employee_garnishments(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        query = _query(params, ["page", "per"])
        garnishments = self._send(
            "GET", f"/employees/{e}/garnishments", params, credentials, query
        )
        return {"garnishments": garnishments or []}

    def _get_garnishment(self, params: dict, credentials: dict) -> dict:
        g = _seg(params, "garnishment_uuid")
        garnishment = self._send("GET", f"/garnishments/{g}", params, credentials)
        return {"garnishment": garnishment}

    def _get_child_support_data(self, params: dict, credentials: dict) -> dict:
        data = self._send("GET", "/garnishments/child_support", params, credentials)
        return {"agencies": (data or {}).get("agencies", [])}

    def _create_garnishment(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        key = _idempotency_key(params)
        body = _body(params, _GARNISHMENT_FIELDS, required=["amount", "court_ordered"])
        if body.get("garnishment_type") == "child_support" and not body.get(
            "child_support"
        ):
            raise ExecutionError(
                BAD_REQUEST, "child_support details are required for child support"
            )
        garnishment = self._send(
            "POST",
            f"/employees/{e}/garnishments",
            params,
            credentials,
            body=body,
            idempotency_key=key,
            retry=False,
        )
        return {"garnishment": garnishment}

    def _update_garnishment(self, params: dict, credentials: dict) -> dict:
        g = _seg(params, "garnishment_uuid")
        body = _body(params, ["version", *_GARNISHMENT_FIELDS], required=["version"])
        garnishment = self._send(
            "PUT", f"/garnishments/{g}", params, credentials, body=body
        )
        return {"garnishment": garnishment}

    # -- Salary estimates -----------------------------------------------------

    def _get_salary_estimate(self, params: dict, credentials: dict) -> dict:
        s = _seg(params, "salary_estimate_uuid")
        estimate = self._send("GET", f"/salary_estimates/{s}", params, credentials)
        return {"salary_estimate": estimate}

    def _create_salary_estimate(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        estimate = self._send(
            "POST",
            f"/employees/{e}/salary_estimates",
            params,
            credentials,
            body=_salary_estimate_body(params),
        )
        return {"salary_estimate": estimate}

    def _update_salary_estimate(self, params: dict, credentials: dict) -> dict:
        s = _seg(params, "salary_estimate_uuid")
        estimate = self._send(
            "PUT",
            f"/salary_estimates/{s}",
            params,
            credentials,
            body=_salary_estimate_body(params),
        )
        return {"salary_estimate": estimate}

    def _accept_salary_estimate(self, params: dict, credentials: dict) -> dict:
        s = _seg(params, "salary_estimate_uuid")
        body = {"employee_job_uuid": _required(params, "employee_job_uuid")}
        estimate = self._send(
            "POST", f"/salary_estimates/{s}/accept", params, credentials, body=body
        )
        return {"salary_estimate": estimate}

    # -- Recurring reimbursements ---------------------------------------------

    def _list_recurring_reimbursements(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        query = _query(params, ["page", "per"])
        reimbursements = self._send(
            "GET",
            f"/employees/{e}/recurring_reimbursements",
            params,
            credentials,
            query,
        )
        return {"recurring_reimbursements": reimbursements or []}

    def _get_recurring_reimbursement(self, params: dict, credentials: dict) -> dict:
        r = _seg(params, "recurring_reimbursement_uuid")
        reimbursement = self._send(
            "GET", f"/recurring_reimbursements/{r}", params, credentials
        )
        return {"recurring_reimbursement": reimbursement}

    def _create_recurring_reimbursement(self, params: dict, credentials: dict) -> dict:
        e = _seg(params, "employee_uuid")
        key = _idempotency_key(params)
        body = _body(
            params, ["description", "amount"], required=["description", "amount"]
        )
        reimbursement = self._send(
            "POST",
            f"/employees/{e}/recurring_reimbursements",
            params,
            credentials,
            body=body,
            idempotency_key=key,
            retry=False,
        )
        return {"recurring_reimbursement": reimbursement}

    def _update_recurring_reimbursement(self, params: dict, credentials: dict) -> dict:
        r = _seg(params, "recurring_reimbursement_uuid")
        body = _body(params, ["version", "description", "amount"], required=["version"])
        reimbursement = self._send(
            "PUT", f"/recurring_reimbursements/{r}", params, credentials, body=body
        )
        return {"recurring_reimbursement": reimbursement}

    def _delete_recurring_reimbursement(self, params: dict, credentials: dict) -> dict:
        r = _seg(params, "recurring_reimbursement_uuid")
        self._send("DELETE", f"/recurring_reimbursements/{r}", params, credentials)
        return {
            "deleted": True,
            "recurring_reimbursement_uuid": params["recurring_reimbursement_uuid"],
        }

    # -- Contractors ----------------------------------------------------------

    def _list_contractors(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        query = _query(
            params,
            [
                "search_term",
                "sort_by",
                "onboarded",
                "onboarded_active",
                "terminated",
                "terminated_today",
                "include",
                "page",
                "per",
            ],
        )
        contractors = self._send(
            "GET", f"/companies/{c}/contractors", params, credentials, query
        )
        return {"contractors": contractors or []}

    def _get_contractor(self, params: dict, credentials: dict) -> dict:
        k = _seg(params, "contractor_uuid")
        query = _query(params, ["include"])
        contractor = self._send("GET", f"/contractors/{k}", params, credentials, query)
        return {"contractor": contractor}

    def _create_contractor(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(
            params, _CONTRACTOR_FIELDS, required=["type", "wage_type", "start_date"]
        )
        _check_contractor(body)
        contractor = self._send(
            "POST", f"/companies/{c}/contractors", params, credentials, body=body
        )
        return {"contractor": contractor}

    def _update_contractor(self, params: dict, credentials: dict) -> dict:
        k = _seg(params, "contractor_uuid")
        body = _body(params, ["version", *_CONTRACTOR_FIELDS], required=["version"])
        contractor = self._send(
            "PUT", f"/contractors/{k}", params, credentials, body=body
        )
        return {"contractor": contractor}

    # -- Time off policies and activity ---------------------------------------

    def _list_time_off_policies(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        policies = self._send(
            "GET", f"/companies/{c}/time_off_policies", params, credentials
        )
        return {"time_off_policies": policies or []}

    def _get_time_off_policy(self, params: dict, credentials: dict) -> dict:
        t = _seg(params, "time_off_policy_uuid")
        policy = self._send("GET", f"/time_off_policies/{t}", params, credentials)
        return {"time_off_policy": policy}

    def _add_time_off_policy_employees(self, params: dict, credentials: dict) -> dict:
        t = _seg(params, "time_off_policy_uuid")
        employees = _required(params, "employees")
        if not isinstance(employees, list) or not all(
            isinstance(e, dict) and e.get("uuid") for e in employees
        ):
            raise ExecutionError(
                BAD_REQUEST, "employees must be a list of objects with a uuid"
            )
        body = {
            "employees": [
                {k: e[k] for k in ("uuid", "balance") if e.get(k) is not None}
                for e in employees
            ]
        }
        policy = self._send(
            "PUT",
            f"/time_off_policies/{t}/add_employees",
            params,
            credentials,
            body=body,
        )
        return {"time_off_policy": policy}

    def _list_employee_time_off_activities(
        self, params: dict, credentials: dict
    ) -> dict:
        e = _seg(params, "employee_uuid")
        _required(params, "time_off_type")
        query = _query(params, ["time_off_type"])
        activities = self._send(
            "GET", f"/employees/{e}/time_off_activities", params, credentials, query
        )
        return {"time_off_activities": activities or []}

    # -- Time tracking --------------------------------------------------------

    def _list_time_sheets(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        query = _query(
            params,
            [
                "entity_uuids",
                "entity_type",
                "status",
                "sort_by",
                "sort_order",
                "before",
                "after",
                "page",
                "per",
            ],
        )
        sheets = self._send(
            "GET",
            f"/companies/{c}/time_tracking/time_sheets",
            params,
            credentials,
            query,
        )
        return {"time_sheets": sheets or []}

    def _get_time_sheet(self, params: dict, credentials: dict) -> dict:
        t = _seg(params, "time_sheet_uuid")
        sheet = self._send(
            "GET", f"/time_tracking/time_sheets/{t}", params, credentials
        )
        return {"time_sheet": sheet}

    def _create_time_sheet(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(params, _TIME_SHEET_FIELDS, required=_TIME_SHEET_REQUIRED)
        sheet = self._send(
            "POST",
            f"/companies/{c}/time_tracking/time_sheets",
            params,
            credentials,
            body=body,
        )
        return {"time_sheet": sheet}

    def _update_time_sheet(self, params: dict, credentials: dict) -> dict:
        t = _seg(params, "time_sheet_uuid")
        body = _body(params, ["version", *_TIME_SHEET_FIELDS], required=["version"])
        sheet = self._send(
            "PUT", f"/time_tracking/time_sheets/{t}", params, credentials, body=body
        )
        return {"time_sheet": sheet}

    def _delete_time_sheet(self, params: dict, credentials: dict) -> dict:
        t = _seg(params, "time_sheet_uuid")
        query = {"version": str(_required(params, "version"))}
        self._send(
            "DELETE", f"/time_tracking/time_sheets/{t}", params, credentials, query
        )
        return {"deleted": True, "time_sheet_uuid": params["time_sheet_uuid"]}

    def _create_time_sheets_batch(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(
            params,
            ["idempotency_key", "batch_action", "time_sheets"],
            required=["idempotency_key", "time_sheets"],
        )
        if not isinstance(body["time_sheets"], list) or not body["time_sheets"]:
            raise ExecutionError(BAD_REQUEST, "time_sheets must be a non-empty list")
        batch = self._send(
            "POST",
            f"/companies/{c}/time_tracking/time_sheets_batches",
            params,
            credentials,
            body=body,
        )
        return {"batch": batch}

    def _get_time_sheets_batch(self, params: dict, credentials: dict) -> dict:
        b = _seg(params, "time_sheets_batch_uuid")
        batch = self._send(
            "GET", f"/time_tracking/time_sheets_batches/{b}", params, credentials
        )
        return {"batch": batch}

    def _create_payroll_sync(self, params: dict, credentials: dict) -> dict:
        c = _seg(params, "company_uuid")
        body = _body(
            params,
            ["pay_schedule_uuid", "pay_period_start_date", "pay_period_end_date"],
            required=[
                "pay_schedule_uuid",
                "pay_period_start_date",
                "pay_period_end_date",
            ],
        )
        body["kind"] = "regular"
        sync = self._send(
            "POST",
            f"/companies/{c}/time_tracking/payroll_syncs",
            params,
            credentials,
            body=body,
        )
        return {"payroll_sync": sync}

    def _get_payroll_sync(self, params: dict, credentials: dict) -> dict:
        s = _seg(params, "payroll_sync_uuid")
        sync = self._send(
            "GET", f"/time_tracking/payroll_syncs/{s}", params, credentials
        )
        return {"payroll_sync": sync}

    # -- Reports --------------------------------------------------------------

    def _create_general_ledger_report(self, params: dict, credentials: dict) -> dict:
        p = _seg(params, "payroll_uuid")
        body = _body(
            params, ["aggregation", "integration_type"], required=["aggregation"]
        )
        if body["aggregation"] == "integration" and not body.get("integration_type"):
            raise ExecutionError(
                BAD_REQUEST, "integration_type is required for integration aggregation"
            )
        if body["aggregation"] != "integration" and body.get("integration_type"):
            raise ExecutionError(
                BAD_REQUEST,
                "integration_type is only allowed for integration aggregation",
            )
        report = self._send(
            "POST",
            f"/payrolls/{p}/reports/general_ledger",
            params,
            credentials,
            body=body,
        )
        return {"report": report}

    def _get_report(self, params: dict, credentials: dict) -> dict:
        r = _seg(params, "request_uuid")
        return {"report": self._send("GET", f"/reports/{r}", params, credentials)}


# ---- Module helpers ---------------------------------------------------------


_LOCATION_FIELDS = [
    "street_1",
    "street_2",
    "city",
    "state",
    "zip",
    "country",
    "phone_number",
    "mailing_address",
    "filing_address",
]
_LOCATION_REQUIRED = ["street_1", "city", "state", "zip", "phone_number"]
_EARNING_TYPE_FIELDS = ["name", "category", "included_in_overtime_pay"]
_ACCRUAL_HOUR_FIELDS = [
    "regular_hours_worked",
    "overtime_hours_worked",
    "double_overtime_hours_worked",
    "pto_hours_used",
    "sick_hours_used",
]
_TERMINATION_FIELDS = ["effective_date", "run_termination_payroll"]
_REHIRE_FIELDS = [
    "effective_date",
    "file_new_hire_report",
    "work_location_uuid",
    "employment_status",
    "two_percent_shareholder",
]
_REHIRE_REQUIRED = ["effective_date", "file_new_hire_report", "work_location_uuid"]
_TIME_SHEET_FIELDS = [
    "entity_uuid",
    "entity_type",
    "job_uuid",
    "time_zone",
    "shift_started_at",
    "shift_ended_at",
    "metadata",
    "entries",
]
_TIME_SHEET_REQUIRED = ["entity_uuid", "entity_type", "time_zone", "shift_started_at"]
_PAYROLL_FILTERS = [
    "processing_statuses",
    "payroll_types",
    "include_off_cycle",
    "include",
    "date_filter_by",
    "sort_order",
]
_PAYROLL_UPDATE_FIELDS = [
    "withholding_pay_period",
    "skip_regular_deductions",
    "fixed_withholding_rate",
]
_MAX_PAYROLL_COMPENSATIONS = 100
_EMPLOYEE_FILTERS = [
    "location_uuid",
    "payroll_uuid",
    "search_term",
    "sort_by",
    "include",
    "onboarded",
    "onboarded_active",
    "terminated_today",
    "uuids",
]
_EMPLOYEE_PROFILE_FIELDS = [
    "first_name",
    "middle_initial",
    "last_name",
    "preferred_first_name",
    "email",
    "work_email",
    "date_of_birth",
    "ssn",
]
_NEW_EMPLOYEE_FIELDS = [*_EMPLOYEE_PROFILE_FIELDS, "self_onboarding"]
_EMPLOYEE_FIELDS = [*_EMPLOYEE_PROFILE_FIELDS, "two_percent_shareholder"]
_HOME_ADDRESS_FIELDS = [
    "street_1",
    "street_2",
    "city",
    "state",
    "zip",
    "effective_date",
    "courtesy_withholding",
]
_HOME_ADDRESS_REQUIRED = ["street_1", "city", "state", "zip"]
_WORK_ADDRESS_FIELDS = ["location_uuid", "effective_date"]
_COMPENSATION_FIELDS = [
    "rate",
    "payment_unit",
    "flsa_status",
    "effective_date",
    "title",
    "adjust_for_minimum_wage",
]
_COMPENSATION_REQUIRED = ["rate", "payment_unit", "flsa_status"]
_COMPANY_BENEFIT_FIELDS = [
    "description",
    "active",
    "responsible_for_employer_taxes",
    "responsible_for_employee_w2",
    "catch_up_type",
]
_EMPLOYEE_BENEFIT_FIELDS = [
    "active",
    "employee_deduction",
    "deduct_as_percentage",
    "employee_deduction_annual_maximum",
    "contribution",
    "elective",
    "company_contribution",
    "contribute_as_percentage",
    "company_contribution_annual_maximum",
    "limit_option",
    "catch_up",
    "coverage_amount",
    "coverage_salary_multiplier",
    "deduction_reduces_taxable_income",
    "effective_date",
    "expiration_date",
]
_GARNISHMENT_FIELDS = [
    "amount",
    "court_ordered",
    "garnishment_type",
    "description",
    "active",
    "recurring",
    "times",
    "deduct_as_percentage",
    "annual_maximum",
    "pay_period_maximum",
    "total_amount",
    "child_support",
]
_CONTRACTOR_FIELDS = [
    "type",
    "wage_type",
    "start_date",
    "hourly_rate",
    "self_onboarding",
    "email",
    "work_email",
    "first_name",
    "middle_initial",
    "last_name",
    "business_name",
    "ein",
    "ssn",
    "file_new_hire_report",
    "work_state",
    "is_active",
]
_OCCUPATION_KEYS = ["code", "experience_level", "time_percentage"]
_YTD_BENEFIT_FIELDS = [
    "benefit_type",
    "tax_year",
    "ytd_employee_deduction_amount",
    "ytd_company_contribution_amount",
]


def _seg(params: dict, name: str) -> str:
    value = _required(params, name)
    if isinstance(value, bool) or not _SEGMENT_RE.fullmatch(str(value)):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid Gusto identifier")
    return str(value)


def _optional_seg(params: dict, name: str) -> str | None:
    return _seg(params, name) if params.get(name) not in (None, "") else None


def _query(params: dict, keys: list[str]) -> dict[str, str]:
    query: dict[str, str] = {}
    for key in keys:
        value = params.get(key)
        if value is None or value == "" or value == []:
            continue
        if isinstance(value, bool):
            query[key] = "true" if value else "false"
        elif isinstance(value, list):
            query[key] = ",".join(str(v) for v in value)
        elif key == "per":
            query[key] = str(_clamp(value, 1, 100))
        else:
            query[key] = str(value)
    return query


def _body(params: dict, keys: list[str], required: list[str] = ()) -> dict:
    for key in required:
        _required(params, key)
    return {k: params[k] for k in keys if params.get(k) is not None}


def _compensation_body(params: dict, required: list[str]) -> dict:
    body = _body(params, _COMPENSATION_FIELDS, required=required)
    wages = _uuid_list(params, "minimum_wage_uuids")
    if wages:
        body["minimum_wages"] = [{"uuid": u} for u in wages]
    return body


def _check_contractor(body: dict) -> None:
    if body["type"] == "Individual":
        missing = [k for k in ("first_name", "last_name") if not body.get(k)]
        if body.get("file_new_hire_report") and not body.get("work_state"):
            missing.append("work_state")
    else:
        missing = [] if body.get("business_name") else ["business_name"]
    if body["wage_type"] == "Hourly" and not body.get("hourly_rate"):
        missing.append("hourly_rate")
    if body.get("self_onboarding") and not body.get("email"):
        missing.append("email")
    if missing:
        raise ExecutionError(
            BAD_REQUEST,
            f"{body['type']} {body['wage_type']} contractor needs {', '.join(missing)}",
        )


def _salary_estimate_body(params: dict) -> dict:
    body = _body(
        params,
        ["zip_code", "annual_net_revenue"],
        required=["zip_code"],
    )
    occupations = _object_list(params, "occupations", _OCCUPATION_KEYS)
    body["occupations"] = [
        {k: o[k] for k in [*_OCCUPATION_KEYS, "primary"] if o.get(k) is not None}
        for o in occupations
    ]
    return body


def _object_list(params: dict, name: str, keys: list[str]) -> list[dict]:
    items = _required(params, name)
    if (
        not isinstance(items, list)
        or not items
        or not all(
            isinstance(i, dict) and all(i.get(k) is not None for k in keys)
            for i in items
        )
    ):
        raise ExecutionError(
            BAD_REQUEST,
            f"{name} must be a non-empty list of objects with {', '.join(keys)}",
        )
    return items


def _uuid_list(params: dict, name: str) -> list[str]:
    values = params.get(name) or []
    if not isinstance(values, list) or not all(
        isinstance(v, str) and v for v in values
    ):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a list of UUID strings")
    return values


def _normalize_environment(value: Any, source: str) -> str | None:
    if value in (None, ""):
        return None
    if not isinstance(value, str) or value.lower() not in ENVIRONMENTS:
        raise ExecutionError(
            BAD_REQUEST, f"{source} must be one of {', '.join(ENVIRONMENTS)}"
        )
    return value.lower()


def _resolve_environment(
    params: dict, credentials: dict, allow_narrowing: bool = True
) -> str:
    """Pick the Gusto host environment. The credential is authoritative.

    A caller cannot widen its own scope: a credential provisioned for the demo
    sandbox stays on the demo host no matter what the request asks for. The
    only caller-supplied value honoured is a narrowing one — a live credential
    asking for ``demo``, which is the documented read-only smoke-test path.
    Money-moving capabilities pass ``allow_narrowing=False``: they run against
    the credential's own environment or not at all.
    """
    cred_env = _normalize_environment(
        credentials.get("environment"), "credentials.environment"
    )
    if cred_env is None:
        cred_env = DEMO
    req_env = _normalize_environment(params.get("environment"), "environment")
    if req_env is None or req_env == cred_env:
        return cred_env
    if req_env == LIVE:
        raise ExecutionError(
            BAD_REQUEST,
            "environment 'live' is not available: the connected credential is "
            "scoped to the Gusto demo environment",
        )
    if not allow_narrowing:
        raise ExecutionError(
            BAD_REQUEST,
            "environment must match the connected credential for writes",
        )
    return req_env



def _require_confirm(params: dict) -> None:
    if params.get("confirm") is not True:
        raise ExecutionError(BAD_REQUEST, "confirm must be true")


def _idempotency_key(params: dict) -> str:
    """Return the caller's dedup token, or mint one so a token is always sent."""
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    if len(key) > IDEMPOTENCY_KEY_MAX:
        raise ExecutionError(
            BAD_REQUEST, f"idempotency_key exceeds {IDEMPOTENCY_KEY_MAX} chars"
        )
    return key


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_user(u: dict) -> dict:
    return {
        "uuid": u.get("uuid"),
        "email": u.get("email"),
        "first_name": u.get("first_name"),
        "last_name": u.get("last_name"),
        "roles": u.get("roles"),
    }


def _strip_company(c: dict) -> dict:
    return {
        "uuid": c.get("uuid"),
        "ein": c.get("ein"),
        "name": c.get("name"),
        "trade_name": c.get("trade_name"),
        "entity_type": c.get("entity_type"),
        "company_status": c.get("company_status"),
        "join_date": c.get("join_date"),
        "tier": c.get("tier"),
        "is_suspended": c.get("is_suspended"),
        "locations": c.get("locations"),
        "primary_payroll_admin": c.get("primary_payroll_admin"),
    }


def _strip_employee(e: dict) -> dict:
    return {
        "uuid": e.get("uuid"),
        "first_name": e.get("first_name"),
        "middle_initial": e.get("middle_initial"),
        "last_name": e.get("last_name"),
        "email": e.get("email"),
        "company_uuid": e.get("company_uuid"),
        "manager_uuid": e.get("manager_uuid"),
        "version": e.get("version"),
        "department": e.get("department"),
        "department_uuid": e.get("department_uuid"),
        "terminated": e.get("terminated"),
        "two_percent_shareholder": e.get("two_percent_shareholder"),
        "onboarded": e.get("onboarded"),
        "onboarding_status": e.get("onboarding_status"),
        "jobs": e.get("jobs"),
        "eligible_paid_time_off": e.get("eligible_paid_time_off"),
        "terminations": e.get("terminations"),
        "home_address": e.get("home_address"),
        "work_email": e.get("work_email"),
        "current_employment_status": e.get("current_employment_status"),
    }


def _strip_payroll(p: dict) -> dict:
    return {
        "payroll_uuid": p.get("payroll_uuid") or p.get("uuid"),
        "company_uuid": p.get("company_uuid"),
        "pay_period": p.get("pay_period"),
        "processed": p.get("processed"),
        "processed_date": p.get("processed_date"),
        "calculated_at": p.get("calculated_at"),
        "check_date": p.get("check_date"),
        "off_cycle": p.get("off_cycle"),
        "off_cycle_reason": p.get("off_cycle_reason"),
        "external": p.get("external"),
        "payroll_deadline": p.get("payroll_deadline"),
        "payroll_status_meta": p.get("payroll_status_meta"),
        "totals": p.get("totals"),
        "employee_compensations": p.get("employee_compensations"),
        "pay_schedule_uuid": p.get("pay_schedule_uuid"),
    }


def _strip_pay_schedule(s: dict) -> dict:
    return {
        "uuid": s.get("uuid"),
        "frequency": s.get("frequency"),
        "anchor_pay_date": s.get("anchor_pay_date"),
        "anchor_end_of_pay_period": s.get("anchor_end_of_pay_period"),
        "day_1": s.get("day_1"),
        "day_2": s.get("day_2"),
        "name": s.get("name"),
        "auto_payroll": s.get("auto_payroll"),
        "active": s.get("active"),
        "version": s.get("version"),
    }


def _strip_time_off(r: dict) -> dict:
    return {
        "uuid": r.get("uuid"),
        "status": r.get("status"),
        "employee_note": r.get("employee_note"),
        "employer_note": r.get("employer_note"),
        "request_type": r.get("request_type"),
        "creator_uuid": r.get("creator_uuid"),
        "approver_uuid": r.get("approver_uuid"),
        "employee_uuid": r.get("employee_uuid"),
        "days": r.get("days"),
        "initiator_uuid": r.get("initiator_uuid"),
    }


def _strip_pay_period(p: dict) -> dict:
    return {
        "start_date": p.get("start_date"),
        "end_date": p.get("end_date"),
        "pay_schedule_uuid": p.get("pay_schedule_uuid"),
        "pay_schedule_name": p.get("pay_schedule_name"),
        "eligible_employees": p.get("eligible_employees"),
        "payroll": p.get("payroll"),
    }


def _strip_job(j: dict) -> dict:
    return {
        "uuid": j.get("uuid"),
        "version": j.get("version"),
        "employee_uuid": j.get("employee_uuid"),
        "hire_date": j.get("hire_date"),
        "title": j.get("title"),
        "primary": j.get("primary"),
        "rate": j.get("rate"),
        "payment_unit": j.get("payment_unit"),
        "current_compensation_uuid": j.get("current_compensation_uuid"),
        "location_uuid": j.get("location_uuid"),
        "compensations": j.get("compensations"),
    }


def _strip_compensation(c: dict) -> dict:
    return {
        "uuid": c.get("uuid"),
        "version": c.get("version"),
        "job_uuid": c.get("job_uuid"),
        "rate": c.get("rate"),
        "payment_unit": c.get("payment_unit"),
        "flsa_status": c.get("flsa_status"),
        "effective_date": c.get("effective_date"),
        "adjust_for_minimum_wage": c.get("adjust_for_minimum_wage"),
    }


def _strip_location(loc: dict) -> dict:
    return {
        "uuid": loc.get("uuid"),
        "company_uuid": loc.get("company_uuid"),
        "phone_number": loc.get("phone_number"),
        "street_1": loc.get("street_1"),
        "street_2": loc.get("street_2"),
        "city": loc.get("city"),
        "state": loc.get("state"),
        "zip": loc.get("zip"),
        "country": loc.get("country"),
        "active": loc.get("active"),
        "mailing_address": loc.get("mailing_address"),
        "filing_address": loc.get("filing_address"),
    }


def _strip_company_benefit(b: dict) -> dict:
    return {
        "uuid": b.get("uuid"),
        "version": b.get("version"),
        "company_uuid": b.get("company_uuid"),
        "benefit_type": b.get("benefit_type"),
        "active": b.get("active"),
        "description": b.get("description"),
        "deletable": b.get("deletable"),
        "supports_percentage_amounts": b.get("supports_percentage_amounts"),
        "responsible_for_employer_taxes": b.get("responsible_for_employer_taxes"),
        "responsible_for_employee_w2": b.get("responsible_for_employee_w2"),
    }


def _strip_employee_benefit(b: dict) -> dict:
    return {
        "uuid": b.get("uuid"),
        "version": b.get("version"),
        "employee_uuid": b.get("employee_uuid"),
        "company_benefit_uuid": b.get("company_benefit_uuid"),
        "active": b.get("active"),
        "employee_deduction": b.get("employee_deduction"),
        "employee_deduction_annual_maximum": b.get("employee_deduction_annual_maximum"),
        "company_contribution": b.get("company_contribution"),
        "company_contribution_annual_maximum": b.get(
            "company_contribution_annual_maximum"
        ),
        "limit_option": b.get("limit_option"),
        "deduct_as_percentage": b.get("deduct_as_percentage"),
        "contribute_as_percentage": b.get("contribute_as_percentage"),
        "catch_up": b.get("catch_up"),
        "coverage_amount": b.get("coverage_amount"),
        "deduction_reduces_taxable_income": b.get("deduction_reduces_taxable_income"),
        "coverage_salary_multiplier": b.get("coverage_salary_multiplier"),
    }
