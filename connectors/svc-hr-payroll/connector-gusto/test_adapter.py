"""Tests for the Gusto adapter."""

import uuid

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    API_VERSION,
    DEMO_BASE,
    IDEMPOTENCY_HEADER,
    LIVE_BASE,
    GustoAdapter,
)
from capabilities import CAPABILITIES


def _adapter_with(session) -> GustoAdapter:
    adapter = GustoAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "T"}
    base.update(overrides)
    return base


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verify_issues_one_me_request(self):
        session = fake_session([FakeResponse(200, json_body={"uuid": "u1"})])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "gusto.get_current_user"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url == f"{DEMO_BASE}/me"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "gusto.get_current_user"
        )
        assert not cap.get("destructive", False)


# ---- environment / auth ----------------------------------------------------


class TestEnvironment:
    def test_pins_supported_api_version(self):
        assert API_VERSION == "2026-06-15"

    def test_default_demo(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("gusto.get_current_user", {}, _credentials())
        url = session.request.call_args.args[1]
        assert url.startswith(DEMO_BASE)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer T"
        assert headers["X-Gusto-API-Version"] == API_VERSION

    def test_live_credential_uses_live_host(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("gusto.get_current_user", {}, _credentials(environment="live"))
        url = session.request.call_args.args[1]
        assert url.startswith(LIVE_BASE)

    def test_param_cannot_promote_demo_credential_to_live(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_current_user",
                {"environment": "live"},
                _credentials(environment="demo"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_param_cannot_promote_default_credential_to_live(self):
        """No credentials.environment at all still means demo — not promotable."""
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_current_user", {"environment": "LIVE"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_live_credential_narrows_to_demo(self):
        """The documented smoke-test path: live credential, demo request."""
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.get_current_user",
            {"environment": "demo"},
            _credentials(environment="live"),
        )
        url = session.request.call_args.args[1]
        assert url.startswith(DEMO_BASE)

    def test_unknown_environment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_current_user",
                {"environment": "production"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_credential_environment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_current_user", {}, _credentials(environment="prod")
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_token_raises(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gusto.get_current_user", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gusto.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestExtendedEnvironment:
    def test_read_cannot_promote_demo_credential_to_live(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_garnishment",
                {"garnishment_uuid": "g-1", "environment": "live"},
                _credentials(environment="demo"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_read_narrows_live_credential_to_demo(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.get_garnishment",
            {"garnishment_uuid": "g-1", "environment": "demo"},
            _credentials(environment="live"),
        )
        assert session.request.call_args.args[1].startswith(DEMO_BASE)

    def test_write_refuses_environment_override(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "employee_compensations": [{"employee_uuid": "emp-1"}],
                    "environment": "demo",
                },
                _credentials(environment="live"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_write_uses_credential_host(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_garnishment",
            {"garnishment_uuid": "g-1", "version": "v1", "active": False},
            _credentials(environment="live"),
        )
        assert session.request.call_args.args[1].startswith(LIVE_BASE)

    def test_mutations_do_not_offer_environment(self):
        from capabilities import CAPABILITIES, EXTENDED_CAPABILITIES

        effects = {c["capability_id"]: c["effect"] for c in CAPABILITIES}
        for c in EXTENDED_CAPABILITIES:
            has_env = "environment" in c["parameter_schema"]["properties"]
            mutates = effects[c["capability_id"]] != "read"
            assert has_env != mutates, c["capability_id"]


# ---- me / companies --------------------------------------------------------


class TestCurrentUser:
    def test_returns_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uuid": "u-1",
                        "email": "admin@acme.test",
                        "first_name": "Admin",
                        "last_name": "Person",
                        "roles": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gusto.get_current_user", {}, _credentials())
        assert result["user"]["uuid"] == "u-1"
        assert result["user"]["email"] == "admin@acme.test"


class TestListCompanies:
    def test_extracts_from_payroll_admin_roles(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uuid": "u-1",
                        "email": "admin@acme.test",
                        "roles": {
                            "payroll_admin": {
                                "companies": [
                                    {
                                        "uuid": "co-1",
                                        "name": "Acme Co",
                                        "ein": "12-3456789",
                                        "entity_type": "S-Corp",
                                    },
                                    {
                                        "uuid": "co-2",
                                        "name": "Beta LLC",
                                    },
                                ]
                            }
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gusto.list_companies", {}, _credentials())
        assert len(result["companies"]) == 2
        assert result["companies"][0]["uuid"] == "co-1"
        assert result["companies"][0]["name"] == "Acme Co"

    def test_empty_when_no_admin_role(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uuid": "u-1", "roles": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gusto.list_companies", {}, _credentials())
        assert result["companies"] == []


class TestGetCompany:
    def test_fetches_by_uuid(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uuid": "co-1",
                        "name": "Acme Co",
                        "ein": "12-3456789",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.get_company", {"company_uuid": "co-1"}, _credentials()
        )
        assert result["company"]["name"] == "Acme Co"
        url = session.request.call_args.args[1]
        assert url.endswith("/companies/co-1")

    def test_requires_company_uuid(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gusto.get_company", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- employees -------------------------------------------------------------


class TestEmployees:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "emp-1",
                            "first_name": "Ada",
                            "last_name": "Lovelace",
                            "email": "ada@acme.test",
                            "company_uuid": "co-1",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_employees",
            {"company_uuid": "co-1", "terminated": False, "per": 50},
            _credentials(),
        )
        assert len(result["employees"]) == 1
        assert result["employees"][0]["uuid"] == "emp-1"
        url = session.request.call_args.args[1]
        assert "/companies/co-1/employees" in url
        query = session.request.call_args.kwargs.get("params") or {}
        assert query.get("terminated") == "false"
        assert query.get("per") == "50"

    def test_get_employee(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uuid": "emp-1",
                        "first_name": "Ada",
                        "last_name": "Lovelace",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.get_employee", {"employee_uuid": "emp-1"}, _credentials()
        )
        assert result["employee"]["first_name"] == "Ada"
        url = session.request.call_args.args[1]
        assert url.endswith("/employees/emp-1")

    def test_get_employee_requires_uuid(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gusto.get_employee", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- payrolls --------------------------------------------------------------


class TestPayrolls:
    def test_list_with_date_range(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "payroll_uuid": "pay-1",
                            "company_uuid": "co-1",
                            "check_date": "2026-05-01",
                            "processed": True,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_payrolls",
            {
                "company_uuid": "co-1",
                "start_date": "2026-04-01",
                "end_date": "2026-05-31",
                "processed": True,
            },
            _credentials(),
        )
        assert result["payrolls"][0]["payroll_uuid"] == "pay-1"
        query = session.request.call_args.kwargs.get("params") or {}
        assert query["start_date"] == "2026-04-01"
        assert query["end_date"] == "2026-05-31"
        assert query["processed"] == "true"

    def test_get_payroll_with_include_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "payroll_uuid": "pay-1",
                        "company_uuid": "co-1",
                        "totals": {"company_debit": "12345.00"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.get_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "include": ["benefits", "taxes"],
            },
            _credentials(),
        )
        assert result["payroll"]["payroll_uuid"] == "pay-1"
        query = session.request.call_args.kwargs.get("params") or {}
        assert query["include"] == "benefits,taxes"

    def test_get_payroll_forwards_paging_and_sort(self):
        session = fake_session([FakeResponse(200, json_body={"uuid": "pay-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.get_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "include": ["payroll_taxes", "totals"],
                "sort_by": "last_name:asc",
                "page": 2,
                "per": 500,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/companies/co-1/payrolls/pay-1")
        assert call.kwargs["params"] == {
            "include": "payroll_taxes,totals",
            "sort_by": "last_name:asc",
            "page": "2",
            "per": "100",
        }

    def test_get_payroll_requires_both_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_payroll", {"company_uuid": "co-1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# ---- pay schedules ---------------------------------------------------------


class TestPaySchedules:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "sch-1",
                            "frequency": "Twice per month",
                            "name": "Standard",
                            "active": True,
                            "auto_payroll": True,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_pay_schedules", {"company_uuid": "co-1"}, _credentials()
        )
        assert result["pay_schedules"][0]["uuid"] == "sch-1"
        assert result["pay_schedules"][0]["auto_payroll"] is True


# ---- time off --------------------------------------------------------------


class TestTimeOff:
    def test_list_by_employee(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "to-1",
                            "status": "pending",
                            "request_type": "vacation",
                            "employee_uuid": "emp-1",
                            "days": {"2026-06-01": "8.0"},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_time_off_requests",
            {"employee_uuid": "emp-1", "status": "pending"},
            _credentials(),
        )
        assert result["time_off_requests"][0]["uuid"] == "to-1"
        url = session.request.call_args.args[1]
        assert "/employees/emp-1/time_off_requests" in url

    def test_list_by_company(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.list_time_off_requests",
            {"company_uuid": "co-1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/companies/co-1/time_off_requests" in url

    def test_list_requires_one_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gusto.list_time_off_requests", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uuid": "to-2",
                        "status": "pending",
                        "request_type": "vacation",
                        "employee_uuid": "emp-1",
                        "days": {"2026-06-01": "8.0"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_time_off_request",
            {
                "employee_uuid": "emp-1",
                "request_type": "vacation",
                "days": {"2026-06-01": 8},
                "employee_note": "Beach week",
            },
            _credentials(),
        )
        assert result["time_off_request"]["uuid"] == "to-2"
        body = session.request.call_args.kwargs.get("json")
        assert body["request_type"] == "vacation"
        assert body["days"] == {"2026-06-01": "8"}
        assert body["employee_note"] == "Beach week"

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_time_off_request",
                {
                    "employee_uuid": "emp-1",
                    "request_type": "jury_duty",
                    "days": {"2026-06-01": 8},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_requires_days(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_time_off_request",
                {"employee_uuid": "emp-1", "request_type": "sick", "days": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- pay periods -----------------------------------------------------------


class TestPayPeriods:
    def test_list_with_date_range(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "start_date": "2026-04-01",
                            "end_date": "2026-04-15",
                            "pay_schedule_uuid": "sch-1",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_pay_periods",
            {
                "company_uuid": "co-1",
                "start_date": "2026-04-01",
                "end_date": "2026-04-30",
            },
            _credentials(),
        )
        assert result["pay_periods"][0]["pay_schedule_uuid"] == "sch-1"
        url = session.request.call_args.args[1]
        assert url.endswith("/companies/co-1/pay_periods")
        query = session.request.call_args.kwargs.get("params") or {}
        assert query["start_date"] == "2026-04-01"
        assert query["end_date"] == "2026-04-30"


# ---- jobs / compensations --------------------------------------------------


class TestEmployeeJobs:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "job-1",
                            "employee_uuid": "emp-1",
                            "title": "Engineer",
                            "rate": "75000.00",
                            "payment_unit": "Year",
                            "primary": True,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_employee_jobs",
            {"company_uuid": "co-1", "employee_uuid": "emp-1"},
            _credentials(),
        )
        assert result["jobs"][0]["uuid"] == "job-1"
        url = session.request.call_args.args[1]
        assert url.endswith("/employees/emp-1/jobs")


class TestEmployeeCompensations:
    def test_get_by_job(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "comp-1",
                            "job_uuid": "job-1",
                            "rate": "70000.00",
                            "payment_unit": "Year",
                            "flsa_status": "Exempt",
                            "effective_date": "2025-01-01",
                        },
                        {
                            "uuid": "comp-2",
                            "job_uuid": "job-1",
                            "rate": "75000.00",
                            "payment_unit": "Year",
                            "flsa_status": "Exempt",
                            "effective_date": "2026-01-01",
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.get_employee_compensations",
            {"company_uuid": "co-1", "job_uuid": "job-1"},
            _credentials(),
        )
        assert len(result["compensations"]) == 2
        assert result["compensations"][1]["rate"] == "75000.00"
        url = session.request.call_args.args[1]
        assert url.endswith("/jobs/job-1/compensations")

    def test_requires_job_uuid(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_employee_compensations",
                {"company_uuid": "co-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- locations -------------------------------------------------------------


class TestLocations:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "loc-1",
                            "company_uuid": "co-1",
                            "street_1": "1 Main St",
                            "city": "Springfield",
                            "state": "IL",
                            "zip": "62701",
                            "active": True,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_locations", {"company_uuid": "co-1"}, _credentials()
        )
        assert result["locations"][0]["uuid"] == "loc-1"
        url = session.request.call_args.args[1]
        assert url.endswith("/companies/co-1/locations")


# ---- benefits --------------------------------------------------------------


class TestCompanyBenefits:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "cb-1",
                            "company_uuid": "co-1",
                            "benefit_type": 1,
                            "active": True,
                            "description": "Medical",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_company_benefits", {"company_uuid": "co-1"}, _credentials()
        )
        assert result["company_benefits"][0]["uuid"] == "cb-1"
        url = session.request.call_args.args[1]
        assert url.endswith("/companies/co-1/company_benefits")


class TestEmployeeBenefits:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "uuid": "eb-1",
                            "employee_uuid": "emp-1",
                            "company_benefit_uuid": "cb-1",
                            "active": True,
                            "employee_deduction": "50.00",
                            "company_contribution": "100.00",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_employee_benefits",
            {"company_uuid": "co-1", "employee_uuid": "emp-1"},
            _credentials(),
        )
        assert result["employee_benefits"][0]["employee_deduction"] == "50.00"
        url = session.request.call_args.args[1]
        assert url.endswith("/employees/emp-1/employee_benefits")


# ---- payroll mutations -----------------------------------------------------


class TestRunPayroll:
    def test_calculate_then_submit(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={}),  # calculate
                FakeResponse(
                    200,
                    json_body={
                        "payroll_uuid": "pay-1",
                        "company_uuid": "co-1",
                        "processed": True,
                        "processed_date": "2026-05-15",
                        "totals": {"company_debit": "10000.00"},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.run_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "confirm": True,
            },
            _credentials(),
        )
        assert result["payroll"]["processed"] is True
        # Two PUTs: calculate first, then submit.
        assert session.request.call_count == 2
        first = session.request.call_args_list[0]
        second = session.request.call_args_list[1]
        assert first.args[0] == "PUT"
        assert first.args[1].endswith("/companies/co-1/payrolls/pay-1/calculate")
        assert second.args[0] == "PUT"
        assert second.args[1].endswith("/companies/co-1/payrolls/pay-1/submit")

    def test_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.run_payroll",
                {"company_uuid": "co-1", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_sends_callers_idempotency_key_on_both_legs(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={}),
                FakeResponse(200, json_body={"payroll_uuid": "pay-1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.run_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "confirm": True,
                "idempotency_key": "run-2026-05-15",
            },
            _credentials(),
        )
        keys = [
            call.kwargs["headers"][IDEMPOTENCY_HEADER]
            for call in session.request.call_args_list
        ]
        assert keys == ["run-2026-05-15-calculate", "run-2026-05-15-submit"]

    def test_generates_key_when_caller_omits_one(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={}),
                FakeResponse(200, json_body={"payroll_uuid": "pay-1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.run_payroll",
            {"company_uuid": "co-1", "payroll_uuid": "pay-1", "confirm": True},
            _credentials(),
        )
        keys = [
            call.kwargs["headers"][IDEMPOTENCY_HEADER]
            for call in session.request.call_args_list
        ]
        assert len(keys) == 2
        # One UUID4, two distinct per-leg tokens — never an absent header.
        assert all(k for k in keys)
        assert keys[0].endswith("-calculate")
        assert keys[1].endswith("-submit")
        assert uuid.UUID(keys[0][: -len("-calculate")]).version == 4
        assert keys[0][: -len("-calculate")] == keys[1][: -len("-submit")]

    def test_rejects_blank_idempotency_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.run_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "confirm": True,
                    "idempotency_key": "",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_oversized_idempotency_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.run_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "confirm": True,
                    "idempotency_key": "k" * 129,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_demo_credential_never_reaches_live_host(self):
        """A demo-scoped credential cannot be talked into running live payroll."""
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.run_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "confirm": True,
                    "environment": "live",
                },
                _credentials(environment="demo"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_live_credential_rejects_demo_override(self):
        """Money-moving calls run where the credential lives — no narrowing."""
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.run_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "confirm": True,
                    "environment": "demo",
                },
                _credentials(environment="live"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestCancelPayroll:
    def test_put_cancel(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "payroll_uuid": "pay-1",
                        "company_uuid": "co-1",
                        "processed": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.cancel_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "confirm": True,
            },
            _credentials(),
        )
        assert result["payroll"]["processed"] is False
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/companies/co-1/payrolls/pay-1/cancel")
        assert call.kwargs["headers"][IDEMPOTENCY_HEADER].endswith("-cancel")

    def test_sends_callers_idempotency_key(self):
        session = fake_session([FakeResponse(200, json_body={"payroll_uuid": "p-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.cancel_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "confirm": True,
                "idempotency_key": "cancel-1",
            },
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers[IDEMPOTENCY_HEADER] == "cancel-1-cancel"

    def test_demo_credential_never_reaches_live_host(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.cancel_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "confirm": True,
                    "environment": "live",
                },
                _credentials(environment="demo"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


# ---- capability shape ------------------------------------------------------


@pytest.mark.parametrize(
    "capability,scope",
    [
        ("gusto.list_locations", "companies:read"),
        ("gusto.list_company_benefits", "company_benefits:read"),
        ("gusto.list_employee_benefits", "employee_benefits:read"),
        ("gusto.get_employee_compensations", "compensations:read"),
        ("gusto.list_supported_benefits", "benefits:read"),
    ],
)
def test_original_reads_sit_under_gusto_scope(capability, scope):
    from capabilities import _SCOPE_OPTIONS

    owners = [o["scope"] for o in _SCOPE_OPTIONS if capability in o["capabilities"]]
    assert owners == [scope]


def test_capabilities_module_loads():
    """Smoke-check capability declarations are well-formed + destructive gate."""
    import json
    from capabilities import CAPABILITIES, EXTENDED_CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("gusto.") for i in ids)

    # Payroll mutations are the high-blast-radius surface; time-off creates are
    # bounded mutations (one employee, one date range) and stay ungated.
    payroll_mutations = {"gusto.run_payroll", "gusto.cancel_payroll"}
    extended_ids = {c["capability_id"] for c in EXTENDED_CAPABILITIES}
    for c in CAPABILITIES:
        if c["capability_id"] in payroll_mutations:
            assert c.get("destructive") is True
            assert c["effect"] == "destructive"
            assert "confirm" in c["parameter_schema"]["required"]
            confirm = c["parameter_schema"]["properties"]["confirm"]
            assert confirm["enum"] == [True, False]
        elif c["capability_id"] not in extended_ids:
            assert c.get("destructive") is not True

    json.dumps(CAPABILITIES)


# ---- extended read surface -------------------------------------------------

_EMP = {"company_uuid": "co-1", "employee_uuid": "emp-1"}

# (capability, params, upstream body, method, path, query, result key)
READ_CASES = [
    (
        "gusto.get_token_info",
        {},
        {"scope": "employees:read"},
        "GET",
        "/token_info",
        {},
        "token_info",
    ),
    (
        "gusto.list_company_admins",
        {"company_uuid": "co-1", "per": 500},
        [{"uuid": "a-1"}],
        "GET",
        "/companies/co-1/admins",
        {"per": "100"},
        "admins",
    ),
    (
        "gusto.list_company_custom_fields",
        {"company_uuid": "co-1", "page": 2},
        {"custom_fields": [{"id": "f-1"}]},
        "GET",
        "/companies/co-1/custom_fields",
        {"page": "2"},
        "custom_fields",
    ),
    (
        "gusto.list_company_notifications",
        {"company_uuid": "co-1", "status": "open"},
        [{"uuid": "n-1"}],
        "GET",
        "/companies/co-1/notifications",
        {"status": "open"},
        "notifications",
    ),
    (
        "gusto.get_location",
        {"location_uuid": "loc-1"},
        {"uuid": "loc-1"},
        "GET",
        "/locations/loc-1",
        {},
        "location",
    ),
    (
        "gusto.list_location_minimum_wages",
        {"location_uuid": "loc-1", "effective_date": "2026-01-01"},
        [{"uuid": "mw-1"}],
        "GET",
        "/locations/loc-1/minimum_wages",
        {"effective_date": "2026-01-01"},
        "minimum_wages",
    ),
    (
        "gusto.list_departments",
        {"company_uuid": "co-1"},
        [{"uuid": "d-1"}],
        "GET",
        "/companies/co-1/departments",
        {},
        "departments",
    ),
    (
        "gusto.get_department",
        {"department_uuid": "d-1"},
        {"uuid": "d-1"},
        "GET",
        "/departments/d-1",
        {},
        "department",
    ),
    (
        "gusto.get_pay_schedule",
        {"company_uuid": "co-1", "pay_schedule_uuid": "sch-1"},
        {"uuid": "sch-1"},
        "GET",
        "/companies/co-1/pay_schedules/sch-1",
        {},
        "pay_schedule",
    ),
    (
        "gusto.get_pay_schedule_assignments",
        {"company_uuid": "co-1"},
        {"type": "single"},
        "GET",
        "/companies/co-1/pay_schedules/assignments",
        {},
        "assignments",
    ),
    (
        "gusto.list_termination_pay_periods",
        {"company_uuid": "co-1"},
        [{"start_date": "2026-01-01"}],
        "GET",
        "/companies/co-1/pay_periods/unprocessed_termination_pay_periods",
        {},
        "pay_periods",
    ),
    (
        "gusto.list_contractor_payments",
        {
            "company_uuid": "co-1",
            "start_date": "2026-01-01",
            "end_date": "2026-03-31",
            "group_by_date": True,
        },
        {"contractor_payments": []},
        "GET",
        "/companies/co-1/contractor_payments",
        {"start_date": "2026-01-01", "end_date": "2026-03-31", "group_by_date": "true"},
        "contractor_payments",
    ),
    (
        "gusto.get_contractor_payment",
        {"company_uuid": "co-1", "contractor_payment_uuid": "cp-1"},
        {"uuid": "cp-1"},
        "GET",
        "/companies/co-1/contractor_payments/cp-1",
        {},
        "contractor_payment",
    ),
    (
        "gusto.list_employee_custom_fields",
        {**_EMP},
        {"custom_fields": [{"id": "f-1"}]},
        "GET",
        "/employees/emp-1/custom_fields",
        {},
        "custom_fields",
    ),
    (
        "gusto.list_employee_home_addresses",
        {**_EMP},
        [{"uuid": "ha-1"}],
        "GET",
        "/employees/emp-1/home_addresses",
        {},
        "home_addresses",
    ),
    (
        "gusto.get_home_address",
        {"home_address_uuid": "ha-1"},
        {"uuid": "ha-1"},
        "GET",
        "/home_addresses/ha-1",
        {},
        "home_address",
    ),
    (
        "gusto.list_employee_work_addresses",
        {**_EMP},
        [{"uuid": "wa-1"}],
        "GET",
        "/employees/emp-1/work_addresses",
        {},
        "work_addresses",
    ),
    (
        "gusto.get_work_address",
        {"work_address_uuid": "wa-1"},
        {"uuid": "wa-1"},
        "GET",
        "/work_addresses/wa-1",
        {},
        "work_address",
    ),
    (
        "gusto.list_employee_terminations",
        {**_EMP},
        [{"uuid": "t-1"}],
        "GET",
        "/employees/emp-1/terminations",
        {},
        "terminations",
    ),
    (
        "gusto.get_employee_termination",
        {**_EMP},
        {"uuid": "t-1"},
        "GET",
        "/terminations/emp-1",
        {},
        "termination",
    ),
    (
        "gusto.get_employee_rehire",
        {**_EMP},
        {"effective_date": "2026-07-01"},
        "GET",
        "/employees/emp-1/rehire",
        {},
        "rehire",
    ),
    (
        "gusto.get_employment_history",
        {**_EMP},
        [{"hire_date": "2020-01-01"}],
        "GET",
        "/employees/emp-1/employment_history",
        {},
        "employment_history",
    ),
    (
        "gusto.get_compensation",
        {"compensation_uuid": "comp-1"},
        {"uuid": "comp-1"},
        "GET",
        "/compensations/comp-1",
        {},
        "compensation",
    ),
    (
        "gusto.list_supported_benefits",
        {},
        [{"benefit_type": 1}],
        "GET",
        "/benefits",
        {},
        "benefits",
    ),
    (
        "gusto.get_supported_benefit",
        {"benefit_type": 1},
        {"benefit_type": 1},
        "GET",
        "/benefits/1",
        {},
        "benefit",
    ),
    (
        "gusto.get_benefit_requirements",
        {"benefit_type": 5},
        {"catch_up": {}},
        "GET",
        "/benefits/5/requirements",
        {},
        "requirements",
    ),
    (
        "gusto.get_company_benefit",
        {
            "company_benefit_uuid": "cb-1",
            "with_employee_benefits": True,
            "include": "all_benefits",
        },
        {"uuid": "cb-1"},
        "GET",
        "/company_benefits/cb-1",
        {"with_employee_benefits": "true", "include": "all_benefits"},
        "company_benefit",
    ),
    (
        "gusto.get_company_benefit_summary",
        {"company_benefit_uuid": "cb-1", "start_date": "2026-01-01", "detailed": False},
        {"description": "Medical"},
        "GET",
        "/company_benefits/cb-1/summary",
        {"start_date": "2026-01-01", "detailed": "false"},
        "summary",
    ),
    (
        "gusto.list_contribution_exclusions",
        {"company_benefit_uuid": "cb-1"},
        [{"contribution_uuid": "x-1"}],
        "GET",
        "/company_benefits/cb-1/contribution_exclusions",
        {},
        "contribution_exclusions",
    ),
    (
        "gusto.list_company_benefit_employee_benefits",
        {"company_benefit_uuid": "cb-1", "per": 10},
        [{"uuid": "eb-1"}],
        "GET",
        "/company_benefits/cb-1/employee_benefits",
        {"per": "10"},
        "employee_benefits",
    ),
    (
        "gusto.get_employee_benefit",
        {"employee_benefit_uuid": "eb-1"},
        {"uuid": "eb-1"},
        "GET",
        "/employee_benefits/eb-1",
        {},
        "employee_benefit",
    ),
    (
        "gusto.list_employee_ytd_benefit_amounts",
        {**_EMP, "tax_year": 2026},
        [{"uuid": "y-1"}],
        "GET",
        "/employees/emp-1/ytd_benefit_amounts_from_different_company",
        {"tax_year": "2026"},
        "ytd_benefit_amounts",
    ),
    (
        "gusto.list_section603_statuses",
        {**_EMP},
        [{"effective_year": 2026}],
        "GET",
        "/employees/emp-1/section603_high_earner_statuses",
        {},
        "section603_statuses",
    ),
    (
        "gusto.get_section603_status",
        {**_EMP, "effective_year": 2026},
        {"effective_year": 2026},
        "GET",
        "/employees/emp-1/section603_high_earner_statuses/2026",
        {},
        "section603_status",
    ),
    (
        "gusto.list_employee_garnishments",
        {**_EMP},
        [{"uuid": "g-1"}],
        "GET",
        "/employees/emp-1/garnishments",
        {},
        "garnishments",
    ),
    (
        "gusto.get_garnishment",
        {"garnishment_uuid": "g-1"},
        {"uuid": "g-1"},
        "GET",
        "/garnishments/g-1",
        {},
        "garnishment",
    ),
    (
        "gusto.get_salary_estimate",
        {"salary_estimate_uuid": "se-1"},
        {"uuid": "se-1"},
        "GET",
        "/salary_estimates/se-1",
        {},
        "salary_estimate",
    ),
    (
        "gusto.list_recurring_reimbursements",
        {**_EMP},
        [{"uuid": "rr-1"}],
        "GET",
        "/employees/emp-1/recurring_reimbursements",
        {},
        "recurring_reimbursements",
    ),
    (
        "gusto.get_recurring_reimbursement",
        {"recurring_reimbursement_uuid": "rr-1"},
        {"uuid": "rr-1"},
        "GET",
        "/recurring_reimbursements/rr-1",
        {},
        "recurring_reimbursement",
    ),
    (
        "gusto.list_contractors",
        {"company_uuid": "co-1", "terminated": False, "include": ["company_name"]},
        [{"uuid": "k-1"}],
        "GET",
        "/companies/co-1/contractors",
        {"terminated": "false", "include": "company_name"},
        "contractors",
    ),
    (
        "gusto.get_contractor",
        {"contractor_uuid": "k-1"},
        {"uuid": "k-1"},
        "GET",
        "/contractors/k-1",
        {},
        "contractor",
    ),
    (
        "gusto.list_time_off_policies",
        {"company_uuid": "co-1"},
        [{"uuid": "p-1"}],
        "GET",
        "/companies/co-1/time_off_policies",
        {},
        "time_off_policies",
    ),
    (
        "gusto.get_time_off_policy",
        {"time_off_policy_uuid": "p-1"},
        {"uuid": "p-1"},
        "GET",
        "/time_off_policies/p-1",
        {},
        "time_off_policy",
    ),
    (
        "gusto.list_employee_time_off_activities",
        {**_EMP, "time_off_type": "vacation"},
        [{"event_type": "accrual"}],
        "GET",
        "/employees/emp-1/time_off_activities",
        {"time_off_type": "vacation"},
        "time_off_activities",
    ),
    (
        "gusto.list_time_sheets",
        {
            "company_uuid": "co-1",
            "entity_uuids": ["emp-1", "emp-2"],
            "status": "approved",
            "sort_order": "desc",
        },
        [{"uuid": "ts-1"}],
        "GET",
        "/companies/co-1/time_tracking/time_sheets",
        {"entity_uuids": "emp-1,emp-2", "status": "approved", "sort_order": "desc"},
        "time_sheets",
    ),
    (
        "gusto.get_time_sheet",
        {"time_sheet_uuid": "ts-1"},
        {"uuid": "ts-1"},
        "GET",
        "/time_tracking/time_sheets/ts-1",
        {},
        "time_sheet",
    ),
    (
        "gusto.get_time_sheets_batch",
        {"time_sheets_batch_uuid": "b-1"},
        {"uuid": "b-1"},
        "GET",
        "/time_tracking/time_sheets_batches/b-1",
        {},
        "batch",
    ),
    (
        "gusto.get_payroll_sync",
        {"payroll_sync_uuid": "s-1"},
        {"uuid": "s-1"},
        "GET",
        "/time_tracking/payroll_syncs/s-1",
        {},
        "payroll_sync",
    ),
    (
        "gusto.get_report",
        {"request_uuid": "r-1"},
        {"status": "Succeeded"},
        "GET",
        "/reports/r-1",
        {},
        "report",
    ),
]


@pytest.mark.parametrize(
    "capability,params,upstream,method,path,query,key",
    READ_CASES,
    ids=[c[0] for c in READ_CASES],
)
def test_extended_reads(capability, params, upstream, method, path, query, key):
    session = fake_session([FakeResponse(200, json_body=upstream)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    call = session.request.call_args
    assert call.args[0] == method
    assert call.args[1] == DEMO_BASE + path
    assert (call.kwargs.get("params") or {}) == query
    assert call.kwargs["headers"]["X-Gusto-API-Version"] == API_VERSION
    assert "json" not in call.kwargs
    if isinstance(upstream, dict) and set(upstream) == {"custom_fields"}:
        assert result == {key: upstream["custom_fields"]}
    else:
        assert result == {key: upstream}


def test_reads_cover_every_extended_read_capability():
    from capabilities import CAPABILITIES, EXTENDED_CAPABILITIES

    tested = {c[0] for c in READ_CASES} | {
        "gusto.list_earning_types",
        "gusto.get_child_support_data",
        "gusto.calculate_accruing_time_off_hours",
    }
    extended_ids = {c["capability_id"] for c in EXTENDED_CAPABILITIES}
    reads = {
        c["capability_id"]
        for c in CAPABILITIES
        if c["effect"] == "read" and c["capability_id"] in extended_ids
    }
    assert reads == tested


class TestExtendedReadShaping:
    def test_list_earning_types_splits_default_and_custom(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "default": [{"uuid": "et-d", "name": "Bonus"}],
                        "custom": [{"uuid": "et-c", "name": "Tips"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.list_earning_types", {"company_uuid": "co-1"}, _credentials()
        )
        assert result["earning_types"]["custom"][0]["uuid"] == "et-c"
        assert result["earning_types"]["default"][0]["name"] == "Bonus"
        assert session.request.call_args.args[1].endswith(
            "/companies/co-1/earning_types"
        )

    def test_child_support_data_returns_agencies(self):
        session = fake_session(
            [FakeResponse(200, json_body={"agencies": [{"state": "CA"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gusto.get_child_support_data", {}, _credentials())
        assert result == {"agencies": [{"state": "CA"}]}
        assert session.request.call_args.args[1] == (
            DEMO_BASE + "/garnishments/child_support"
        )

    def test_rehire_absent_returns_none(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.get_employee_rehire", {"employee_uuid": "emp-1"}, _credentials()
        )
        assert result == {"rehire": None}

    def test_calculate_accruing_hours_posts_decimal_strings(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"time_off_policy_uuid": "p-1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.calculate_accruing_time_off_hours",
            {
                "payroll_uuid": "pay-1",
                "employee_uuid": "emp-1",
                "regular_hours_worked": 40,
                "pto_hours_used": "8.0",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(
            "/payrolls/pay-1/employees/emp-1/calculate_accruing_time_off_hours"
        )
        assert call.kwargs["json"] == {
            "regular_hours_worked": "40",
            "pto_hours_used": "8.0",
        }
        assert result["accruing_time_off_hours"][0]["time_off_policy_uuid"] == "p-1"

    def test_contractor_payments_require_date_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.list_contractor_payments",
                {"company_uuid": "co-1", "start_date": "2026-01-01"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_time_off_activities_require_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.list_employee_time_off_activities",
                {"employee_uuid": "emp-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestPathSegments:
    @pytest.mark.parametrize(
        "bad", ["../companies/co-2", "loc/1", "a?b=c", "x" * 129, "", True]
    )
    def test_rejects_unsafe_identifiers(self, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_location", {"location_uuid": bad}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "gusto.list_employees",
                {"company_uuid": "co-1/../../employees/emp-9/garnishments?x="},
            ),
            ("gusto.get_employee", {"employee_uuid": "emp-1/garnishments"}),
            (
                "gusto.get_employee_compensations",
                {"job_uuid": "../employees/emp-9/garnishments"},
            ),
            (
                "gusto.get_payroll",
                {"company_uuid": "co-1", "payroll_uuid": "p-1/../../x"},
            ),
            ("gusto.list_time_off_requests", {"employee_uuid": "emp-1?x="}),
            (
                "gusto.run_payroll",
                {"company_uuid": "co-1/..", "payroll_uuid": "p-1", "confirm": True},
            ),
        ],
    )
    def test_original_handlers_reject_unsafe_identifiers(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_upstream_not_found_maps_to_not_found(self):
        from constellation_connector import NOT_FOUND

        session = fake_session([FakeResponse(404, text="not found")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.get_department", {"department_uuid": "d-x"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_conflicting_version_maps_to_bad_request(self):
        session = fake_session([FakeResponse(409, text="version mismatch")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_department",
                {"department_uuid": "d-1", "version": "stale", "title": "Ops"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- extended write surface ------------------------------------------------


def _one(body, status=200):
    return fake_session([FakeResponse(status, json_body=body)])


def _no_content():
    return fake_session([FakeResponse(204, text="")])


class TestLocationWrites:
    def test_create(self):
        session = _one({"uuid": "loc-2"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_location",
            {
                "company_uuid": "co-1",
                "street_1": "1 Main St",
                "city": "Denver",
                "state": "CO",
                "zip": "80202",
                "phone_number": "3035550100",
                "filing_address": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/companies/co-1/locations")
        assert call.kwargs["json"] == {
            "street_1": "1 Main St",
            "city": "Denver",
            "state": "CO",
            "zip": "80202",
            "phone_number": "3035550100",
            "filing_address": True,
        }
        assert call.kwargs["headers"]["Content-Type"] == "application/json"
        assert result == {"location": {"uuid": "loc-2"}}

    def test_create_requires_phone(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_location",
                {
                    "company_uuid": "co-1",
                    "street_1": "1 Main St",
                    "city": "Denver",
                    "state": "CO",
                    "zip": "80202",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = _one({"uuid": "loc-1", "city": "Boulder"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_location",
            {"location_uuid": "loc-1", "version": "v1", "city": "Boulder"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/locations/loc-1")
        assert call.kwargs["json"] == {"version": "v1", "city": "Boulder"}


class TestDepartmentWrites:
    def test_create(self):
        session = _one({"uuid": "d-1", "title": "Ops"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_department",
            {"company_uuid": "co-1", "title": "Ops"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/companies/co-1/departments")
        assert call.kwargs["json"] == {"title": "Ops"}
        assert result["department"]["uuid"] == "d-1"

    def test_update(self):
        session = _one({"uuid": "d-1", "title": "Operations"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_department",
            {"department_uuid": "d-1", "version": "v1", "title": "Operations"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/departments/d-1")
        assert call.kwargs["json"] == {"version": "v1", "title": "Operations"}

    def test_delete(self):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.delete_department", {"department_uuid": "d-1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/departments/d-1")
        assert result == {"deleted": True, "department_uuid": "d-1"}

    @pytest.mark.parametrize(
        "capability,action",
        [
            ("gusto.add_department_people", "add"),
            ("gusto.remove_department_people", "remove"),
        ],
    )
    def test_change_people(self, capability, action):
        session = _one({"uuid": "d-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            capability,
            {
                "department_uuid": "d-1",
                "version": "v1",
                "employee_uuids": ["emp-1"],
                "contractor_uuids": ["k-1"],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith(f"/departments/d-1/{action}")
        assert call.kwargs["json"] == {
            "version": "v1",
            "employees": [{"uuid": "emp-1"}],
            "contractors": [{"uuid": "k-1"}],
        }

    def test_change_people_requires_someone(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.add_department_people",
                {"department_uuid": "d-1", "version": "v1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_change_people_rejects_non_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.add_department_people",
                {"department_uuid": "d-1", "version": "v1", "employee_uuids": "emp-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestEarningTypeWrites:
    def test_create(self):
        session = _one({"uuid": "et-1", "name": "Tips"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_earning_type",
            {"company_uuid": "co-1", "name": "Tips", "category": "Other"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/companies/co-1/earning_types")
        assert call.kwargs["json"] == {"name": "Tips", "category": "Other"}
        assert result["earning_type"]["uuid"] == "et-1"

    def test_update(self):
        session = _one({"uuid": "et-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_earning_type",
            {
                "company_uuid": "co-1",
                "earning_type_uuid": "et-1",
                "included_in_overtime_pay": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/companies/co-1/earning_types/et-1")
        assert call.kwargs["json"] == {"included_in_overtime_pay": False}

    def test_update_does_not_send_category(self):
        session = _one({"uuid": "et-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_earning_type",
            {
                "company_uuid": "co-1",
                "earning_type_uuid": "et-1",
                "name": "Stipend",
                "category": "Bonus",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"name": "Stipend"}

    def test_deactivate(self):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.deactivate_earning_type",
            {"company_uuid": "co-1", "earning_type_uuid": "et-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/companies/co-1/earning_types/et-1")
        assert result == {"deactivated": True, "earning_type_uuid": "et-1"}


class TestEmploymentWrites:
    def test_create_termination(self):
        session = _one({"uuid": "t-1", "effective_date": "2026-06-30"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_employee_termination",
            {
                "employee_uuid": "emp-1",
                "effective_date": "2026-06-30",
                "run_termination_payroll": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/terminations")
        assert call.kwargs["json"] == {
            "effective_date": "2026-06-30",
            "run_termination_payroll": True,
        }
        assert result["termination"]["uuid"] == "t-1"

    def test_update_termination(self):
        session = _one({"uuid": "t-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_employee_termination",
            {"employee_uuid": "emp-1", "version": "v1", "effective_date": "2026-07-15"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/terminations/emp-1")
        assert call.kwargs["json"] == {"version": "v1", "effective_date": "2026-07-15"}

    def test_update_termination_requires_version(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_employee_termination",
                {"employee_uuid": "emp-1", "effective_date": "2026-07-15"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_termination(self):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.delete_employee_termination",
            {"employee_uuid": "emp-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/employees/emp-1/terminations")
        assert result == {"deleted": True, "employee_uuid": "emp-1"}

    def test_create_rehire(self):
        session = _one({"employee_uuid": "emp-1", "active": True}, 201)
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.create_employee_rehire",
            {
                "employee_uuid": "emp-1",
                "effective_date": "2026-08-01",
                "file_new_hire_report": False,
                "work_location_uuid": "loc-1",
                "employment_status": "full_time",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/rehire")
        assert call.kwargs["json"] == {
            "effective_date": "2026-08-01",
            "file_new_hire_report": False,
            "work_location_uuid": "loc-1",
            "employment_status": "full_time",
        }

    def test_create_rehire_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_employee_rehire",
                {
                    "employee_uuid": "emp-1",
                    "effective_date": "2026-08-01",
                    "file_new_hire_report": False,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_rehire(self):
        session = _one({"employee_uuid": "emp-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_employee_rehire",
            {
                "employee_uuid": "emp-1",
                "version": "v2",
                "effective_date": "2026-08-15",
                "file_new_hire_report": True,
                "work_location_uuid": "loc-1",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/employees/emp-1/rehire")
        assert call.kwargs["json"]["version"] == "v2"

    def test_delete_rehire(self):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.delete_employee_rehire", {"employee_uuid": "emp-1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/employees/emp-1/rehire")
        assert result["deleted"] is True


class TestTimeOffPolicyWrites:
    def test_add_employees(self):
        session = _one({"uuid": "p-1", "employees": [{"uuid": "emp-1"}]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.add_time_off_policy_employees",
            {
                "time_off_policy_uuid": "p-1",
                "employees": [{"uuid": "emp-1", "balance": "16.0"}, {"uuid": "emp-2"}],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/time_off_policies/p-1/add_employees")
        assert call.kwargs["json"] == {
            "employees": [{"uuid": "emp-1", "balance": "16.0"}, {"uuid": "emp-2"}]
        }
        assert result["time_off_policy"]["uuid"] == "p-1"

    def test_add_employees_requires_uuids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.add_time_off_policy_employees",
                {"time_off_policy_uuid": "p-1", "employees": [{"balance": "8"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTimeTrackingWrites:
    def test_create_time_sheet(self):
        session = _one({"uuid": "ts-1", "status": "pending"}, 201)
        adapter = _adapter_with(session)
        entries = [{"hours_worked": 8, "pay_classification": "Regular"}]
        result = adapter.execute(
            "gusto.create_time_sheet",
            {
                "company_uuid": "co-1",
                "entity_uuid": "emp-1",
                "entity_type": "Employee",
                "job_uuid": "job-1",
                "time_zone": "America/Denver",
                "shift_started_at": "2026-06-01T09:00:00-06:00",
                "shift_ended_at": "2026-06-01T17:00:00-06:00",
                "entries": entries,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/companies/co-1/time_tracking/time_sheets")
        assert call.kwargs["json"]["entity_type"] == "Employee"
        assert call.kwargs["json"]["entries"] == entries
        assert "company_uuid" not in call.kwargs["json"]
        assert result["time_sheet"]["uuid"] == "ts-1"

    def test_create_time_sheet_requires_shift_start(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_time_sheet",
                {
                    "company_uuid": "co-1",
                    "entity_uuid": "emp-1",
                    "entity_type": "Employee",
                    "time_zone": "America/Denver",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_time_sheet(self):
        session = _one({"uuid": "ts-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_time_sheet",
            {
                "time_sheet_uuid": "ts-1",
                "version": "v3",
                "shift_ended_at": "2026-06-01T18:00:00-06:00",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/time_tracking/time_sheets/ts-1")
        assert call.kwargs["json"] == {
            "version": "v3",
            "shift_ended_at": "2026-06-01T18:00:00-06:00",
        }

    def test_delete_time_sheet_sends_version_query(self):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.delete_time_sheet",
            {"time_sheet_uuid": "ts-1", "version": "v3"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/time_tracking/time_sheets/ts-1")
        assert call.kwargs["params"] == {"version": "v3"}
        assert result == {"deleted": True, "time_sheet_uuid": "ts-1"}

    def test_create_batch_forwards_idempotency_key(self):
        session = _one({"uuid": "b-1", "status": "pending"}, 202)
        adapter = _adapter_with(session)
        sheets = [{"external_id": "x-1", "entity_uuid": "emp-1"}]
        result = adapter.execute(
            "gusto.create_time_sheets_batch",
            {
                "company_uuid": "co-1",
                "idempotency_key": "batch-2026-06-01",
                "batch_action": "create",
                "time_sheets": sheets,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(
            "/companies/co-1/time_tracking/time_sheets_batches"
        )
        assert call.kwargs["json"] == {
            "idempotency_key": "batch-2026-06-01",
            "batch_action": "create",
            "time_sheets": sheets,
        }
        assert result["batch"]["uuid"] == "b-1"

    def test_create_batch_requires_idempotency_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_time_sheets_batch",
                {"company_uuid": "co-1", "time_sheets": [{"external_id": "x"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_batch_rejects_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_time_sheets_batch",
                {"company_uuid": "co-1", "idempotency_key": "k", "time_sheets": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_payroll_sync(self):
        session = _one({"uuid": "s-1", "status": "pending"}, 202)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_payroll_sync",
            {
                "company_uuid": "co-1",
                "pay_schedule_uuid": "sch-1",
                "pay_period_start_date": "2026-06-01",
                "pay_period_end_date": "2026-06-15",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/companies/co-1/time_tracking/payroll_syncs")
        assert call.kwargs["json"] == {
            "kind": "regular",
            "pay_schedule_uuid": "sch-1",
            "pay_period_start_date": "2026-06-01",
            "pay_period_end_date": "2026-06-15",
        }
        assert result["payroll_sync"]["uuid"] == "s-1"


class TestReportWrites:
    def test_create_general_ledger_report(self):
        session = _one({"request_uuid": "r-1", "aggregation": "department"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_general_ledger_report",
            {"payroll_uuid": "pay-1", "aggregation": "department"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/payrolls/pay-1/reports/general_ledger")
        assert call.kwargs["json"] == {"aggregation": "department"}
        assert result["report"]["request_uuid"] == "r-1"

    def test_integration_aggregation_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_general_ledger_report",
                {"payroll_uuid": "pay-1", "aggregation": "integration"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_integration_type_rejected_without_integration_aggregation(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_general_ledger_report",
                {
                    "payroll_uuid": "pay-1",
                    "aggregation": "job",
                    "integration_type": "qbo",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestEmployeeWrites:
    def test_list_employees_forwards_filters(self):
        session = _one([{"uuid": "emp-1"}])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.list_employees",
            {
                "company_uuid": "co-1",
                "search_term": "Ada",
                "include": ["custom_fields", "company_name"],
                "onboarded": False,
                "uuids": ["emp-1", "emp-2"],
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "search_term": "Ada",
            "include": "custom_fields,company_name",
            "onboarded": "false",
            "uuids": "emp-1,emp-2",
        }

    def test_get_employee_forwards_include(self):
        session = _one({"uuid": "emp-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.get_employee",
            {"employee_uuid": "emp-1", "include": ["all_home_addresses"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/employees/emp-1")
        assert call.kwargs["params"] == {"include": "all_home_addresses"}

    def test_create_employee(self):
        session = _one(
            {"uuid": "emp-9", "first_name": "Ada", "ssn": "", "has_ssn": True}, 201
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_employee",
            {
                "company_uuid": "co-1",
                "first_name": "Ada",
                "last_name": "Lovelace",
                "email": "ada@acme.test",
                "self_onboarding": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == DEMO_BASE + "/companies/co-1/employees"
        assert call.kwargs["json"] == {
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada@acme.test",
            "self_onboarding": True,
        }
        assert result["employee"]["uuid"] == "emp-9"
        assert "ssn" not in result["employee"]

    def test_create_employee_self_onboarding_needs_email(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_employee",
                {
                    "company_uuid": "co-1",
                    "first_name": "Ada",
                    "last_name": "Lovelace",
                    "self_onboarding": True,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_update_employee(self):
        session = _one({"uuid": "emp-1", "version": "v2"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.update_employee",
            {
                "employee_uuid": "emp-1",
                "version": "v1",
                "preferred_first_name": "Addie",
                "two_percent_shareholder": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/employees/emp-1")
        assert call.kwargs["json"] == {
            "version": "v1",
            "preferred_first_name": "Addie",
            "two_percent_shareholder": False,
        }
        assert result["employee"]["version"] == "v2"

    def test_update_employee_requires_version(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_employee",
                {"employee_uuid": "emp-1", "first_name": "Ada"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,key,path",
        [
            ("gusto.delete_employee", "employee_uuid", "/employees/x-1"),
            ("gusto.delete_home_address", "home_address_uuid", "/home_addresses/x-1"),
            ("gusto.delete_work_address", "work_address_uuid", "/work_addresses/x-1"),
            ("gusto.delete_compensation", "compensation_uuid", "/compensations/x-1"),
        ],
    )
    def test_deletes(self, capability, key, path):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {key: "x-1"}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == DEMO_BASE + path
        assert "json" not in call.kwargs
        assert result == {"deleted": True, key: "x-1"}

    def test_create_home_address(self):
        session = _one({"uuid": "h-1"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_home_address",
            {
                "employee_uuid": "emp-1",
                "street_1": "1 Main St",
                "city": "Denver",
                "state": "CO",
                "zip": "80202",
                "courtesy_withholding": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/home_addresses")
        assert call.kwargs["json"] == {
            "street_1": "1 Main St",
            "city": "Denver",
            "state": "CO",
            "zip": "80202",
            "courtesy_withholding": True,
        }
        assert result == {"home_address": {"uuid": "h-1"}}

    def test_create_home_address_requires_zip(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_home_address",
                {
                    "employee_uuid": "emp-1",
                    "street_1": "1 Main St",
                    "city": "Denver",
                    "state": "CO",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_home_address(self):
        session = _one({"uuid": "h-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_home_address",
            {"home_address_uuid": "h-1", "version": "v1", "street_2": "Apt 2"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/home_addresses/h-1")
        assert call.kwargs["json"] == {"version": "v1", "street_2": "Apt 2"}

    def test_create_work_address(self):
        session = _one({"uuid": "w-1"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_work_address",
            {
                "employee_uuid": "emp-1",
                "location_uuid": "loc-1",
                "effective_date": "2026-07-01",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/work_addresses")
        assert call.kwargs["json"] == {
            "location_uuid": "loc-1",
            "effective_date": "2026-07-01",
        }
        assert result == {"work_address": {"uuid": "w-1"}}

    def test_update_work_address(self):
        session = _one({"uuid": "w-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_work_address",
            {"work_address_uuid": "w-1", "version": "v1", "location_uuid": "loc-2"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/work_addresses/w-1")
        assert call.kwargs["json"] == {"version": "v1", "location_uuid": "loc-2"}


class TestCompensationWrites:
    def test_create(self):
        session = _one({"uuid": "comp-2"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_compensation",
            {
                "job_uuid": "job-1",
                "rate": "70000.00",
                "payment_unit": "Year",
                "flsa_status": "Exempt",
                "effective_date": "2026-07-01",
                "minimum_wage_uuids": ["mw-1"],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == DEMO_BASE + "/jobs/job-1/compensations"
        assert call.kwargs["json"] == {
            "rate": "70000.00",
            "payment_unit": "Year",
            "flsa_status": "Exempt",
            "effective_date": "2026-07-01",
            "minimum_wages": [{"uuid": "mw-1"}],
        }
        assert result == {"compensation": {"uuid": "comp-2"}}

    def test_create_requires_flsa_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_compensation",
                {"job_uuid": "job-1", "rate": "20.00", "payment_unit": "Hour"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = _one({"uuid": "comp-1", "rate": "75000.00"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_compensation",
            {"compensation_uuid": "comp-1", "version": "v1", "rate": "75000.00"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/compensations/comp-1")
        assert call.kwargs["json"] == {"version": "v1", "rate": "75000.00"}

    def test_update_rejects_non_list_minimum_wages(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_compensation",
                {
                    "compensation_uuid": "comp-1",
                    "version": "v1",
                    "minimum_wage_uuids": "mw-1",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestBenefitWrites:
    def test_list_company_benefits_forwards_filters(self):
        session = _one([{"uuid": "cb-1"}])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.list_company_benefits",
            {"company_uuid": "co-1", "active": True, "benefit_type": [5, 105]},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "active": "true",
            "benefit_type": "5,105",
        }

    def test_list_employee_benefits_forwards_paging(self):
        session = _one([{"uuid": "eb-1"}])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.list_employee_benefits",
            {"employee_uuid": "emp-1", "include": "all_benefits", "per": 500},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "include": "all_benefits",
            "per": "100",
        }

    def test_create_company_benefit(self):
        session = _one({"uuid": "cb-2"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_company_benefit",
            {
                "company_uuid": "co-1",
                "benefit_type": 1,
                "description": "Kaiser Gold",
                "active": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == DEMO_BASE + "/companies/co-1/company_benefits"
        assert call.kwargs["json"] == {
            "benefit_type": 1,
            "description": "Kaiser Gold",
            "active": True,
        }
        assert result == {"company_benefit": {"uuid": "cb-2"}}

    def test_create_company_benefit_requires_description(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_company_benefit",
                {"company_uuid": "co-1", "benefit_type": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_company_benefit(self):
        session = _one({"uuid": "cb-1", "active": False})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_company_benefit",
            {"company_benefit_uuid": "cb-1", "version": "v1", "active": False},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/company_benefits/cb-1")
        assert call.kwargs["json"] == {"version": "v1", "active": False}

    @pytest.mark.parametrize(
        "capability,key,path",
        [
            (
                "gusto.delete_company_benefit",
                "company_benefit_uuid",
                "/company_benefits/x-1",
            ),
            (
                "gusto.delete_employee_benefit",
                "employee_benefit_uuid",
                "/employee_benefits/x-1",
            ),
        ],
    )
    def test_deletes(self, capability, key, path):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {key: "x-1"}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == DEMO_BASE + path
        assert result == {"deleted": True, key: "x-1"}

    def test_update_contribution_exclusions_sends_only_known_fields(self):
        updated = [{"contribution_uuid": "k-1", "excluded": True}]
        session = _one(updated)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.update_contribution_exclusions",
            {
                "company_benefit_uuid": "cb-1",
                "contribution_exclusions": [
                    {
                        "contribution_uuid": "k-1",
                        "contribution_type": "Bonus",
                        "excluded": True,
                        "extra": "dropped",
                    }
                ],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/company_benefits/cb-1/contribution_exclusions")
        assert call.kwargs["json"] == {
            "contribution_exclusions": [
                {
                    "contribution_uuid": "k-1",
                    "contribution_type": "Bonus",
                    "excluded": True,
                }
            ]
        }
        assert result == {"contribution_exclusions": updated}

    def test_update_contribution_exclusions_requires_excluded_flag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_contribution_exclusions",
                {
                    "company_benefit_uuid": "cb-1",
                    "contribution_exclusions": [
                        {"contribution_uuid": "k-1", "contribution_type": "Bonus"}
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_employee_benefits(self):
        enrollments = [{"employee_uuid": "emp-1", "employee_deduction": "100.00"}]
        session = _one([{"uuid": "eb-1"}])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.update_company_benefit_employee_benefits",
            {"company_benefit_uuid": "cb-1", "employee_benefits": enrollments},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/company_benefits/cb-1/employee_benefits")
        assert call.kwargs["json"] == {"employee_benefits": enrollments}
        assert result == {"employee_benefits": [{"uuid": "eb-1"}]}

    @pytest.mark.parametrize(
        "enrollments", [[], [{"employee_deduction": "1"}], "emp-1", None]
    )
    def test_bulk_employee_benefits_rejects_bad_input(self, enrollments):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_company_benefit_employee_benefits",
                {"company_benefit_uuid": "cb-1", "employee_benefits": enrollments},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_create_employee_benefit(self):
        session = _one({"uuid": "eb-2"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_employee_benefit",
            {
                "employee_uuid": "emp-1",
                "company_benefit_uuid": "cb-1",
                "employee_deduction": "100.00",
                "contribution": {"type": "amount", "value": "50.00"},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/employee_benefits")
        assert call.kwargs["json"] == {
            "company_benefit_uuid": "cb-1",
            "employee_deduction": "100.00",
            "contribution": {"type": "amount", "value": "50.00"},
        }
        assert result == {"employee_benefit": {"uuid": "eb-2"}}

    def test_update_employee_benefit(self):
        session = _one({"uuid": "eb-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_employee_benefit",
            {
                "employee_benefit_uuid": "eb-1",
                "version": "v1",
                "expiration_date": "2026-12-31",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/employee_benefits/eb-1")
        assert call.kwargs["json"] == {
            "version": "v1",
            "expiration_date": "2026-12-31",
        }

    def test_create_ytd_benefit_amount(self):
        session = _no_content()
        adapter = _adapter_with(session)
        params = {
            "employee_uuid": "emp-1",
            "benefit_type": 105,
            "tax_year": 2026,
            "ytd_employee_deduction_amount": "1200.00",
            "ytd_company_contribution_amount": "0.00",
        }
        result = adapter.execute(
            "gusto.create_employee_ytd_benefit_amount", params, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(
            "/employees/emp-1/ytd_benefit_amounts_from_different_company"
        )
        body = {k: v for k, v in params.items() if k != "employee_uuid"}
        assert call.kwargs["json"] == body
        assert result == {"saved": True, "employee_uuid": "emp-1", **body}

    def test_create_ytd_benefit_amount_requires_all_amounts(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_employee_ytd_benefit_amount",
                {"employee_uuid": "emp-1", "benefit_type": 105, "tax_year": 2026},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_section603_status(self):
        session = _one({"effective_year": 2026, "is_high_earner": True}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_section603_status",
            {"employee_uuid": "emp-1", "effective_year": 2026, "is_high_earner": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/section603_high_earner_statuses")
        assert call.kwargs["json"] == {"effective_year": 2026, "is_high_earner": True}
        assert result["section603_status"]["is_high_earner"] is True

    def test_update_section603_status_patches_year(self):
        session = _one({"effective_year": 2026, "is_high_earner": False})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_section603_status",
            {
                "employee_uuid": "emp-1",
                "effective_year": 2026,
                "is_high_earner": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith(
            "/employees/emp-1/section603_high_earner_statuses/2026"
        )
        assert call.kwargs["json"] == {"is_high_earner": False}


class TestGarnishmentWrites:
    def test_create_sends_idempotency_header(self):
        session = _one({"uuid": "g-1"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_garnishment",
            {
                "employee_uuid": "emp-1",
                "idempotency_key": "garn-emp-1-2026",
                "amount": "8.00",
                "court_ordered": False,
                "description": "Loan repayment",
                "recurring": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == DEMO_BASE + "/employees/emp-1/garnishments"
        assert call.kwargs["headers"][IDEMPOTENCY_HEADER] == "garn-emp-1-2026"
        assert call.kwargs["json"] == {
            "amount": "8.00",
            "court_ordered": False,
            "description": "Loan repayment",
            "recurring": True,
        }
        assert result == {"garnishment": {"uuid": "g-1"}}

    def test_create_mints_idempotency_key_when_omitted(self):
        session = _one({"uuid": "g-1"}, 201)
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.create_garnishment",
            {"employee_uuid": "emp-1", "amount": "8.00", "court_ordered": False},
            _credentials(),
        )
        assert session.request.call_args.kwargs["headers"][IDEMPOTENCY_HEADER]

    def test_create_is_not_auto_retried(self):
        from constellation_connector import UPSTREAM_ERROR

        session = fake_session(
            [FakeResponse(503, text="busy"), FakeResponse(201, json_body={})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_garnishment",
                {"employee_uuid": "emp-1", "amount": "8.00", "court_ordered": False},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_create_rejects_oversized_idempotency_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_garnishment",
                {
                    "employee_uuid": "emp-1",
                    "idempotency_key": "k" * 129,
                    "amount": "8.00",
                    "court_ordered": False,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_child_support_needs_order_details(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_garnishment",
                {
                    "employee_uuid": "emp-1",
                    "idempotency_key": "k-1",
                    "amount": "40",
                    "court_ordered": True,
                    "garnishment_type": "child_support",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = _one({"uuid": "g-1", "active": False})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_garnishment",
            {"garnishment_uuid": "g-1", "version": "v1", "active": False},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/garnishments/g-1")
        assert call.kwargs["json"] == {"version": "v1", "active": False}
        assert IDEMPOTENCY_HEADER not in call.kwargs["headers"]


class TestRecurringReimbursementWrites:
    def test_create_sends_idempotency_header(self):
        session = _one({"uuid": "r-1"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_recurring_reimbursement",
            {
                "employee_uuid": "emp-1",
                "idempotency_key": "phone-stipend-emp-1",
                "description": "Phone stipend",
                "amount": 50,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/employees/emp-1/recurring_reimbursements")
        assert call.kwargs["headers"][IDEMPOTENCY_HEADER] == "phone-stipend-emp-1"
        assert call.kwargs["json"] == {"description": "Phone stipend", "amount": 50}
        assert result == {"recurring_reimbursement": {"uuid": "r-1"}}

    def test_create_is_not_auto_retried(self):
        session = fake_session(
            [FakeResponse(502, text="bad gateway"), FakeResponse(201, json_body={})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "gusto.create_recurring_reimbursement",
                {"employee_uuid": "emp-1", "description": "Phone", "amount": 50},
                _credentials(),
            )
        assert session.request.call_count == 1

    def test_update(self):
        session = _one({"uuid": "r-1", "amount": "60.0"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_recurring_reimbursement",
            {"recurring_reimbursement_uuid": "r-1", "version": "v1", "amount": 60},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/recurring_reimbursements/r-1")
        assert call.kwargs["json"] == {"version": "v1", "amount": 60}

    def test_delete(self):
        session = _no_content()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.delete_recurring_reimbursement",
            {"recurring_reimbursement_uuid": "r-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/recurring_reimbursements/r-1")
        assert result == {"deleted": True, "recurring_reimbursement_uuid": "r-1"}


_OCCUPATION = {
    "code": "11-1021",
    "experience_level": "skilled",
    "time_percentage": "1.0",
    "primary": True,
}


class TestSalaryEstimateWrites:
    def test_create(self):
        session = _one({"uuid": "se-1"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_salary_estimate",
            {
                "employee_uuid": "emp-1",
                "zip_code": "80202",
                "annual_net_revenue": 250000,
                "occupations": [{**_OCCUPATION, "note": "dropped"}],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == DEMO_BASE + "/employees/emp-1/salary_estimates"
        assert call.kwargs["json"] == {
            "zip_code": "80202",
            "annual_net_revenue": 250000,
            "occupations": [_OCCUPATION],
        }
        assert result == {"salary_estimate": {"uuid": "se-1"}}

    def test_create_rejects_incomplete_occupation(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_salary_estimate",
                {
                    "employee_uuid": "emp-1",
                    "zip_code": "80202",
                    "occupations": [{"code": "11-1021"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = _one({"uuid": "se-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_salary_estimate",
            {
                "salary_estimate_uuid": "se-1",
                "zip_code": "94107",
                "occupations": [_OCCUPATION],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/salary_estimates/se-1")
        assert call.kwargs["json"] == {
            "zip_code": "94107",
            "occupations": [_OCCUPATION],
        }

    def test_accept(self):
        session = _one({"uuid": "se-1", "accepted_at": "2026-06-01T00:00:00Z"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.accept_salary_estimate",
            {"salary_estimate_uuid": "se-1", "employee_job_uuid": "job-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/salary_estimates/se-1/accept")
        assert call.kwargs["json"] == {"employee_job_uuid": "job-1"}
        assert result["salary_estimate"]["accepted_at"]


class TestContractorWrites:
    def test_create_individual(self):
        session = _one({"uuid": "k-1"}, 201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.create_contractor",
            {
                "company_uuid": "co-1",
                "type": "Individual",
                "wage_type": "Hourly",
                "hourly_rate": "80.00",
                "start_date": "2026-07-01",
                "first_name": "Grace",
                "last_name": "Hopper",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == DEMO_BASE + "/companies/co-1/contractors"
        assert call.kwargs["json"] == {
            "type": "Individual",
            "wage_type": "Hourly",
            "start_date": "2026-07-01",
            "hourly_rate": "80.00",
            "first_name": "Grace",
            "last_name": "Hopper",
        }
        assert result == {"contractor": {"uuid": "k-1"}}

    def test_create_business(self):
        session = _one({"uuid": "k-2"}, 201)
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.create_contractor",
            {
                "company_uuid": "co-1",
                "type": "Business",
                "wage_type": "Fixed",
                "start_date": "2026-07-01",
                "business_name": "Acme LLC",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["business_name"] == "Acme LLC"

    @pytest.mark.parametrize(
        "extra",
        [
            {"type": "Individual", "wage_type": "Fixed", "first_name": "Grace"},
            {"type": "Business", "wage_type": "Fixed"},
            {"type": "Business", "wage_type": "Hourly", "business_name": "Acme"},
            {
                "type": "Business",
                "wage_type": "Fixed",
                "business_name": "Acme",
                "self_onboarding": True,
            },
            {
                "type": "Individual",
                "wage_type": "Fixed",
                "first_name": "Grace",
                "last_name": "Hopper",
                "file_new_hire_report": True,
            },
        ],
    )
    def test_create_rejects_missing_type_fields(self, extra):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.create_contractor",
                {"company_uuid": "co-1", "start_date": "2026-07-01", **extra},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_update(self):
        session = _one({"uuid": "k-1", "hourly_rate": "90.00"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.update_contractor",
            {"contractor_uuid": "k-1", "version": "v1", "hourly_rate": "90.00"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/contractors/k-1")
        assert call.kwargs["json"] == {"version": "v1", "hourly_rate": "90.00"}


class TestCompanyAndPayrollWrites:
    def test_list_payrolls_forwards_filters(self):
        session = _one([{"payroll_uuid": "pay-1"}])
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.list_payrolls",
            {
                "company_uuid": "co-1",
                "processing_statuses": ["processed", "unprocessed"],
                "payroll_types": ["regular", "off_cycle"],
                "include": ["totals"],
                "sort_order": "desc",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "processing_statuses": "processed,unprocessed",
            "payroll_types": "regular,off_cycle",
            "include": "totals",
            "sort_order": "desc",
        }

    @pytest.mark.parametrize(
        "capability,params,query",
        [
            (
                "gusto.list_pay_periods",
                {"company_uuid": "co-1", "payroll_types": ["regular", "transition"]},
                {"payroll_types": "regular,transition"},
            ),
            (
                "gusto.list_pay_schedules",
                {"company_uuid": "co-1", "page": 2, "per": 50},
                {"page": "2", "per": "50"},
            ),
            (
                "gusto.list_locations",
                {"company_uuid": "co-1", "per": 0},
                {"per": "1"},
            ),
            (
                "gusto.get_employee_compensations",
                {"job_uuid": "job-1", "include": "all_compensations"},
                {"include": "all_compensations"},
            ),
        ],
    )
    def test_list_paging_and_filters(self, capability, params, query):
        session = _one([])
        adapter = _adapter_with(session)
        adapter.execute(capability, params, _credentials())
        assert session.request.call_args.kwargs["params"] == query

    def test_update_company(self):
        session = _one({"uuid": "co-1", "name": "Acme", "contractor_only": False})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.update_company",
            {"company_uuid": "co-1", "contractor_only": False},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == DEMO_BASE + "/companies/co-1"
        assert call.kwargs["json"] == {"contractor_only": False}
        assert result["company"]["uuid"] == "co-1"

    @pytest.mark.parametrize("value", [True, "false", None])
    def test_update_company_only_turns_contractor_only_off(self, value):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_company",
                {"company_uuid": "co-1", "contractor_only": value},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_prepare_payroll(self):
        session = _one(
            {"payroll_uuid": "pay-1", "employee_compensations": [{"version": "v1"}]}
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.prepare_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "employee_uuids": ["emp-1"],
                "sort_by": "last_name",
                "per": 100,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == DEMO_BASE + "/companies/co-1/payrolls/pay-1/prepare"
        assert call.kwargs["params"] == {"sort_by": "last_name", "per": "100"}
        assert call.kwargs["json"] == {"employee_uuids": ["emp-1"]}
        assert result["payroll"]["payroll_uuid"] == "pay-1"
        assert result["payroll"]["employee_compensations"] == [{"version": "v1"}]

    def test_prepare_payroll_without_employees_sends_empty_body(self):
        session = _one({"payroll_uuid": "pay-1"})
        adapter = _adapter_with(session)
        adapter.execute(
            "gusto.prepare_payroll",
            {"company_uuid": "co-1", "payroll_uuid": "pay-1"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {}

    def test_update_payroll(self):
        entries = [
            {
                "employee_uuid": "emp-1",
                "version": "v1",
                "hourly_compensations": [
                    {"name": "Regular Hours", "hours": "40.000", "job_uuid": "job-1"}
                ],
            }
        ]
        session = _one({"payroll_uuid": "pay-1", "employee_compensations": entries})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gusto.update_payroll",
            {
                "company_uuid": "co-1",
                "payroll_uuid": "pay-1",
                "employee_compensations": entries,
                "fixed_withholding_rate": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == DEMO_BASE + "/companies/co-1/payrolls/pay-1"
        assert call.kwargs["json"] == {
            "employee_compensations": entries,
            "fixed_withholding_rate": False,
        }
        assert result["payroll"]["employee_compensations"] == entries

    def test_update_payroll_caps_batch_size(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        entries = [{"employee_uuid": f"emp-{i}"} for i in range(101)]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gusto.update_payroll",
                {
                    "company_uuid": "co-1",
                    "payroll_uuid": "pay-1",
                    "employee_compensations": entries,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_prepare_payroll_requires_both_scopes(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "gusto.prepare_payroll"
        )
        assert cap["required_scopes"] == ["payrolls:write", "employees:read"]


def test_extended_capabilities_are_scoped_and_flagged():
    from capabilities import CAPABILITIES, EXTENDED_CAPABILITIES, _SCOPE_OPTIONS

    effects = {c["capability_id"]: c["effect"] for c in CAPABILITIES}
    by_scope = {o["scope"]: o for o in _SCOPE_OPTIONS}
    for c in EXTENDED_CAPABILITIES:
        cid = c["capability_id"]
        primary, *extra = c["required_scopes"]
        assert all(scope in by_scope for scope in extra), cid
        option = by_scope[primary]
        assert cid in option["capabilities"], cid
        writes = primary.endswith((":write", ":manage"))
        assert (effects[cid] != "read") == writes, cid
        if writes:
            assert option["default"] is False, cid
        for name, prop in c["parameter_schema"]["properties"].items():
            text = prop.get("description", "")
            assert text, (cid, name)
            assert len(text) <= 100, (cid, name)
            assert "—" not in text and "–" not in text, (cid, name)


def test_money_moving_capabilities_require_an_idempotency_key():
    """Reads must not carry the key; anything that moves money must require it."""
    from capabilities import CAPABILITIES

    payroll = {"gusto.run_payroll", "gusto.cancel_payroll"}
    keyed = {
        *payroll,
        "gusto.create_garnishment",
        "gusto.create_recurring_reimbursement",
        "gusto.create_time_sheets_batch",
    }
    for c in CAPABILITIES:
        schema = c["parameter_schema"]
        required = schema.get("required", [])
        has_prop = "idempotency_key" in schema["properties"]
        if c["capability_id"] in keyed:
            assert has_prop, c["capability_id"]
        else:
            assert not has_prop, c["capability_id"]
        if c["capability_id"] in payroll:
            assert "idempotency_key" in required, c["capability_id"]


@pytest.mark.parametrize("capability", ["gusto.run_payroll", "gusto.cancel_payroll"])
@pytest.mark.parametrize("confirm", [False, None])
def test_payroll_mutations_require_confirm(capability, confirm):
    session = fake_session([])
    params = {"company_uuid": "co-1", "payroll_uuid": "pay-1"}
    if confirm is not None:
        params["confirm"] = confirm
    with pytest.raises(ExecutionError) as exc:
        _adapter_with(session).execute(capability, params, _credentials())
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0
