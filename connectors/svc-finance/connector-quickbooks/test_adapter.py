"""Tests for the QuickBooks adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    ENTITIES,
    PROD_BASE,
    RECURRING_ENTITIES,
    REPORTS,
    SANDBOX_BASE,
    QuickBooksAdapter,
    _capability_id,
)
from capabilities import CAPABILITIES, MONEY_MOVERS


def _adapter_with(session) -> QuickBooksAdapter:
    adapter = QuickBooksAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda base, session=None: HTTPClient(
        base_url=base, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {
        "access_token": "TOK",
        "expires_in": 3600,
        "realm_id": "9341454...",
    }
    base.update(overrides)
    return base


# ---- environment / auth -----------------------------------------------------


class TestEnvironment:
    def test_sandbox_default(self):
        session = fake_session([FakeResponse(200, json_body={"QueryResponse": {}})])
        adapter = _adapter_with(session)
        adapter.execute("quickbooks.list_customers", {}, _credentials())
        url = session.request.call_args.args[1]
        assert url.startswith(SANDBOX_BASE)

    def test_production(self):
        session = fake_session([FakeResponse(200, json_body={"QueryResponse": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "quickbooks.list_customers",
            {"environment": "production"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.startswith(PROD_BASE)

    def test_missing_realm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("quickbooks.list_customers", {}, {"access_token": "T"})
        assert exc.value.code == BAD_REQUEST


# ---- customers --------------------------------------------------------------


class TestVerify:
    def test_verify_gets_company_info_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"CompanyInfo": {"CompanyName": "Acme"}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "quickbooks.get_company_info"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == (
            "GET",
            f"{SANDBOX_BASE}/company/9341454.../companyinfo/9341454...",
        )

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"fault": {}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "quickbooks.get_company_info"
        )
        assert not cap.get("destructive")


class TestCustomers:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "QueryResponse": {
                            "Customer": [
                                {
                                    "Id": "1",
                                    "DisplayName": "Acme Co",
                                    "PrimaryEmailAddr": {
                                        "Address": "billing@acme.example"
                                    },
                                    "Balance": 0,
                                    "Active": True,
                                    "SyncToken": "0",
                                }
                            ],
                            "totalCount": 1,
                            "startPosition": 1,
                            "maxResults": 1,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("quickbooks.list_customers", {}, _credentials())
        assert result["customers"][0]["display_name"] == "Acme Co"
        params = session.request.call_args.kwargs["params"]
        assert "SELECT * FROM Customer" in params["query"]

    def test_where_clause(self):
        session = fake_session([FakeResponse(200, json_body={"QueryResponse": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "quickbooks.list_customers",
            {"where": "Active = true"},
            _credentials(),
        )
        query = session.request.call_args.kwargs["params"]["query"]
        assert "WHERE Active = true" in query

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Customer": {"Id": "1", "DisplayName": "X", "Balance": 0}
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "quickbooks.get_customer",
            {"customer_id": "1"},
            _credentials(),
        )
        assert result["customer"]["id"] == "1"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Customer": {"Id": "newid", "DisplayName": "Acme"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "quickbooks.create_customer",
            {
                "display_name": "Acme",
                "primary_email": "x@x.com",
                "company_name": "Acme Inc",
            },
            _credentials(),
        )
        assert result["customer"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["DisplayName"] == "Acme"
        assert body["PrimaryEmailAddr"]["Address"] == "x@x.com"
        assert body["CompanyName"] == "Acme Inc"


# ---- invoices ---------------------------------------------------------------


class TestInvoices:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "QueryResponse": {
                            "Invoice": [
                                {
                                    "Id": "9",
                                    "DocNumber": "1009",
                                    "TxnDate": "2026-04-23",
                                    "TotalAmt": 1000,
                                    "Balance": 1000,
                                    "CustomerRef": {"value": "1", "name": "Acme"},
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("quickbooks.list_invoices", {}, _credentials())
        assert result["invoices"][0]["doc_number"] == "1009"
        assert result["invoices"][0]["customer_id"] == "1"

    def test_create_requires_lines(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_invoice",
                {"customer_id": "1", "line_items": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Invoice": {
                            "Id": "100",
                            "DocNumber": "1100",
                            "TotalAmt": 250,
                            "CustomerRef": {"value": "1"},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "quickbooks.create_invoice",
            {
                "customer_id": "1",
                "line_items": [
                    {
                        "amount": 250,
                        "description": "Consulting",
                        "item_id": "5",
                        "qty": 1,
                        "unit_price": 250,
                    },
                ],
                "txn_date": "2026-04-23",
                "due_date": "2026-05-23",
            },
            _credentials(),
        )
        assert result["invoice"]["id"] == "100"
        body = session.request.call_args.kwargs["json"]
        assert body["CustomerRef"] == {"value": "1"}
        assert body["Line"][0]["Amount"] == 250
        assert body["TxnDate"] == "2026-04-23"


# ---- accounts / company info / query ---------------------------------------


class TestAccountsAndCompany:
    def test_list_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "QueryResponse": {
                            "Account": [
                                {
                                    "Id": "1",
                                    "Name": "Bank",
                                    "FullyQualifiedName": "Bank",
                                    "AccountType": "Bank",
                                    "AccountSubType": "Checking",
                                    "CurrentBalance": 5000,
                                    "Active": True,
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("quickbooks.list_accounts", {}, _credentials())
        assert result["accounts"][0]["account_type"] == "Bank"

    def test_company_info(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "CompanyInfo": {
                            "CompanyName": "Acme",
                            "LegalName": "Acme Inc",
                            "Country": "US",
                            "Email": {"Address": "founders@acme.example"},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("quickbooks.get_company_info", {}, _credentials())
        assert result["company_name"] == "Acme"
        assert result["email"] == "founders@acme.example"

    def test_run_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"QueryResponse": {"Item": [{"Id": "1"}]}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "quickbooks.run_query",
            {"query": "SELECT * FROM Item"},
            _credentials(),
        )
        assert result["response"]["Item"][0]["Id"] == "1"

    def test_run_query_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("quickbooks.run_query", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- entity families --------------------------------------------------------


_CAPS = {c["capability_id"]: c for c in CAPABILITIES}


def _ok(body=None):
    return FakeResponse(200, json_body=body if body is not None else {})


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _entity_cases(op):
    return [pytest.param(e, id=_capability_id(e, op)) for e in ENTITIES if op in e.ops]


CREATE_CASES = {
    "account": (
        {"name": "Petty Cash", "account_type": "Bank", "parent_id": "35"},
        {
            "Name": "Petty Cash",
            "AccountType": "Bank",
            "ParentRef": {"value": "35"},
            "SubAccount": True,
        },
    ),
    "vendor": (
        {
            "display_name": "Paper Co",
            "primary_email": "ap@paper.example",
            "bill_address": {"line1": "1 Main", "city": "Austin"},
            "vendor_1099": True,
        },
        {
            "DisplayName": "Paper Co",
            "PrimaryEmailAddr": {"Address": "ap@paper.example"},
            "BillAddr": {"Line1": "1 Main", "City": "Austin"},
            "Vendor1099": True,
        },
    ),
    "employee": (
        {"given_name": "Ada", "family_name": "Lovelace", "bill_rate": 120},
        {"GivenName": "Ada", "FamilyName": "Lovelace", "BillRate": 120.0},
    ),
    "item": (
        {
            "name": "Consulting",
            "type": "Service",
            "unit_price": 150,
            "income_account_id": "79",
        },
        {
            "Name": "Consulting",
            "Type": "Service",
            "UnitPrice": 150.0,
            "IncomeAccountRef": {"value": "79"},
        },
    ),
    "class": ({"name": "East"}, {"Name": "East"}),
    "department": (
        {"name": "Store 2", "parent_id": "1"},
        {"Name": "Store 2", "ParentRef": {"value": "1"}, "SubDepartment": True},
    ),
    "term": ({"name": "Net 45", "due_days": 45}, {"Name": "Net 45", "DueDays": 45}),
    "payment_method": (
        {"name": "Wire", "type": "NON_CREDIT_CARD"},
        {"Name": "Wire", "Type": "NON_CREDIT_CARD"},
    ),
    "tax_agency": (
        {"display_name": "State Board", "tax_tracked_on_sales": True},
        {"DisplayName": "State Board", "TaxTrackedOnSales": True},
    ),
    "company_currency": ({"code": "EUR"}, {"Code": "EUR"}),
    "journal_code": (
        {"name": "VT", "type": "Sales", "description": "Ventes"},
        {"Name": "VT", "Type": "Sales", "Description": "Ventes"},
    ),
    "attachable": (
        {"note": "Signed contract", "entity_type": "Invoice", "entity_id": "130"},
        {
            "Note": "Signed contract",
            "AttachableRef": [
                {
                    "EntityRef": {"type": "Invoice", "value": "130"},
                    "IncludeOnSend": False,
                }
            ],
        },
    ),
    "estimate": (
        {
            "customer_id": "3",
            "line_items": [
                {"amount": 500, "item_id": "1", "qty": 5, "unit_price": 100}
            ],
            "expiration_date": "2026-12-01",
        },
        {
            "CustomerRef": {"value": "3"},
            "ExpirationDate": "2026-12-01",
            "Line": [
                {
                    "Amount": 500.0,
                    "DetailType": "SalesItemLineDetail",
                    "SalesItemLineDetail": {
                        "ItemRef": {"value": "1"},
                        "Qty": 5,
                        "UnitPrice": 100,
                    },
                }
            ],
        },
    ),
    "sales_receipt": (
        {
            "customer_id": "3",
            "line_items": [{"amount": 40, "item_id": "2"}],
            "deposit_to_account_id": "4",
            "idempotency_key": "sr-1",
        },
        {"CustomerRef": {"value": "3"}, "DepositToAccountRef": {"value": "4"}},
    ),
    "credit_memo": (
        {
            "customer_id": "3",
            "line_items": [{"amount": 10, "description": "Goodwill", "item_id": "2"}],
            "customer_memo": "Sorry for the delay",
        },
        {
            "CustomerRef": {"value": "3"},
            "CustomerMemo": {"value": "Sorry for the delay"},
        },
    ),
    "refund_receipt": (
        {
            "customer_id": "3",
            "line_items": [{"amount": 10, "item_id": "2"}],
            "deposit_to_account_id": "35",
            "idempotency_key": "rr-1",
        },
        {"DepositToAccountRef": {"value": "35"}},
    ),
    "payment": (
        {
            "customer_id": "3",
            "total_amount": 250,
            "line_items": [{"amount": 250, "txn_id": "130", "txn_type": "Invoice"}],
            "idempotency_key": "pay-1",
        },
        {
            "CustomerRef": {"value": "3"},
            "TotalAmt": 250.0,
            "Line": [
                {
                    "Amount": 250.0,
                    "LinkedTxn": [{"TxnId": "130", "TxnType": "Invoice"}],
                }
            ],
        },
    ),
    "deposit": (
        {
            "deposit_to_account_id": "35",
            "line_items": [
                {"amount": 100, "txn_id": "77"},
                {"amount": 20, "account_id": "87", "description": "Interest"},
            ],
            "idempotency_key": "dep-1",
        },
        {
            "DepositToAccountRef": {"value": "35"},
            "Line": [
                {
                    "Amount": 100.0,
                    "LinkedTxn": [{"TxnId": "77", "TxnType": "Payment"}],
                },
                {
                    "Amount": 20.0,
                    "Description": "Interest",
                    "DetailType": "DepositLineDetail",
                    "DepositLineDetail": {"AccountRef": {"value": "87"}},
                },
            ],
        },
    ),
    "transfer": (
        {
            "from_account_id": "35",
            "to_account_id": "36",
            "amount": 500,
            "idempotency_key": "tr-1",
        },
        {
            "FromAccountRef": {"value": "35"},
            "ToAccountRef": {"value": "36"},
            "Amount": 500.0,
        },
    ),
    "bill": (
        {
            "vendor_id": "56",
            "line_items": [
                {
                    "amount": 200,
                    "account_id": "7",
                    "billable_status": "Billable",
                    "customer_id": "3",
                }
            ],
            "due_date": "2026-11-30",
        },
        {
            "VendorRef": {"value": "56"},
            "DueDate": "2026-11-30",
            "Line": [
                {
                    "Amount": 200.0,
                    "DetailType": "AccountBasedExpenseLineDetail",
                    "AccountBasedExpenseLineDetail": {
                        "AccountRef": {"value": "7"},
                        "CustomerRef": {"value": "3"},
                        "BillableStatus": "Billable",
                    },
                }
            ],
        },
    ),
    "bill_payment": (
        {
            "vendor_id": "56",
            "total_amount": 200,
            "pay_type": "Check",
            "bank_account_id": "35",
            "line_items": [{"amount": 200, "txn_id": "46", "txn_type": "Bill"}],
            "idempotency_key": "bp-1",
        },
        {
            "VendorRef": {"value": "56"},
            "PayType": "Check",
            "CheckPayment": {"BankAccountRef": {"value": "35"}},
            "TotalAmt": 200.0,
        },
    ),
    "vendor_credit": (
        {"vendor_id": "56", "line_items": [{"amount": 15, "item_id": "11", "qty": 1}]},
        {
            "VendorRef": {"value": "56"},
            "Line": [
                {
                    "Amount": 15.0,
                    "DetailType": "ItemBasedExpenseLineDetail",
                    "ItemBasedExpenseLineDetail": {
                        "ItemRef": {"value": "11"},
                        "Qty": 1,
                    },
                }
            ],
        },
    ),
    "expense": (
        {
            "account_id": "42",
            "payment_type": "CreditCard",
            "payee_id": "56",
            "line_items": [{"amount": 30, "account_id": "13"}],
            "idempotency_key": "exp-1",
        },
        {
            "AccountRef": {"value": "42"},
            "PaymentType": "CreditCard",
            "EntityRef": {"value": "56", "type": "Vendor"},
        },
    ),
    "purchase_order": (
        {
            "vendor_id": "56",
            "line_items": [{"amount": 75, "item_id": "11", "qty": 3}],
            "po_email": "orders@paper.example",
        },
        {"VendorRef": {"value": "56"}, "POEmail": {"Address": "orders@paper.example"}},
    ),
    "journal_entry": (
        {
            "line_items": [
                {"amount": 100, "posting_type": "Debit", "account_id": "1"},
                {
                    "amount": 100,
                    "posting_type": "Credit",
                    "account_id": "2",
                    "entity_type": "Vendor",
                    "entity_id": "56",
                },
            ],
            "adjustment": True,
        },
        {
            "Adjustment": True,
            "Line": [
                {
                    "Amount": 100.0,
                    "DetailType": "JournalEntryLineDetail",
                    "JournalEntryLineDetail": {
                        "PostingType": "Debit",
                        "AccountRef": {"value": "1"},
                    },
                },
                {
                    "Amount": 100.0,
                    "DetailType": "JournalEntryLineDetail",
                    "JournalEntryLineDetail": {
                        "PostingType": "Credit",
                        "AccountRef": {"value": "2"},
                        "Entity": {"Type": "Vendor", "EntityRef": {"value": "56"}},
                    },
                },
            ],
        },
    ),
    "time_activity": (
        {"employee_id": "55", "customer_id": "3", "hours": 2, "minutes": 30},
        {
            "NameOf": "Employee",
            "EmployeeRef": {"value": "55"},
            "CustomerRef": {"value": "3"},
            "Hours": 2,
            "Minutes": 30,
        },
    ),
    "credit_card_payment": (
        {
            "credit_card_account_id": "42",
            "bank_account_id": "35",
            "amount": 900,
            "idempotency_key": "ccp-1",
        },
        {
            "CreditCardAccountRef": {"value": "42"},
            "BankAccountRef": {"value": "35"},
            "Amount": 900.0,
        },
    ),
    "inventory_adjustment": (
        {
            "adjust_account_id": "91",
            "line_items": [{"item_id": "11", "qty_diff": -2}],
            "txn_date": "2026-05-02",
        },
        {
            "AdjustAccountRef": {"value": "91"},
            "Line": [
                {
                    "DetailType": "ItemAdjustmentLineDetail",
                    "ItemAdjustmentLineDetail": {
                        "ItemRef": {"value": "11"},
                        "QtyDiff": -2.0,
                    },
                }
            ],
            "TxnDate": "2026-05-02",
        },
    ),
}


class TestEntityFamilies:
    @pytest.mark.parametrize("ent", _entity_cases("list"))
    def test_list(self, ent):
        session = fake_session(
            [
                _ok(
                    {
                        "QueryResponse": {
                            ent.name: [{"Id": "7", "domain": "QBO", "sparse": False}],
                            "startPosition": 1,
                            "maxResults": 1,
                        }
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            _capability_id(ent, "list"),
            {"where": "Active = true", "max_results": 5000, "start_position": 11},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{SANDBOX_BASE}/company/9341454.../query"
        assert kw["params"]["query"] == (
            f"SELECT * FROM {ent.name} WHERE Active = true "
            "STARTPOSITION 11 MAXRESULTS 1000"
        )
        assert result[ent.plural] == [{"Id": "7"}]
        assert result["start_position"] == 1

    def test_list_order_by(self):
        session = fake_session([_ok({"QueryResponse": {}})])
        _adapter_with(session).execute(
            "quickbooks.list_bills",
            {"order_by": "TxnDate DESC"},
            _credentials(),
        )
        query = _call(session)[2]["params"]["query"]
        assert query == (
            "SELECT * FROM Bill ORDERBY TxnDate DESC STARTPOSITION 1 MAXRESULTS 100"
        )

    @pytest.mark.parametrize("ent", _entity_cases("get"))
    def test_get(self, ent):
        session = fake_session([_ok({ent.name: {"Id": "42", "domain": "QBO"}})])
        result = _adapter_with(session).execute(
            _capability_id(ent, "get"), {ent.id_param: "42"}, _credentials()
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{SANDBOX_BASE}/company/9341454.../{ent.path}/42"
        assert kw["params"]["minorversion"] == "75"
        assert result[ent.key]["id" if ent.key == "customer" else "Id"] == "42"

    @pytest.mark.parametrize("ent", _entity_cases("create"))
    def test_create(self, ent):
        params, expected = CREATE_CASES[ent.key]
        session = fake_session([_ok({ent.name: {"Id": "900", "domain": "QBO"}})])
        result = _adapter_with(session).execute(
            _capability_id(ent, "create"), dict(params), _credentials()
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../{ent.path}"
        assert kw["headers"]["Content-Type"] == "application/json"
        assert kw["params"]["requestid"] == params.get(
            "idempotency_key", kw["params"]["requestid"]
        )
        assert len(kw["params"]["requestid"]) <= 50
        for key, value in expected.items():
            assert kw["json"][key] == value, key
        assert result[ent.key] == {"Id": "900"}

    @pytest.mark.parametrize(
        "ent", [c for c in _entity_cases("create") if c.values[0].create_required]
    )
    def test_create_missing_required(self, ent):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(_capability_id(ent, "create"), {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("ent", _entity_cases("update"))
    def test_update_is_sparse(self, ent):
        session = fake_session([_ok({ent.name: {"Id": "42", "SyncToken": "3"}})])
        _adapter_with(session).execute(
            _capability_id(ent, "update"),
            {ent.id_param: "42", "sync_token": "2", "active": False},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../{ent.path}"
        assert kw["json"]["Id"] == "42"
        assert kw["json"]["SyncToken"] == "2"
        assert kw["json"]["sparse"] is True
        assert "requestid" in kw["params"]

    @pytest.mark.parametrize("ent", _entity_cases("update"))
    def test_update_requires_sync_token(self, ent):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                _capability_id(ent, "update"), {ent.id_param: "42"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("ent", _entity_cases("delete"))
    def test_delete(self, ent):
        session = fake_session(
            [_ok({ent.name: {"Id": "42", "status": "Deleted", "domain": "QBO"}})]
        )
        result = _adapter_with(session).execute(
            _capability_id(ent, "delete"),
            {ent.id_param: "42", "sync_token": "1"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../{ent.path}"
        assert kw["params"]["operation"] == "delete"
        assert kw["json"] == {"Id": "42", "SyncToken": "1"}
        assert result == {"id": "42", "status": "Deleted"}

    @pytest.mark.parametrize("ent", _entity_cases("void"))
    def test_void(self, ent):
        session = fake_session([_ok({ent.name: {"Id": "42", "PrivateNote": "Voided"}})])
        _adapter_with(session).execute(
            _capability_id(ent, "void"),
            {ent.id_param: "42", "sync_token": "1"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../{ent.path}"
        if ent.name == "Invoice":
            assert kw["params"]["operation"] == "void"
            assert kw["json"] == {"Id": "42", "SyncToken": "1"}
        else:
            assert kw["params"]["operation"] == "update"
            assert kw["params"]["include"] == "void"
            assert kw["json"] == {"Id": "42", "SyncToken": "1", "sparse": True}

    @pytest.mark.parametrize("ent", _entity_cases("send"))
    def test_send(self, ent):
        session = fake_session(
            [_ok({ent.name: {"Id": "42", "EmailStatus": "EmailSent"}})]
        )
        _adapter_with(session).execute(
            _capability_id(ent, "send"),
            {ent.id_param: "42", "email_to": "ap@acme.example"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../{ent.path}/42/send"
        assert kw["params"]["sendTo"] == "ap@acme.example"
        assert kw["headers"]["Content-Type"] == "application/octet-stream"
        assert "json" not in kw


class TestEntityShaping:
    def test_update_customer_keeps_customer_shape(self):
        session = fake_session(
            [_ok({"Customer": {"Id": "1", "DisplayName": "New", "SyncToken": "4"}})]
        )
        result = _adapter_with(session).execute(
            "quickbooks.update_customer",
            {
                "customer_id": "1",
                "sync_token": "3",
                "display_name": "New",
                "ship_address": {"postal_code": "94040"},
            },
            _credentials(),
        )
        assert result["customer"]["display_name"] == "New"
        assert result["customer"]["sync_token"] == "4"
        body = _call(session)[2]["json"]
        assert body["ShipAddr"] == {"PostalCode": "94040"}

    def test_update_invoice_replaces_lines(self):
        session = fake_session([_ok({"Invoice": {"Id": "9", "TotalAmt": 75}})])
        result = _adapter_with(session).execute(
            "quickbooks.update_invoice",
            {
                "invoice_id": "9",
                "sync_token": "0",
                "line_items": [
                    {
                        "amount": 75,
                        "detail_type": "DescriptionOnly",
                        "description": "Note",
                    }
                ],
            },
            _credentials(),
        )
        assert result["invoice"]["total_amount"] == 75
        line = _call(session)[2]["json"]["Line"][0]
        assert line == {
            "Amount": 75.0,
            "Description": "Note",
            "DetailType": "DescriptionOnly",
            "DescriptionLineDetail": {},
        }

    def test_get_account_returns_full_entity(self):
        session = fake_session(
            [_ok({"Account": {"Id": "35", "Name": "Checking", "domain": "QBO"}})]
        )
        result = _adapter_with(session).execute(
            "quickbooks.get_account", {"account_id": "35"}, _credentials()
        )
        assert result == {"account": {"Id": "35", "Name": "Checking"}}


class TestEntityValidation:
    def test_journal_entry_must_balance(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_journal_entry",
                {
                    "line_items": [
                        {"amount": 100, "posting_type": "Debit", "account_id": "1"},
                        {"amount": 90, "posting_type": "Credit", "account_id": "2"},
                    ]
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "balance" in str(exc.value)

    def test_expense_line_needs_account_or_item(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_bill",
                {"vendor_id": "56", "line_items": [{"amount": 5}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_check_bill_payment_needs_bank_account(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_bill_payment",
                {
                    "vendor_id": "56",
                    "total_amount": 5,
                    "pay_type": "Check",
                    "line_items": [{"amount": 5, "txn_id": "1", "txn_type": "Bill"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_credit_card_bill_payment(self):
        session = fake_session([_ok({"BillPayment": {"Id": "1"}})])
        _adapter_with(session).execute(
            "quickbooks.create_bill_payment",
            {
                "vendor_id": "56",
                "total_amount": 5,
                "pay_type": "CreditCard",
                "credit_card_account_id": "42",
                "line_items": [{"amount": 5, "txn_id": "1", "txn_type": "Bill"}],
            },
            _credentials(),
        )
        body = _call(session)[2]["json"]
        assert body["CreditCardPayment"] == {"CCAccountRef": {"value": "42"}}

    def test_time_activity_needs_worker(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_time_activity", {"hours": 1}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_linked_lines_need_txn(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_payment",
                {"customer_id": "1", "total_amount": 5, "line_items": [{"amount": 5}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("bad", ["../companyinfo", "1/2", "..", "1?x=1", "", "1\n"])
    def test_id_path_segment_rejected(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("quickbooks.get_vendor", {"vendor_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_realm_path_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.list_vendors", {}, _credentials(realm_id="1/../2")
            )
        assert exc.value.code == BAD_REQUEST


class TestIdempotency:
    def test_caller_key_is_sent_as_requestid(self):
        session = fake_session([_ok({"Transfer": {"Id": "1"}})])
        _adapter_with(session).execute(
            "quickbooks.create_transfer",
            {
                "from_account_id": "1",
                "to_account_id": "2",
                "amount": 5,
                "idempotency_key": "abc-123",
            },
            _credentials(),
        )
        assert _call(session)[2]["params"]["requestid"] == "abc-123"

    def test_key_generated_when_omitted(self):
        session = fake_session([_ok({"Customer": {"Id": "1"}})])
        _adapter_with(session).execute(
            "quickbooks.create_customer", {"display_name": "A"}, _credentials()
        )
        assert len(_call(session)[2]["params"]["requestid"]) == 36

    def test_key_too_long(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_payment",
                {"customer_id": "1", "total_amount": 5, "idempotency_key": "x" * 51},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap_id,params",
        [
            ("quickbooks.create_payment", {"customer_id": "1", "total_amount": 5}),
            ("quickbooks.create_charge", {"amount": 5, "token": "t"}),
        ],
    )
    @pytest.mark.parametrize("key", ["order:42", "a\r\nX-Evil: 1", "..", "a b"])
    def test_key_must_be_segment_safe(self, cap_id, params, key):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                cap_id, {**params, "idempotency_key": key}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "idempotency_key" in str(exc.value)
        assert not session.request.called

    def test_key_pattern_in_schema(self):
        for cap_id in ("quickbooks.create_payment", "quickbooks.create_charge"):
            prop = _CAPS[cap_id]["parameter_schema"]["properties"]["idempotency_key"]
            assert prop["pattern"] == "^[A-Za-z0-9._-]+$"

    def test_money_movers_require_key_in_schema(self):
        for cap_id in MONEY_MOVERS:
            schema = _CAPS[cap_id]["parameter_schema"]
            assert "idempotency_key" in schema["required"], cap_id
            assert _CAPS[cap_id]["effect"] != "read"


# ---- company settings ------------------------------------------------------


class TestCompanySettings:
    def test_update_company_info(self):
        session = fake_session(
            [
                _ok({"CompanyInfo": {"Id": "1", "SyncToken": "5"}}),
                _ok({"CompanyInfo": {"Id": "1", "LegalName": "Acme LLC"}}),
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.update_company_info",
            {"sync_token": "5", "legal_name": "Acme LLC", "web_addr": "acme.example"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[0] == "GET"
        assert first.args[1].endswith("/companyinfo/9341454...")
        assert second.args[0] == "POST"
        assert second.args[1].endswith("/company/9341454.../companyinfo")
        assert second.kwargs["json"] == {
            "LegalName": "Acme LLC",
            "WebAddr": {"URI": "acme.example"},
            "Id": "1",
            "SyncToken": "5",
            "sparse": True,
        }
        assert result["company_info"]["LegalName"] == "Acme LLC"

    def test_get_company_info_exposes_sync_token(self):
        session = fake_session([_ok({"CompanyInfo": {"Id": "1", "SyncToken": "5"}})])
        result = _adapter_with(session).execute(
            "quickbooks.get_company_info", {}, _credentials()
        )
        assert result["id"] == "1"
        assert result["sync_token"] == "5"

    def test_get_preferences(self):
        session = fake_session(
            [_ok({"Preferences": {"SyncToken": "2", "TaxPrefs": {}}})]
        )
        result = _adapter_with(session).execute(
            "quickbooks.get_preferences", {}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/company/9341454.../preferences")
        assert result["preferences"]["SyncToken"] == "2"

    def test_update_preferences(self):
        session = fake_session([_ok({"Preferences": {"SyncToken": "3"}})])
        _adapter_with(session).execute(
            "quickbooks.update_preferences",
            {
                "sync_token": "2",
                "email_messages_prefs": {"InvoiceMessage": {"Subject": "Hi"}},
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/preferences")
        assert kw["json"] == {
            "EmailMessagesPrefs": {"InvoiceMessage": {"Subject": "Hi"}},
            "SyncToken": "2",
            "sparse": True,
        }

    def test_update_preferences_needs_section(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.update_preferences", {"sync_token": "1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_exchange_rate(self):
        session = fake_session([_ok({"ExchangeRate": {"Rate": 1.08, "domain": "QBO"}})])
        result = _adapter_with(session).execute(
            "quickbooks.get_exchange_rate",
            {"source_currency_code": "EUR", "as_of_date": "2026-10-01"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url.endswith("/exchangerate")
        assert kw["params"]["sourcecurrencycode"] == "EUR"
        assert kw["params"]["asofdate"] == "2026-10-01"
        assert result == {"exchange_rate": {"Rate": 1.08}}

    def test_update_exchange_rate(self):
        session = fake_session([_ok({"ExchangeRate": {"Rate": 1.1}})])
        _adapter_with(session).execute(
            "quickbooks.update_exchange_rate",
            {
                "source_currency_code": "EUR",
                "rate": "1.1",
                "as_of_date": "2026-10-01",
                "sync_token": "0",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/exchangerate")
        assert kw["json"] == {
            "SourceCurrencyCode": "EUR",
            "Rate": 1.1,
            "AsOfDate": "2026-10-01",
            "SyncToken": "0",
        }

    def test_create_tax_code(self):
        session = fake_session(
            [
                _ok(
                    {
                        "TaxCodeId": "8",
                        "TaxCode": "City",
                        "TaxRateDetails": [
                            {"TaxRateId": "3", "RateValue": "8%", "TaxAgencyId": "1"}
                        ],
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.create_tax_code",
            {
                "name": "City",
                "tax_rate_details": [
                    {
                        "tax_rate_name": "City rate",
                        "rate_value": 8,
                        "tax_agency_id": "1",
                        "tax_applicable_on": "Sales",
                    }
                ],
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/company/9341454.../taxservice/taxcode")
        assert kw["json"] == {
            "TaxCode": "City",
            "TaxRateDetails": [
                {
                    "TaxRateName": "City rate",
                    "RateValue": "8",
                    "TaxAgencyId": "1",
                    "TaxApplicableOn": "Sales",
                }
            ],
        }
        assert result["tax_code"]["id"] == "8"
        assert result["tax_code"]["tax_rate_details"][0]["tax_rate_id"] == "3"

    def test_create_tax_code_needs_rates(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("quickbooks.create_tax_code", {"name": "X"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- reports / cdc / identity ----------------------------------------------


_REPORT_BODY = {"Header": {"ReportName": "X"}, "Columns": {"Column": []}, "Rows": {}}


class TestReports:
    @pytest.mark.parametrize(
        "cap_id,report",
        [
            ("quickbooks.report_profit_and_loss", "ProfitAndLoss"),
            ("quickbooks.report_balance_sheet", "BalanceSheet"),
            ("quickbooks.report_cash_flow", "CashFlow"),
        ],
    )
    def test_named(self, cap_id, report):
        session = fake_session([_ok(_REPORT_BODY)])
        result = _adapter_with(session).execute(
            cap_id,
            {
                "start_date": "2026-01-01",
                "end_date": "2026-03-31",
                "accounting_method": "Cash",
                "customer_ids": ["1", "2"],
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{SANDBOX_BASE}/company/9341454.../reports/{report}"
        assert kw["params"]["start_date"] == "2026-01-01"
        assert kw["params"]["accounting_method"] == "Cash"
        assert kw["params"]["customer"] == "1,2"
        assert result["header"] == {"ReportName": "X"}
        assert set(result) == {"header", "columns", "rows"}

    def test_run_report(self):
        session = fake_session([_ok(_REPORT_BODY)])
        _adapter_with(session).execute(
            "quickbooks.run_report",
            {"report": "AgedReceivables", "aging_method": "Current", "class_ids": []},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/reports/AgedReceivables")
        assert kw["params"]["aging_method"] == "Current"
        assert "class" not in kw["params"]

    def test_run_report_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.run_report", {"report": "../query"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_report_enum_matches_adapter(self):
        schema = _CAPS["quickbooks.run_report"]["parameter_schema"]
        assert schema["properties"]["report"]["enum"] == list(REPORTS)


class TestChangeDataCapture:
    def test_list_changes(self):
        session = fake_session(
            [
                _ok(
                    {
                        "CDCResponse": [
                            {
                                "QueryResponse": [
                                    {"Customer": [{"Id": "1", "domain": "QBO"}]},
                                    {
                                        "Invoice": [{"Id": "9", "status": "Deleted"}],
                                        "startPosition": 1,
                                    },
                                ]
                            }
                        ]
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.list_changes",
            {
                "entities": ["Customer", "Invoice"],
                "changed_since": "2026-10-01T00:00:00Z",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{SANDBOX_BASE}/company/9341454.../cdc"
        assert kw["params"]["entities"] == "Customer,Invoice"
        assert kw["params"]["changedSince"] == "2026-10-01T00:00:00Z"
        assert result == {
            "changes": {
                "Customer": [{"Id": "1"}],
                "Invoice": [{"Id": "9", "status": "Deleted"}],
            }
        }

    def test_list_changes_rejects_unknown_entity(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.list_changes",
                {"entities": ["Nope"], "changed_since": "2026-10-01"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestUserInfo:
    @pytest.mark.parametrize(
        "env,host",
        [
            ("sandbox", "https://sandbox-accounts.platform.intuit.com"),
            ("production", "https://accounts.platform.intuit.com"),
        ],
    )
    def test_get_user_info(self, env, host):
        session = fake_session(
            [
                _ok(
                    {
                        "sub": "abc",
                        "email": "owner@acme.example",
                        "emailVerified": True,
                        "givenName": "Ada",
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.get_user_info", {"environment": env}, {"access_token": "TOK"}
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{host}/v1/openid_connect/userinfo"
        assert kw["headers"]["Authorization"] == "Bearer TOK"
        assert result == {
            "sub": "abc",
            "email": "owner@acme.example",
            "email_verified": True,
            "given_name": "Ada",
            "family_name": None,
        }

    def test_requires_identity_scopes(self):
        cap = _CAPS["quickbooks.get_user_info"]
        assert cap["required_scopes"] == ["openid", "email", "profile"]
        scopes = {
            o["scope"]
            for o in cap["scope_options"]
            if "quickbooks.get_user_info" in o["capabilities"]
        }
        assert scopes == {"openid", "email", "profile"}


class TestInventoryAdjustment:
    def test_adjustment_line_needs_item_and_qty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_inventory_adjustment",
                {"adjust_account_id": "91", "line_items": [{"item_id": "11"}]},
                _credentials(),
            )
        assert "qty_diff" in str(exc.value)

    def test_not_listed_in_cdc(self):
        schema = _CAPS["quickbooks.list_changes"]["parameter_schema"]
        assert (
            "InventoryAdjustment"
            not in schema["properties"]["entities"]["items"]["enum"]
        )


class TestChangeDataCaptureEntities:
    _ENUM = _CAPS["quickbooks.list_changes"]["parameter_schema"]["properties"][
        "entities"
    ]["items"]["enum"]

    @pytest.mark.parametrize(
        "name", ["JournalCode", "TaxAgency", "TimeActivity", "TaxCode", "TaxRate"]
    )
    def test_unsupported_entities_excluded(self, name):
        assert name not in self._ENUM
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "quickbooks.list_changes",
                {"entities": [name], "changed_since": "2026-10-01T00:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_budget_supported(self):
        assert "Budget" in self._ENUM


_ENTITLEMENTS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<EntitlementsResponse>
  <QboCompany>true</QboCompany>
  <PlanName>QBWEBPLUS</PlanName>
  <MaxUsers>10</MaxUsers>
  <CurrentUsers>4</CurrentUsers>
  <DaysRemainingTrial>0</DaysRemainingTrial>
  <Entitlement id="1"><name>Class Tracking</name><term>On</term></Entitlement>
  <Entitlement id="7"><name>PayPal</name><term>Off</term></Entitlement>
  <Thresholds>
    <threshold>
      <name>ACCOUNTS</name><limit>250</limit><enforced>true</enforced>
      <currentCount>7</currentCount><aboveThreshold>false</aboveThreshold>
    </threshold>
  </Thresholds>
</EntitlementsResponse>"""


