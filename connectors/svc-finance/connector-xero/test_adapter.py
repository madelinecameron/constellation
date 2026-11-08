"""Tests for the Xero adapter."""

import json
import uuid

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, XeroAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> XeroAdapter:
    adapter = XeroAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK", "expires_in": 3600, "tenant_id": "TEN-1"}
    base.update(overrides)
    return base


# ---- list_tenants -----------------------------------------------------------


class TestTenants:
    def test_no_tenant_header_required(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "conn1",
                            "tenantId": "TEN-1",
                            "tenantName": "Acme Org",
                            "tenantType": "ORGANISATION",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        # Don't supply tenant_id — list_tenants is a discovery call.
        result = adapter.execute(
            "xero.list_tenants",
            {},
            {"access_token": "TOK", "expires_in": 3600},
        )
        assert result["tenants"][0]["tenant_id"] == "TEN-1"
        headers = session.request.call_args.kwargs["headers"]
        assert "Xero-tenant-id" not in headers


# ---- contacts ---------------------------------------------------------------


class TestVerify:
    def test_verify_runs_list_tenants_once(self):
        session = fake_session([FakeResponse(200, json_body=[{"tenantId": "TEN-1"}])])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "xero.list_tenants"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/connections"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401, json_body={})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "xero.list_tenants")
        assert not cap.get("destructive")


class TestContacts:
    def test_list_attaches_tenant_header(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Contacts": [
                            {
                                "ContactID": "c1",
                                "Name": "Acme",
                                "EmailAddress": "billing@acme.example",
                                "ContactStatus": "ACTIVE",
                                "IsCustomer": True,
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("xero.list_contacts", {}, _credentials())
        assert result["contacts"][0]["name"] == "Acme"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Xero-tenant-id"] == "TEN-1"

    def test_missing_tenant(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.list_contacts", {}, {"access_token": "TOK"})
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Contacts": [
                            {"ContactID": "c1", "Name": "X", "EmailAddress": "x@y.com"}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "xero.get_contact", {"contact_id": "c1"}, _credentials()
        )
        assert result["contact"]["id"] == "c1"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"Contacts": [{"ContactID": "newid", "Name": "New"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "xero.create_contact",
            {"name": "New", "email": "n@x.com"},
            _credentials(),
        )
        assert result["contact"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["Contacts"][0]["Name"] == "New"


# ---- invoices ---------------------------------------------------------------


class TestInvoices:
    def test_list_with_status_filter(self):
        session = fake_session([FakeResponse(200, json_body={"Invoices": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "xero.list_invoices",
            {"status": "AUTHORISED"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert 'Status=="AUTHORISED"' in params["where"]

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Invoices": [
                            {
                                "InvoiceID": "i1",
                                "InvoiceNumber": "INV-001",
                                "Type": "ACCREC",
                                "Status": "AUTHORISED",
                                "Total": 1000,
                                "AmountDue": 0,
                                "AmountPaid": 1000,
                                "Contact": {"ContactID": "c1", "Name": "Acme"},
                                "LineItems": [
                                    {
                                        "Description": "Consulting",
                                        "Quantity": 10,
                                        "UnitAmount": 100,
                                        "AccountCode": "200",
                                    }
                                ],
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "xero.get_invoice", {"invoice_id": "i1"}, _credentials()
        )
        assert result["invoice"]["invoice_number"] == "INV-001"
        assert result["invoice"]["line_items"][0]["unit_amount"] == 100

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"Invoices": [{"InvoiceID": "newid"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "xero.create_invoice",
            {
                "contact_id": "c1",
                "line_items": [
                    {
                        "description": "X",
                        "quantity": 1,
                        "unit_amount": 99,
                        "account_code": "200",
                    }
                ],
                "due_date": "2026-05-01",
                "reference": "REF",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]["Invoices"][0]
        assert body["Contact"] == {"ContactID": "c1"}
        assert body["LineItems"][0]["UnitAmount"] == 99.0
        assert body["DueDate"] == "2026-05-01"
        assert body["Reference"] == "REF"

    def test_create_requires_lines(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_invoice",
                {"contact_id": "c1", "line_items": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- accounts / bank txns --------------------------------------------------


class TestAccountsAndBankTxns:
    def test_list_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "Accounts": [
                            {
                                "AccountID": "a1",
                                "Code": "200",
                                "Name": "Sales",
                                "Type": "REVENUE",
                                "Status": "ACTIVE",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("xero.list_accounts", {}, _credentials())
        assert result["accounts"][0]["code"] == "200"

    def test_list_bank_transactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "BankTransactions": [
                            {
                                "BankTransactionID": "bt1",
                                "Type": "SPEND",
                                "Date": "2026-04-23",
                                "Total": -150,
                                "CurrencyCode": "USD",
                                "BankAccount": {"AccountID": "ba1"},
                                "Contact": {"ContactID": "c1"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("xero.list_bank_transactions", {}, _credentials())
        assert result["transactions"][0]["type"] == "SPEND"


# ---- table-driven resources -------------------------------------------------

ACC = f"{API_BASE}/api.xro/2.0"
G1 = "11111111-1111-1111-1111-111111111111"
G2 = "22222222-2222-2222-2222-222222222222"


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _run(capability, params, body=None, status=200):
    response = (
        FakeResponse(status, json_body=body)
        if body is not None
        else FakeResponse(status, text="")
    )
    session = fake_session([response])
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, session


# (capability, params, method, url, response body, result key, expected id)
ROUTES = [
    (
        "xero.list_organisations",
        {},
        "GET",
        f"{ACC}/Organisation",
        {"Organisations": [{"OrganisationID": G1, "Name": "Acme"}]},
        "organisations",
        G1,
    ),
    (
        "xero.list_organisation_actions",
        {},
        "GET",
        f"{ACC}/Organisation/Actions",
        {"Actions": [{"Name": "CreateInvoice", "Status": "ALLOWED"}]},
        "actions",
        None,
    ),
    (
        "xero.get_invoice_reminder_settings",
        {},
        "GET",
        f"{ACC}/InvoiceReminders/Settings",
        {"InvoiceReminders": [{"Enabled": True}]},
        "invoice_reminders",
        None,
    ),
    (
        "xero.get_account",
        {"account_id": G1},
        "GET",
        f"{ACC}/Accounts/{G1}",
        {"Accounts": [{"AccountID": G1, "Code": "200"}]},
        "account",
        G1,
    ),
    (
        "xero.list_branding_themes",
        {},
        "GET",
        f"{ACC}/BrandingThemes",
        {"BrandingThemes": [{"BrandingThemeID": G1, "Name": "Standard"}]},
        "branding_themes",
        G1,
    ),
    (
        "xero.get_branding_theme",
        {"branding_theme_id": G1},
        "GET",
        f"{ACC}/BrandingThemes/{G1}",
        {"BrandingThemes": [{"BrandingThemeID": G1}]},
        "branding_theme",
        G1,
    ),
    (
        "xero.list_currencies",
        {},
        "GET",
        f"{ACC}/Currencies",
        {"Currencies": [{"Code": "NZD", "Description": "New Zealand Dollar"}]},
        "currencies",
        "NZD",
    ),
    (
        "xero.list_items",
        {},
        "GET",
        f"{ACC}/Items",
        {"Items": [{"ItemID": G1, "Code": "W1"}]},
        "items",
        G1,
    ),
    (
        "xero.get_item",
        {"item_id": G1},
        "GET",
        f"{ACC}/Items/{G1}",
        {"Items": [{"ItemID": G1}]},
        "item",
        G1,
    ),
    (
        "xero.list_tax_rates",
        {},
        "GET",
        f"{ACC}/TaxRates",
        {"TaxRates": [{"TaxType": "OUTPUT2", "Name": "GST"}]},
        "tax_rates",
        "OUTPUT2",
    ),
    (
        "xero.get_tax_rate",
        {"tax_type": "OUTPUT2"},
        "GET",
        f"{ACC}/TaxRates/OUTPUT2",
        {"TaxRates": [{"TaxType": "OUTPUT2"}]},
        "tax_rate",
        "OUTPUT2",
    ),
    (
        "xero.get_tracking_category",
        {"tracking_category_id": G1},
        "GET",
        f"{ACC}/TrackingCategories/{G1}",
        {"TrackingCategories": [{"TrackingCategoryID": G1}]},
        "tracking_category",
        G1,
    ),
    (
        "xero.list_users",
        {},
        "GET",
        f"{ACC}/Users",
        {"Users": [{"UserID": G1, "EmailAddress": "a@b.example"}]},
        "users",
        G1,
    ),
    (
        "xero.get_user",
        {"user_id": G1},
        "GET",
        f"{ACC}/Users/{G1}",
        {"Users": [{"UserID": G1}]},
        "user",
        G1,
    ),
    (
        "xero.list_contact_groups",
        {},
        "GET",
        f"{ACC}/ContactGroups",
        {"ContactGroups": [{"ContactGroupID": G1, "Name": "VIP"}]},
        "contact_groups",
        G1,
    ),
    (
        "xero.get_contact_group",
        {"contact_group_id": G1},
        "GET",
        f"{ACC}/ContactGroups/{G1}",
        {"ContactGroups": [{"ContactGroupID": G1}]},
        "contact_group",
        G1,
    ),
    (
        "xero.list_credit_notes",
        {},
        "GET",
        f"{ACC}/CreditNotes",
        {"CreditNotes": [{"CreditNoteID": G1}]},
        "credit_notes",
        G1,
    ),
    (
        "xero.get_credit_note",
        {"credit_note_id": G1},
        "GET",
        f"{ACC}/CreditNotes/{G1}",
        {"CreditNotes": [{"CreditNoteID": G1}]},
        "credit_note",
        G1,
    ),
    (
        "xero.list_purchase_orders",
        {},
        "GET",
        f"{ACC}/PurchaseOrders",
        {"PurchaseOrders": [{"PurchaseOrderID": G1}]},
        "purchase_orders",
        G1,
    ),
    (
        "xero.get_purchase_order",
        {"purchase_order_id": G1},
        "GET",
        f"{ACC}/PurchaseOrders/{G1}",
        {"PurchaseOrders": [{"PurchaseOrderID": G1}]},
        "purchase_order",
        G1,
    ),
    (
        "xero.list_quotes",
        {},
        "GET",
        f"{ACC}/Quotes",
        {"Quotes": [{"QuoteID": G1}]},
        "quotes",
        G1,
    ),
    (
        "xero.get_quote",
        {"quote_id": G1},
        "GET",
        f"{ACC}/Quotes/{G1}",
        {"Quotes": [{"QuoteID": G1}]},
        "quote",
        G1,
    ),
    (
        "xero.list_repeating_invoices",
        {},
        "GET",
        f"{ACC}/RepeatingInvoices",
        {"RepeatingInvoices": [{"RepeatingInvoiceID": G1}]},
        "repeating_invoices",
        G1,
    ),
    (
        "xero.get_repeating_invoice",
        {"repeating_invoice_id": G1},
        "GET",
        f"{ACC}/RepeatingInvoices/{G1}",
        {"RepeatingInvoices": [{"RepeatingInvoiceID": G1}]},
        "repeating_invoice",
        G1,
    ),
    (
        "xero.list_linked_transactions",
        {},
        "GET",
        f"{ACC}/LinkedTransactions",
        {"LinkedTransactions": [{"LinkedTransactionID": G1}]},
        "linked_transactions",
        G1,
    ),
    (
        "xero.get_linked_transaction",
        {"linked_transaction_id": G1},
        "GET",
        f"{ACC}/LinkedTransactions/{G1}",
        {"LinkedTransactions": [{"LinkedTransactionID": G1}]},
        "linked_transaction",
        G1,
    ),
    (
        "xero.list_payments",
        {},
        "GET",
        f"{ACC}/Payments",
        {"Payments": [{"PaymentID": G1, "Amount": 10}]},
        "payments",
        G1,
    ),
    (
        "xero.get_payment",
        {"payment_id": G1},
        "GET",
        f"{ACC}/Payments/{G1}",
        {"Payments": [{"PaymentID": G1}]},
        "payment",
        G1,
    ),
    (
        "xero.list_batch_payments",
        {},
        "GET",
        f"{ACC}/BatchPayments",
        {"BatchPayments": [{"BatchPaymentID": G1}]},
        "batch_payments",
        G1,
    ),
    (
        "xero.get_batch_payment",
        {"batch_payment_id": G1},
        "GET",
        f"{ACC}/BatchPayments/{G1}",
        {"BatchPayments": [{"BatchPaymentID": G1}]},
        "batch_payment",
        G1,
    ),
    (
        "xero.list_overpayments",
        {},
        "GET",
        f"{ACC}/Overpayments",
        {"Overpayments": [{"OverpaymentID": G1}]},
        "overpayments",
        G1,
    ),
    (
        "xero.get_overpayment",
        {"overpayment_id": G1},
        "GET",
        f"{ACC}/Overpayments/{G1}",
        {"Overpayments": [{"OverpaymentID": G1}]},
        "overpayment",
        G1,
    ),
    (
        "xero.list_prepayments",
        {},
        "GET",
        f"{ACC}/Prepayments",
        {"Prepayments": [{"PrepaymentID": G1}]},
        "prepayments",
        G1,
    ),
    (
        "xero.get_prepayment",
        {"prepayment_id": G1},
        "GET",
        f"{ACC}/Prepayments/{G1}",
        {"Prepayments": [{"PrepaymentID": G1}]},
        "prepayment",
        G1,
    ),
    (
        "xero.get_bank_transaction",
        {"bank_transaction_id": G1},
        "GET",
        f"{ACC}/BankTransactions/{G1}",
        {"BankTransactions": [{"BankTransactionID": G1}]},
        "bank_transaction",
        G1,
    ),
    (
        "xero.list_bank_transfers",
        {},
        "GET",
        f"{ACC}/BankTransfers",
        {"BankTransfers": [{"BankTransferID": G1}]},
        "bank_transfers",
        G1,
    ),
    (
        "xero.get_bank_transfer",
        {"bank_transfer_id": G1},
        "GET",
        f"{ACC}/BankTransfers/{G1}",
        {"BankTransfers": [{"BankTransferID": G1}]},
        "bank_transfer",
        G1,
    ),
    (
        "xero.list_manual_journals",
        {},
        "GET",
        f"{ACC}/ManualJournals",
        {"ManualJournals": [{"ManualJournalID": G1}]},
        "manual_journals",
        G1,
    ),
    (
        "xero.get_manual_journal",
        {"manual_journal_id": G1},
        "GET",
        f"{ACC}/ManualJournals/{G1}",
        {"ManualJournals": [{"ManualJournalID": G1}]},
        "manual_journal",
        G1,
    ),
    (
        "xero.list_budgets",
        {},
        "GET",
        f"{ACC}/Budgets",
        {"Budgets": [{"BudgetID": G1, "Type": "OVERALL"}]},
        "budgets",
        G1,
    ),
    (
        "xero.list_tax_reports",
        {},
        "GET",
        f"{ACC}/Reports",
        {"Reports": [{"ReportID": G1, "ReportName": "GST Return"}]},
        "reports",
        G1,
    ),
    (
        "xero.get_tax_report",
        {"report_id": G1},
        "GET",
        f"{ACC}/Reports/{G1}",
        {"Reports": [{"ReportID": G1}]},
        "report",
        G1,
    ),
    (
        "xero.delete_account",
        {"account_id": G1},
        "DELETE",
        f"{ACC}/Accounts/{G1}",
        {"Accounts": [{"AccountID": G1, "Status": "DELETED"}]},
        "id",
        None,
    ),
    (
        "xero.delete_item",
        {"item_id": G1},
        "DELETE",
        f"{ACC}/Items/{G1}",
        None,
        "id",
        None,
    ),
    (
        "xero.delete_tracking_category",
        {"tracking_category_id": G1},
        "DELETE",
        f"{ACC}/TrackingCategories/{G1}",
        {"TrackingCategories": [{"TrackingCategoryID": G1}]},
        "id",
        None,
    ),
    (
        "xero.delete_linked_transaction",
        {"linked_transaction_id": G1},
        "DELETE",
        f"{ACC}/LinkedTransactions/{G1}",
        None,
        "id",
        None,
    ),
]


class TestRoutes:
    @pytest.mark.parametrize(
        "capability,params,method,url,body,key,expected_id",
        ROUTES,
        ids=[r[0] for r in ROUTES],
    )
    def test_route_and_shape(
        self, capability, params, method, url, body, key, expected_id
    ):
        result, session = _run(capability, params, body)
        sent_method, sent_url, kwargs = _call(session)
        assert (sent_method, sent_url) == (method, url)
        assert kwargs["headers"]["Xero-tenant-id"] == "TEN-1"
        value = result[key]
        if isinstance(value, list):
            value = value[0]
        if expected_id is not None:
            assert value["id"] == expected_id
        elif isinstance(value, dict):
            assert all(k == k.lower() for k in value)
        else:
            assert value == params[next(iter(params))]

    def test_every_capability_has_handler(self):
        adapter = XeroAdapter(client_id="cid", client_secret="csec")
        known = set(adapter._extended_handlers()) | {
            "xero.list_tenants",
            "xero.list_contacts",
            "xero.get_contact",
            "xero.create_contact",
            "xero.list_invoices",
            "xero.get_invoice",
            "xero.create_invoice",
            "xero.list_accounts",
            "xero.list_bank_transactions",
        }
        assert {c["capability_id"] for c in CAPABILITIES} == known


class TestShaping:
    def test_snake_case_and_nested(self):
        result, _ = _run(
            "xero.get_credit_note",
            {"credit_note_id": G1},
            {
                "CreditNotes": [
                    {
                        "CreditNoteID": G1,
                        "UpdatedDateUTC": "/Date(1)/",
                        "Contact": {"ContactID": G2},
                        "LineItems": [{"UnitAmount": 5, "AccountCode": "200"}],
                    }
                ]
            },
        )
        note = result["credit_note"]
        assert note["id"] == G1
        assert note["credit_note_id"] == G1
        assert note["updated_date_utc"] == "/Date(1)/"
        assert note["contact"] == {"contact_id": G2}
        assert note["line_items"][0] == {"unit_amount": 5, "account_code": "200"}

    def test_empty_get_returns_none(self):
        result, _ = _run("xero.get_quote", {"quote_id": G1}, {"Quotes": []})
        assert result == {"quote": None}


class TestListQueries:
    def test_paged_list_params(self):
        result, session = _run(
            "xero.list_payments",
            {
                "page": 2,
                "page_size": 500,
                "where": 'Status=="AUTHORISED"',
                "order": "Date DESC",
                "if_modified_since": "2026-01-01T00:00:00",
            },
            {
                "Payments": [],
                "pagination": {"page": 2, "pageSize": 500, "pageCount": 3},
            },
        )
        _, _, kwargs = _call(session)
        assert kwargs["params"] == {
            "page": "2",
            "pageSize": "500",
            "where": 'Status=="AUTHORISED"',
            "order": "Date DESC",
        }
        assert kwargs["headers"]["If-Modified-Since"] == "2026-01-01T00:00:00"
        assert result["page"] == "2"
        assert result["pagination"]["page_count"] == 3

    def test_unpaged_list_has_no_page(self):
        result, session = _run("xero.list_users", {}, {"Users": []})
        assert _call(session)[2]["params"] == {}
        assert "page" not in result

    def test_quote_filters(self):
        _, session = _run(
            "xero.list_quotes",
            {"contact_id": G1, "status": "SENT", "date_from": "2026-01-01"},
            {"Quotes": []},
        )
        params = _call(session)[2]["params"]
        assert params["ContactID"] == G1
        assert params["Status"] == "SENT"
        assert params["DateFrom"] == "2026-01-01"
        assert params["page"] == "1"

    def test_purchase_order_filters(self):
        _, session = _run(
            "xero.list_purchase_orders",
            {"status": "AUTHORISED", "date_to": "2026-02-01"},
            {"PurchaseOrders": []},
        )
        params = _call(session)[2]["params"]
        assert params["Status"] == "AUTHORISED"
        assert params["DateTo"] == "2026-02-01"

    def test_linked_transaction_filters(self):
        _, session = _run(
            "xero.list_linked_transactions",
            {"source_transaction_id": G1, "status": "BILLED"},
            {"LinkedTransactions": []},
        )
        params = _call(session)[2]["params"]
        assert params["SourceTransactionID"] == G1
        assert params["Status"] == "BILLED"

    def test_budget_ids_joined(self):
        _, session = _run(
            "xero.list_budgets",
            {"budget_ids": [G1, G2], "date_from": "2026-01-01"},
            {"Budgets": []},
        )
        params = _call(session)[2]["params"]
        assert params["IDs"] == f"{G1},{G2}"
        assert params["DateFrom"] == "2026-01-01"

    def test_get_budget_period(self):
        _, session = _run(
            "xero.get_budget",
            {"budget_id": G1, "date_to": "2026-12-31"},
            {"Budgets": [{"BudgetID": G1}]},
        )
        method, url, kwargs = _call(session)
        assert url == f"{ACC}/Budgets/{G1}"
        assert kwargs["params"] == {"DateTo": "2026-12-31"}

    def test_boolean_filters(self):
        _, session = _run(
            "xero.list_tracking_categories",
            {"include_archived": True},
            {"TrackingCategories": []},
        )
        assert _call(session)[2]["params"] == {"includeArchived": "true"}
        _, session = _run(
            "xero.list_bank_transfers",
            {"include_deleted": False},
            {"BankTransfers": []},
        )
        assert _call(session)[2]["params"] == {"includeDeleted": "false"}


class TestPathSafety:
    def test_segments_are_escaped(self):
        _, session = _run(
            "xero.get_item", {"item_id": "../Invoices?x=1"}, {"Items": []}
        )
        url = _call(session)[1]
        assert url == f"{ACC}/Items/..%2FInvoices%3Fx%3D1"

    def test_dot_segments_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.get_item", {"item_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_existing_get_escapes(self):
        _, session = _run("xero.get_contact", {"contact_id": "a/b"}, {"Contacts": []})
        assert _call(session)[1] == f"{ACC}/Contacts/a%2Fb"

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.get_payment", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


LINE = {
    "description": "Widget",
    "quantity": 2,
    "unit_amount": 10,
    "account_code": "200",
}
XERO_LINE = {
    "Description": "Widget",
    "Quantity": 2.0,
    "UnitAmount": 10.0,
    "AccountCode": "200",
}

# (capability, params, url, collection key, expected body subset)
CREATES = [
    (
        "xero.create_account",
        {"name": "Sales", "type": "REVENUE", "code": "201"},
        f"{ACC}/Accounts",
        "Accounts",
        {"Name": "Sales", "Type": "REVENUE", "Code": "201"},
    ),
    (
        "xero.create_currency",
        {"code": "EUR"},
        f"{ACC}/Currencies",
        "Currencies",
        {"Code": "EUR"},
    ),
    (
        "xero.create_item",
        {"code": "W1", "name": "Widget", "sales_unit_price": 9, "sales_tax_type": "X"},
        f"{ACC}/Items",
        "Items",
        {
            "Code": "W1",
            "Name": "Widget",
            "SalesDetails": {"UnitPrice": 9.0, "TaxType": "X"},
        },
    ),
    (
        "xero.create_tax_rate",
        {"name": "Local", "tax_components": [{"name": "State", "rate": 7.5}]},
        f"{ACC}/TaxRates",
        "TaxRates",
        {"Name": "Local", "TaxComponents": [{"Name": "State", "Rate": 7.5}]},
    ),
    (
        "xero.create_tracking_category",
        {"name": "Region"},
        f"{ACC}/TrackingCategories",
        "TrackingCategories",
        {"Name": "Region"},
    ),
    (
        "xero.create_contact_group",
        {"name": "VIP"},
        f"{ACC}/ContactGroups",
        "ContactGroups",
        {"Name": "VIP"},
    ),
    (
        "xero.create_credit_note",
        {
            "type": "ACCRECCREDIT",
            "contact_id": G1,
            "line_items": [LINE],
            "date": "2026-03-01",
        },
        f"{ACC}/CreditNotes",
        "CreditNotes",
        {
            "Type": "ACCRECCREDIT",
            "Contact": {"ContactID": G1},
            "LineItems": [XERO_LINE],
            "Date": "2026-03-01",
        },
    ),
    (
        "xero.create_purchase_order",
        {"contact_id": G1, "line_items": [LINE], "delivery_date": "2026-04-01"},
        f"{ACC}/PurchaseOrders",
        "PurchaseOrders",
        {
            "Contact": {"ContactID": G1},
            "LineItems": [XERO_LINE],
            "DeliveryDate": "2026-04-01",
        },
    ),
    (
        "xero.create_quote",
        {
            "contact_id": G1,
            "line_items": [LINE],
            "date": "2026-03-01",
            "expiry_date": "2026-04-01",
            "title": "Fit-out",
        },
        f"{ACC}/Quotes",
        "Quotes",
        {
            "Contact": {"ContactID": G1},
            "Date": "2026-03-01",
            "ExpiryDate": "2026-04-01",
            "Title": "Fit-out",
        },
    ),
    (
        "xero.create_repeating_invoice",
        {
            "type": "ACCREC",
            "contact_id": G1,
            "line_items": [LINE],
            "schedule_period": 1,
            "schedule_unit": "MONTHLY",
            "start_date": "2026-05-01",
            "due_date": 20,
            "due_date_type": "OFFOLLOWINGMONTH",
            "include_pdf": True,
        },
        f"{ACC}/RepeatingInvoices",
        "RepeatingInvoices",
        {
            "Type": "ACCREC",
            "Schedule": {
                "Period": 1,
                "Unit": "MONTHLY",
                "StartDate": "2026-05-01",
                "DueDate": 20,
                "DueDateType": "OFFOLLOWINGMONTH",
            },
            "IncludePDF": True,
        },
    ),
    (
        "xero.create_linked_transaction",
        {"source_transaction_id": G1, "source_line_item_id": G2, "contact_id": G1},
        f"{ACC}/LinkedTransactions",
        "LinkedTransactions",
        {"SourceTransactionID": G1, "SourceLineItemID": G2, "ContactID": G1},
    ),
    (
        "xero.create_manual_journal",
        {
            "narration": "Accrual",
            "journal_lines": [
                {
                    "line_amount": 100,
                    "account_code": "400",
                    "tracking": [{"name": "Region", "option": "North"}],
                },
                {"line_amount": -100, "account_code": "800"},
            ],
        },
        f"{ACC}/ManualJournals",
        "ManualJournals",
        {
            "Narration": "Accrual",
            "JournalLines": [
                {
                    "LineAmount": 100.0,
                    "AccountCode": "400",
                    "Tracking": [{"Name": "Region", "Option": "North"}],
                },
                {"LineAmount": -100.0, "AccountCode": "800"},
            ],
        },
    ),
]

MONEY_CREATES = [
    (
        "xero.create_payment",
        {"invoice_id": G1, "account_id": G2, "amount": 50, "date": "2026-03-02"},
        f"{ACC}/Payments",
        "Payments",
        {
            "Invoice": {"InvoiceID": G1},
            "Account": {"AccountID": G2},
            "Amount": 50.0,
            "Date": "2026-03-02",
        },
    ),
    (
        "xero.create_batch_payment",
        {
            "account_id": G2,
            "date": "2026-03-02",
            "reference": "Run 7",
            "payments": [{"invoice_id": G1, "amount": 25}],
        },
        f"{ACC}/BatchPayments",
        "BatchPayments",
        {
            "Account": {"AccountID": G2},
            "Reference": "Run 7",
            "Payments": [{"Invoice": {"InvoiceID": G1}, "Amount": 25.0}],
        },
    ),
    (
        "xero.create_bank_transaction",
        {
            "type": "SPEND",
            "contact_id": G1,
            "bank_account_id": G2,
            "line_items": [LINE],
        },
        f"{ACC}/BankTransactions",
        "BankTransactions",
        {
            "Type": "SPEND",
            "Contact": {"ContactID": G1},
            "BankAccount": {"AccountID": G2},
            "LineItems": [XERO_LINE],
        },
    ),
    (
        "xero.create_bank_transfer",
        {"from_bank_account_id": G1, "to_bank_account_id": G2, "amount": 75},
        f"{ACC}/BankTransfers",
        "BankTransfers",
        {
            "FromBankAccount": {"AccountID": G1},
            "ToBankAccount": {"AccountID": G2},
            "Amount": 75.0,
        },
    ),
]


def _assert_subset(expected: dict, actual: dict):
    for key, value in expected.items():
        assert actual[key] == value, key


# Xero's spec takes a single bare object, not the plural envelope, on these.
BARE_BODY = {
    "xero.create_account",
    "xero.create_currency",
    "xero.create_tracking_category",
    "xero.update_tracking_category",
    "xero.create_linked_transaction",
}


class TestCreates:
    @pytest.mark.parametrize(
        "capability,params,url,key,expected",
        CREATES + MONEY_CREATES,
        ids=[c[0] for c in CREATES + MONEY_CREATES],
    )
    def test_put_with_wrapped_body(self, capability, params, url, key, expected):
        result, session = _run(capability, params, {key: [{"Status": "OK"}]})
        method, sent_url, kwargs = _call(session)
        assert (method, sent_url) == ("PUT", url)
        if capability in BARE_BODY:
            assert key not in kwargs["json"]
            _assert_subset(expected, kwargs["json"])
        else:
            sent = kwargs["json"][key]
            assert len(sent) == 1
            _assert_subset(expected, sent[0])
        assert kwargs["headers"]["Content-Type"] == "application/json"
        assert list(result.values())[0]["status"] == "OK"

    @pytest.mark.parametrize(
        "capability,params,url,key,expected",
        CREATES,
        ids=[c[0] for c in CREATES],
    )
    def test_non_money_create_sends_no_key_unless_given(
        self, capability, params, url, key, expected
    ):
        _, session = _run(capability, params, {key: []})
        assert "Idempotency-Key" not in _call(session)[2]["headers"]
        _, session = _run(capability, {**params, "idempotency_key": "k1"}, {key: []})
        assert _call(session)[2]["headers"]["Idempotency-Key"] == "k1"

    @pytest.mark.parametrize(
        "capability", ["xero.create_credit_note", "xero.create_quote"]
    )
    def test_missing_required(self, capability):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {"contact_id": G1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_empty_line_items_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_purchase_order",
                {"contact_id": G1, "line_items": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestMoneyMoverIdempotency:
    @pytest.mark.parametrize(
        "capability,params,url,key,expected",
        MONEY_CREATES,
        ids=[c[0] for c in MONEY_CREATES],
    )
    def test_generated_when_omitted(self, capability, params, url, key, expected):
        _, session = _run(capability, params, {key: []})
        sent = _call(session)[2]["headers"]["Idempotency-Key"]
        assert uuid.UUID(sent).version == 4

    @pytest.mark.parametrize(
        "capability,params,url,key,expected",
        MONEY_CREATES,
        ids=[c[0] for c in MONEY_CREATES],
    )
    def test_caller_value_passed_through(self, capability, params, url, key, expected):
        _, session = _run(capability, {**params, "idempotency_key": "pay-1"}, {key: []})
        assert _call(session)[2]["headers"]["Idempotency-Key"] == "pay-1"

    @pytest.mark.parametrize("bad", ["", "x" * 129, 42])
    def test_rejects_invalid_key(self, bad):
        params = {**MONEY_CREATES[0][1], "idempotency_key": bad}
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.create_payment", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_distinct_per_call(self):
        session = fake_session([FakeResponse(200, json_body={"Payments": []})] * 2)
        adapter = _adapter_with(session)
        keys = []
        for _ in range(2):
            adapter.execute("xero.create_payment", MONEY_CREATES[0][1], _credentials())
            keys.append(session.request.call_args.kwargs["headers"]["Idempotency-Key"])
        assert keys[0] != keys[1]

    def test_schema_requires_key_on_money_movers(self):
        movers = {
            "xero.create_payment",
            "xero.create_batch_payment",
            "xero.create_bank_transaction",
            "xero.create_bank_transfer",
            "xero.allocate_credit_note",
            "xero.allocate_overpayment",
            "xero.allocate_prepayment",
        }
        for cap in CAPABILITIES:
            if cap["capability_id"] in movers:
                assert "idempotency_key" in cap["parameter_schema"]["required"]

    @pytest.mark.parametrize(
        "params",
        [
            {"account_id": G2, "amount": 5, "date": "2026-01-01"},
            {"invoice_id": G1, "amount": 5, "date": "2026-01-01"},
        ],
    )
    def test_payment_needs_target_and_account(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.create_payment", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "one of" in exc.value.message


# (capability, params, url, collection key, expected body subset)
UPDATES = [
    (
        "xero.update_account",
        {"account_id": G1, "status": "ARCHIVED"},
        f"{ACC}/Accounts/{G1}",
        "Accounts",
        {"Status": "ARCHIVED"},
    ),
    (
        "xero.update_item",
        {"item_id": G1, "code": "W1", "purchase_unit_price": 4},
        f"{ACC}/Items/{G1}",
        "Items",
        {"Code": "W1", "PurchaseDetails": {"UnitPrice": 4.0}},
    ),
    (
        "xero.update_tracking_category",
        {"tracking_category_id": G1, "name": "Area"},
        f"{ACC}/TrackingCategories/{G1}",
        "TrackingCategories",
        {"Name": "Area"},
    ),
    (
        "xero.update_contact_group",
        {"contact_group_id": G1, "status": "DELETED"},
        f"{ACC}/ContactGroups/{G1}",
        "ContactGroups",
        {"Status": "DELETED"},
    ),
    (
        "xero.update_credit_note",
        {"credit_note_id": G1, "status": "AUTHORISED"},
        f"{ACC}/CreditNotes/{G1}",
        "CreditNotes",
        {"Status": "AUTHORISED"},
    ),
    (
        "xero.update_purchase_order",
        {"purchase_order_id": G1, "attention_to": "Sam"},
        f"{ACC}/PurchaseOrders/{G1}",
        "PurchaseOrders",
        {"AttentionTo": "Sam"},
    ),
    (
        "xero.update_quote",
        {"quote_id": G1, "contact_id": G2, "date": "2026-01-01", "status": "SENT"},
        f"{ACC}/Quotes/{G1}",
        "Quotes",
        {"Contact": {"ContactID": G2}, "Status": "SENT"},
    ),
    (
        "xero.update_repeating_invoice",
        {"repeating_invoice_id": G1, "end_date": "2027-01-01"},
        f"{ACC}/RepeatingInvoices/{G1}",
        "RepeatingInvoices",
        {"Schedule": {"EndDate": "2027-01-01"}},
    ),
    (
        "xero.update_linked_transaction",
        {"linked_transaction_id": G1, "target_transaction_id": G2},
        f"{ACC}/LinkedTransactions/{G1}",
        "LinkedTransactions",
        {"TargetTransactionID": G2},
    ),
    (
        "xero.update_bank_transaction",
        {"bank_transaction_id": G1, "reference": "Fixed"},
        f"{ACC}/BankTransactions/{G1}",
        "BankTransactions",
        {"Reference": "Fixed"},
    ),
    (
        "xero.update_manual_journal",
        {"manual_journal_id": G1, "status": "POSTED"},
        f"{ACC}/ManualJournals/{G1}",
        "ManualJournals",
        {"Status": "POSTED"},
    ),
]


class TestUpdates:
    @pytest.mark.parametrize(
        "capability,params,url,key,expected",
        UPDATES,
        ids=[u[0] for u in UPDATES],
    )
    def test_post_to_record(self, capability, params, url, key, expected):
        result, session = _run(capability, params, {key: [{"Status": "UPDATED"}]})
        method, sent_url, kwargs = _call(session)
        assert (method, sent_url) == ("POST", url)
        sent = kwargs["json"] if capability in BARE_BODY else kwargs["json"][key][0]
        _assert_subset(expected, sent)
        assert list(result.values())[0]["status"] == "UPDATED"

    def test_update_with_no_fields_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.update_quote", {"quote_id": G1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_contact_keeps_contact_shape(self):
        result, session = _run(
            "xero.update_contact",
            {"contact_id": G1, "email": "new@acme.example", "tax_number": "12-345"},
            {"Contacts": [{"ContactID": G1, "EmailAddress": "new@acme.example"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{ACC}/Contacts/{G1}")
        assert kwargs["json"] == {
            "Contacts": [{"EmailAddress": "new@acme.example", "TaxNumber": "12-345"}]
        }
        assert result["contact"]["email"] == "new@acme.example"
        assert result["contact"]["id"] == G1

    def test_update_invoice_keeps_invoice_shape(self):
        result, session = _run(
            "xero.update_invoice",
            {"invoice_id": G1, "status": "VOIDED"},
            {"Invoices": [{"InvoiceID": G1, "Status": "VOIDED"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{ACC}/Invoices/{G1}")
        assert kwargs["json"] == {"Invoices": [{"Status": "VOIDED"}]}
        assert result["invoice"]["status"] == "VOIDED"
        assert result["invoice"]["line_items"] == []

    def test_update_tax_rate_posts_collection(self):
        result, session = _run(
            "xero.update_tax_rate",
            {"tax_type": "TAX001", "status": "ARCHIVED"},
            {"TaxRates": [{"TaxType": "TAX001", "Status": "ARCHIVED"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{ACC}/TaxRates")
        assert kwargs["json"] == {
            "TaxRates": [{"TaxType": "TAX001", "Status": "ARCHIVED"}]
        }
        assert result["tax_rate"]["id"] == "TAX001"


class TestStatusDeletes:
    @pytest.mark.parametrize(
        "capability,param,path,key",
        [
            ("xero.delete_payment", "payment_id", "Payments", "Payments"),
            (
                "xero.delete_batch_payment",
                "batch_payment_id",
                "BatchPayments",
                "BatchPayments",
            ),
            (
                "xero.delete_bank_transfer",
                "bank_transfer_id",
                "BankTransfers",
                "BankTransfers",
            ),
        ],
    )
    def test_posts_deleted_status(self, capability, param, path, key):
        result, session = _run(capability, {param: G1}, {key: [{"Status": "DELETED"}]})
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{ACC}/{path}/{G1}")
        assert kwargs["json"] == {"Status": "DELETED"}
        assert list(result.values())[0]["status"] == "DELETED"


class TestAllocations:
    @pytest.mark.parametrize(
        "noun,path",
        [
            ("credit_note", "CreditNotes"),
            ("overpayment", "Overpayments"),
            ("prepayment", "Prepayments"),
        ],
    )
    def test_allocate(self, noun, path):
        result, session = _run(
            f"xero.allocate_{noun}",
            {f"{noun}_id": G1, "invoice_id": G2, "amount": 30, "date": "2026-02-02"},
            {"Allocations": [{"AllocationID": "al1", "Amount": 30}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACC}/{path}/{G1}/Allocations")
        assert kwargs["json"] == {
            "Allocations": [
                {"Invoice": {"InvoiceID": G2}, "Amount": 30.0, "Date": "2026-02-02"}
            ]
        }
        assert uuid.UUID(kwargs["headers"]["Idempotency-Key"]).version == 4
        assert result["allocation"]["allocation_id"] == "al1"

    @pytest.mark.parametrize(
        "noun,path",
        [
            ("credit_note", "CreditNotes"),
            ("overpayment", "Overpayments"),
            ("prepayment", "Prepayments"),
        ],
    )
    def test_delete_allocation(self, noun, path):
        result, session = _run(
            f"xero.delete_{noun}_allocation",
            {f"{noun}_id": G1, "allocation_id": "al1"},
            {"AllocationID": "al1", "IsDeleted": True},
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{ACC}/{path}/{G1}/Allocations/al1")
        assert result["allocation"]["is_deleted"] is True

    def test_allocate_requires_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.allocate_credit_note",
                {"credit_note_id": G1, "invoice_id": G2, "date": "2026-01-01"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestContactGroupMembership:
    def test_add(self):
        result, session = _run(
            "xero.add_contacts_to_group",
            {"contact_group_id": G1, "contact_ids": [G2]},
            {"Contacts": [{"ContactID": G2, "Name": "Acme"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACC}/ContactGroups/{G1}/Contacts")
        assert kwargs["json"] == {"Contacts": [{"ContactID": G2}]}
        assert result["contacts"][0]["name"] == "Acme"

    def test_remove_one(self):
        result, session = _run(
            "xero.remove_contact_from_group",
            {"contact_group_id": G1, "contact_id": G2},
            status=204,
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{ACC}/ContactGroups/{G1}/Contacts/{G2}")
        assert result["removed"] is True

    def test_remove_all(self):
        result, session = _run(
            "xero.remove_all_contacts_from_group",
            {"contact_group_id": G1},
            status=204,
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{ACC}/ContactGroups/{G1}/Contacts")
        assert result == {"removed": True, "contact_group_id": G1}


class TestTrackingOptions:
    def test_create(self):
        result, session = _run(
            "xero.create_tracking_option",
            {"tracking_category_id": G1, "name": "North"},
            {"Options": [{"TrackingOptionID": G2, "Name": "North"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACC}/TrackingCategories/{G1}/Options")
        assert kwargs["json"] == {"Name": "North"}
        assert result["tracking_option"]["id"] == G2

    def test_update(self):
        _, session = _run(
            "xero.update_tracking_option",
            {
                "tracking_category_id": G1,
                "tracking_option_id": G2,
                "status": "ARCHIVED",
            },
            {"Options": [{"TrackingOptionID": G2}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{ACC}/TrackingCategories/{G1}/Options/{G2}",
        )
        assert kwargs["json"] == {"Status": "ARCHIVED"}

    def test_delete(self):
        result, session = _run(
            "xero.delete_tracking_option",
            {"tracking_category_id": G1, "tracking_option_id": G2},
            {"Options": [{"TrackingOptionID": G2, "Status": "DELETED"}]},
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "DELETE",
            f"{ACC}/TrackingCategories/{G1}/Options/{G2}",
        )
        assert result["tracking_option"]["status"] == "DELETED"


class TestInvoiceActions:
    def test_email(self):
        result, session = _run("xero.email_invoice", {"invoice_id": G1}, status=204)
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{ACC}/Invoices/{G1}/Email")
        assert kwargs["json"] == {}
        assert result == {"sent": True, "invoice_id": G1}

    def test_online_url(self):
        result, session = _run(
            "xero.get_online_invoice_url",
            {"invoice_id": G1},
            {"OnlineInvoices": [{"OnlineInvoiceUrl": "https://in.xero.com/abc"}]},
        )
        assert _call(session)[1] == f"{ACC}/Invoices/{G1}/OnlineInvoice"
        assert result["url"] == "https://in.xero.com/abc"


class TestCisSettings:
    def test_contact(self):
        result, session = _run(
            "xero.get_contact_cis_settings",
            {"contact_id": G1},
            {"CISSettings": [{"CISEnabled": True, "Rate": 20}]},
        )
        assert _call(session)[1] == f"{ACC}/Contacts/{G1}/CISSettings"
        assert result["cis_settings"] == [{"cis_enabled": True, "rate": 20}]

    def test_organisation(self):
        result, session = _run(
            "xero.get_organisation_cis_settings",
            {"organisation_id": G1},
            {"CISSettings": [{"CISContractorEnabled": False}]},
        )
        assert _call(session)[1] == f"{ACC}/Organisation/{G1}/CISSettings"
        assert result["cis_settings"][0]["cis_contractor_enabled"] is False


class TestAttachments:
    def test_list(self):
        result, session = _run(
            "xero.list_attachments",
            {"entity": "Invoices", "record_id": G1},
            {
                "Attachments": [
                    {
                        "AttachmentID": G2,
                        "FileName": "receipt.pdf",
                        "MimeType": "application/pdf",
                        "ContentLength": 1024,
                    }
                ]
            },
        )
        assert _call(session)[1] == f"{ACC}/Invoices/{G1}/Attachments"
        attachment = result["attachments"][0]
        assert attachment["id"] == G2
        assert attachment["file_name"] == "receipt.pdf"
        assert attachment["content_length"] == 1024

    def test_unknown_entity_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.list_attachments",
                {"entity": "Journals", "record_id": G1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


REPORT_BODY = {
    "Reports": [
        {
            "ReportID": "ProfitAndLoss",
            "ReportName": "Profit and Loss",
            "Rows": [{"RowType": "Header", "Cells": [{"Value": "2026"}]}],
        }
    ]
}


class TestReports:
    @pytest.mark.parametrize(
        "capability,params,path,query",
        [
            (
                "xero.report_profit_and_loss",
                {
                    "from_date": "2026-01-01",
                    "to_date": "2026-03-31",
                    "periods": 2,
                    "timeframe": "QUARTER",
                    "tracking_category_id": G1,
                    "standard_layout": True,
                },
                "ProfitAndLoss",
                {
                    "fromDate": "2026-01-01",
                    "toDate": "2026-03-31",
                    "periods": "2",
                    "timeframe": "QUARTER",
                    "trackingCategoryID": G1,
                    "standardLayout": "true",
                },
            ),
            (
                "xero.report_balance_sheet",
                {
                    "date": "2026-03-31",
                    "tracking_option_id_1": G1,
                    "payments_only": False,
                },
                "BalanceSheet",
                {
                    "date": "2026-03-31",
                    "trackingOptionID1": G1,
                    "paymentsOnly": "false",
                },
            ),
            (
                "xero.report_aged_receivables",
                {"contact_id": G1, "date": "2026-03-31"},
                "AgedReceivablesByContact",
                {"contactId": G1, "date": "2026-03-31"},
            ),
            (
                "xero.report_aged_payables",
                {"contact_id": G1, "from_date": "2026-01-01", "to_date": "2026-02-01"},
                "AgedPayablesByContact",
                {"contactId": G1, "fromDate": "2026-01-01", "toDate": "2026-02-01"},
            ),
            (
                "xero.report_bank_summary",
                {"from_date": "2026-01-01"},
                "BankSummary",
                {"fromDate": "2026-01-01"},
            ),
            (
                "xero.report_executive_summary",
                {"date": "2026-03-01"},
                "ExecutiveSummary",
                {"date": "2026-03-01"},
            ),
            (
                "xero.report_trial_balance",
                {"date": "2026-03-31"},
                "TrialBalance",
                {"date": "2026-03-31"},
            ),
            (
                "xero.report_ten_ninety_nine",
                {"report_year": "2025"},
                "TenNinetyNine",
                {"reportYear": "2025"},
            ),
        ],
    )
    def test_report_query(self, capability, params, path, query):
        result, session = _run(capability, params, REPORT_BODY)
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{ACC}/Reports/{path}")
        assert kwargs["params"] == query
        assert result["report"]["report_name"] == "Profit and Loss"
        assert result["report"]["rows"][0]["cells"][0]["value"] == "2026"

    def test_aged_requires_contact(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.report_aged_payables", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_empty_report(self):
        result, _ = _run("xero.report_trial_balance", {}, {"Reports": []})
        assert result == {"report": None}


class TestDisconnect:
    def test_deletes_connection_without_tenant(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "xero.disconnect_tenant",
            {"connection_id": "conn1"},
            {"access_token": "TOK", "expires_in": 3600},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/connections/conn1")
        assert "Xero-tenant-id" not in kwargs["headers"]
        assert result == {"disconnected": True, "connection_id": "conn1"}


class TestErrors:
    def test_validation_error_maps_to_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "Type": "ValidationException",
                        "Elements": [{"ValidationErrors": [{"Message": "bad"}]}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_bank_transfer",
                MONEY_CREATES[3][1],
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_not_found(self):
        session = fake_session([FakeResponse(404, text="not found")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.get_quote", {"quote_id": G1}, _credentials())
        assert exc.value.code == "NOT_FOUND"


class TestCapabilityDeclarations:
    def test_every_required_scope_lists_the_capability(self):
        for cap in CAPABILITIES:
            options = {o["scope"]: o for o in cap["scope_options"]}
            for scope in cap["required_scopes"]:
                assert cap["capability_id"] in options[scope]["capabilities"]

    def test_no_empty_scope_options(self):
        for option in CAPABILITIES[0]["scope_options"]:
            assert option["capabilities"], option["scope"]

    def test_writes_are_destructive(self):
        prefixes = (
            "xero.create_",
            "xero.update_",
            "xero.delete_",
            "xero.allocate_",
            "xero.add_",
            "xero.remove_",
            "xero.email_",
            "xero.disconnect_",
            "xero.approve_",
            "xero.reject_",
            "xero.revert_",
        )
        for cap in CAPABILITIES:
            if cap["capability_id"].startswith(prefixes):
                assert cap.get("destructive") is True, cap["capability_id"]
            else:
                assert not cap.get("destructive"), cap["capability_id"]

    def test_descriptions_are_short_ui_copy(self):
        def walk(node):
            if isinstance(node, dict):
                text = node.get("description")
                if isinstance(text, str):
                    assert len(text) <= 100, text
                    assert "—" not in text and "–" not in text, text
                for value in node.values():
                    walk(value)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_enum_from_targets_exist(self):
        ids = {c["capability_id"] for c in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                if "x-enum-from" in node:
                    assert node["x-enum-from"] in ids
                for value in node.values():
                    walk(value)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])


HISTORY = [
    ("bank_transaction", "BankTransactions"),
    ("bank_transfer", "BankTransfers"),
    ("batch_payment", "BatchPayments"),
    ("contact", "Contacts"),
    ("credit_note", "CreditNotes"),
    ("invoice", "Invoices"),
    ("item", "Items"),
    ("manual_journal", "ManualJournals"),
    ("overpayment", "Overpayments"),
    ("payment", "Payments"),
    ("prepayment", "Prepayments"),
    ("purchase_order", "PurchaseOrders"),
    ("quote", "Quotes"),
    ("repeating_invoice", "RepeatingInvoices"),
]


class TestHistory:
    @pytest.mark.parametrize("noun,path", HISTORY)
    def test_list(self, noun, path):
        result, session = _run(
            f"xero.list_{noun}_history",
            {f"{noun}_id": G1},
            {
                "HistoryRecords": [
                    {"Changes": "Created", "User": "Ann", "DateUTC": "/Date(1)/"}
                ]
            },
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{ACC}/{path}/{G1}/History")
        assert result["history_records"] == [
            {"changes": "Created", "user": "Ann", "date_utc": "/Date(1)/"}
        ]

    @pytest.mark.parametrize("noun,path", HISTORY)
    def test_add_note(self, noun, path):
        result, session = _run(
            f"xero.add_{noun}_note",
            {f"{noun}_id": G1, "details": "Called the customer"},
            {"HistoryRecords": [{"Details": "Called the customer"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{ACC}/{path}/{G1}/History")
        assert kwargs["json"] == {
            "HistoryRecords": [{"Details": "Called the customer"}]
        }
        assert "Idempotency-Key" not in kwargs["headers"]
        assert result["history_record"] == {"details": "Called the customer"}

    def test_note_forwards_idempotency_key(self):
        _, session = _run(
            "xero.add_invoice_note",
            {"invoice_id": G1, "details": "x", "idempotency_key": "k1"},
            {"HistoryRecords": []},
        )
        assert _call(session)[2]["headers"]["Idempotency-Key"] == "k1"

    def test_note_requires_details(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.add_invoice_note", {"invoice_id": G1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_history_escapes_id(self):
        _, session = _run(
            "xero.list_contact_history", {"contact_id": "a/b"}, {"HistoryRecords": []}
        )
        assert _call(session)[1] == f"{ACC}/Contacts/a%2Fb/History"


class TestSetup:
    def test_posts_conversion_balances(self):
        result, session = _run(
            "xero.update_setup",
            {
                "conversion_month": 4,
                "conversion_year": 2026,
                "conversion_balances": [
                    {
                        "account_code": "090",
                        "balance": 100,
                        "balance_details": [
                            {
                                "balance": 60,
                                "currency_code": "USD",
                                "currency_rate": 1.5,
                            }
                        ],
                    }
                ],
                "accounts": [{"code": "201", "name": "Sales", "type": "REVENUE"}],
            },
            {"ImportSummary": {"Accounts": {"Total": 1, "New": 1}}},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{ACC}/Setup")
        assert kwargs["json"] == {
            "ConversionDate": {"Month": 4, "Year": 2026},
            "ConversionBalances": [
                {
                    "AccountCode": "090",
                    "Balance": 100.0,
                    "BalanceDetails": [
                        {"Balance": 60.0, "CurrencyCode": "USD", "CurrencyRate": 1.5}
                    ],
                }
            ],
            "Accounts": [{"Code": "201", "Name": "Sales", "Type": "REVENUE"}],
        }
        assert result["import_summary"] == {"accounts": {"total": 1, "new": 1}}

    def test_empty_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.update_setup", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


AST = f"{API_BASE}/assets.xro/1.0"
PRJ = f"{API_BASE}/projects.xro/2.0"
FIL = f"{API_BASE}/files.xro/1.0"


class TestAssets:
    def test_list(self):
        result, session = _run(
            "xero.list_assets",
            {
                "status": "REGISTERED",
                "page": 2,
                "page_size": 10,
                "order_by": "AssetName",
                "sort_direction": "desc",
                "filter_by": "Laptop",
            },
            {
                "pagination": {"page": 2, "pageSize": 10, "pageCount": 3},
                "items": [{"assetId": G1, "assetName": "Laptop"}],
            },
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{AST}/Assets")
        assert kwargs["params"] == {
            "page": "2",
            "pageSize": "10",
            "status": "REGISTERED",
            "orderBy": "AssetName",
            "sortDirection": "desc",
            "filterBy": "Laptop",
        }
        assert kwargs["headers"]["Xero-tenant-id"] == "TEN-1"
        assert result["assets"] == [{"id": G1, "asset_id": G1, "asset_name": "Laptop"}]
        assert result["page"] == "2"
        assert result["pagination"]["page_count"] == 3

    def test_get(self):
        result, session = _run(
            "xero.get_asset", {"asset_id": G1}, {"assetId": G1, "assetName": "Van"}
        )
        assert _call(session)[1] == f"{AST}/Assets/{G1}"
        assert result["asset"]["asset_name"] == "Van"

    def test_create(self):
        result, session = _run(
            "xero.create_asset",
            {
                "asset_name": "Van",
                "asset_type_id": G2,
                "purchase_price": 20000,
                "depreciation_method": "StraightLine",
                "effective_life_years": 5,
                "residual_value": 1000,
            },
            {"assetId": G1, "assetName": "Van"},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{AST}/Assets")
        assert kwargs["json"] == {
            "assetName": "Van",
            "assetTypeId": G2,
            "purchasePrice": 20000.0,
            "bookDepreciationSetting": {
                "depreciationMethod": "StraightLine",
                "effectiveLifeYears": 5,
            },
            "bookDepreciationDetail": {"residualValue": 1000.0},
        }
        assert result["asset"]["id"] == G1

    def test_create_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.create_asset", {"purchase_price": 1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_asset_types(self):
        result, session = _run(
            "xero.list_asset_types",
            {},
            [{"assetTypeId": G1, "assetTypeName": "Vehicles", "locks": 0}],
        )
        assert _call(session)[1] == f"{AST}/AssetTypes"
        assert result["asset_types"][0]["id"] == G1
        assert result["asset_types"][0]["asset_type_name"] == "Vehicles"

    def test_create_asset_type(self):
        result, session = _run(
            "xero.create_asset_type",
            {
                "asset_type_name": "Vehicles",
                "fixed_asset_account_id": G2,
                "depreciation_method": "DiminishingValue100",
                "averaging_method": "ActualDays",
                "depreciation_rate": 0.2,
                "idempotency_key": "k-at",
            },
            {"assetTypeId": G1, "assetTypeName": "Vehicles"},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{AST}/AssetTypes")
        assert kwargs["json"] == {
            "assetTypeName": "Vehicles",
            "fixedAssetAccountId": G2,
            "bookDepreciationSetting": {
                "depreciationMethod": "DiminishingValue100",
                "averagingMethod": "ActualDays",
                "depreciationRate": 0.2,
            },
        }
        assert kwargs["headers"]["Idempotency-Key"] == "k-at"
        assert result["asset_type"]["id"] == G1

    def test_settings(self):
        result, session = _run(
            "xero.get_asset_settings",
            {},
            {"assetNumberPrefix": "FA-", "optInForTax": False},
        )
        assert _call(session)[1] == f"{AST}/Settings"
        assert result["settings"] == {
            "asset_number_prefix": "FA-",
            "opt_in_for_tax": False,
        }


PROJECT = {"projectId": G1, "name": "Fit-out", "status": "INPROGRESS"}


class TestProjects:
    def test_list(self):
        result, session = _run(
            "xero.list_projects",
            {"project_ids": [G1, G2], "states": "INPROGRESS", "page_size": 20},
            {"pagination": {"page": 1, "itemCount": 1}, "items": [PROJECT]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{PRJ}/Projects")
        assert kwargs["params"] == {
            "page": "1",
            "pageSize": "20",
            "projectIds": f"{G1},{G2}",
            "states": "INPROGRESS",
        }
        assert result["projects"][0]["id"] == G1
        assert result["pagination"]["item_count"] == 1

    def test_get(self):
        result, session = _run("xero.get_project", {"project_id": G1}, PROJECT)
        assert _call(session)[1] == f"{PRJ}/Projects/{G1}"
        assert result["project"]["name"] == "Fit-out"

    def test_create(self):
        result, session = _run(
            "xero.create_project",
            {"name": "Fit-out", "contact_id": G2, "estimate_amount": 5000},
            PROJECT,
            status=201,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRJ}/Projects")
        assert kwargs["json"] == {
            "name": "Fit-out",
            "contactId": G2,
            "estimateAmount": 5000.0,
        }
        assert result["project"]["project_id"] == G1

    def test_update_returns_flag_on_204(self):
        result, session = _run(
            "xero.update_project",
            {
                "project_id": G1,
                "name": "Renamed",
                "deadline_utc": "2026-12-01T00:00:00Z",
            },
            status=204,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{PRJ}/Projects/{G1}")
        assert kwargs["json"] == {
            "name": "Renamed",
            "deadlineUtc": "2026-12-01T00:00:00Z",
        }
        assert result == {"updated": True, "project_id": G1}

    def test_update_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.update_project", {"project_id": G1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_status_patch(self):
        result, session = _run(
            "xero.update_project_status",
            {"project_id": G1, "status": "CLOSED"},
            status=204,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{PRJ}/Projects/{G1}")
        assert kwargs["json"] == {"status": "CLOSED"}
        assert result == {"updated": True, "project_id": G1}

    def test_users(self):
        result, session = _run(
            "xero.list_project_users",
            {},
            {"items": [{"userId": G2, "name": "Ann", "email": "ann@example.test"}]},
        )
        assert _call(session)[1] == f"{PRJ}/ProjectsUsers"
        assert result["users"][0]["id"] == G2

    def test_list_tasks(self):
        result, session = _run(
            "xero.list_project_tasks",
            {"project_id": G1, "charge_type": "TIME", "task_ids": [G2]},
            {"items": [{"taskId": G2, "name": "Design"}]},
        )
        method, url, kwargs = _call(session)
        assert url == f"{PRJ}/Projects/{G1}/Tasks"
        assert kwargs["params"] == {"page": "1", "taskIds": G2, "chargeType": "TIME"}
        assert result["tasks"][0]["id"] == G2

    def test_get_task(self):
        result, session = _run(
            "xero.get_project_task",
            {"project_id": G1, "task_id": G2},
            {"taskId": G2, "name": "Design"},
        )
        assert _call(session)[1] == f"{PRJ}/Projects/{G1}/Tasks/{G2}"
        assert result["task"]["name"] == "Design"

    def test_create_task(self):
        result, session = _run(
            "xero.create_project_task",
            {
                "project_id": G1,
                "name": "Design",
                "rate_value": 120,
                "rate_currency": "NZD",
                "charge_type": "TIME",
                "estimate_minutes": 600,
            },
            {"taskId": G2, "name": "Design"},
            status=201,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRJ}/Projects/{G1}/Tasks")
        assert kwargs["json"] == {
            "name": "Design",
            "rate": {"value": 120.0, "currency": "NZD"},
            "chargeType": "TIME",
            "estimateMinutes": 600,
        }
        assert result["task"]["id"] == G2

    def test_create_task_requires_rate(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_project_task",
                {"project_id": G1, "name": "Design", "charge_type": "TIME"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_task(self):
        result, session = _run(
            "xero.update_project_task",
            {
                "project_id": G1,
                "task_id": G2,
                "name": "Build",
                "rate_value": 100,
                "rate_currency": "NZD",
                "charge_type": "FIXED",
            },
            status=204,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{PRJ}/Projects/{G1}/Tasks/{G2}")
        assert kwargs["json"]["chargeType"] == "FIXED"
        assert result == {"updated": True, "project_id": G1, "task_id": G2}

    def test_delete_task(self):
        result, session = _run(
            "xero.delete_project_task", {"project_id": G1, "task_id": G2}, status=204
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{PRJ}/Projects/{G1}/Tasks/{G2}")
        assert result == {"deleted": True, "project_id": G1, "task_id": G2}

    def test_list_time(self):
        result, session = _run(
            "xero.list_time_entries",
            {
                "project_id": G1,
                "user_id": G2,
                "states": ["ACTIVE", "INVOICED"],
                "is_chargeable": True,
                "date_after_utc": "2026-01-01T00:00:00Z",
            },
            {"items": [{"timeEntryId": G2, "duration": 60}]},
        )
        method, url, kwargs = _call(session)
        assert url == f"{PRJ}/Projects/{G1}/Time"
        assert kwargs["params"] == {
            "page": "1",
            "userId": G2,
            "states": "ACTIVE,INVOICED",
            "isChargeable": "true",
            "dateAfterUtc": "2026-01-01T00:00:00Z",
        }
        assert result["time_entries"] == [
            {"id": G2, "time_entry_id": G2, "duration": 60}
        ]

    def test_get_time(self):
        result, session = _run(
            "xero.get_time_entry",
            {"project_id": G1, "time_entry_id": G2},
            {"timeEntryId": G2},
        )
        assert _call(session)[1] == f"{PRJ}/Projects/{G1}/Time/{G2}"
        assert result["time_entry"]["id"] == G2

    def test_create_time(self):
        result, session = _run(
            "xero.create_time_entry",
            {
                "project_id": G1,
                "user_id": G2,
                "task_id": G2,
                "date_utc": "2026-03-01T09:00:00Z",
                "duration": 90,
                "description": "Site visit",
            },
            {"timeEntryId": G1, "duration": 90},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRJ}/Projects/{G1}/Time")
        assert kwargs["json"] == {
            "userId": G2,
            "taskId": G2,
            "dateUtc": "2026-03-01T09:00:00Z",
            "duration": 90,
            "description": "Site visit",
        }
        assert result["time_entry"]["duration"] == 90

    def test_update_and_delete_time(self):
        params = {
            "project_id": G1,
            "time_entry_id": G2,
            "user_id": G2,
            "task_id": G2,
            "date_utc": "2026-03-01T09:00:00Z",
            "duration": 30,
        }
        result, session = _run("xero.update_time_entry", params, status=204)
        method, url, _ = _call(session)
        assert (method, url) == ("PUT", f"{PRJ}/Projects/{G1}/Time/{G2}")
        assert result == {"updated": True, "project_id": G1, "time_entry_id": G2}
        result, session = _run(
            "xero.delete_time_entry",
            {"project_id": G1, "time_entry_id": G2},
            status=204,
        )
        assert _call(session)[0] == "DELETE"
        assert result["deleted"] is True

    def test_path_ids_escaped(self):
        _, session = _run("xero.get_project", {"project_id": "../Files"}, PROJECT)
        assert _call(session)[1] == f"{PRJ}/Projects/..%2FFiles"

    def test_missing_project_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.list_project_tasks", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


FILE = {"Id": G1, "Name": "receipt.png", "MimeType": "image/png", "Size": 10}


class TestFiles:
    def test_list(self):
        result, session = _run(
            "xero.list_files",
            {"page": 2, "page_size": 50, "sort": "Name", "direction": "ASC"},
            {"TotalCount": 51, "Page": 2, "PerPage": 50, "Items": [FILE]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{FIL}/Files")
        assert kwargs["params"] == {
            "page": "2",
            "pagesize": "50",
            "sort": "Name",
            "direction": "ASC",
        }
        assert result["files"][0]["id"] == G1
        assert result["files"][0]["mime_type"] == "image/png"
        assert result["pagination"] == {"total_count": 51, "page": 2, "per_page": 50}

    def test_get(self):
        result, session = _run("xero.get_file", {"file_id": G1}, FILE)
        assert _call(session)[1] == f"{FIL}/Files/{G1}"
        assert result["file"]["name"] == "receipt.png"

    def test_update(self):
        result, session = _run(
            "xero.update_file",
            {"file_id": G1, "name": "r.png", "folder_id": G2},
            {**FILE, "Name": "r.png", "FolderId": G2},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{FIL}/Files/{G1}")
        assert kwargs["json"] == {"Name": "r.png", "FolderId": G2}
        assert result["file"]["folder_id"] == G2

    def test_update_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("xero.update_file", {"file_id": G1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        result, session = _run("xero.delete_file", {"file_id": G1}, status=204)
        assert _call(session)[:2] == ("DELETE", f"{FIL}/Files/{G1}")
        assert result == {"deleted": True, "file_id": G1}

    def test_file_associations(self):
        result, session = _run(
            "xero.list_file_associations",
            {"file_id": G1},
            [{"FileId": G1, "ObjectId": G2, "ObjectGroup": "Invoice"}],
        )
        assert _call(session)[1] == f"{FIL}/Files/{G1}/Associations"
        assert result["associations"][0]["id"] == G2
        assert result["associations"][0]["object_group"] == "Invoice"

    def test_create_association(self):
        result, session = _run(
            "xero.create_file_association",
            {
                "file_id": G1,
                "object_id": G2,
                "object_group": "Contact",
                "object_type": "Business",
                "send_with_object": False,
            },
            {"FileId": G1, "ObjectId": G2, "ObjectGroup": "Contact"},
            status=201,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{FIL}/Files/{G1}/Associations")
        assert kwargs["json"] == {
            "ObjectId": G2,
            "ObjectGroup": "Contact",
            "ObjectType": "Business",
            "SendWithObject": False,
        }
        assert result["association"]["id"] == G2

    def test_delete_association(self):
        result, session = _run(
            "xero.delete_file_association",
            {"file_id": G1, "object_id": G2},
            status=204,
        )
        assert _call(session)[:2] == (
            "DELETE",
            f"{FIL}/Files/{G1}/Associations/{G2}",
        )
        assert result == {"deleted": True, "file_id": G1, "object_id": G2}

    def test_object_associations(self):
        result, session = _run(
            "xero.list_object_associations",
            {"object_id": G2, "page": 1, "page_size": 10, "sort": "Name"},
            [{"FileId": G1, "ObjectId": G2}],
        )
        method, url, kwargs = _call(session)
        assert url == f"{FIL}/Associations/{G2}"
        assert kwargs["params"] == {"page": "1", "pagesize": "10", "sort": "Name"}
        assert result["associations"][0]["id"] == G1

    def test_count_keeps_ids_as_keys(self):
        upper = G1.upper().replace("1", "A")
        result, session = _run(
            "xero.count_associations",
            {"object_ids": [upper, G2]},
            {upper: 2, G2: 0},
        )
        method, url, kwargs = _call(session)
        assert url == f"{FIL}/Associations/Count"
        assert kwargs["params"] == {"ObjectIds": f"{upper},{G2}"}
        assert result == {"counts": {upper: 2, G2: 0}}

    def test_folders(self):
        result, session = _run(
            "xero.list_folders",
            {"sort": "Name"},
            [{"Id": G1, "Name": "Inbox", "IsInbox": True, "FileCount": 3}],
        )
        assert _call(session)[1] == f"{FIL}/Folders"
        assert result["folders"][0] == {
            "id": G1,
            "name": "Inbox",
            "is_inbox": True,
            "file_count": 3,
        }

    def test_folder_crud(self):
        result, session = _run(
            "xero.create_folder", {"name": "Receipts"}, {"Id": G1, "Name": "Receipts"}
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{FIL}/Folders")
        assert kwargs["json"] == {"Name": "Receipts"}
        assert result["folder"]["id"] == G1
        result, session = _run(
            "xero.update_folder",
            {"folder_id": G1, "name": "Bills"},
            {"Id": G1, "Name": "Bills"},
        )
        assert _call(session)[:2] == ("PUT", f"{FIL}/Folders/{G1}")
        assert result["folder"]["name"] == "Bills"
        result, session = _run("xero.get_folder", {"folder_id": G1}, {"Id": G1})
        assert _call(session)[:2] == ("GET", f"{FIL}/Folders/{G1}")
        result, session = _run("xero.delete_folder", {"folder_id": G1}, status=204)
        assert _call(session)[:2] == ("DELETE", f"{FIL}/Folders/{G1}")
        assert result == {"deleted": True, "folder_id": G1}

    def test_inbox(self):
        result, session = _run(
            "xero.get_inbox",
            {},
            {"Id": G1, "Name": "Inbox", "IsInbox": True, "Email": "in@xero.test"},
        )
        assert _call(session)[1] == f"{FIL}/Inbox"
        assert result["folder"]["email"] == "in@xero.test"

    def test_not_found_maps(self):
        session = fake_session([FakeResponse(404, text="missing")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "xero.get_file", {"file_id": G1}, _credentials()
            )
        assert exc.value.code == "NOT_FOUND"


AU = f"{API_BASE}/payroll.xro/1.0"
V2 = f"{API_BASE}/payroll.xro/2.0"

# (capability, params, method, url, result key, response key, id field, shape)
PAYROLL = [
    (
        "xero.list_payroll_au_employees",
        {},
        "GET",
        f"{AU}/Employees",
        "employees",
        "Employees",
        "EmployeeID",
        "many",
    ),
    (
        "xero.get_payroll_au_employee",
        {"employee_id": G1},
        "GET",
        f"{AU}/Employees/{G1}",
        "employee",
        "Employees",
        "EmployeeID",
        "list",
    ),
    (
        "xero.create_payroll_au_employee",
        {
            "first_name": "FIRST_NAME",
            "last_name": "LAST_NAME",
            "date_of_birth": "2026-01-01",
        },
        "POST",
        f"{AU}/Employees",
        "employee",
        "Employees",
        "EmployeeID",
        "list",
    ),
    (
        "xero.update_payroll_au_employee",
        {"employee_id": G1, "first_name": "FIRST_NAME"},
        "POST",
        f"{AU}/Employees/{G1}",
        "employee",
        "Employees",
        "EmployeeID",
        "list",
    ),
    (
        "xero.list_payroll_au_leave_applications",
        {},
        "GET",
        f"{AU}/LeaveApplications",
        "leave_applications",
        "LeaveApplications",
        "LeaveApplicationID",
        "many",
    ),
    (
        "xero.list_payroll_au_leave_applications_with_periods",
        {},
        "GET",
        f"{AU}/LeaveApplications/v2",
        "leave_applications",
        "LeaveApplications",
        "LeaveApplicationID",
        "many",
    ),
    (
        "xero.get_payroll_au_leave_application",
        {"leave_application_id": G1},
        "GET",
        f"{AU}/LeaveApplications/{G1}",
        "leave_application",
        "LeaveApplications",
        "LeaveApplicationID",
        "list",
    ),
    (
        "xero.create_payroll_au_leave_application",
        {
            "employee_id": "EMPLOYEE_ID",
            "leave_type_id": "LEAVE_TYPE_ID",
            "title": "TITLE",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
        },
        "POST",
        f"{AU}/LeaveApplications",
        "leave_application",
        "LeaveApplications",
        "LeaveApplicationID",
        "list",
    ),
    (
        "xero.update_payroll_au_leave_application",
        {"leave_application_id": G1, "employee_id": "EMPLOYEE_ID"},
        "POST",
        f"{AU}/LeaveApplications/{G1}",
        "leave_application",
        "LeaveApplications",
        "LeaveApplicationID",
        "list",
    ),
    (
        "xero.approve_payroll_au_leave_application",
        {"leave_application_id": G1},
        "POST",
        f"{AU}/LeaveApplications/{G1}/approve",
        "leave_application",
        "LeaveApplications",
        "LeaveApplicationID",
        "list",
    ),
    (
        "xero.reject_payroll_au_leave_application",
        {"leave_application_id": G1},
        "POST",
        f"{AU}/LeaveApplications/{G1}/reject",
        "leave_application",
        "LeaveApplications",
        "LeaveApplicationID",
        "list",
    ),
    (
        "xero.list_payroll_au_pay_items",
        {},
        "GET",
        f"{AU}/PayItems",
        "pay_items",
        "PayItems",
        "",
        "one",
    ),
    (
        "xero.update_payroll_au_pay_items",
        {"earnings_rates": [{"earnings_rate_id": "EARNINGS_RATE_ID"}]},
        "POST",
        f"{AU}/PayItems",
        "pay_items",
        "PayItems",
        "",
        "one",
    ),
    (
        "xero.list_payroll_au_payroll_calendars",
        {},
        "GET",
        f"{AU}/PayrollCalendars",
        "payroll_calendars",
        "PayrollCalendars",
        "PayrollCalendarID",
        "many",
    ),
    (
        "xero.get_payroll_au_payroll_calendar",
        {"payroll_calendar_id": G1},
        "GET",
        f"{AU}/PayrollCalendars/{G1}",
        "payroll_calendar",
        "PayrollCalendars",
        "PayrollCalendarID",
        "list",
    ),
    (
        "xero.create_payroll_au_payroll_calendar",
        {
            "name": "NAME",
            "calendar_type": "WEEKLY",
            "start_date": "2026-01-01",
            "payment_date": "2026-01-01",
        },
        "POST",
        f"{AU}/PayrollCalendars",
        "payroll_calendar",
        "PayrollCalendars",
        "PayrollCalendarID",
        "list",
    ),
    (
        "xero.list_payroll_au_pay_runs",
        {},
        "GET",
        f"{AU}/PayRuns",
        "pay_runs",
        "PayRuns",
        "PayRunID",
        "many",
    ),
    (
        "xero.get_payroll_au_pay_run",
        {"pay_run_id": G1},
        "GET",
        f"{AU}/PayRuns/{G1}",
        "pay_run",
        "PayRuns",
        "PayRunID",
        "list",
    ),
    (
        "xero.create_payroll_au_pay_run",
        {"payroll_calendar_id": "PAYROLL_CALENDAR_ID"},
        "POST",
        f"{AU}/PayRuns",
        "pay_run",
        "PayRuns",
        "PayRunID",
        "list",
    ),
    (
        "xero.update_payroll_au_pay_run",
        {"pay_run_id": G1, "idempotency_key": "key-1", "pay_run_status": "POSTED"},
        "POST",
        f"{AU}/PayRuns/{G1}",
        "pay_run",
        "PayRuns",
        "PayRunID",
        "list",
    ),
    (
        "xero.get_payroll_au_payslip",
        {"payslip_id": G1},
        "GET",
        f"{AU}/Payslip/{G1}",
        "payslip",
        "Payslip",
        "PayslipID",
        "one",
    ),
    (
        "xero.update_payroll_au_payslip",
        {
            "payslip_id": G1,
            "earnings_lines": [{"earnings_rate_id": "EARNINGS_RATE_ID"}],
        },
        "POST",
        f"{AU}/Payslip/{G1}",
        "payslip",
        "Payslips",
        "PayslipID",
        "list",
    ),
    (
        "xero.get_payroll_au_settings",
        {},
        "GET",
        f"{AU}/Settings",
        "settings",
        "Settings",
        "",
        "one",
    ),
    (
        "xero.list_payroll_au_superfunds",
        {},
        "GET",
        f"{AU}/Superfunds",
        "superfunds",
        "SuperFunds",
        "SuperFundID",
        "many",
    ),
    (
        "xero.get_payroll_au_superfund",
        {"superfund_id": G1},
        "GET",
        f"{AU}/Superfunds/{G1}",
        "superfund",
        "SuperFunds",
        "SuperFundID",
        "list",
    ),
    (
        "xero.create_payroll_au_superfund",
        {"type": "REGULATED"},
        "POST",
        f"{AU}/Superfunds",
        "superfund",
        "SuperFunds",
        "SuperFundID",
        "list",
    ),
    (
        "xero.update_payroll_au_superfund",
        {"superfund_id": G1, "type": "REGULATED"},
        "POST",
        f"{AU}/Superfunds/{G1}",
        "superfund",
        "SuperFunds",
        "SuperFundID",
        "list",
    ),
    (
        "xero.list_payroll_au_superfund_products",
        {},
        "GET",
        f"{AU}/SuperfundProducts",
        "products",
        "SuperFundProducts",
        "USI",
        "many",
    ),
    (
        "xero.list_payroll_au_timesheets",
        {},
        "GET",
        f"{AU}/Timesheets",
        "timesheets",
        "Timesheets",
        "TimesheetID",
        "many",
    ),
    (
        "xero.get_payroll_au_timesheet",
        {"timesheet_id": G1},
        "GET",
        f"{AU}/Timesheets/{G1}",
        "timesheet",
        "Timesheet",
        "TimesheetID",
        "one",
    ),
    (
        "xero.create_payroll_au_timesheet",
        {
            "employee_id": "EMPLOYEE_ID",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
        },
        "POST",
        f"{AU}/Timesheets",
        "timesheet",
        "Timesheets",
        "TimesheetID",
        "list",
    ),
    (
        "xero.update_payroll_au_timesheet",
        {"timesheet_id": G1, "employee_id": "EMPLOYEE_ID"},
        "POST",
        f"{AU}/Timesheets/{G1}",
        "timesheet",
        "Timesheets",
        "TimesheetID",
        "list",
    ),
    (
        "xero.list_payroll_uk_employees",
        {},
        "GET",
        f"{V2}/Employees",
        "employees",
        "employees",
        "employeeID",
        "many",
    ),
    (
        "xero.get_payroll_uk_employee",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}",
        "employee",
        "employee",
        "employeeID",
        "one",
    ),
    (
        "xero.create_payroll_uk_employee",
        {
            "title": "TITLE",
            "first_name": "FIRST_NAME",
            "last_name": "LAST_NAME",
            "date_of_birth": "2026-01-01",
            "gender": "M",
            "address_line1": "ADDRESS_LINE1",
            "city": "CITY",
            "post_code": "POST_CODE",
        },
        "POST",
        f"{V2}/Employees",
        "employee",
        "employee",
        "employeeID",
        "one",
    ),
    (
        "xero.update_payroll_uk_employee",
        {
            "employee_id": G1,
            "title": "TITLE",
            "first_name": "FIRST_NAME",
            "last_name": "LAST_NAME",
            "date_of_birth": "2026-01-01",
            "gender": "M",
            "address_line1": "ADDRESS_LINE1",
            "city": "CITY",
            "post_code": "POST_CODE",
        },
        "PUT",
        f"{V2}/Employees/{G1}",
        "employee",
        "employee",
        "employeeID",
        "one",
    ),
    (
        "xero.create_payroll_uk_employment",
        {
            "employee_id": G1,
            "payroll_calendar_id": "PAYROLL_CALENDAR_ID",
            "start_date": "2026-01-01",
            "employee_number": "EMPLOYEE_NUMBER",
            "ni_categories": [
                {"ni_category": "A", "workplace_postcode": "WORKPLACE_POSTCODE"}
            ],
        },
        "POST",
        f"{V2}/Employees/{G1}/Employment",
        "employment",
        "employment",
        "",
        "one",
    ),
    (
        "xero.get_payroll_uk_employee_tax",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Tax",
        "employee_tax",
        "employeeTax",
        "",
        "one",
    ),
    (
        "xero.list_payroll_uk_employee_leave",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Leave",
        "leave",
        "leave",
        "leaveID",
        "many",
    ),
    (
        "xero.create_payroll_uk_employee_leave",
        {
            "employee_id": G1,
            "leave_type_id": "LEAVE_TYPE_ID",
            "description": "DESCRIPTION",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
        },
        "POST",
        f"{V2}/Employees/{G1}/Leave",
        "leave",
        "leave",
        "leaveID",
        "one",
    ),
    (
        "xero.update_payroll_uk_employee_leave",
        {
            "employee_id": G1,
            "leave_type_id": "LEAVE_TYPE_ID",
            "description": "DESCRIPTION",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
            "leave_id": G1,
        },
        "PUT",
        f"{V2}/Employees/{G1}/Leave/{G1}",
        "leave",
        "leave",
        "leaveID",
        "one",
    ),
    (
        "xero.delete_payroll_uk_employee_leave",
        {"employee_id": G1, "leave_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/Leave/{G1}",
        "leave",
        "",
        "",
        "done",
    ),
    (
        "xero.list_payroll_uk_leave_balances",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/LeaveBalances",
        "leave_balances",
        "leaveBalances",
        "leaveTypeID",
        "many",
    ),
    (
        "xero.list_payroll_uk_leave_periods",
        {"employee_id": G1, "start_date": "2026-01-01", "end_date": "2026-01-01"},
        "GET",
        f"{V2}/Employees/{G1}/LeavePeriods",
        "periods",
        "periods",
        "",
        "many",
    ),
    (
        "xero.list_payroll_uk_employee_leave_types",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/LeaveTypes",
        "leave_types",
        "leaveTypes",
        "leaveTypeID",
        "many",
    ),
    (
        "xero.create_payroll_uk_employee_leave_type",
        {
            "employee_id": G1,
            "leave_type_id": "LEAVE_TYPE_ID",
            "schedule_of_accrual": "BeginningOfCalendarYear",
        },
        "POST",
        f"{V2}/Employees/{G1}/LeaveTypes",
        "leave_type",
        "leaveType",
        "leaveTypeID",
        "one",
    ),
    (
        "xero.get_payroll_uk_payment_method",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/PaymentMethods",
        "payment_method",
        "paymentMethod",
        "",
        "one",
    ),
    (
        "xero.create_payroll_uk_payment_method",
        {"employee_id": G1, "payment_method": "Cheque"},
        "POST",
        f"{V2}/Employees/{G1}/PaymentMethods",
        "payment_method",
        "paymentMethod",
        "",
        "one",
    ),
    (
        "xero.get_payroll_uk_pay_template",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/PayTemplates",
        "pay_template",
        "payTemplate",
        "",
        "one",
    ),
    (
        "xero.create_payroll_uk_earnings_template",
        {"employee_id": G1, "earnings_rate_id": "EARNINGS_RATE_ID"},
        "POST",
        f"{V2}/Employees/{G1}/PayTemplates/earnings",
        "earnings_template",
        "earningTemplate",
        "payTemplateEarningID",
        "one",
    ),
    (
        "xero.update_payroll_uk_earnings_template",
        {
            "employee_id": G1,
            "pay_template_earning_id": G1,
            "earnings_rate_id": "EARNINGS_RATE_ID",
        },
        "PUT",
        f"{V2}/Employees/{G1}/PayTemplates/earnings/{G1}",
        "earnings_template",
        "earningTemplate",
        "payTemplateEarningID",
        "one",
    ),
    (
        "xero.delete_payroll_uk_earnings_template",
        {"employee_id": G1, "pay_template_earning_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/PayTemplates/earnings/{G1}",
        "earnings_template",
        "",
        "",
        "done",
    ),
    (
        "xero.create_payroll_uk_earnings_templates",
        {
            "employee_id": G1,
            "earnings_templates": [{"earnings_rate_id": "EARNINGS_RATE_ID"}],
        },
        "POST",
        f"{V2}/Employees/{G1}/paytemplateearnings",
        "earnings_templates",
        "earningTemplates",
        "",
        "one",
    ),
    (
        "xero.list_payroll_uk_timesheets",
        {},
        "GET",
        f"{V2}/Timesheets",
        "timesheets",
        "timesheets",
        "timesheetID",
        "many",
    ),
    (
        "xero.get_payroll_uk_timesheet",
        {"timesheet_id": G1},
        "GET",
        f"{V2}/Timesheets/{G1}",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.create_payroll_uk_timesheet",
        {
            "payroll_calendar_id": "PAYROLL_CALENDAR_ID",
            "employee_id": "EMPLOYEE_ID",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
        },
        "POST",
        f"{V2}/Timesheets",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.delete_payroll_uk_timesheet",
        {"timesheet_id": G1},
        "DELETE",
        f"{V2}/Timesheets/{G1}",
        "timesheet",
        "",
        "",
        "done",
    ),
    (
        "xero.approve_payroll_uk_timesheet",
        {"timesheet_id": G1},
        "POST",
        f"{V2}/Timesheets/{G1}/Approve",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.revert_payroll_uk_timesheet",
        {"timesheet_id": G1},
        "POST",
        f"{V2}/Timesheets/{G1}/RevertToDraft",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.create_payroll_uk_timesheet_line",
        {
            "timesheet_id": G1,
            "date": "2026-01-01",
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units": 1.5,
        },
        "POST",
        f"{V2}/Timesheets/{G1}/Lines",
        "timesheet_line",
        "timesheetLine",
        "timesheetLineID",
        "one",
    ),
    (
        "xero.update_payroll_uk_timesheet_line",
        {
            "timesheet_id": G1,
            "timesheet_line_id": G1,
            "date": "2026-01-01",
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units": 1.5,
        },
        "PUT",
        f"{V2}/Timesheets/{G1}/Lines/{G1}",
        "timesheet_line",
        "timesheetLine",
        "timesheetLineID",
        "one",
    ),
    (
        "xero.delete_payroll_uk_timesheet_line",
        {"timesheet_id": G1, "timesheet_line_id": G1},
        "DELETE",
        f"{V2}/Timesheets/{G1}/Lines/{G1}",
        "timesheet_line",
        "",
        "",
        "done",
    ),
    (
        "xero.list_payroll_uk_salary_and_wages",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/SalaryAndWages",
        "salary_and_wages",
        "salaryAndWages",
        "salaryAndWagesID",
        "many",
    ),
    (
        "xero.get_payroll_uk_salary_and_wage",
        {"employee_id": G1, "salary_and_wages_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/SalaryAndWages/{G1}",
        "salary_and_wage",
        "salaryAndWages",
        "salaryAndWagesID",
        "one",
    ),
    (
        "xero.create_payroll_uk_salary_and_wage",
        {
            "employee_id": G1,
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units_per_week": 1.5,
            "effective_from": "2026-01-01",
            "annual_salary": 1.5,
            "status": "Active",
            "payment_type": "Salary",
        },
        "POST",
        f"{V2}/Employees/{G1}/SalaryAndWages",
        "salary_and_wage",
        "salaryAndWages",
        "salaryAndWagesID",
        "one",
    ),
    (
        "xero.update_payroll_uk_salary_and_wage",
        {
            "employee_id": G1,
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units_per_week": 1.5,
            "effective_from": "2026-01-01",
            "annual_salary": 1.5,
            "status": "Active",
            "payment_type": "Salary",
            "salary_and_wages_id": G1,
        },
        "PUT",
        f"{V2}/Employees/{G1}/SalaryAndWages/{G1}",
        "salary_and_wage",
        "salaryAndWages",
        "salaryAndWagesID",
        "one",
    ),
    (
        "xero.delete_payroll_uk_salary_and_wage",
        {"employee_id": G1, "salary_and_wages_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/SalaryAndWages/{G1}",
        "salary_and_wage",
        "",
        "",
        "done",
    ),
    (
        "xero.list_payroll_uk_pay_runs",
        {},
        "GET",
        f"{V2}/PayRuns",
        "pay_runs",
        "payRuns",
        "payRunID",
        "many",
    ),
    (
        "xero.get_payroll_uk_pay_run",
        {"pay_run_id": G1},
        "GET",
        f"{V2}/PayRuns/{G1}",
        "pay_run",
        "payRun",
        "payRunID",
        "one",
    ),
    (
        "xero.list_payroll_uk_payslips",
        {"pay_run_id": "PAY_RUN_ID"},
        "GET",
        f"{V2}/Payslips",
        "payslips",
        "paySlips",
        "paySlipID",
        "many",
    ),
    (
        "xero.get_payroll_uk_payslip",
        {"payslip_id": G1},
        "GET",
        f"{V2}/Payslips/{G1}",
        "payslip",
        "paySlip",
        "paySlipID",
        "one",
    ),
    (
        "xero.get_payroll_uk_settings",
        {},
        "GET",
        f"{V2}/Settings",
        "settings",
        "settings",
        "",
        "one",
    ),
    (
        "xero.get_payroll_uk_tracking_categories",
        {},
        "GET",
        f"{V2}/Settings/trackingCategories",
        "tracking_categories",
        "trackingCategories",
        "",
        "one",
    ),
    (
        "xero.list_payroll_uk_deductions",
        {},
        "GET",
        f"{V2}/Deductions",
        "deductions",
        "deductions",
        "deductionId",
        "many",
    ),
    (
        "xero.get_payroll_uk_deduction",
        {"deduction_id": G1},
        "GET",
        f"{V2}/Deductions/{G1}",
        "deduction",
        "deduction",
        "deductionId",
        "one",
    ),
    (
        "xero.create_payroll_uk_deduction",
        {
            "deduction_name": "DEDUCTION_NAME",
            "liability_account_id": "LIABILITY_ACCOUNT_ID",
        },
        "POST",
        f"{V2}/Deductions",
        "deduction",
        "deduction",
        "deductionId",
        "one",
    ),
    (
        "xero.list_payroll_uk_earnings_rates",
        {},
        "GET",
        f"{V2}/EarningsRates",
        "earnings_rates",
        "earningsRates",
        "earningsRateID",
        "many",
    ),
    (
        "xero.get_payroll_uk_earnings_rate",
        {"earnings_rate_id": G1},
        "GET",
        f"{V2}/EarningsRates/{G1}",
        "earnings_rate",
        "earningsRate",
        "earningsRateID",
        "one",
    ),
    (
        "xero.create_payroll_uk_earnings_rate",
        {
            "name": "NAME",
            "earnings_type": "Allowance",
            "rate_type": "RatePerUnit",
            "type_of_units": "TYPE_OF_UNITS",
            "expense_account_id": "EXPENSE_ACCOUNT_ID",
        },
        "POST",
        f"{V2}/EarningsRates",
        "earnings_rate",
        "earningsRate",
        "earningsRateID",
        "one",
    ),
    (
        "xero.list_payroll_uk_leave_types",
        {},
        "GET",
        f"{V2}/LeaveTypes",
        "leave_types",
        "leaveTypes",
        "leaveTypeID",
        "many",
    ),
    (
        "xero.get_payroll_uk_leave_type",
        {"leave_type_id": G1},
        "GET",
        f"{V2}/LeaveTypes/{G1}",
        "leave_type",
        "leaveType",
        "leaveTypeID",
        "one",
    ),
    (
        "xero.create_payroll_uk_leave_type",
        {"name": "NAME", "is_paid_leave": True, "show_on_payslip": True},
        "POST",
        f"{V2}/LeaveTypes",
        "leave_type",
        "leaveType",
        "leaveTypeID",
        "one",
    ),
    (
        "xero.list_payroll_uk_reimbursements",
        {},
        "GET",
        f"{V2}/Reimbursements",
        "reimbursements",
        "reimbursements",
        "reimbursementID",
        "many",
    ),
    (
        "xero.get_payroll_uk_reimbursement",
        {"reimbursement_id": G1},
        "GET",
        f"{V2}/Reimbursements/{G1}",
        "reimbursement",
        "reimbursement",
        "reimbursementID",
        "one",
    ),
    (
        "xero.create_payroll_uk_reimbursement",
        {"name": "NAME", "account_id": "ACCOUNT_ID"},
        "POST",
        f"{V2}/Reimbursements",
        "reimbursement",
        "reimbursement",
        "reimbursementID",
        "one",
    ),
    (
        "xero.list_payroll_uk_pay_run_calendars",
        {},
        "GET",
        f"{V2}/PayRunCalendars",
        "pay_run_calendars",
        "payRunCalendars",
        "payrollCalendarID",
        "many",
    ),
    (
        "xero.get_payroll_uk_pay_run_calendar",
        {"pay_run_calendar_id": G1},
        "GET",
        f"{V2}/PayRunCalendars/{G1}",
        "pay_run_calendar",
        "payRunCalendar",
        "payrollCalendarID",
        "one",
    ),
    (
        "xero.create_payroll_uk_pay_run_calendar",
        {
            "name": "NAME",
            "calendar_type": "Weekly",
            "period_start_date": "2026-01-01",
            "payment_date": "2026-01-01",
        },
        "POST",
        f"{V2}/PayRunCalendars",
        "pay_run_calendar",
        "payRunCalendar",
        "payrollCalendarID",
        "one",
    ),
    (
        "xero.list_payroll_nz_employees",
        {},
        "GET",
        f"{V2}/Employees",
        "employees",
        "employees",
        "employeeID",
        "many",
    ),
    (
        "xero.get_payroll_nz_employee",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}",
        "employee",
        "employee",
        "employeeID",
        "one",
    ),
    (
        "xero.create_payroll_nz_employee",
        {
            "first_name": "FIRST_NAME",
            "last_name": "LAST_NAME",
            "date_of_birth": "2026-01-01",
            "address_line1": "ADDRESS_LINE1",
            "city": "CITY",
            "post_code": "POST_CODE",
        },
        "POST",
        f"{V2}/Employees",
        "employee",
        "employee",
        "employeeID",
        "one",
    ),
    (
        "xero.update_payroll_nz_employee",
        {
            "employee_id": G1,
            "first_name": "FIRST_NAME",
            "last_name": "LAST_NAME",
            "date_of_birth": "2026-01-01",
            "address_line1": "ADDRESS_LINE1",
            "city": "CITY",
            "post_code": "POST_CODE",
        },
        "PUT",
        f"{V2}/Employees/{G1}",
        "employee",
        "employee",
        "employeeID",
        "one",
    ),
    (
        "xero.create_payroll_nz_employment",
        {
            "employee_id": G1,
            "payroll_calendar_id": "PAYROLL_CALENDAR_ID",
            "start_date": "2026-01-01",
            "engagement_type": "ENGAGEMENT_TYPE",
        },
        "POST",
        f"{V2}/Employees/{G1}/Employment",
        "employment",
        "employment",
        "",
        "one",
    ),
    (
        "xero.get_payroll_nz_employee_tax",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Tax",
        "employee_tax",
        "employeeTax",
        "",
        "one",
    ),
    (
        "xero.list_payroll_nz_employee_leave",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Leave",
        "leave",
        "leave",
        "leaveID",
        "many",
    ),
    (
        "xero.create_payroll_nz_employee_leave",
        {
            "employee_id": G1,
            "leave_type_id": "LEAVE_TYPE_ID",
            "description": "DESCRIPTION",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
        },
        "POST",
        f"{V2}/Employees/{G1}/Leave",
        "leave",
        "leave",
        "leaveID",
        "one",
    ),
    (
        "xero.update_payroll_nz_employee_leave",
        {
            "employee_id": G1,
            "leave_type_id": "LEAVE_TYPE_ID",
            "description": "DESCRIPTION",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
            "leave_id": G1,
        },
        "PUT",
        f"{V2}/Employees/{G1}/Leave/{G1}",
        "leave",
        "leave",
        "leaveID",
        "one",
    ),
    (
        "xero.delete_payroll_nz_employee_leave",
        {"employee_id": G1, "leave_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/Leave/{G1}",
        "leave",
        "",
        "",
        "done",
    ),
    (
        "xero.list_payroll_nz_leave_balances",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/LeaveBalances",
        "leave_balances",
        "leaveBalances",
        "leaveTypeID",
        "many",
    ),
    (
        "xero.list_payroll_nz_leave_periods",
        {"employee_id": G1, "start_date": "2026-01-01", "end_date": "2026-01-01"},
        "GET",
        f"{V2}/Employees/{G1}/LeavePeriods",
        "periods",
        "periods",
        "",
        "many",
    ),
    (
        "xero.list_payroll_nz_employee_leave_types",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/LeaveTypes",
        "leave_types",
        "leaveTypes",
        "leaveTypeID",
        "many",
    ),
    (
        "xero.create_payroll_nz_employee_leave_type",
        {
            "employee_id": G1,
            "leave_type_id": "LEAVE_TYPE_ID",
            "schedule_of_accrual": "AnnuallyAfter6Months",
        },
        "POST",
        f"{V2}/Employees/{G1}/LeaveTypes",
        "leave_type",
        "leaveType",
        "leaveTypeID",
        "one",
    ),
    (
        "xero.get_payroll_nz_payment_method",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/PaymentMethods",
        "payment_method",
        "paymentMethod",
        "",
        "one",
    ),
    (
        "xero.create_payroll_nz_payment_method",
        {"employee_id": G1, "payment_method": "Cheque"},
        "POST",
        f"{V2}/Employees/{G1}/PaymentMethods",
        "payment_method",
        "paymentMethod",
        "",
        "one",
    ),
    (
        "xero.get_payroll_nz_pay_template",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/PayTemplates",
        "pay_template",
        "payTemplate",
        "",
        "one",
    ),
    (
        "xero.create_payroll_nz_earnings_template",
        {"employee_id": G1, "earnings_rate_id": "EARNINGS_RATE_ID"},
        "POST",
        f"{V2}/Employees/{G1}/PayTemplates/Earnings",
        "earnings_template",
        "earningTemplate",
        "payTemplateEarningID",
        "one",
    ),
    (
        "xero.update_payroll_nz_earnings_template",
        {
            "employee_id": G1,
            "pay_template_earning_id": G1,
            "earnings_rate_id": "EARNINGS_RATE_ID",
        },
        "PUT",
        f"{V2}/Employees/{G1}/PayTemplates/Earnings/{G1}",
        "earnings_template",
        "earningTemplate",
        "payTemplateEarningID",
        "one",
    ),
    (
        "xero.delete_payroll_nz_earnings_template",
        {"employee_id": G1, "pay_template_earning_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/PayTemplates/Earnings/{G1}",
        "earnings_template",
        "",
        "",
        "done",
    ),
    (
        "xero.create_payroll_nz_earnings_templates",
        {
            "employee_id": G1,
            "earnings_templates": [{"earnings_rate_id": "EARNINGS_RATE_ID"}],
        },
        "POST",
        f"{V2}/Employees/{G1}/PayTemplateEarnings",
        "earnings_templates",
        "earningTemplates",
        "",
        "one",
    ),
    (
        "xero.list_payroll_nz_timesheets",
        {},
        "GET",
        f"{V2}/Timesheets",
        "timesheets",
        "timesheets",
        "timesheetID",
        "many",
    ),
    (
        "xero.get_payroll_nz_timesheet",
        {"timesheet_id": G1},
        "GET",
        f"{V2}/Timesheets/{G1}",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.create_payroll_nz_timesheet",
        {
            "payroll_calendar_id": "PAYROLL_CALENDAR_ID",
            "employee_id": "EMPLOYEE_ID",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
        },
        "POST",
        f"{V2}/Timesheets",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.delete_payroll_nz_timesheet",
        {"timesheet_id": G1},
        "DELETE",
        f"{V2}/Timesheets/{G1}",
        "timesheet",
        "",
        "",
        "done",
    ),
    (
        "xero.approve_payroll_nz_timesheet",
        {"timesheet_id": G1},
        "POST",
        f"{V2}/Timesheets/{G1}/Approve",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.revert_payroll_nz_timesheet",
        {"timesheet_id": G1},
        "POST",
        f"{V2}/Timesheets/{G1}/RevertToDraft",
        "timesheet",
        "timesheet",
        "timesheetID",
        "one",
    ),
    (
        "xero.create_payroll_nz_timesheet_line",
        {
            "timesheet_id": G1,
            "date": "2026-01-01",
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units": 1.5,
        },
        "POST",
        f"{V2}/Timesheets/{G1}/Lines",
        "timesheet_line",
        "timesheetLine",
        "timesheetLineID",
        "one",
    ),
    (
        "xero.update_payroll_nz_timesheet_line",
        {
            "timesheet_id": G1,
            "timesheet_line_id": G1,
            "date": "2026-01-01",
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units": 1.5,
        },
        "PUT",
        f"{V2}/Timesheets/{G1}/Lines/{G1}",
        "timesheet_line",
        "timesheetLine",
        "timesheetLineID",
        "one",
    ),
    (
        "xero.delete_payroll_nz_timesheet_line",
        {"timesheet_id": G1, "timesheet_line_id": G1},
        "DELETE",
        f"{V2}/Timesheets/{G1}/Lines/{G1}",
        "timesheet_line",
        "",
        "",
        "done",
    ),
    (
        "xero.list_payroll_nz_salary_and_wages",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/SalaryAndWages",
        "salary_and_wages",
        "salaryAndWages",
        "salaryAndWagesID",
        "many",
    ),
    (
        "xero.get_payroll_nz_salary_and_wage",
        {"employee_id": G1, "salary_and_wages_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/SalaryAndWages/{G1}",
        "salary_and_wage",
        "salaryAndWages",
        "salaryAndWagesID",
        "one",
    ),
    (
        "xero.create_payroll_nz_salary_and_wage",
        {
            "employee_id": G1,
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units_per_week": 1.5,
            "effective_from": "2026-01-01",
            "annual_salary": 1.5,
            "status": "Active",
            "payment_type": "Salary",
            "number_of_units_per_day": 1.5,
        },
        "POST",
        f"{V2}/Employees/{G1}/SalaryAndWages",
        "salary_and_wage",
        "salaryAndWages",
        "salaryAndWagesID",
        "one",
    ),
    (
        "xero.update_payroll_nz_salary_and_wage",
        {
            "employee_id": G1,
            "earnings_rate_id": "EARNINGS_RATE_ID",
            "number_of_units_per_week": 1.5,
            "effective_from": "2026-01-01",
            "annual_salary": 1.5,
            "status": "Active",
            "payment_type": "Salary",
            "number_of_units_per_day": 1.5,
            "salary_and_wages_id": G1,
        },
        "PUT",
        f"{V2}/Employees/{G1}/SalaryAndWages/{G1}",
        "salary_and_wage",
        "salaryAndWages",
        "salaryAndWagesID",
        "one",
    ),
    (
        "xero.delete_payroll_nz_salary_and_wage",
        {"employee_id": G1, "salary_and_wages_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/SalaryAndWages/{G1}",
        "salary_and_wage",
        "",
        "",
        "done",
    ),
    (
        "xero.list_payroll_nz_pay_runs",
        {},
        "GET",
        f"{V2}/PayRuns",
        "pay_runs",
        "payRuns",
        "payRunID",
        "many",
    ),
    (
        "xero.get_payroll_nz_pay_run",
        {"pay_run_id": G1},
        "GET",
        f"{V2}/PayRuns/{G1}",
        "pay_run",
        "payRun",
        "payRunID",
        "one",
    ),
    (
        "xero.list_payroll_nz_payslips",
        {"pay_run_id": "PAY_RUN_ID"},
        "GET",
        f"{V2}/PaySlips",
        "payslips",
        "paySlips",
        "paySlipID",
        "many",
    ),
    (
        "xero.get_payroll_nz_payslip",
        {"payslip_id": G1},
        "GET",
        f"{V2}/PaySlips/{G1}",
        "payslip",
        "paySlip",
        "paySlipID",
        "one",
    ),
    (
        "xero.get_payroll_nz_settings",
        {},
        "GET",
        f"{V2}/Settings",
        "settings",
        "settings",
        "",
        "one",
    ),
    (
        "xero.get_payroll_nz_tracking_categories",
        {},
        "GET",
        f"{V2}/Settings/TrackingCategories",
        "tracking_categories",
        "trackingCategories",
        "",
        "one",
    ),
    (
        "xero.list_payroll_nz_deductions",
        {},
        "GET",
        f"{V2}/Deductions",
        "deductions",
        "deductions",
        "deductionId",
        "many",
    ),
    (
        "xero.get_payroll_nz_deduction",
        {"deduction_id": G1},
        "GET",
        f"{V2}/Deductions/{G1}",
        "deduction",
        "deduction",
        "deductionId",
        "one",
    ),
    (
        "xero.create_payroll_nz_deduction",
        {
            "deduction_name": "DEDUCTION_NAME",
            "deduction_category": "PayrollGiving",
            "liability_account_id": "LIABILITY_ACCOUNT_ID",
        },
        "POST",
        f"{V2}/Deductions",
        "deduction",
        "deduction",
        "deductionId",
        "one",
    ),
    (
        "xero.list_payroll_nz_earnings_rates",
        {},
        "GET",
        f"{V2}/EarningsRates",
        "earnings_rates",
        "earningsRates",
        "earningsRateID",
        "many",
    ),
    (
        "xero.get_payroll_nz_earnings_rate",
        {"earnings_rate_id": G1},
        "GET",
        f"{V2}/EarningsRates/{G1}",
        "earnings_rate",
        "earningsRate",
        "earningsRateID",
        "one",
    ),
    (
        "xero.create_payroll_nz_earnings_rate",
        {
            "name": "NAME",
            "earnings_type": "Allowance",
            "rate_type": "RatePerUnit",
            "type_of_units": "TYPE_OF_UNITS",
            "expense_account_id": "EXPENSE_ACCOUNT_ID",
        },
        "POST",
        f"{V2}/EarningsRates",
        "earnings_rate",
        "earningsRate",
        "earningsRateID",
        "one",
    ),
    (
        "xero.list_payroll_nz_leave_types",
        {},
        "GET",
        f"{V2}/LeaveTypes",
        "leave_types",
        "leaveTypes",
        "leaveTypeID",
        "many",
    ),
    (
        "xero.get_payroll_nz_leave_type",
        {"leave_type_id": G1},
        "GET",
        f"{V2}/LeaveTypes/{G1}",
        "leave_type",
        "leaveType",
        "leaveTypeID",
        "one",
    ),
    (
        "xero.create_payroll_nz_leave_type",
        {"name": "NAME", "is_paid_leave": True, "show_on_payslip": True},
        "POST",
        f"{V2}/LeaveTypes",
        "leave_type",
        "leaveType",
        "leaveTypeID",
        "one",
    ),
    (
        "xero.list_payroll_nz_reimbursements",
        {},
        "GET",
        f"{V2}/Reimbursements",
        "reimbursements",
        "reimbursements",
        "reimbursementID",
        "many",
    ),
    (
        "xero.get_payroll_nz_reimbursement",
        {"reimbursement_id": G1},
        "GET",
        f"{V2}/Reimbursements/{G1}",
        "reimbursement",
        "reimbursement",
        "reimbursementID",
        "one",
    ),
    (
        "xero.create_payroll_nz_reimbursement",
        {"name": "NAME", "account_id": "ACCOUNT_ID"},
        "POST",
        f"{V2}/Reimbursements",
        "reimbursement",
        "reimbursement",
        "reimbursementID",
        "one",
    ),
    (
        "xero.list_payroll_nz_pay_run_calendars",
        {},
        "GET",
        f"{V2}/PayRunCalendars",
        "pay_run_calendars",
        "payRunCalendars",
        "payrollCalendarID",
        "many",
    ),
    (
        "xero.get_payroll_nz_pay_run_calendar",
        {"pay_run_calendar_id": G1},
        "GET",
        f"{V2}/PayRunCalendars/{G1}",
        "pay_run_calendar",
        "payRunCalendar",
        "payrollCalendarID",
        "one",
    ),
    (
        "xero.create_payroll_nz_pay_run_calendar",
        {
            "name": "NAME",
            "calendar_type": "Weekly",
            "period_start_date": "2026-01-01",
            "payment_date": "2026-01-01",
        },
        "POST",
        f"{V2}/PayRunCalendars",
        "pay_run_calendar",
        "payRunCalendar",
        "payrollCalendarID",
        "one",
    ),
    (
        "xero.get_payroll_uk_opening_balances",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/ukopeningbalances",
        "opening_balances",
        "openingBalances",
        "",
        "one",
    ),
    (
        "xero.create_payroll_uk_opening_balances",
        {"employee_id": G1, "statutory_adoption_pay": 1.5},
        "POST",
        f"{V2}/Employees/{G1}/ukopeningbalances",
        "opening_balances",
        "openingBalances",
        "",
        "one",
    ),
    (
        "xero.update_payroll_uk_opening_balances",
        {"employee_id": G1, "statutory_adoption_pay": 1.5},
        "PUT",
        f"{V2}/Employees/{G1}/ukopeningbalances",
        "opening_balances",
        "openingBalances",
        "",
        "one",
    ),
    (
        "xero.get_payroll_uk_employee_leave",
        {"employee_id": G1, "leave_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Leave/{G1}",
        "leave",
        "leave",
        "leaveID",
        "one",
    ),
    (
        "xero.get_payroll_uk_statutory_leave_balance",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/StatutoryLeaveBalance",
        "leave_balance",
        "leaveBalance",
        "",
        "one",
    ),
    (
        "xero.list_payroll_uk_statutory_leaves",
        {"employee_id": G1},
        "GET",
        f"{V2}/StatutoryLeaves/Summary/{G1}",
        "statutory_leaves",
        "statutoryLeaves",
        "statutoryLeaveID",
        "many",
    ),
    (
        "xero.create_payroll_uk_statutory_sick_leave",
        {
            "employee_id": "EMPLOYEE_ID",
            "leave_type_id": "LEAVE_TYPE_ID",
            "start_date": "2026-01-01",
            "end_date": "2026-01-01",
            "work_pattern": ["Monday"],
            "is_pregnancy_related": True,
            "sufficient_notice": True,
        },
        "POST",
        f"{V2}/StatutoryLeaves/Sick",
        "statutory_sick_leave",
        "statutorySickLeave",
        "statutoryLeaveID",
        "one",
    ),
    (
        "xero.get_payroll_uk_statutory_sick_leave",
        {"statutory_sick_leave_id": G1},
        "GET",
        f"{V2}/StatutoryLeaves/Sick/{G1}",
        "statutory_sick_leave",
        "statutorySickLeave",
        "statutoryLeaveID",
        "one",
    ),
    (
        "xero.list_payroll_uk_benefits",
        {},
        "GET",
        f"{V2}/Benefits",
        "benefits",
        "benefits",
        "id",
        "many",
    ),
    (
        "xero.get_payroll_uk_benefit",
        {"benefit_id": G1},
        "GET",
        f"{V2}/Benefits/{G1}",
        "benefit",
        "benefit",
        "id",
        "one",
    ),
    (
        "xero.create_payroll_uk_benefit",
        {
            "name": "NAME",
            "category": "StakeholderPension",
            "liability_account_id": "LIABILITY_ACCOUNT_ID",
            "expense_account_id": "EXPENSE_ACCOUNT_ID",
            "calculation_type": "FixedAmount",
            "percentage": 1.5,
        },
        "POST",
        f"{V2}/Benefits",
        "benefit",
        "benefit",
        "id",
        "one",
    ),
    (
        "xero.list_payroll_uk_earnings_orders",
        {},
        "GET",
        f"{V2}/EarningsOrders",
        "earnings_orders",
        "statutoryDeductions",
        "id",
        "many",
    ),
    (
        "xero.get_payroll_uk_earnings_order",
        {"earnings_order_id": G1},
        "GET",
        f"{V2}/EarningsOrders/{G1}",
        "earnings_order",
        "statutoryDeduction",
        "id",
        "one",
    ),
    (
        "xero.update_payroll_nz_employee_tax",
        {"employee_id": G1, "ird_number": "IRD_NUMBER"},
        "POST",
        f"{V2}/Employees/{G1}/Tax",
        "employee_tax",
        "employeeTax",
        "",
        "one",
    ),
    (
        "xero.list_payroll_nz_opening_balances",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/OpeningBalances",
        "opening_balances",
        "openingBalances",
        "",
        "many",
    ),
    (
        "xero.create_payroll_nz_opening_balances",
        {"employee_id": G1, "opening_balances": [{"period_end_date": "2026-01-01"}]},
        "POST",
        f"{V2}/Employees/{G1}/OpeningBalances",
        "opening_balances",
        "openingBalances",
        "",
        "many",
    ),
    (
        "xero.create_payroll_nz_leave_setup",
        {"employee_id": G1, "include_holiday_pay": True},
        "POST",
        f"{V2}/Employees/{G1}/LeaveSetup",
        "leave_setup",
        "leaveSetup",
        "",
        "one",
    ),
    (
        "xero.list_payroll_nz_statutory_deductions",
        {},
        "GET",
        f"{V2}/StatutoryDeductions",
        "statutory_deductions",
        "statutoryDeductions",
        "id",
        "many",
    ),
    (
        "xero.get_payroll_nz_statutory_deduction",
        {"statutory_deduction_id": G1},
        "GET",
        f"{V2}/StatutoryDeductions/{G1}",
        "statutory_deduction",
        "statutoryDeduction",
        "id",
        "one",
    ),
    (
        "xero.list_payroll_nz_superannuations",
        {},
        "GET",
        f"{V2}/Superannuations",
        "superannuations",
        "benefits",
        "id",
        "many",
    ),
    (
        "xero.get_payroll_nz_superannuation",
        {"superannuation_id": G1},
        "GET",
        f"{V2}/Superannuations/{G1}",
        "superannuation",
        "benefit",
        "id",
        "one",
    ),
    (
        "xero.create_payroll_nz_superannuation",
        {
            "name": "NAME",
            "category": "KiwiSaver",
            "liability_account_id": "LIABILITY_ACCOUNT_ID",
            "expense_account_id": "EXPENSE_ACCOUNT_ID",
        },
        "POST",
        f"{V2}/Superannuations",
        "superannuation",
        "benefit",
        "id",
        "one",
    ),
    (
        "xero.create_payroll_nz_pay_run",
        {"payroll_calendar_id": "PAYROLL_CALENDAR_ID"},
        "POST",
        f"{V2}/PayRuns",
        "pay_run",
        "payRun",
        "payRunID",
        "one",
    ),
    (
        "xero.update_payroll_nz_payslip",
        {
            "payslip_id": G1,
            "earnings_lines": [{"earnings_line_id": "EARNINGS_LINE_ID"}],
        },
        "PUT",
        f"{V2}/PaySlips/{G1}",
        "payslip",
        "paySlip",
        "paySlipID",
        "one",
    ),
    (
        "xero.list_payroll_nz_working_patterns",
        {"employee_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Working-Patterns",
        "working_patterns",
        "payeeWorkingPatterns",
        "",
        "one",
    ),
    (
        "xero.get_payroll_nz_working_pattern",
        {"employee_id": G1, "working_pattern_id": G1},
        "GET",
        f"{V2}/Employees/{G1}/Working-Patterns/{G1}",
        "working_pattern",
        "payeeWorkingPattern",
        "payeeWorkingPatternID",
        "one",
    ),
    (
        "xero.create_payroll_nz_working_pattern",
        {
            "employee_id": G1,
            "effective_from": "2026-01-01",
            "working_weeks": [
                {
                    "monday": 1.5,
                    "tuesday": 1.5,
                    "wednesday": 1.5,
                    "thursday": 1.5,
                    "friday": 1.5,
                    "saturday": 1.5,
                    "sunday": 1.5,
                }
            ],
        },
        "POST",
        f"{V2}/Employees/{G1}/Working-Patterns",
        "working_pattern",
        "payeeWorkingPattern",
        "payeeWorkingPatternID",
        "one",
    ),
    (
        "xero.delete_payroll_nz_working_pattern",
        {"employee_id": G1, "working_pattern_id": G1},
        "DELETE",
        f"{V2}/Employees/{G1}/Working-Patterns/{G1}",
        "working_pattern",
        "",
        "",
        "done",
    ),
]


def _payroll_response(items, id_field, shape):
    record = {"extraField": 7}
    if id_field:
        record[id_field] = "R1"
    envelope = {"Id": "env", "Status": "OK", "ProviderName": "app"}
    return {**envelope, items: record if shape == "one" else [record]}


def _sent_values(params):
    for name, value in params.items():
        if name in ("idempotency_key", "tenant_id") or value == G1:
            continue
        if isinstance(value, list):
            for row in value:
                yield from (row.values() if isinstance(row, dict) else [row])
        else:
            yield value


class TestPayrollRoutes:
    def test_covers_every_payroll_capability(self):
        listed = {row[0] for row in PAYROLL}
        declared = {
            c["capability_id"]
            for c in CAPABILITIES
            if "_payroll_" in c["capability_id"]
        }
        assert listed == declared
        assert len(declared) == 172

    @pytest.mark.parametrize(
        "capability,params,method,url,out,items,id_field,shape",
        PAYROLL,
        ids=[row[0] for row in PAYROLL],
    )
    def test_route(self, capability, params, method, url, out, items, id_field, shape):
        if shape == "done":
            result, session = _run(capability, params)
            assert result["deleted"] is True
        else:
            body = _payroll_response(items, id_field, shape)
            result, session = _run(capability, params, body)
            value = result[out]
            row = value[0] if shape == "many" else value
            assert row["extra_field"] == 7
            if id_field:
                assert row["id"] == "R1"
        call_method, call_url, kwargs = _call(session)
        assert (call_method, call_url) == (method, url)
        assert kwargs["headers"]["Xero-tenant-id"] == "TEN-1"
        if method in ("GET", "DELETE"):
            assert "json" not in kwargs
        sent = json.dumps([kwargs.get("json"), kwargs.get("params")])
        for value in _sent_values(params):
            assert json.dumps(value).strip('"') in sent, value

    def test_every_write_is_destructive_and_scoped(self):
        for cap in CAPABILITIES:
            name = cap["capability_id"]
            if "_payroll_" not in name:
                continue
            reads = name.startswith(("xero.list_", "xero.get_"))
            assert bool(cap.get("destructive")) is not reads, name
            scope = cap["required_scopes"][1]
            assert scope.startswith("payroll.")
            assert scope.endswith(".read") is reads, name


class TestPayrollAU:
    def test_list_employees_pages_and_filters(self):
        result, session = _run(
            "xero.list_payroll_au_employees",
            {
                "page": 2,
                "where": 'Status=="ACTIVE"',
                "order": "LastName",
                "if_modified_since": "2026-01-01T00:00:00",
            },
            {
                "Id": "env",
                "Status": "OK",
                "ProviderName": "app",
                "DateTimeUTC": "/Date(1)/",
                "Employees": [{"EmployeeID": G1, "FirstName": "Ann"}],
            },
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{AU}/Employees")
        assert kwargs["params"] == {
            "page": "2",
            "where": 'Status=="ACTIVE"',
            "order": "LastName",
        }
        assert kwargs["headers"]["If-Modified-Since"] == "2026-01-01T00:00:00"
        assert result == {
            "employees": [{"id": G1, "employee_id": G1, "first_name": "Ann"}],
            "page": "2",
        }

    def test_get_employee_unwraps_list(self):
        result, _ = _run(
            "xero.get_payroll_au_employee",
            {"employee_id": G1},
            {"Employees": [{"EmployeeID": G1, "HomeAddress": {"City": "Perth"}}]},
        )
        assert result["employee"]["home_address"] == {"city": "Perth"}

    def test_get_employee_empty(self):
        result, _ = _run(
            "xero.get_payroll_au_employee", {"employee_id": G1}, {"Employees": []}
        )
        assert result == {"employee": None}

    def test_create_employee_sends_array_with_nested_parts(self):
        _, session = _run(
            "xero.create_payroll_au_employee",
            {
                "first_name": "Ann",
                "last_name": "Lee",
                "date_of_birth": "1990-02-01",
                "city": "Perth",
                "region": "WA",
                "tax_declaration": {
                    "employment_basis": "FULLTIME",
                    "tax_free_threshold_claimed": True,
                    "tax_offset_estimated_amount": 10,
                },
                "bank_accounts": [
                    {"account_name": "Ann", "bsb": "062000", "remainder": True}
                ],
                "super_memberships": [{"super_fund_id": G2, "employee_number": "9"}],
                "pay_template": {
                    "earnings_lines": [
                        {"earnings_rate_id": G2, "annual_salary": 90000}
                    ],
                    "leave_lines": [{"leave_type_id": G1, "number_of_units": 152}],
                },
                "idempotency_key": "emp-1",
            },
            {"Employees": [{"EmployeeID": G1}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{AU}/Employees")
        assert kwargs["headers"]["Idempotency-Key"] == "emp-1"
        assert kwargs["json"] == [
            {
                "FirstName": "Ann",
                "LastName": "Lee",
                "DateOfBirth": "1990-02-01",
                "HomeAddress": {"City": "Perth", "Region": "WA"},
                "TaxDeclaration": {
                    "EmploymentBasis": "FULLTIME",
                    "TaxFreeThresholdClaimed": True,
                    "TaxOffsetEstimatedAmount": 10.0,
                },
                "BankAccounts": [
                    {"AccountName": "Ann", "BSB": "062000", "Remainder": True}
                ],
                "SuperMemberships": [{"SuperFundID": G2, "EmployeeNumber": "9"}],
                "PayTemplate": {
                    "EarningsLines": [{"EarningsRateID": G2, "AnnualSalary": 90000.0}],
                    "LeaveLines": [{"LeaveTypeID": G1, "NumberOfUnits": 152.0}],
                },
            }
        ]

    def test_create_employee_requires_names(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_payroll_au_employee", {"first_name": "Ann"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_employee_is_partial(self):
        _, session = _run(
            "xero.update_payroll_au_employee",
            {"employee_id": G1, "email": "ann@example.test"},
            {"Employees": [{"EmployeeID": G1}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{AU}/Employees/{G1}")
        assert kwargs["json"] == [{"EmployeeID": G1, "Email": "ann@example.test"}]
        assert "Idempotency-Key" not in kwargs["headers"]

    def test_approve_leave_sends_no_body(self):
        result, session = _run(
            "xero.approve_payroll_au_leave_application",
            {"leave_application_id": G1},
            {"LeaveApplications": [{"LeaveApplicationID": G1, "Title": "Trip"}]},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{AU}/LeaveApplications/{G1}/approve")
        assert "json" not in kwargs
        assert result["leave_application"]["title"] == "Trip"

    def test_post_pay_run_always_sends_idempotency_key(self):
        _, session = _run(
            "xero.update_payroll_au_pay_run",
            {"pay_run_id": G1, "pay_run_status": "POSTED"},
            {"PayRuns": [{"PayRunID": G1, "PayRunStatus": "POSTED"}]},
        )
        _, _, kwargs = _call(session)
        uuid.UUID(kwargs["headers"]["Idempotency-Key"])
        assert kwargs["json"] == [{"PayRunID": G1, "PayRunStatus": "POSTED"}]

    def test_post_pay_run_requires_key_in_schema(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "xero.update_payroll_au_pay_run"
        )
        assert "idempotency_key" in cap["parameter_schema"]["required"]

    def test_pay_items_is_one_object(self):
        result, session = _run(
            "xero.update_payroll_au_pay_items",
            {"leave_types": [{"name": "Study", "is_paid_leave": True}]},
            {"PayItems": {"LeaveTypes": [{"LeaveTypeID": G1, "Name": "Study"}]}},
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"] == {
            "LeaveTypes": [{"Name": "Study", "IsPaidLeave": True}]
        }
        assert result["pay_items"]["leave_types"][0]["leave_type_id"] == G1

    def test_timesheet_lines_keep_daily_units(self):
        _, session = _run(
            "xero.create_payroll_au_timesheet",
            {
                "employee_id": G1,
                "start_date": "2026-03-02",
                "end_date": "2026-03-08",
                "timesheet_lines": [
                    {"earnings_rate_id": G2, "number_of_units": [8, 8, 8, 8, 8, 0, 0]}
                ],
            },
            {"Timesheets": [{"TimesheetID": G2}]},
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"][0]["TimesheetLines"] == [
            {"EarningsRateID": G2, "NumberOfUnits": [8, 8, 8, 8, 8, 0, 0]}
        ]

    def test_superfund_products_query(self):
        result, session = _run(
            "xero.list_payroll_au_superfund_products",
            {"abn": "40022701955"},
            {"SuperFundProducts": [{"USI": "STA0100AU", "ProductName": "Fund"}]},
        )
        _, url, kwargs = _call(session)
        assert url == f"{AU}/SuperfundProducts"
        assert kwargs["params"] == {"ABN": "40022701955"}
        assert result["products"][0]["id"] == "STA0100AU"


class TestPayrollV2:
    def test_list_employees_keeps_pagination(self):
        result, session = _run(
            "xero.list_payroll_uk_employees",
            {"page": 3, "filter": "lastName==Lee"},
            {
                "id": "env",
                "pagination": {"page": 3, "pageCount": 4, "itemCount": 301},
                "problem": None,
                "employees": [{"employeeID": G1, "firstName": "Ann"}],
            },
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{V2}/Employees")
        assert kwargs["params"] == {"page": "3", "filter": "lastName==Lee"}
        assert result["employees"][0]["id"] == G1
        assert result["pagination"] == {"page": 3, "page_count": 4, "item_count": 301}

    def test_create_uk_employee_body(self):
        _, session = _run(
            "xero.create_payroll_uk_employee",
            {
                "title": "Ms",
                "first_name": "Ann",
                "last_name": "Lee",
                "date_of_birth": "1990-02-01",
                "gender": "F",
                "address_line1": "1 High St",
                "city": "Leeds",
                "post_code": "LS1 1AA",
                "national_insurance_number": "QQ123456C",
                "ni_categories": [
                    {"ni_category": "A", "workplace_postcode": "LS1 1AA"}
                ],
            },
            {"employee": {"employeeID": G1}},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{V2}/Employees")
        assert kwargs["json"] == {
            "title": "Ms",
            "firstName": "Ann",
            "lastName": "Lee",
            "dateOfBirth": "1990-02-01",
            "gender": "F",
            "address": {
                "addressLine1": "1 High St",
                "city": "Leeds",
                "postCode": "LS1 1AA",
            },
            "nationalInsuranceNumber": "QQ123456C",
            "niCategories": [{"niCategory": "A", "workplacePostcode": "LS1 1AA"}],
        }

    def test_uk_employee_requires_address(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_payroll_uk_employee",
                {
                    "title": "Ms",
                    "first_name": "Ann",
                    "last_name": "Lee",
                    "date_of_birth": "1990-02-01",
                    "gender": "F",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_nz_employee_suburb(self):
        _, session = _run(
            "xero.create_payroll_nz_employee",
            {
                "first_name": "Ann",
                "last_name": "Lee",
                "date_of_birth": "1990-02-01",
                "address_line1": "1 Queen St",
                "address_suburb": "CBD",
                "city": "Auckland",
                "post_code": "1010",
                "engagement_type": "Permanent",
            },
            {"employee": {"employeeID": G1}},
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"]["address"]["suburb"] == "CBD"
        assert kwargs["json"]["engagementType"] == "Permanent"

    def test_earnings_templates_sends_list(self):
        result, session = _run(
            "xero.create_payroll_nz_earnings_templates",
            {
                "employee_id": G1,
                "earnings_templates": [
                    {"earnings_rate_id": G2, "rate_per_unit": 30, "number_of_units": 40}
                ],
            },
            {"earningTemplates": [{"payTemplateEarningID": G1}]},
        )
        _, url, kwargs = _call(session)
        assert url == f"{V2}/Employees/{G1}/PayTemplateEarnings"
        assert kwargs["json"] == [
            {"earningsRateID": G2, "ratePerUnit": 30.0, "numberOfUnits": 40.0}
        ]
        assert result["earnings_templates"] == {"pay_template_earning_id": G1}

    def test_earnings_templates_rejects_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_payroll_uk_earnings_templates",
                {"employee_id": G1, "earnings_templates": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_timesheet_query(self):
        _, session = _run(
            "xero.list_payroll_nz_timesheets",
            {"status": "Draft", "start_date": "2026-03-01", "end_date": "2026-03-31"},
            {"timesheets": []},
        )
        _, _, kwargs = _call(session)
        assert kwargs["params"] == {
            "page": "1",
            "status": "Draft",
            "startDate": "2026-03-01",
            "endDate": "2026-03-31",
        }

    def test_delete_timesheet_line_returns_flag_and_body(self):
        result, session = _run(
            "xero.delete_payroll_uk_timesheet_line",
            {"timesheet_id": G1, "timesheet_line_id": G2},
            {"timesheetLineID": G2},
        )
        method, path, _ = _call(session)
        assert (method, path) == ("DELETE", f"{V2}/Timesheets/{G1}/Lines/{G2}")
        assert result == {
            "deleted": True,
            "timesheet_id": G1,
            "timesheet_line_id": G2,
            "timesheet_line": {"timesheet_line_id": G2},
        }

    def test_delete_without_body_returns_flag(self):
        result, _ = _run(
            "xero.delete_payroll_nz_employee_leave", {"employee_id": G1, "leave_id": G2}
        )
        assert result == {"deleted": True, "employee_id": G1, "leave_id": G2}

    def test_salary_get_unwraps_list(self):
        result, _ = _run(
            "xero.get_payroll_uk_salary_and_wage",
            {"employee_id": G1, "salary_and_wages_id": G2},
            {"salaryAndWages": [{"salaryAndWagesID": G2, "annualSalary": 50000}]},
        )
        assert result["salary_and_wage"]["annual_salary"] == 50000

    def test_nz_salary_needs_units_per_day(self):
        adapter = _adapter_with(fake_session([]))
        params = {
            "employee_id": G1,
            "earnings_rate_id": G2,
            "number_of_units_per_week": 40,
            "effective_from": "2026-04-01",
            "annual_salary": 80000,
            "status": "Active",
            "payment_type": "Salary",
        }
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_payroll_nz_salary_and_wage", params, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_payslips_filter_by_pay_run(self):
        _, session = _run(
            "xero.list_payroll_uk_payslips",
            {"pay_run_id": G1},
            {"paySlips": [{"paySlipID": G2}]},
        )
        _, url, kwargs = _call(session)
        assert url == f"{V2}/Payslips"
        assert kwargs["params"] == {"page": "1", "PayRunID": G1}

    def test_nz_working_pattern_weeks(self):
        week = dict.fromkeys(
            ("monday", "tuesday", "wednesday", "thursday", "friday"), 8
        ) | {"saturday": 0, "sunday": 0}
        _, session = _run(
            "xero.create_payroll_nz_working_pattern",
            {
                "employee_id": G1,
                "effective_from": "2026-04-01",
                "working_weeks": [week],
            },
            {"payeeWorkingPattern": {"payeeWorkingPatternID": G2}},
        )
        _, url, kwargs = _call(session)
        assert url == f"{V2}/Employees/{G1}/Working-Patterns"
        assert kwargs["json"]["workingWeeks"][0]["monday"] == 8.0
        assert kwargs["json"]["effectiveFrom"] == "2026-04-01"

    def test_nz_opening_balances_list_body(self):
        result, session = _run(
            "xero.create_payroll_nz_opening_balances",
            {
                "employee_id": G1,
                "opening_balances": [
                    {
                        "period_end_date": "2026-03-31",
                        "days_paid": 5,
                        "gross_earnings": 900,
                    }
                ],
            },
            {"openingBalances": [{"periodEndDate": "2026-03-31", "daysPaid": 5}]},
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"] == [
            {"periodEndDate": "2026-03-31", "daysPaid": 5, "grossEarnings": 900.0}
        ]
        assert result["opening_balances"] == [
            {"period_end_date": "2026-03-31", "days_paid": 5}
        ]

    def test_uk_statutory_leave_balance_query(self):
        result, session = _run(
            "xero.get_payroll_uk_statutory_leave_balance",
            {"employee_id": G1, "leave_type": "Sick", "as_of_date": "2026-05-01"},
            {"leaveBalance": {"balanceRemaining": 10}},
        )
        _, _, kwargs = _call(session)
        assert kwargs["params"] == {"LeaveType": "Sick", "AsOfDate": "2026-05-01"}
        assert result["leave_balance"] == {"balance_remaining": 10}

    def test_path_ids_escaped(self):
        _, session = _run(
            "xero.get_payroll_nz_employee", {"employee_id": "a/b"}, {"employee": {}}
        )
        assert _call(session)[1] == f"{V2}/Employees/a%2Fb"

    def test_not_found_maps(self):
        session = fake_session([FakeResponse(404, json_body={"title": "Not found"})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "xero.get_payroll_uk_pay_run", {"pay_run_id": G1}, _credentials()
            )
        assert exc.value.code == "NOT_FOUND"


class TestContactGroupStatus:
    @pytest.mark.parametrize(
        "capability", ["xero.create_contact_group", "xero.update_contact_group"]
    )
    def test_status_allows_delete_not_archive(self, capability):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        status = cap["parameter_schema"]["properties"]["status"]
        assert status["enum"] == ["ACTIVE", "DELETED"]

    def test_tracking_status_still_archives(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "xero.update_tracking_category"
        )
        status = cap["parameter_schema"]["properties"]["status"]
        assert status["enum"] == ["ACTIVE", "ARCHIVED"]


class TestLegacyListParams:
    @pytest.mark.parametrize(
        "capability,path,key",
        [
            ("xero.list_contacts", "Contacts", "Contacts"),
            ("xero.list_invoices", "Invoices", "Invoices"),
        ],
    )
    def test_search_and_page_size(self, capability, path, key):
        _, session = _run(
            capability,
            {"page_size": 250, "search_term": "Acme", "summary_only": True},
            {key: []},
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{ACC}/{path}")
        assert kwargs["params"] == {
            "page": "1",
            "pageSize": "250",
            "searchTerm": "Acme",
            "summaryOnly": "true",
        }


class TestBadInput:
    @pytest.mark.parametrize(
        "capability,params,name",
        [
            (
                "xero.create_payment",
                {
                    "invoice_id": G1,
                    "account_id": G2,
                    "amount": "abc",
                    "date": "2026-01-01",
                    "idempotency_key": "k1",
                },
                "amount",
            ),
            (
                "xero.update_invoice",
                {"invoice_id": G1, "line_items": [{"unit_amount": "x"}]},
                "unit_amount",
            ),
            (
                "xero.update_invoice",
                {"invoice_id": G1, "line_items": ["not-a-row"]},
                "line_items",
            ),
            (
                "xero.update_invoice",
                {"invoice_id": G1, "line_items": [{"tracking": ["Region"]}]},
                "tracking",
            ),
        ],
    )
    def test_bad_values_are_bad_request(self, capability, params, name):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == f"invalid value for {name}"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("xero.list_contacts", {"page": "x"}),
            ("xero.list_credit_notes", {"page": "x"}),
            ("xero.list_credit_notes", {"page_size": "x"}),
            ("xero.list_files", {"page": "x"}),
        ],
    )
    def test_bad_page_is_bad_request(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "must be an integer" in exc.value.message

    def test_bad_list_body_row_is_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "xero.create_payroll_uk_earnings_templates",
                {"employee_id": G1, "earnings_templates": ["x"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "invalid value for earnings_templates"
