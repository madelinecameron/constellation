"""Tests for the FreshBooks adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, FreshBooksAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> FreshBooksAdapter:
    adapter = FreshBooksAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK", "expires_in": 3600, "account_id": "ABC123"}
    base.update(overrides)
    return base


# ---- get_me -----------------------------------------------------------------


class TestGetMe:
    def test_returns_memberships(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "id": 1,
                            "email": "u@x.com",
                            "first_name": "U",
                            "last_name": "X",
                            "business_memberships": [
                                {
                                    "id": "m1",
                                    "role": "owner",
                                    "business": {
                                        "id": "b1",
                                        "account_id": "ABC123",
                                        "name": "My Biz",
                                    },
                                }
                            ],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("freshbooks.get_me", {}, _credentials())
        assert result["business_memberships"][0]["account_id"] == "ABC123"


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verify_issues_one_get_me_request(self):
        session = fake_session([FakeResponse(200, json_body={"response": {"id": 1}})])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "freshbooks.get_me"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url == f"{API_BASE}/auth/api/v1/users/me"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "freshbooks.get_me")
        assert not cap.get("destructive", False)


# ---- clients ----------------------------------------------------------------


class TestClients:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "result": {
                                "clients": [
                                    {
                                        "id": 11,
                                        "fname": "Alice",
                                        "lname": "Roberts",
                                        "organization": "Acme",
                                        "email": "alice@acme.example",
                                        "currency_code": "USD",
                                    }
                                ],
                                "page": 1,
                                "pages": 1,
                                "total": 1,
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("freshbooks.list_clients", {}, _credentials())
        assert result["clients"][0]["organization"] == "Acme"
        url = session.request.call_args.args[1]
        assert "/accounting/account/ABC123/users/clients" in url

    def test_missing_account(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("freshbooks.list_clients", {}, {"access_token": "T"})
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "result": {
                                "client": {
                                    "id": 99,
                                    "fname": "New",
                                    "lname": "Client",
                                    "email": "n@x.com",
                                }
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "freshbooks.create_client",
            {"first_name": "New", "last_name": "Client", "email": "n@x.com"},
            _credentials(),
        )
        assert result["client"]["id"] == 99
        body = session.request.call_args.kwargs["json"]
        assert body["client"]["fname"] == "New"
        assert body["client"]["email"] == "n@x.com"

    def test_create_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("freshbooks.create_client", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- invoices ---------------------------------------------------------------


class TestInvoices:
    def test_list_with_status(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "result": {
                                "invoices": [
                                    {
                                        "id": 1,
                                        "invoice_number": "INV-1",
                                        "v3_status": "paid",
                                        "customerid": 11,
                                        "amount": {"amount": "200", "code": "USD"},
                                        "lines": [
                                            {
                                                "name": "Consulting",
                                                "qty": 2,
                                                "unit_cost": {
                                                    "amount": "100",
                                                    "code": "USD",
                                                },
                                            }
                                        ],
                                    }
                                ]
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "freshbooks.list_invoices",
            {"status": "paid"},
            _credentials(),
        )
        assert result["invoices"][0]["v3_status"] == "paid"
        params = session.request.call_args.kwargs["params"]
        assert params["search[v3_status]"] == "paid"

    def test_list_date_and_number_filters(self):
        session = fake_session([_wrapped({"invoices": []})])
        _adapter_with(session).execute(
            "freshbooks.list_invoices",
            {
                "status": "overdue",
                "invoice_number": "INV-1",
                "date_min": "2026-01-01",
                "updated_min": "2026-02-01",
                "updated_max": "2026-03-01",
            },
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["search[v3_status]"] == "overdue"
        assert params["search[invoice_number_like]"] == "INV-1"
        assert params["search[date_min]"] == "2026-01-01"
        assert params["search[updated_min]"] == "2026-02-01"
        assert params["search[updated_max]"] == "2026-03-01"

    def test_create_requires_lines(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.create_invoice",
                {"client_id": "11", "line_items": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "result": {"invoice": {"id": 5, "invoice_number": "INV-5"}}
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "freshbooks.create_invoice",
            {
                "client_id": "11",
                "line_items": [
                    {"name": "Hour", "qty": 10, "unit_cost": 75, "currency": "USD"},
                ],
                "create_date": "2026-04-23",
                "due_offset_days": 30,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]["invoice"]
        assert body["customerid"] == 11
        assert body["lines"][0]["unit_cost"] == {"amount": "75", "code": "USD"}
        assert body["create_date"] == "2026-04-23"
        assert body["due_offset_days"] == 30


class TestExpenses:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "result": {
                                "expenses": [
                                    {
                                        "id": 1,
                                        "amount": {"amount": "12.50", "code": "USD"},
                                        "date": "2026-04-23",
                                        "vendor": "Coffee shop",
                                        "categoryid": 7,
                                        "status": 0,
                                    }
                                ]
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("freshbooks.list_expenses", {}, _credentials())
        assert result["expenses"][0]["vendor"] == "Coffee shop"


# ---- helpers for new capabilities -------------------------------------------


def _ok(body: dict) -> FakeResponse:
    return FakeResponse(200, json_body=body)


def _wrapped(result: dict) -> FakeResponse:
    return _ok({"response": {"result": result}})


def _call(session, index: int = -1):
    call = session.request.call_args_list[index]
    return call.args[0], call.args[1], call.kwargs


ACCT = f"{API_BASE}/accounting/account/ABC123"


# ---- accounting CRUD table --------------------------------------------------

LIST_CASES = [
    ("list_invoice_profiles", "invoice_profiles/invoice_profiles", "invoice_profiles"),
    ("list_estimates", "estimates/estimates", "estimates"),
    ("list_credit_notes", "credit_notes/credit_notes", "credit_notes"),
    ("list_payments", "payments/payments", "payments"),
    (
        "list_other_income",
        "other_incomes/other_incomes",
        "other_incomes",
        "other_income",
    ),
    ("list_taxes", "taxes/taxes", "taxes"),
    ("list_items", "items/items", "items"),
    ("list_tasks", "projects/tasks", "tasks"),
    ("list_expense_categories", "expenses/categories", "categories"),
    ("list_bills", "bills/bills", "bills"),
    ("list_bill_vendors", "bill_vendors/bill_vendors", "bill_vendors"),
    ("list_bill_payments", "bill_payments/bill_payments", "bill_payments"),
    ("list_gateways", "systems/gateways", "gateways"),
]


@pytest.mark.parametrize("case", LIST_CASES, ids=lambda case: case[0])
def test_accounting_list(case):
    cap, path, plural = case[:3]
    key = case[3] if len(case) > 3 else plural
    session = fake_session(
        [_wrapped({key: [{"id": 1}], "page": 2, "pages": 3, "total": 21})]
    )
    result = _adapter_with(session).execute(
        f"freshbooks.{cap}", {"page": 2, "per_page": 500}, _credentials()
    )
    method, url, kwargs = _call(session)
    assert method == "GET"
    assert url == f"{ACCT}/{path}"
    assert kwargs["params"]["page"] == "2"
    assert kwargs["params"]["per_page"] == "100"
    assert result == {plural: [{"id": 1}], "page": 2, "pages": 3, "total": 21}


GET_CASES = [
    (
        "get_invoice_profile",
        "invoice_profile_id",
        "invoice_profiles/invoice_profiles",
        "invoice_profile",
    ),
    ("get_estimate", "estimate_id", "estimates/estimates", "estimate"),
    ("get_credit_note", "credit_note_id", "credit_notes/credit_notes", "credit_note"),
    ("get_payment", "payment_id", "payments/payments", "payment"),
    ("get_other_income", "income_id", "other_incomes/other_incomes", "other_income"),
    ("get_tax", "tax_id", "taxes/taxes", "tax"),
    ("get_item", "item_id", "items/items", "item"),
    ("get_task", "task_id", "projects/tasks", "task"),
    ("get_expense", "expense_id", "expenses/expenses", "expense"),
    ("get_expense_category", "category_id", "expenses/categories", "category"),
    ("get_bill", "bill_id", "bills/bills", "bill"),
    ("get_bill_vendor", "vendor_id", "bill_vendors/bill_vendors", "bill_vendor"),
    (
        "get_bill_payment",
        "bill_payment_id",
        "bill_payments/bill_payments",
        "bill_payment",
    ),
]


@pytest.mark.parametrize("cap,id_param,path,key", GET_CASES)
def test_accounting_get(cap, id_param, path, key):
    session = fake_session([_wrapped({key: {"id": 7, "name": "x"}})])
    result = _adapter_with(session).execute(
        f"freshbooks.{cap}", {id_param: "7"}, _credentials()
    )
    method, url, _ = _call(session)
    assert (method, url) == ("GET", f"{ACCT}/{path}/7")
    assert result == {key: {"id": 7, "name": "x"}}


DELETE_CASES = [
    ("delete_client", "client_id", "users/clients", "client", "PUT"),
    ("delete_invoice", "invoice_id", "invoices/invoices", "invoice", "PUT"),
    (
        "delete_invoice_profile",
        "invoice_profile_id",
        "invoice_profiles/invoice_profiles",
        "invoice_profile",
        "PUT",
    ),
    ("delete_estimate", "estimate_id", "estimates/estimates", "estimate", "PUT"),
    (
        "delete_credit_note",
        "credit_note_id",
        "credit_notes/credit_notes",
        "credit_note",
        "PUT",
    ),
    ("delete_payment", "payment_id", "payments/payments", "payment", "PUT"),
    (
        "delete_other_income",
        "income_id",
        "other_incomes/other_incomes",
        "other_income",
        "DELETE",
    ),
    ("delete_tax", "tax_id", "taxes/taxes", "tax", "DELETE"),
    ("delete_item", "item_id", "items/items", "item", "PUT"),
    ("delete_task", "task_id", "projects/tasks", "task", "PUT"),
    ("delete_expense", "expense_id", "expenses/expenses", "expense", "PUT"),
    ("delete_bill", "bill_id", "bills/bills", "bill", "PUT"),
    (
        "delete_bill_vendor",
        "vendor_id",
        "bill_vendors/bill_vendors",
        "bill_vendor",
        "PUT",
    ),
    (
        "delete_bill_payment",
        "bill_payment_id",
        "bill_payments/bill_payments",
        "bill_payment",
        "PUT",
    ),
    ("delete_gateway", "gateway_id", "systems/gateways", "gateway", "DELETE"),
]


@pytest.mark.parametrize("cap,id_param,path,key,verb", DELETE_CASES)
def test_accounting_delete(cap, id_param, path, key, verb):
    session = fake_session([_ok({"response": {}})])
    result = _adapter_with(session).execute(
        f"freshbooks.{cap}", {id_param: "9"}, _credentials()
    )
    method, url, kwargs = _call(session)
    assert (method, url) == (verb, f"{ACCT}/{path}/9")
    if verb == "PUT":
        assert kwargs["json"] == {key: {"vis_state": 1}}
    assert result == {"deleted": True, id_param: "9"}


CREATE_CASES = [
    (
        "create_estimate",
        {
            "client_id": "11",
            "currency_code": "CAD",
            "line_items": [{"name": "Design", "qty": 2, "unit_cost": 50}],
        },
        "estimates/estimates",
        "estimate",
        {
            "customerid": 11,
            "currency_code": "CAD",
            "lines": [
                {
                    "name": "Design",
                    "qty": "2",
                    "unit_cost": {"amount": "50", "code": "CAD"},
                    "type": "0",
                }
            ],
        },
    ),
    (
        "create_credit_note",
        {
            "client_id": "11",
            "credit_type": "goodwill",
            "line_items": [
                {
                    "name": "Refund",
                    "unit_cost": 20,
                    "tax_name1": "GST",
                    "tax_amount1": 5,
                }
            ],
        },
        "credit_notes/credit_notes",
        "credit_note",
        {
            "clientid": 11,
            "credit_type": "goodwill",
            "lines": [
                {
                    "name": "Refund",
                    "qty": "1",
                    "unit_cost": {"amount": "20"},
                    "type": "0",
                    "taxName1": "GST",
                    "taxAmount1": "5",
                }
            ],
        },
    ),
    (
        "create_invoice_profile",
        {
            "client_id": "11",
            "frequency": "m",
            "number_recurring": 0,
            "send_email": True,
            "line_items": [{"name": "Retainer", "unit_cost": 1000}],
        },
        "invoice_profiles/invoice_profiles",
        "invoice_profile",
        {
            "customerid": 11,
            "frequency": "m",
            "numberRecurring": 0,
            "send_email": True,
            "lines": [
                {
                    "name": "Retainer",
                    "qty": "1",
                    "unit_cost": {"amount": "1000"},
                    "type": "0",
                }
            ],
        },
    ),
    (
        "create_payment",
        {
            "invoice_id": "5",
            "amount": 120.5,
            "currency_code": "USD",
            "date": "2026-05-01",
            "type": "Check",
            "send_client_notification": False,
        },
        "payments/payments",
        "payment",
        {
            "invoiceid": 5,
            "amount": {"amount": "120.5", "code": "USD"},
            "date": "2026-05-01",
            "type": "Check",
            "send_client_notification": False,
        },
    ),
    (
        "create_other_income",
        {
            "amount": 30,
            "category_name": "online_sales",
            "date": "2026-05-02",
            "source": "Etsy",
            "taxes": [{"name": "HST", "amount": 3.9}],
        },
        "other_incomes/other_incomes",
        "other_income",
        {
            "amount": {"amount": "30"},
            "category_name": "online_sales",
            "date": "2026-05-02",
            "source": "Etsy",
            "taxes": [{"name": "HST", "amount": "3.9"}],
        },
    ),
    (
        "create_tax",
        {"name": "GST", "amount": 5, "compound": False},
        "taxes/taxes",
        "tax",
        {"name": "GST", "amount": "5", "compound": False},
    ),
    (
        "create_item",
        {
            "name": "Widget",
            "unit_cost": 9.99,
            "currency_code": "USD",
            "tax1": "3",
            "sku": "W-1",
        },
        "items/items",
        "item",
        {
            "name": "Widget",
            "unit_cost": {"amount": "9.99", "code": "USD"},
            "tax1": 3,
            "sku": "W-1",
        },
    ),
    (
        "create_task",
        {"name": "Design", "rate": 80, "billable": True},
        "projects/tasks",
        "task",
        {"name": "Design", "rate": {"amount": "80"}, "billable": True},
    ),
    (
        "create_expense",
        {
            "amount": 12.5,
            "currency_code": "USD",
            "category_id": "7",
            "staff_id": "1",
            "date": "2026-05-03",
            "vendor": "Cafe",
            "tax_name1": "GST",
            "tax_amount1": 0.63,
        },
        "expenses/expenses",
        "expense",
        {
            "amount": {"amount": "12.5", "code": "USD"},
            "categoryid": 7,
            "staffid": 1,
            "date": "2026-05-03",
            "vendor": "Cafe",
            "taxName1": "GST",
            "taxAmount1": {"amount": "0.63", "code": "USD"},
        },
    ),
    (
        "create_bill",
        {
            "vendor_id": "4",
            "issue_date": "2026-05-04",
            "due_offset_days": 30,
            "currency_code": "USD",
            "line_items": [
                {
                    "category_id": "7",
                    "quantity": 2,
                    "unit_cost": 15,
                    "tax_name1": "GST",
                    "tax_percent1": 5,
                }
            ],
        },
        "bills/bills",
        "bill",
        {
            "vendorid": 4,
            "issue_date": "2026-05-04",
            "due_offset_days": 30,
            "currency_code": "USD",
            "lines": [
                {
                    "categoryid": 7,
                    "quantity": 2,
                    "unit_cost": {"amount": "15", "code": "USD"},
                    "tax_name1": "GST",
                    "tax_percent1": 5,
                }
            ],
        },
    ),
    (
        "create_bill_vendor",
        {
            "vendor_name": "Paper Co",
            "primary_contact_email": "ap@paper.example",
            "is_1099": True,
        },
        "bill_vendors/bill_vendors",
        "bill_vendor",
        {
            "vendor_name": "Paper Co",
            "primary_contact_email": "ap@paper.example",
            "is_1099": True,
        },
    ),
    (
        "create_bill_payment",
        {
            "bill_id": "8",
            "amount": 40,
            "currency_code": "USD",
            "paid_date": "2026-05-05",
            "payment_type": "Check",
        },
        "bill_payments/bill_payments",
        "bill_payment",
        {
            "billid": 8,
            "amount": {"amount": "40", "code": "USD"},
            "paid_date": "2026-05-05",
            "payment_type": "Check",
        },
    ),
]


@pytest.mark.parametrize("cap,params,path,key,expected", CREATE_CASES)
def test_accounting_create(cap, params, path, key, expected):
    session = fake_session([_wrapped({key: {"id": 100}})])
    result = _adapter_with(session).execute(f"freshbooks.{cap}", params, _credentials())
    method, url, kwargs = _call(session)
    assert (method, url) == ("POST", f"{ACCT}/{path}")
    assert kwargs["json"] == {key: expected}
    assert kwargs["headers"]["Content-Type"] == "application/json"
    assert result == {key: {"id": 100}}


UPDATE_CASES = [
    (
        "update_invoice_profile",
        "invoice_profile_id",
        "invoice_profiles/invoice_profiles",
        "invoice_profile",
        {"disable": True},
        {"disable": True},
    ),
    (
        "update_estimate",
        "estimate_id",
        "estimates/estimates",
        "estimate",
        {"notes": "n"},
        {"notes": "n"},
    ),
    (
        "update_credit_note",
        "credit_note_id",
        "credit_notes/credit_notes",
        "credit_note",
        {"terms": "t"},
        {"terms": "t"},
    ),
    (
        "update_payment",
        "payment_id",
        "payments/payments",
        "payment",
        {"note": "ref 1"},
        {"note": "ref 1"},
    ),
    (
        "update_other_income",
        "income_id",
        "other_incomes/other_incomes",
        "other_income",
        {"source": "Shop"},
        {"source": "Shop"},
    ),
    (
        "update_tax",
        "tax_id",
        "taxes/taxes",
        "tax",
        {"number": "123"},
        {"number": "123"},
    ),
    (
        "update_item",
        "item_id",
        "items/items",
        "item",
        {"inventory": 4},
        {"inventory": "4"},
    ),
    (
        "update_task",
        "task_id",
        "projects/tasks",
        "task",
        {"description": "d"},
        {"description": "d"},
    ),
    (
        "update_expense",
        "expense_id",
        "expenses/expenses",
        "expense",
        {"vendor": "V"},
        {"vendor": "V"},
    ),
    (
        "update_bill",
        "bill_id",
        "bills/bills",
        "bill",
        {"bill_number": "B-1"},
        {"bill_number": "B-1"},
    ),
    (
        "update_bill_vendor",
        "vendor_id",
        "bill_vendors/bill_vendors",
        "bill_vendor",
        {"phone": "555"},
        {"phone": "555"},
    ),
    (
        "update_bill_payment",
        "bill_payment_id",
        "bill_payments/bill_payments",
        "bill_payment",
        {"note": "n"},
        {"note": "n"},
    ),
]


@pytest.mark.parametrize("cap,id_param,path,key,params,expected", UPDATE_CASES)
def test_accounting_update(cap, id_param, path, key, params, expected):
    session = fake_session([_wrapped({key: {"id": 3}})])
    result = _adapter_with(session).execute(
        f"freshbooks.{cap}", {id_param: "3", **params}, _credentials()
    )
    method, url, kwargs = _call(session)
    assert (method, url) == ("PUT", f"{ACCT}/{path}/3")
    assert kwargs["json"] == {key: expected}
    assert result == {key: {"id": 3}}


class TestAccountingEdges:
    def test_update_vis_state_sends_only_vis_state(self):
        session = fake_session([_wrapped({"bill": {"id": 3, "vis_state": 2}})])
        _adapter_with(session).execute(
            "freshbooks.update_bill",
            {"bill_id": "3", "vis_state": 2, "bill_number": "ignored"},
            _credentials(),
        )
        assert _call(session)[2]["json"] == {"bill": {"vis_state": 2}}

    def test_update_without_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("freshbooks.update_item", {"item_id": "3"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.create_payment", {"invoice_id": "5"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_path_traversal_in_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.get_estimate", {"estimate_id": "../1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_trailing_newline_in_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.get_estimate", {"estimate_id": "123\n"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_lines_without_currency_omit_code(self):
        session = fake_session([_wrapped({"invoice": {"id": 5}})])
        _adapter_with(session).execute(
            "freshbooks.update_invoice",
            {"invoice_id": "5", "line_items": [{"unit_cost": 5}]},
            _credentials(),
        )
        assert _call(session)[2]["json"] == {
            "invoice": {
                "lines": [{"qty": "1", "unit_cost": {"amount": "5"}, "type": "0"}]
            }
        }

    def test_bill_line_uses_line_currency_from_document(self):
        session = fake_session([_wrapped({"bill": {"id": 3}})])
        _adapter_with(session).execute(
            "freshbooks.update_bill",
            {"bill_id": "3", "line_items": [{"category_id": "7", "unit_cost": 9}]},
            _credentials(),
        )
        line = _call(session)[2]["json"]["bill"]["lines"][0]
        assert line["unit_cost"] == {"amount": "9"}

    def test_create_is_not_retried_on_server_error(self):
        session = fake_session([FakeResponse(503), _wrapped({"payment": {"id": 1}})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "freshbooks.create_payment",
                {"invoice_id": "5", "amount": 10, "date": "2026-05-01", "type": "Cash"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_read_is_retried_on_server_error(self):
        session = fake_session([FakeResponse(503), _wrapped({"taxes": []})])
        _adapter_with(session).execute("freshbooks.list_taxes", {}, _credentials())
        assert session.request.call_count == 2

    def test_rejects_bad_account_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.list_taxes", {"account_id": "x/../y"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_filters_become_search_params(self):
        session = fake_session([_wrapped({"payments": []})])
        _adapter_with(session).execute(
            "freshbooks.list_payments",
            {"invoice_id": "5", "date_min": "2026-01-01"},
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["search[invoiceid]"] == "5"
        assert params["search[date_min]"] == "2026-01-01"

    def test_bool_filter(self):
        session = fake_session([_wrapped({"tasks": []})])
        _adapter_with(session).execute(
            "freshbooks.list_tasks", {"billable": False}, _credentials()
        )
        assert _call(session)[2]["params"]["search[billable]"] == "false"

    def test_list_expenses_filters(self):
        session = fake_session([_wrapped({"expenses": []})])
        _adapter_with(session).execute(
            "freshbooks.list_expenses",
            {"category_id": "7", "vendor": "Cafe"},
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["search[categoryid]"] == "7"
        assert params["search[vendor]"] == "Cafe"


# ---- clients and invoices ----------------------------------------------------


class TestClientUpdates:
    def test_update_client(self):
        session = fake_session(
            [_wrapped({"client": {"id": 11, "fname": "Al", "organization": "Acme"}})]
        )
        result = _adapter_with(session).execute(
            "freshbooks.update_client",
            {
                "client_id": "11",
                "first_name": "Al",
                "notes": "VIP",
                "postal_code": "M5V",
                "contacts": [{"email": "b@acme.example", "first_name": "Bo"}],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACCT}/users/clients/11")
        assert kwargs["json"] == {
            "client": {
                "fname": "Al",
                "note": "VIP",
                "p_code": "M5V",
                "contacts": [{"email": "b@acme.example", "fname": "Bo"}],
            }
        }
        assert result["client"]["first_name"] == "Al"


class TestInvoiceActions:
    def test_update_invoice(self):
        session = fake_session([_wrapped({"invoice": {"id": 5, "v3_status": "draft"}})])
        result = _adapter_with(session).execute(
            "freshbooks.update_invoice",
            {"invoice_id": "5", "due_offset_days": 15, "notes": "Thanks"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACCT}/invoices/invoices/5")
        assert kwargs["json"] == {"invoice": {"due_offset_days": 15, "notes": "Thanks"}}
        assert result["invoice"]["v3_status"] == "draft"

    def test_send_invoice(self):
        session = fake_session([_wrapped({"invoice": {"id": 5, "v3_status": "sent"}})])
        result = _adapter_with(session).execute(
            "freshbooks.send_invoice",
            {
                "invoice_id": "5",
                "email_recipients": ["a@x.example"],
                "email_subject": "Invoice",
                "email_include_pdf": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACCT}/invoices/invoices/5")
        assert kwargs["json"] == {
            "invoice": {
                "action_email": True,
                "email_recipients": ["a@x.example"],
                "email_include_pdf": True,
                "invoice_customized_email": {"subject": "Invoice"},
            }
        }
        assert result["invoice"]["v3_status"] == "sent"

    def test_send_is_not_retried_on_server_error(self):
        session = fake_session([FakeResponse(502), _wrapped({"invoice": {"id": 5}})])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "freshbooks.send_invoice", {"invoice_id": "5"}, _credentials()
            )
        assert session.request.call_count == 1

    def test_mark_sent(self):
        session = fake_session([_wrapped({"invoice": {"id": 5}})])
        _adapter_with(session).execute(
            "freshbooks.mark_invoice_sent", {"invoice_id": "5"}, _credentials()
        )
        assert _call(session)[2]["json"] == {"invoice": {"action_mark_as_sent": True}}


class TestOnlinePayments:
    def test_get_invoice_options(self):
        session = fake_session([_ok({"payment_options": {"gateway_name": "stripe"}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_invoice_payment_options",
            {"invoice_id": "5"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "GET",
            f"{API_BASE}/payments/account/ABC123/invoice/5/payment_options",
        )
        assert result["payment_options"]["gateway_name"] == "stripe"

    def test_add_invoice_option(self):
        session = fake_session([_ok({"payment_options": {"has_credit_card": True}})])
        _adapter_with(session).execute(
            "freshbooks.add_invoice_payment_option",
            {"invoice_id": "5", "gateway_name": "stripe", "has_credit_card": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url.endswith("/payments/account/ABC123/invoice/5/payment_options")
        assert kwargs["json"] == {
            "gateway_name": "stripe",
            "entity_id": "5",
            "entity_type": "invoice",
            "has_credit_card": True,
        }

    def test_default_options(self):
        session = fake_session([_ok({"payment_options": {"entity_type": "invoice"}})])
        _adapter_with(session).execute(
            "freshbooks.get_default_payment_options", {}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert url == f"{API_BASE}/payments/account/ABC123/payment_options"
        assert kwargs["params"] == {"entity_type": "invoice"}


# ---- identity and team --------------------------------------------------------


class TestTeam:
    def test_get_me_returns_business_uuid(self):
        session = fake_session(
            [
                _ok(
                    {
                        "response": {
                            "id": 1,
                            "business_memberships": [
                                {
                                    "business": {
                                        "id": 77,
                                        "business_uuid": "uuid-1",
                                        "account_id": "ABC123",
                                    }
                                }
                            ],
                        }
                    }
                )
            ]
        )
        result = _adapter_with(session).execute("freshbooks.get_me", {}, _credentials())
        assert result["business_memberships"][0]["business_uuid"] == "uuid-1"

    def test_list_team_members(self):
        session = fake_session(
            [
                _ok(
                    {
                        "response": [{"uuid": "u1"}],
                        "meta": {"page": 1, "per_page": 50, "total": 1},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "freshbooks.list_team_members",
            {"business_id": "77", "active": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert url == f"{API_BASE}/auth/api/v1/businesses/77/team_members"
        assert kwargs["params"]["active"] == "true"
        assert result["team_members"] == [{"uuid": "u1"}]
        assert result["total"] == 1

    def test_get_team_member(self):
        session = fake_session([_ok({"response": {"uuid": "u1"}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_team_member",
            {"team_member_id": "u1"},
            _credentials(business_id="77"),
        )
        assert (
            _call(session)[1] == f"{API_BASE}/auth/api/v1/businesses/77/team_members/u1"
        )
        assert result == {"team_member": {"uuid": "u1"}}

    def test_business_id_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("freshbooks.list_team_members", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- projects, services, time --------------------------------------------------


PROJ = f"{API_BASE}/projects/business/77"


class TestProjects:
    def test_list(self):
        session = fake_session(
            [
                _ok(
                    {
                        "projects": [{"id": 1}],
                        "meta": {"page": 1, "pages": 1, "total": 1},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "freshbooks.list_projects",
            {"business_id": "77", "complete": False, "sort": "-due_date"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{PROJ}/projects")
        assert kwargs["params"]["complete"] == "false"
        assert kwargs["params"]["sort"] == "-due_date"
        assert "Content-Type" not in kwargs["headers"]
        assert result == {"projects": [{"id": 1}], "page": 1, "pages": 1, "total": 1}

    def test_get(self):
        session = fake_session([_ok({"project": {"id": 2}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_project",
            {"business_id": "77", "project_id": "2"},
            _credentials(),
        )
        assert _call(session)[1] == f"{PROJ}/project/2"
        assert result == {"project": {"id": 2}}

    def test_create(self):
        session = fake_session([_ok({"project": {"id": 3}})])
        _adapter_with(session).execute(
            "freshbooks.create_project",
            {
                "business_id": "77",
                "title": "Site",
                "client_id": "11",
                "project_type": "fixed_price",
                "fixed_price": 600,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PROJ}/project")
        assert kwargs["json"] == {
            "project": {
                "title": "Site",
                "client_id": 11,
                "project_type": "fixed_price",
                "fixed_price": "600",
            }
        }

    def test_update(self):
        session = fake_session([_ok({"project": {"id": 3}})])
        _adapter_with(session).execute(
            "freshbooks.update_project",
            {"business_id": "77", "project_id": "3", "due_date": "2026-09-01"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{PROJ}/project/3")
        assert kwargs["json"] == {"project": {"due_date": "2026-09-01"}}

    def test_delete(self):
        session = fake_session([_ok({"response": {}})])
        result = _adapter_with(session).execute(
            "freshbooks.delete_project",
            {"business_id": "77", "project_id": "3"},
            _credentials(),
        )
        assert _call(session)[:2] == ("DELETE", f"{PROJ}/project/3")
        assert result == {"deleted": True, "project_id": "3"}


SVC = f"{API_BASE}/comments/business/77"


class TestServices:
    def test_list(self):
        session = fake_session([_ok({"services": [{"id": 1}], "meta": {"total": 1}})])
        result = _adapter_with(session).execute(
            "freshbooks.list_services", {"business_id": "77"}, _credentials()
        )
        assert _call(session)[:2] == ("GET", f"{SVC}/services")
        assert result["services"] == [{"id": 1}]

    def test_get(self):
        session = fake_session([_ok({"service": {"id": 4}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_service",
            {"business_id": "77", "service_id": "4"},
            _credentials(),
        )
        assert _call(session)[1] == f"{SVC}/service/4"
        assert result == {"service": {"id": 4}}

    def test_create(self):
        session = fake_session([_ok({"service": {"id": 4, "name": "Design"}})])
        _adapter_with(session).execute(
            "freshbooks.create_service",
            {"business_id": "77", "name": "Design", "billable": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{SVC}/service")
        assert kwargs["json"] == {"service": {"name": "Design", "billable": True}}

    def test_get_rate(self):
        session = fake_session([_ok({"service_rate": {"rate": "10.00"}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_service_rate",
            {"business_id": "77", "service_id": "4"},
            _credentials(),
        )
        assert _call(session)[1] == f"{SVC}/service/4/rate"
        assert result == {"service_rate": {"rate": "10.00"}}

    @pytest.mark.parametrize(
        "cap,verb",
        [("create_service_rate", "POST"), ("update_service_rate", "PUT")],
    )
    def test_set_rate(self, cap, verb):
        session = fake_session([_ok({"service_rate": {"rate": "95"}})])
        result = _adapter_with(session).execute(
            f"freshbooks.{cap}",
            {"business_id": "77", "service_id": "4", "rate": 95},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (verb, f"{SVC}/service/4/rate")
        assert kwargs["json"] == {"service_rate": {"rate": "95"}}
        assert result == {"service_rate": {"rate": "95"}}


TIME = f"{API_BASE}/timetracking/business/77/time_entries"


class TestTimeEntries:
    def test_list(self):
        session = fake_session(
            [
                _ok(
                    {
                        "time_entries": [{"id": 1}],
                        "meta": {"page": 1, "pages": 1, "total": 1},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "freshbooks.list_time_entries",
            {
                "business_id": "77",
                "started_from": "2026-01-01T00:00:00Z",
                "billed": False,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", TIME)
        assert kwargs["params"]["started_from"] == "2026-01-01T00:00:00Z"
        assert kwargs["params"]["billed"] == "false"
        assert result["time_entries"] == [{"id": 1}]

    def test_list_identity_and_deleted_filters(self):
        session = fake_session([_ok({"time_entries": [], "meta": {}})])
        _adapter_with(session).execute(
            "freshbooks.list_time_entries",
            {
                "business_id": "77",
                "identity_id": "9",
                "include_deleted": True,
                "project_id": "3",
            },
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["identity_id"] == "9"
        assert params["include_deleted"] == "true"
        assert "project_id" not in params

    def test_get(self):
        session = fake_session([_ok({"time_entry": {"id": 5}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_time_entry",
            {"business_id": "77", "time_entry_id": "5"},
            _credentials(),
        )
        assert _call(session)[1] == f"{TIME}/5"
        assert result == {"time_entry": {"id": 5}}

    def test_create(self):
        session = fake_session([_ok({"time_entry": {"id": 5}})])
        _adapter_with(session).execute(
            "freshbooks.create_time_entry",
            {
                "business_id": "77",
                "duration": 3600,
                "started_at": "2026-01-05T14:00:00Z",
                "project_id": "2",
                "note": "Design",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", TIME)
        assert kwargs["json"] == {
            "time_entry": {
                "is_logged": True,
                "duration": 3600,
                "started_at": "2026-01-05T14:00:00Z",
                "project_id": 2,
                "note": "Design",
            }
        }

    def test_create_requires_duration(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.create_time_entry",
                {"business_id": "77", "started_at": "2026-01-05T14:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session([_ok({"time_entry": {"id": 5}})])
        _adapter_with(session).execute(
            "freshbooks.update_time_entry",
            {"business_id": "77", "time_entry_id": "5", "billed": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{TIME}/5")
        assert kwargs["json"] == {"time_entry": {"billed": True}}

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "freshbooks.delete_time_entry",
            {"business_id": "77", "time_entry_id": "5"},
            _credentials(),
        )
        assert _call(session)[:2] == ("DELETE", f"{TIME}/5")
        assert result == {"deleted": True, "time_entry_id": "5"}


# ---- webhooks -------------------------------------------------------------------


CB = f"{API_BASE}/events/account/ABC123/events/callbacks"


class TestCallbacks:
    def test_list(self):
        session = fake_session(
            [_wrapped({"callbacks": [{"callbackid": 1}], "total": 1})]
        )
        result = _adapter_with(session).execute(
            "freshbooks.list_callbacks", {}, _credentials()
        )
        assert _call(session)[:2] == ("GET", CB)
        assert result["callbacks"] == [{"callbackid": 1}]

    def test_get(self):
        session = fake_session([_wrapped({"callback": {"callbackid": 1}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_callback", {"callback_id": "1"}, _credentials()
        )
        assert _call(session)[1] == f"{CB}/1"
        assert result == {"callback": {"callbackid": 1}}

    def test_create(self):
        session = fake_session(
            [_wrapped({"callback": {"callbackid": 2, "verified": False}})]
        )
        result = _adapter_with(session).execute(
            "freshbooks.create_callback",
            {"event": "invoice.create", "uri": "https://hooks.example/fb"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", CB)
        assert kwargs["json"] == {
            "callback": {"event": "invoice.create", "uri": "https://hooks.example/fb"}
        }
        assert result["callback"]["verified"] is False

    def test_verify(self):
        session = fake_session(
            [_wrapped({"callback": {"callbackid": 2, "verified": True}})]
        )
        _adapter_with(session).execute(
            "freshbooks.verify_callback",
            {"callback_id": "2", "verifier": "code123"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{CB}/2")
        assert kwargs["json"] == {"callback": {"verifier": "code123"}}

    def test_resend(self):
        session = fake_session([_wrapped({"callback": {"callbackid": 2}})])
        _adapter_with(session).execute(
            "freshbooks.resend_callback_verification",
            {"callback_id": "2"},
            _credentials(),
        )
        assert _call(session)[2]["json"] == {"callback": {"resend": True}}

    def test_delete(self):
        session = fake_session([_ok({"response": {}})])
        result = _adapter_with(session).execute(
            "freshbooks.delete_callback", {"callback_id": "2"}, _credentials()
        )
        assert _call(session)[:2] == ("DELETE", f"{CB}/2")
        assert result == {"deleted": True, "callback_id": "2"}


# ---- ledger and journal entries --------------------------------------------------


BIZ = f"{API_BASE}/accounting/businesses/uuid-1"


class TestLedger:
    def test_get_account(self):
        session = fake_session([_ok({"data": {"uuid": "acc-1", "name": "Cash"}})])
        result = _adapter_with(session).execute(
            "freshbooks.get_ledger_account",
            {"account_uuid": "acc-1"},
            _credentials(business_uuid="uuid-1"),
        )
        assert _call(session)[:2] == ("GET", f"{BIZ}/ledger_accounts/accounts/acc-1")
        assert result == {"ledger_account": {"uuid": "acc-1", "name": "Cash"}}

    def test_create_account(self):
        session = fake_session([_ok({"data": {"uuid": "acc-2"}})])
        _adapter_with(session).execute(
            "freshbooks.create_ledger_account",
            {
                "business_uuid": "uuid-1",
                "name": "Savings",
                "type": "asset",
                "number": "1010",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{BIZ}/ledger_accounts/accounts")
        assert kwargs["json"] == {"name": "Savings", "number": "1010", "type": "asset"}

    def test_list_journal_entries(self):
        session = fake_session(
            [
                _ok(
                    {
                        "manualJournalEntries": [{"id": "je-1"}],
                        "page": {"number": 1, "size": 50, "pages": 1, "total": 1},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "freshbooks.list_journal_entries",
            {"business_uuid": "uuid-1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{BIZ}/journal_entries")
        assert kwargs["headers"]["x-api-version"] == "2023-09-25"
        assert kwargs["params"] == {"page_number": "1", "page_size": "50"}
        assert result == {
            "journal_entries": [{"id": "je-1"}],
            "page": 1,
            "pages": 1,
            "total": 1,
        }

    def test_create_journal_entry(self):
        session = fake_session([_ok({"manualJournalEntry": {"id": "je-2"}})])
        result = _adapter_with(session).execute(
            "freshbooks.create_journal_entry",
            {
                "business_uuid": "uuid-1",
                "date": "2026-03-31",
                "name": "Depreciation",
                "currency_code": "USD",
                "details": [
                    {"account_uuid": "a1", "amount": 100, "side": "debit"},
                    {"account_uuid": "a2", "amount": 100, "side": "credit"},
                ],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{BIZ}/journal_entries")
        assert kwargs["headers"]["x-api-version"] == "2023-09-25"
        assert kwargs["json"] == {
            "manualJournalEntry": {
                "name": "Depreciation",
                "userEnteredDate": {"year": 2026, "month": 3, "day": 31},
                "details": [
                    {
                        "accountId": "a1",
                        "amount": {"amount": "100", "code": "USD"},
                        "type": "TYPE_DEBIT",
                    },
                    {
                        "accountId": "a2",
                        "amount": {"amount": "100", "code": "USD"},
                        "type": "TYPE_CREDIT",
                    },
                ],
            }
        }
        assert result == {"journal_entry": {"id": "je-2"}}

    @pytest.mark.parametrize(
        "cap,extra",
        [
            ("create_journal_entry", {}),
            ("update_journal_entry", {"journal_entry_id": "je-1"}),
        ],
    )
    @pytest.mark.parametrize("line", [{"side": "Credit"}, {}])
    def test_journal_line_side_must_be_debit_or_credit(self, cap, extra, line):
        adapter = _adapter_with(fake_session([]))
        details = [
            {"account_uuid": "a1", "amount": 100, "side": "debit"},
            {"account_uuid": "a2", "amount": 100, **line},
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                f"freshbooks.{cap}",
                {"business_uuid": "uuid-1", "date": "2026-03-31", "details": details},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_journal_entry_bad_date(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "freshbooks.create_journal_entry",
                {
                    "business_uuid": "uuid-1",
                    "date": "31/03/2026",
                    "details": [{"account_uuid": "a1", "amount": 1, "side": "debit"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_journal_entry(self):
        session = fake_session([_ok({"manualJournalEntry": {"id": "je-2"}})])
        _adapter_with(session).execute(
            "freshbooks.update_journal_entry",
            {
                "business_uuid": "uuid-1",
                "journal_entry_id": "je-2",
                "description": "fix",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{BIZ}/journal_entries/je-2")
        assert kwargs["json"] == {
            "manualJournalEntry": {"id": "je-2", "description": "fix"}
        }

    def test_account_entry_details(self):
        session = fake_session(
            [
                _wrapped(
                    {
                        "account_entry_details": [{"id": 1}],
                        "page": 1,
                        "pages": 1,
                        "total": 1,
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "freshbooks.list_account_entry_details",
            {"business_uuid": "uuid-1", "account_uuid": "a1", "include_children": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert url == f"{BIZ}/reports/account_entry_details/a1"
        assert kwargs["params"]["use_ledger_entries"] == "true"
        assert kwargs["params"]["include_children"] == "true"
        assert result["account_entry_details"] == [{"id": 1}]


# ---- reports ----------------------------------------------------------------------


REPORT_CASES = [
    (
        "report_profit_and_loss",
        f"{BIZ}/reports/profit_and_loss",
        "profit_and_loss",
        True,
    ),
    ("report_balance_sheet", f"{BIZ}/reports/balance_sheet", "balance_sheet", True),
    ("report_cash_flow", f"{BIZ}/reports/cash_flow", "cash_flow", False),
    ("report_general_ledger", f"{BIZ}/reports/general_ledger", "general_ledger", False),
    ("report_trial_balance", f"{BIZ}/reports/trial_balance", "trial_balance", True),
    (
        "report_chart_of_accounts",
        f"{BIZ}/reports/chart_of_accounts",
        "journal_entry_accounts",
        True,
    ),
    (
        "report_expense_details",
        f"{BIZ}/reports/expense_details",
        "expense_details",
        False,
    ),
    (
        "report_manual_journal_entries",
        f"{BIZ}/reports/manual_journal_entry_report",
        "manual_journal_entry_report",
        False,
    ),
    (
        "report_invoice_details",
        f"{ACCT}/reports/accounting/invoice_details",
        "invoice_details",
        False,
    ),
    (
        "report_payments_collected",
        f"{ACCT}/reports/accounting/payments_collected",
        "payments_collected",
        False,
    ),
    (
        "report_tax_summary",
        f"{ACCT}/reports/accounting/taxsummary",
        "taxsummary",
        False,
    ),
    (
        "report_accounts_aging",
        f"{ACCT}/reports/accounting/accounts_aging",
        "accounts_aging",
        False,
    ),
]


@pytest.mark.parametrize("cap,url,key,ledger", REPORT_CASES)
def test_reports(cap, url, key, ledger):
    session = fake_session(
        [_wrapped({key: {"company_name": "Biz", "download_token": "secret"}})]
    )
    result = _adapter_with(session).execute(
        f"freshbooks.{cap}",
        {"start_date": "2026-01-01", "currency_code": "USD"},
        _credentials(business_uuid="uuid-1"),
    )
    method, called, kwargs = _call(session)
    assert (method, called) == ("GET", url)
    assert kwargs["params"].get("use_ledger_entries") == ("true" if ledger else None)
    assert result == {key: {"company_name": "Biz"}}


class TestReportParams:
    def test_balance_sheet_dates(self):
        session = fake_session([_wrapped({"balance_sheet": {}})])
        _adapter_with(session).execute(
            "freshbooks.report_balance_sheet",
            {"business_uuid": "uuid-1", "as_of_date": "2026-06-30", "cash_based": True},
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["date1"] == "2026-06-30"
        assert params["cash_based"] == "true"

    def test_list_params_use_brackets(self):
        session = fake_session([_wrapped({"payments_collected": {}})])
        _adapter_with(session).execute(
            "freshbooks.report_payments_collected",
            {"client_ids": ["1", "2"], "payment_methods": ["Cash"]},
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["clientids[]"] == ["1", "2"]
        assert params["payment_methods[]"] == ["Cash"]

    def test_business_uuid_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("freshbooks.report_cash_flow", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- capability declarations --------------------------------------------------------


def test_every_capability_has_handler_and_scope_option():
    from capabilities import CAPABILITIES

    adapter = FreshBooksAdapter(client_id="cid", client_secret="csec")
    ids = {cap["capability_id"] for cap in CAPABILITIES}
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        try:
            adapter.execute(cid, {}, {})
        except ExecutionError as e:
            assert "unknown capability" not in str(e), cid
        for scope in cap["required_scopes"]:
            assert any(
                o["scope"] == scope and cid in o["capabilities"]
                for o in cap["scope_options"]
            ), (cid, scope)
        for prop in _schema_nodes(cap["parameter_schema"]):
            target = prop.get("x-enum-from")
            assert target is None or target in ids, (cid, target)
        writes = cid.split(".")[1].split("_")[0] in {
            "create",
            "update",
            "delete",
            "send",
            "mark",
            "add",
            "verify",
            "resend",
        }
        assert (cap["effect"] != "read") == writes, cid


def _schema_nodes(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _schema_nodes(value)
    elif isinstance(node, list):
        for value in node:
            yield from _schema_nodes(value)


def test_scope_options_cover_documented_scopes():
    from capabilities import CAPABILITIES

    options = {o["scope"]: o for o in CAPABILITIES[0]["scope_options"]}
    assert "admin:all" not in options
    assert options["user:profile:read"]["default"] is True
    assert len(options["user:profile:read"]["capabilities"]) == len(CAPABILITIES)
    assert "freshbooks.list_clients" in options["user:clients:read"]["capabilities"]
    assert "freshbooks.list_expenses" in options["user:expenses:read"]["capabilities"]
    assert options["user:invoices:write"]["default"] is True
    assert options["user:bills:read"]["default"] is False
    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    assert by_id["freshbooks.list_credit_notes"]["required_scopes"] == [
        "user:profile:read",
        "user:clients:read",
    ]


def test_list_filters_are_published():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    expense = by_id["freshbooks.list_expenses"]["parameter_schema"]["properties"]
    invoice = by_id["freshbooks.list_invoices"]["parameter_schema"]["properties"]
    assert {"category_id", "vendor", "updated_min"} <= set(expense)
    assert {"date_min", "updated_min", "invoice_number"} <= set(invoice)
    assert "outstanding" not in invoice["status"]["enum"]


@pytest.mark.parametrize(
    "capability, key",
    [
        ("freshbooks.get_client", "client_id"),
        ("freshbooks.get_invoice", "invoice_id"),
    ],
)
def test_get_rejects_traversal_out_of_account(capability, key):
    session = fake_session([])
    with pytest.raises(ExecutionError) as exc:
        _adapter_with(session).execute(
            capability,
            {key: "7/../../../../OTHER/users/clients/7"},
            _credentials(),
        )
    assert exc.value.code == BAD_REQUEST
    session.request.assert_not_called()