class TestEntitlements:
    @pytest.mark.parametrize(
        "env,host",
        [
            ("sandbox", "https://sandbox-quickbooks.api.intuit.com"),
            ("production", "https://quickbooks.api.intuit.com"),
        ],
    )
    def test_get_entitlements(self, env, host):
        session = fake_session([FakeResponse(200, text=_ENTITLEMENTS_XML)])
        result = _adapter_with(session).execute(
            "quickbooks.get_entitlements", {"environment": env}, _credentials()
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{host}/manage/entitlements/v3/9341454..."
        assert kw["headers"]["Accept"] == "application/xml"
        assert result["qbo_company"] is True
        assert result["plan_name"] == "QBWEBPLUS"
        assert result["max_users"] == 10
        assert result["entitlements"] == [
            {"id": "1", "name": "Class Tracking", "enabled": True},
            {"id": "7", "name": "PayPal", "enabled": False},
        ]
        assert result["thresholds"] == [
            {
                "name": "ACCOUNTS",
                "limit": 250,
                "enforced": True,
                "current_count": 7,
                "above_threshold": False,
            }
        ]

    def test_unreadable_xml(self):
        session = fake_session([FakeResponse(200, text="<oops")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "quickbooks.get_entitlements", {}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR


class TestRecurringTransactions:
    def test_create(self):
        session = fake_session(
            [
                _ok(
                    {
                        "RecurringTransaction": {
                            "Invoice": {"Id": "77", "SyncToken": "0"},
                            "domain": "QBO",
                        }
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.create_recurring_transaction",
            {
                "txn_type": "Invoice",
                "name": "Monthly retainer",
                "schedule": {
                    "interval_type": "Monthly",
                    "num_interval": 1,
                    "day_of_month": 1,
                    "start_date": "2026-11-01",
                    "max_occurrences": 12,
                },
                "transaction": {
                    "customer_id": "26",
                    "line_items": [{"amount": 55, "item_id": "2"}],
                },
                "idempotency_key": "rt-1",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../recurringtransaction"
        assert kw["params"]["requestid"] == "rt-1"
        invoice = kw["json"]["Invoice"]
        assert invoice["CustomerRef"] == {"value": "26"}
        assert invoice["Line"][0]["SalesItemLineDetail"]["ItemRef"] == {"value": "2"}
        assert invoice["RecurringInfo"] == {
            "Name": "Monthly retainer",
            "RecurType": "Automated",
            "Active": True,
            "ScheduleInfo": {
                "IntervalType": "Monthly",
                "NumInterval": 1,
                "DayOfMonth": 1,
                "StartDate": "2026-11-01",
                "MaxOccurrences": 12,
            },
        }
        assert result["recurring_transaction"] == {
            "Invoice": {"Id": "77", "SyncToken": "0"}
        }

    def test_create_expense_sets_payee(self):
        session = fake_session([_ok({"RecurringTransaction": {}})])
        _adapter_with(session).execute(
            "quickbooks.create_recurring_transaction",
            {
                "txn_type": "Purchase",
                "name": "Rent",
                "recur_type": "Reminded",
                "transaction": {
                    "account_id": "35",
                    "payment_type": "Check",
                    "payee_id": "40",
                    "line_items": [{"amount": 1200, "account_id": "60"}],
                },
            },
            _credentials(),
        )
        purchase = _call(session)[2]["json"]["Purchase"]
        assert purchase["EntityRef"] == {"value": "40", "type": "Vendor"}
        assert purchase["RecurringInfo"]["RecurType"] == "Reminded"
        assert "ScheduleInfo" not in purchase["RecurringInfo"]

    def test_create_rejects_fields_of_other_types(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_recurring_transaction",
                {
                    "txn_type": "Transfer",
                    "name": "Sweep",
                    "transaction": {"amount": 10, "customer_id": "1"},
                },
                _credentials(),
            )
        assert "customer_id" in str(exc.value)

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_recurring_transaction",
                {"txn_type": "Payment", "name": "x", "transaction": {"a": 1}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_checks_type_required_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "quickbooks.create_recurring_transaction",
                {
                    "txn_type": "Invoice",
                    "name": "x",
                    "transaction": {"customer_id": "1"},
                },
                _credentials(),
            )
        assert "line_items" in str(exc.value)

    def test_delete(self):
        session = fake_session(
            [
                _ok(
                    {
                        "RecurringTransaction": {
                            "status": "Deleted",
                            "Invoice": {"Id": "77"},
                        }
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.delete_recurring_transaction",
            {
                "recurring_transaction_id": "77",
                "txn_type": "Invoice",
                "sync_token": "0",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/company/9341454.../recurringtransaction"
        assert kw["params"]["operation"] == "delete"
        assert kw["json"] == {"Invoice": {"Id": "77", "SyncToken": "0"}}
        assert result == {"id": "77", "status": "Deleted"}

    def test_schema_enum_matches_adapter(self):
        schema = _CAPS["quickbooks.create_recurring_transaction"]["parameter_schema"]
        assert set(schema["properties"]["txn_type"]["enum"]) == set(RECURRING_ENTITIES)
        assert len(RECURRING_ENTITIES) == 12


class TestNewReports:
    def test_fec_report_flags(self):
        session = fake_session([_ok(_REPORT_BODY)])
        _adapter_with(session).execute(
            "quickbooks.run_report",
            {
                "report": "FECReport",
                "with_qbo_identifier": True,
                "add_due_date": False,
                "attachment_type": "NONE",
            },
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/reports/FECReport")
        assert kw["params"]["withQboIdentifier"] == "true"
        assert kw["params"]["add_due_date"] == "false"
        assert kw["params"]["attachmentType"] == "NONE"

    def test_general_ledger_fr_filters(self):
        session = fake_session([_ok(_REPORT_BODY)])
        _adapter_with(session).execute(
            "quickbooks.run_report",
            {
                "report": "GeneralLedgerFR",
                "source_account_ids": ["35", "36"],
                "source_account_type": "Bank",
            },
            _credentials(),
        )
        kw = _call(session)[2]
        assert kw["params"]["source_account"] == "35,36"
        assert kw["params"]["account_type"] == "Bank"

    def test_journal_report_fr_codes(self):
        session = fake_session([_ok(_REPORT_BODY)])
        _adapter_with(session).execute(
            "quickbooks.run_report",
            {"report": "JournalReportFR", "journal_codes": ["AN", "VT"]},
            _credentials(),
        )
        assert _call(session)[2]["params"]["journal_code"] == "AN,VT"


_PAY = "https://sandbox.api.intuit.com/quickbooks/v4"


class TestPayments:
    def test_create_charge_with_token(self):
        session = fake_session(
            [
                _ok(
                    {
                        "id": "EAQX3720TN5J",
                        "status": "CAPTURED",
                        "amount": "10.55",
                        "token": "tok-secret",
                        "card": {"number": "xxxxxxxxxxxx1111"},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "quickbooks.create_charge",
            {
                "amount": 10.55,
                "token": "tok-secret",
                "is_ecommerce": True,
                "description": "Order 42",
                "idempotency_key": "charge-1",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{_PAY}/payments/charges"
        assert kw["headers"]["Request-Id"] == "charge-1"
        assert kw["headers"]["Authorization"] == "Bearer TOK"
        assert kw["json"] == {
            "amount": "10.55",
            "currency": "USD",
            "token": "tok-secret",
            "description": "Order 42",
            "context": {"isEcommerce": True},
        }
        assert result["charge"]["status"] == "CAPTURED"
        assert "token" not in result["charge"]

    def test_create_charge_with_saved_card_authorize_only(self):
        session = fake_session([_ok({"id": "C1", "status": "AUTHORIZED"})])
        _adapter_with(session).execute(
            "quickbooks.create_charge",
            {
                "amount": "20",
                "card_id": "card-9",
                "capture": False,
                "currency": "CAD",
                "environment": "production",
            },
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url == "https://api.intuit.com/quickbooks/v4/payments/charges"
        assert kw["json"]["cardOnFile"] == "card-9"
        assert kw["json"]["capture"] is False
        assert kw["json"]["currency"] == "CAD"
        assert kw["json"]["amount"] == "20.00"
        assert len(kw["headers"]["Request-Id"]) <= 50

    @pytest.mark.parametrize(
        "params",
        [
            {"amount": 5},
            {"amount": 5, "token": "t", "card_id": "c"},
            {"amount": 0, "token": "t"},
            {"amount": "abc", "token": "t"},
        ],
    )
    def test_create_charge_validation(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("quickbooks.create_charge", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_charge(self):
        session = fake_session([_ok({"id": "C1", "status": "SETTLED"})])
        result = _adapter_with(session).execute(
            "quickbooks.get_charge", {"charge_id": "C1"}, _credentials()
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{_PAY}/payments/charges/C1"
        assert kw["headers"]["Request-Id"]
        assert result == {"charge": {"id": "C1", "status": "SETTLED"}}

    def test_capture_charge(self):
        session = fake_session([_ok({"id": "C1", "status": "CAPTURED"})])
        _adapter_with(session).execute(
            "quickbooks.capture_charge",
            {"charge_id": "C1", "amount": 10, "idempotency_key": "cap-1"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{_PAY}/payments/charges/C1/capture"
        assert kw["json"] == {"amount": "10.00"}
        assert kw["headers"]["Request-Id"] == "cap-1"

    def test_refund_charge(self):
        session = fake_session([_ok({"id": "R1", "status": "ISSUED"})])
        result = _adapter_with(session).execute(
            "quickbooks.refund_charge",
            {"charge_id": "C1", "amount": 2.5, "description": "Partial"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{_PAY}/payments/charges/C1/refunds"
        assert kw["json"] == {"amount": "2.50", "description": "Partial"}
        assert result["refund"]["status"] == "ISSUED"

    def test_get_charge_refund(self):
        session = fake_session([_ok({"id": "R1"})])
        _adapter_with(session).execute(
            "quickbooks.get_charge_refund",
            {"charge_id": "C1", "refund_id": "R1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{_PAY}/payments/charges/C1/refunds/R1")

    def test_void_charge(self):
        session = fake_session([_ok({"id": "V1", "status": "ISSUED", "type": "VOID"})])
        result = _adapter_with(session).execute(
            "quickbooks.void_charge",
            {"charge_request_id": "charge-1", "idempotency_key": "void-1"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{_PAY}/payments/txn-requests/charge-1/void"
        assert kw["headers"]["Request-Id"] == "void-1"
        assert result["refund"]["type"] == "VOID"

    def test_create_echeck(self):
        session = fake_session([_ok({"id": "E1", "status": "PENDING", "token": "x"})])
        result = _adapter_with(session).execute(
            "quickbooks.create_echeck",
            {
                "amount": 100,
                "bank_account_id": "ba-1",
                "payment_mode": "CCD",
                "check_number": 1042,
                "idempotency_key": "ech-1",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{_PAY}/payments/echecks"
        assert kw["json"] == {
            "amount": "100.00",
            "paymentMode": "CCD",
            "bankAccountOnFile": "ba-1",
            "checkNumber": "1042",
        }
        assert result == {"echeck": {"id": "E1", "status": "PENDING"}}

    def test_create_echeck_defaults_to_web(self):
        session = fake_session([_ok({"id": "E1"})])
        _adapter_with(session).execute(
            "quickbooks.create_echeck", {"amount": 5, "token": "btok"}, _credentials()
        )
        body = _call(session)[2]["json"]
        assert body["paymentMode"] == "WEB"
        assert body["token"] == "btok"

    def test_echeck_reads_and_refund(self):
        session = fake_session(
            [_ok({"id": "E1"}), _ok({"id": "R2"}), _ok({"id": "R2"})]
        )
        adapter = _adapter_with(session)
        adapter.execute("quickbooks.get_echeck", {"echeck_id": "E1"}, _credentials())
        assert session.request.call_args.args[1] == f"{_PAY}/payments/echecks/E1"
        adapter.execute(
            "quickbooks.refund_echeck",
            {"echeck_id": "E1", "amount": 100, "idempotency_key": "r-1"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{_PAY}/payments/echecks/E1/refunds")
        assert kw["json"] == {"amount": "100.00"}
        adapter.execute(
            "quickbooks.get_echeck_refund",
            {"echeck_id": "E1", "refund_id": "R2"},
            _credentials(),
        )
        assert session.request.call_args.args[1] == (
            f"{_PAY}/payments/echecks/E1/refunds/R2"
        )

    @pytest.mark.parametrize("bad", ["../charges", "a/b", ".."])
    def test_payment_ids_validated(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("quickbooks.get_charge", {"charge_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_money_movers_require_key(self):
        for cap_id in (
            "quickbooks.create_charge",
            "quickbooks.capture_charge",
            "quickbooks.refund_charge",
            "quickbooks.void_charge",
            "quickbooks.create_echeck",
            "quickbooks.refund_echeck",
        ):
            assert cap_id in MONEY_MOVERS
            schema = _CAPS[cap_id]["parameter_schema"]
            assert "idempotency_key" in schema["required"], cap_id
            assert _CAPS[cap_id]["required_scopes"] == ["com.intuit.quickbooks.payment"]

    def test_no_raw_card_or_bank_fields(self):
        for cap_id, cap in _CAPS.items():
            props = cap["parameter_schema"]["properties"]
            for raw in ("number", "cvc", "routing_number", "account_number"):
                assert raw not in props, (cap_id, raw)


class TestWallets:
    @pytest.mark.parametrize(
        "kind,path,id_param",
        [
            ("cards", "cards", "card_id"),
            ("bank_accounts", "bank-accounts", "bank_account_id"),
        ],
    )
    def test_list(self, kind, path, id_param):
        session = fake_session([_ok([{"id": "w1", "default": True}])])
        result = _adapter_with(session).execute(
            f"quickbooks.list_customer_{kind}",
            {"customer_id": "26", "count": 500},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{_PAY}/customers/26/{path}"
        assert kw["params"] == {"count": 100}
        assert result == {kind: [{"id": "w1", "default": True}]}

    def test_get_card(self):
        session = fake_session([_ok({"id": "c1", "number": "xxxxxxxxxxxx1111"})])
        result = _adapter_with(session).execute(
            "quickbooks.get_customer_card",
            {"customer_id": "26", "card_id": "c1"},
            _credentials(),
        )
        assert _call(session)[1] == f"{_PAY}/customers/26/cards/c1"
        assert result["card"]["id"] == "c1"

    def test_create_bank_account_from_token(self):
        session = fake_session([_ok({"id": "b1", "accountNumber": "xxxxx6789"})])
        result = _adapter_with(session).execute(
            "quickbooks.create_customer_bank_account",
            {"customer_id": "26", "token": "btok", "idempotency_key": "wb-1"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{_PAY}/customers/26/bank-accounts/createFromToken"
        assert kw["json"] == {"value": "btok"}
        assert kw["headers"]["Request-Id"] == "wb-1"
        assert result["bank_account"]["id"] == "b1"

    def test_delete_card(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "quickbooks.delete_customer_card",
            {"customer_id": "26", "card_id": "c1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{_PAY}/customers/26/cards/c1")
        assert result == {"id": "c1", "deleted": True}

    def test_customer_id_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "quickbooks.list_customer_cards",
                {"customer_id": "../x"},
                _credentials(),
            )

    def test_payment_scope_option(self):
        option = next(
            o
            for o in _CAPS["quickbooks.get_charge"]["scope_options"]
            if o["scope"] == "com.intuit.quickbooks.payment"
        )
        assert option["default"] is False
        assert "quickbooks.delete_customer_bank_account" in option["capabilities"]
        assert "quickbooks.list_customers" not in option["capabilities"]


# ---- declarations -----------------------------------------------------------


class TestDeclarations:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap_id in _CAPS:
            try:
                adapter.execute(cap_id, {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in str(e), cap_id
            except AssertionError:
                pass

    def test_descriptions_add_to_the_name(self):
        for cap_id, cap in _CAPS.items():
            if cap_id == "quickbooks.list_invoices":
                continue
            name = cap_id.split(".", 1)[1].replace("_", " ")
            assert cap["description"].lower() != name, cap_id

    def test_every_capability_in_a_scope_option(self):
        for cap in CAPABILITIES:
            listed = [
                o
                for o in cap["scope_options"]
                if cap["capability_id"] in o["capabilities"]
            ]
            assert listed, cap["capability_id"]
            assert {o["scope"] for o in listed} <= set(cap["required_scopes"])

    def test_only_lookups_and_reports_are_reads(self):
        for cap_id, cap in _CAPS.items():
            verb = cap_id.split(".", 1)[1].split("_", 1)[0]
            if verb in (
                "create",
                "update",
                "delete",
                "void",
                "send",
                "capture",
                "refund",
            ):
                assert cap["effect"] in ("write", "destructive"), cap_id
            else:
                assert cap["effect"] == "read", cap_id

    def test_enum_sources_exist(self):
        def walk(node):
            if isinstance(node, dict):
                if "x-enum-from" in node:
                    assert node["x-enum-from"] in _CAPS, node["x-enum-from"]
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(CAPABILITIES)

    def test_schema_fields_are_consumed(self):
        common = {"realm_id", "environment", "idempotency_key", "sync_token"}
        extras = {
            "bill_payment": {"bank_account_id", "credit_card_account_id"},
            "expense": {"payee_id", "payee_type"},
            "attachable": {"entity_type", "entity_id", "include_on_send"},
        }
        for ent in ENTITIES:
            consumed = {f[0] for f in ent.fields} | extras.get(ent.key, set())
            for op in ("create", "update"):
                if op not in ent.ops:
                    continue
                props = set(
                    _CAPS[_capability_id(ent, op)]["parameter_schema"]["properties"]
                )
                assert props - common - {ent.id_param} <= consumed, (ent.key, op)

    def test_new_param_descriptions(self):
        legacy = {
            "quickbooks.list_customers",
            "quickbooks.get_customer",
            "quickbooks.create_customer",
            "quickbooks.list_invoices",
            "quickbooks.get_invoice",
            "quickbooks.create_invoice",
            "quickbooks.list_accounts",
            "quickbooks.get_company_info",
            "quickbooks.run_query",
        }
        for cap_id, cap in _CAPS.items():
            if cap_id in legacy:
                continue
            for name, prop in cap["parameter_schema"]["properties"].items():
                text = prop.get("description", "")
                assert text, (cap_id, name)
                assert len(text) <= 100, (cap_id, name)
                assert "—" not in text and "–" not in text
