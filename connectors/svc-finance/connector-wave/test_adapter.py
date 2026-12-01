"""Tests for the Wave (GraphQL) adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import WaveAdapter


def _adapter_with(session) -> WaveAdapter:
    adapter = WaveAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="", session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestVerify:
    def test_success_single_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"user": {"id": "U1"}}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "wave.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("POST", "https://gql.waveapps.com/graphql/public")
        assert "user {" in call.kwargs["json"]["query"]

    def test_401_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "wave.get_me")
        assert not cap.get("destructive")


# ---- gql plumbing -----------------------------------------------------------


class TestGQLPlumbing:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("wave.list_businesses", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_graphql_errors_raise(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"errors": [{"message": "permission denied"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("wave.list_businesses", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR
        assert "permission denied" in exc.value.message

    @pytest.mark.parametrize(
        "gql_code, expected",
        [
            ("UNAUTHENTICATED", INVALID_TOKEN),
            ("FORBIDDEN", INVALID_TOKEN),
            ("NOT_FOUND", NOT_FOUND),
            ("INTERNAL_SERVER_ERROR", UPSTREAM_ERROR),
        ],
    )
    def test_graphql_error_codes(self, gql_code, expected):
        body = {
            "errors": [
                {
                    "message": "Invalid request, authentication expired.",
                    "extensions": {"code": gql_code},
                }
            ]
        }
        adapter = _adapter_with(fake_session([FakeResponse(200, json_body=body)]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("wave.list_businesses", {}, _credentials())
        assert exc.value.code == expected

    def test_reads_retry_on_5xx(self):
        session = fake_session(
            [
                FakeResponse(503, text="busy"),
                FakeResponse(200, json_body={"data": {"businesses": {"edges": []}}}),
            ]
        )
        _adapter_with(session).execute("wave.list_businesses", {}, _credentials())
        assert session.request.call_count == 2

    @pytest.mark.parametrize(
        "capability, params",
        [
            (
                "wave.record_invoice_payment",
                {
                    "invoice_id": "i1",
                    "payment_account_id": "a1",
                    "amount": 10,
                    "payment_date": "2026-05-01",
                    "payment_method": "CASH",
                    "exchange_rate": 1,
                },
            ),
            (
                "wave.create_invoice",
                {
                    "business_id": "b1",
                    "customer_id": "c1",
                    "items": [{"product_id": "p1"}],
                },
            ),
            ("wave.create_customer", {"business_id": "b1", "name": "A"}),
            ("wave.run_query", {"query": "{ user { id } }"}),
        ],
    )
    def test_unsafe_writes_are_not_retried(self, capability, params):
        session = fake_session(
            [FakeResponse(503, text="busy"), FakeResponse(200, json_body={})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, _credentials())
        assert session.request.call_count == 1
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False
        assert "check before retrying" in exc.value.message

    def test_deduped_money_transactions_retry(self):
        ok = {
            "data": {
                "moneyTransactionCreate": {
                    "didSucceed": True,
                    "inputErrors": [],
                    "transaction": {"id": "tx1"},
                }
            }
        }
        session = fake_session(
            [FakeResponse(503, text="busy"), FakeResponse(200, json_body=ok)]
        )
        params = {
            "business_id": "b1",
            "external_id": "ext-1",
            "date": "2026-05-01",
            "description": "Coffee",
            "anchor": {"account_id": "bank", "amount": 1, "direction": "DEPOSIT"},
            "line_items": [{"account_id": "x", "amount": 1, "balance": "INCREASE"}],
        }
        _adapter_with(session).execute(
            "wave.create_money_transaction", params, _credentials()
        )
        assert session.request.call_count == 2
        sent = [
            c.kwargs["json"]["variables"]["input"]["externalId"]
            for c in session.request.call_args_list
        ]
        assert sent == ["ext-1", "ext-1"]


# ---- list / get businesses -------------------------------------------------


class TestBusinesses:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "businesses": {
                                "pageInfo": {
                                    "currentPage": 1,
                                    "totalPages": 1,
                                    "totalCount": 1,
                                },
                                "edges": [
                                    {
                                        "node": {
                                            "id": "b1",
                                            "name": "Acme",
                                            "isPersonal": False,
                                            "isClassicAccounting": False,
                                            "isClassicInvoicing": False,
                                            "organizationalType": "SOLE_PROPRIETOR",
                                            "currency": {"code": "USD", "symbol": "$"},
                                        }
                                    }
                                ],
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("wave.list_businesses", {}, _credentials())
        assert result["businesses"][0]["name"] == "Acme"
        assert result["businesses"][0]["currency_code"] == "USD"
        body = session.request.call_args.kwargs["json"]
        assert "businesses(page" in body["query"]
        assert body["variables"] == {"page": 1, "pageSize": 20}

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "business": {
                                "id": "b1",
                                "name": "Acme",
                                "currency": {"code": "USD"},
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wave.get_business", {"business_id": "b1"}, _credentials()
        )
        assert result["business"]["id"] == "b1"

    def test_get_extended_fields(self):
        result, body = _run(
            "wave.get_business",
            {"business_id": "b1"},
            {
                "business": {
                    "id": "b1",
                    "isArchived": False,
                    "timezone": "America/Toronto",
                    "type": {"name": "Consulting", "value": "CONSULTING"},
                    "address": {"addressLine1": "1 Main", "postalCode": "M5V"},
                    "createdAt": "2026-01-01T00:00:00Z",
                }
            },
        )
        for field in ("isArchived", "timezone", "subtype {", "addressLine1"):
            assert field in body["query"]
        biz = result["business"]
        assert biz["is_archived"] is False
        assert biz["timezone"] == "America/Toronto"
        assert biz["type"] == {"name": "Consulting", "value": "CONSULTING"}
        assert biz["address"] == {"address_line1": "1 Main", "postal_code": "M5V"}
        assert biz["subtype"] is None
        assert biz["created_at"] == "2026-01-01T00:00:00Z"


# ---- customers --------------------------------------------------------------


class TestCustomers:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "business": {
                                "customers": {
                                    "pageInfo": {"totalCount": 1},
                                    "edges": [
                                        {
                                            "node": {
                                                "id": "c1",
                                                "name": "Bob",
                                                "email": "b@x.com",
                                                "phone": "+1",
                                                "firstName": "Bob",
                                                "lastName": "X",
                                            }
                                        }
                                    ],
                                }
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wave.list_customers",
            {"business_id": "b1"},
            _credentials(),
        )
        assert result["customers"][0]["email"] == "b@x.com"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "customerCreate": {
                                "didSucceed": True,
                                "inputErrors": [],
                                "customer": {
                                    "id": "newid",
                                    "name": "Alice",
                                    "email": "a@x.com",
                                },
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wave.create_customer",
            {"business_id": "b1", "name": "Alice", "email": "a@x.com"},
            _credentials(),
        )
        assert result["customer"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["variables"]["input"]["name"] == "Alice"
        assert body["variables"]["input"]["businessId"] == "b1"

    def test_create_failure_surfaces_errors(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "customerCreate": {
                                "didSucceed": False,
                                "inputErrors": [
                                    {
                                        "path": "email",
                                        "message": "invalid",
                                        "code": "INVALID",
                                    }
                                ],
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wave.create_customer",
                {"business_id": "b1", "name": "Bad"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- invoices ---------------------------------------------------------------


class TestInvoices:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "business": {
                                "invoices": {
                                    "pageInfo": {"totalCount": 1},
                                    "edges": [
                                        {
                                            "node": {
                                                "id": "inv1",
                                                "status": "PAID",
                                                "invoiceNumber": "INV-1",
                                                "invoiceDate": "2026-04-23",
                                                "dueDate": "2026-05-23",
                                                "customer": {"id": "c1", "name": "Bob"},
                                                "total": {
                                                    "value": "200",
                                                    "currency": {"code": "USD"},
                                                },
                                                "amountDue": {
                                                    "value": "0",
                                                    "currency": {"code": "USD"},
                                                },
                                            }
                                        }
                                    ],
                                }
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wave.list_invoices",
            {"business_id": "b1", "status": "PAID"},
            _credentials(),
        )
        assert result["invoices"][0]["customer_id"] == "c1"
        body = session.request.call_args.kwargs["json"]
        assert body["variables"]["status"] == "PAID"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "invoiceCreate": {
                                "didSucceed": True,
                                "inputErrors": [],
                                "invoice": {
                                    "id": "inv1",
                                    "invoiceNumber": "INV-1",
                                    "status": "DRAFT",
                                    "total": {
                                        "value": "100",
                                        "currency": {"code": "USD"},
                                    },
                                },
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wave.create_invoice",
            {
                "business_id": "b1",
                "customer_id": "c1",
                "items": [{"description": "X", "quantity": 1, "unit_price": 100}],
                "due_date": "2026-05-01",
            },
            _credentials(),
        )
        assert result["invoice"]["id"] == "inv1"
        input_obj = session.request.call_args.kwargs["json"]["variables"]["input"]
        assert input_obj["dueDate"] == "2026-05-01"
        assert input_obj["items"][0]["unitPrice"] == "100"

    def test_create_no_items(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wave.create_invoice",
                {"business_id": "b1", "customer_id": "c1", "items": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRunQuery:
    def test_passthrough(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"foo": "bar"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wave.run_query",
            {"query": "{ foo }", "variables": {"x": 1}},
            _credentials(),
        )
        assert result["data"] == {"foo": "bar"}
        body = session.request.call_args.kwargs["json"]
        assert body["query"] == "{ foo }"
        assert body["variables"] == {"x": 1}


# ---- shared helpers for the extended surface -------------------------------


def _session_with(data: dict):
    return fake_session([FakeResponse(200, json_body={"data": data})])


def _sent(session) -> dict:
    call = session.request.call_args
    assert call.args[0] == "POST"
    assert call.args[1] == "https://gql.waveapps.com/graphql/public"
    assert call.kwargs["headers"]["Authorization"] == "Bearer TOK"
    return call.kwargs["json"]


def _run(capability: str, params: dict, data: dict):
    session = _session_with(data)
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, _sent(session)


def _conn(field: str, nodes: list) -> dict:
    return {
        "business": {
            field: {
                "pageInfo": {
                    "currentPage": 1,
                    "totalPages": 1,
                    "totalCount": len(nodes),
                },
                "edges": [{"node": n} for n in nodes],
            }
        }
    }


def _ok(mutation: str, **payload) -> dict:
    return {mutation: {"didSucceed": True, "inputErrors": [], **payload}}


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler_and_scope_option(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        options = CAPABILITIES[0]["scope_options"]
        listed = {c for o in options for c in o["capabilities"]}
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in listed, cid
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cid, {}, {})
            assert "unknown capability" not in exc.value.message

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_writes_are_not_read(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            writes = any(
                s.endswith((":write", ":send")) for s in cap["required_scopes"]
            )
            if writes:
                assert cap["effect"] in ("write", "destructive"), cap["capability_id"]

    def test_run_query_is_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "wave.run_query")
        assert cap["destructive"] is True

    def test_sends_need_send_scopes(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c["required_scopes"] for c in CAPABILITIES}
        for cid in ("wave.send_invoice", "wave.send_invoice_payment_receipt"):
            assert "invoice:send" in by_id[cid], cid
        for cid in (
            "wave.send_estimate",
            "wave.send_estimate_deposit_receipt",
            "wave.send_estimate_acceptance_email",
        ):
            assert "estimate:send" in by_id[cid], cid
        assert by_id["wave.list_customers"] == ["business:read", "customer:read"]
        assert "invoice:write" not in by_id["wave.create_customer"]


# ---- identity and reference data ------------------------------------------


class TestReference:
    def test_get_me(self):
        result, body = _run(
            "wave.get_me",
            {},
            {"user": {"id": "u1", "defaultEmail": "me@x.com", "firstName": "Me"}},
        )
        assert "user {" in body["query"]
        assert result["user"] == {
            "id": "u1",
            "default_email": "me@x.com",
            "first_name": "Me",
        }

    def test_list_currencies(self):
        result, body = _run(
            "wave.list_currencies",
            {},
            {"currencies": [{"code": "USD", "symbol": "$", "exponent": 2}]},
        )
        assert "currencies {" in body["query"]
        assert result["currencies"][0]["exponent"] == 2

    def test_get_currency(self):
        result, body = _run(
            "wave.get_currency", {"code": "CAD"}, {"currency": {"code": "CAD"}}
        )
        assert body["variables"] == {"code": "CAD"}
        assert result["currency"]["code"] == "CAD"

    def test_get_currency_not_found(self):
        session = _session_with({"currency": None})
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "wave.get_currency", {"code": "ZZZ"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_list_countries(self):
        result, body = _run(
            "wave.list_countries",
            {},
            {"countries": [{"code": "US", "nameWithArticle": "the United States"}]},
        )
        assert "countries {" in body["query"]
        assert result["countries"][0]["name_with_article"] == "the United States"

    def test_get_country(self):
        result, body = _run(
            "wave.get_country",
            {"code": "US"},
            {"country": {"code": "US", "provinces": [{"code": "US-CA"}]}},
        )
        assert "provinces { code name }" in body["query"]
        assert result["country"]["provinces"][0]["code"] == "US-CA"

    def test_get_province(self):
        result, body = _run(
            "wave.get_province",
            {"code": "US-CA"},
            {"province": {"code": "US-CA", "name": "California"}},
        )
        assert body["variables"] == {"code": "US-CA"}
        assert result["province"]["name"] == "California"

    def test_list_account_types(self):
        result, body = _run(
            "wave.list_account_types",
            {},
            {"accountTypes": [{"value": "ASSET", "normalBalanceType": "DEBIT"}]},
        )
        assert "accountTypes" in body["query"]
        assert result["account_types"][0]["normal_balance_type"] == "DEBIT"

    def test_list_account_subtypes(self):
        result, body = _run(
            "wave.list_account_subtypes",
            {},
            {
                "accountSubtypes": [
                    {"value": "CASH_AND_BANK", "type": {"value": "ASSET"}}
                ]
            },
        )
        assert "accountSubtypes" in body["query"]
        assert result["account_subtypes"][0]["type"] == {"value": "ASSET"}

    def test_invoice_estimate_settings(self):
        result, body = _run(
            "wave.get_invoice_estimate_settings",
            {"business_id": "b1"},
            {
                "business": {
                    "emailSendEnabled": True,
                    "invoiceEstimateSettings": {
                        "generalSettings": {"accentColor": "#fff", "logoUrl": None}
                    },
                }
            },
        )
        assert body["variables"] == {"id": "b1"}
        assert result == {
            "email_send_enabled": True,
            "general_settings": {"accent_color": "#fff", "logo_url": None},
        }


# ---- existing capability filters -------------------------------------------


class TestExistingFilters:
    def test_list_businesses_archived_filter(self):
        _, body = _run(
            "wave.list_businesses",
            {"is_archived": True},
            {"businesses": {"edges": []}},
        )
        assert "isArchived: $isArchived" in body["query"]
        assert body["variables"]["isArchived"] is True

    def test_list_customers_filters(self):
        _, body = _run(
            "wave.list_customers",
            {"business_id": "b1", "email": "a@x.com", "sort": ["NAME_ASC"]},
            _conn("customers", []),
        )
        assert "$sort: [CustomerSort!]!" in body["query"]
        assert body["variables"]["email"] == "a@x.com"
        assert body["variables"]["sort"] == ["NAME_ASC"]

    def test_list_invoices_filters(self):
        _, body = _run(
            "wave.list_invoices",
            {
                "business_id": "b1",
                "customer_id": "c1",
                "invoice_date_start": "2026-01-01",
            },
            _conn("invoices", []),
        )
        assert "customerId: $customerId" in body["query"]
        assert body["variables"]["invoiceDateStart"] == "2026-01-01"
        assert "status" not in body["variables"]

    def test_list_invoices_source_and_amount_due(self):
        result, body = _run(
            "wave.list_invoices",
            {"business_id": "b1", "source_id": "src1", "amount_due": 12.5},
            _conn(
                "invoices",
                [{"id": "i1", "invoiceNumber": "7", "customer": {"id": "c1"}}],
            ),
        )
        assert "$sourceId: ID" in body["query"]
        assert "$amountDue: Decimal" in body["query"]
        assert body["variables"]["sourceId"] == "src1"
        assert body["variables"]["amountDue"] == "12.5"
        assert result["invoices"][0]["invoice_number"] == "7"
        assert result["invoices"][0]["customer_id"] == "c1"
        assert result["page_info"]["totalCount"] == 1

    def test_create_customer_address(self):
        _, body = _run(
            "wave.create_customer",
            {
                "business_id": "b1",
                "name": "A",
                "address": {"address_line1": "1 Main", "country_code": "US"},
                "internal_notes": "vip",
            },
            _ok("customerCreate", customer={"id": "c1"}),
        )
        input_obj = body["variables"]["input"]
        assert input_obj["address"] == {"addressLine1": "1 Main", "countryCode": "US"}
        assert input_obj["internalNotes"] == "vip"

    def test_create_invoice_omitted_taxes_mean_no_tax(self):
        _, body = _run(
            "wave.create_invoice",
            {
                "business_id": "b1",
                "customer_id": "c1",
                "items": [{"product_id": "p1", "unit_price": 5}],
                "status": "SAVED",
                "po_number": "PO-1",
            },
            _ok("invoiceCreate", invoice={"id": "i1"}),
        )
        input_obj = body["variables"]["input"]
        assert input_obj["items"][0]["taxes"] == []
        assert input_obj["items"][0]["productId"] == "p1"
        assert input_obj["status"] == "SAVED"
        assert input_obj["poNumber"] == "PO-1"

    def test_create_invoice_drops_item_name(self):
        _, body = _run(
            "wave.create_invoice",
            {
                "business_id": "b1",
                "customer_id": "c1",
                "items": [
                    {
                        "product_id": "p1",
                        "name": "X",
                        "taxes": [{"sales_tax_id": "t1"}],
                    }
                ],
            },
            _ok("invoiceCreate", invoice={"id": "i1"}),
        )
        item = body["variables"]["input"]["items"][0]
        assert "name" not in item
        assert item["taxes"] == [{"salesTaxId": "t1"}]


# ---- customers --------------------------------------------------------------


class TestCustomerLifecycle:
    def test_get(self):
        result, body = _run(
            "wave.get_customer",
            {"business_id": "b1", "customer_id": "c1"},
            {
                "business": {
                    "customer": {
                        "id": "c1",
                        "outstandingAmount": {"value": "10.00"},
                    }
                }
            },
        )
        assert "customer(id: $id)" in body["query"]
        assert body["variables"] == {"businessId": "b1", "id": "c1"}
        assert result["customer"]["outstanding_amount"] == {"value": "10.00"}

    def test_get_missing(self):
        session = _session_with({"business": {"customer": None}})
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "wave.get_customer",
                {"business_id": "b1", "customer_id": "nope"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_update(self):
        result, body = _run(
            "wave.update_customer",
            {"customer_id": "c1", "email": "new@x.com", "toll_free": "800"},
            _ok("customerPatch", customer={"id": "c1", "email": "new@x.com"}),
        )
        assert "customerPatch(input: $input)" in body["query"]
        assert body["variables"]["input"] == {
            "id": "c1",
            "email": "new@x.com",
            "tollFree": "800",
        }
        assert result["customer"]["email"] == "new@x.com"

    def test_update_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.update_customer", {"customer_id": "c1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        result, body = _run(
            "wave.delete_customer", {"customer_id": "c1"}, _ok("customerDelete")
        )
        assert "customerDelete(input: $input)" in body["query"]
        assert body["variables"]["input"] == {"id": "c1"}
        assert result == {"deleted": True, "customer_id": "c1"}

    def test_delete_failure(self):
        session = _session_with(
            {
                "customerDelete": {
                    "didSucceed": False,
                    "inputErrors": [{"message": "has invoices"}],
                }
            }
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "wave.delete_customer", {"customer_id": "c1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "has invoices" in exc.value.message


# ---- accounts ---------------------------------------------------------------


class TestAccounts:
    def test_list(self):
        result, body = _run(
            "wave.list_accounts",
            {"business_id": "b1", "types": ["ASSET"], "page_size": 500},
            _conn(
                "accounts",
                [{"id": "a1", "subtype": {"value": "CASH_AND_BANK"}, "sequence": 3}],
            ),
        )
        assert "$types: [AccountTypeValue!]" in body["query"]
        assert body["variables"]["types"] == ["ASSET"]
        assert body["variables"]["pageSize"] == 50
        assert result["accounts"][0]["subtype"] == {"value": "CASH_AND_BANK"}
        assert result["page_info"]["totalCount"] == 1

    def test_get(self):
        result, body = _run(
            "wave.get_account",
            {"business_id": "b1", "account_id": "a1"},
            {"business": {"account": {"id": "a1", "balanceInBusinessCurrency": "5"}}},
        )
        assert "account(id: $id)" in body["query"]
        assert result["account"]["balance_in_business_currency"] == "5"

    def test_create(self):
        result, body = _run(
            "wave.create_account",
            {
                "business_id": "b1",
                "name": "Checking",
                "subtype": "CASH_AND_BANK",
                "display_id": "1000",
            },
            _ok("accountCreate", account={"id": "a1", "name": "Checking"}),
        )
        assert body["variables"]["input"] == {
            "businessId": "b1",
            "name": "Checking",
            "subtype": "CASH_AND_BANK",
            "displayId": "1000",
        }
        assert result["account"]["id"] == "a1"

    def test_update(self):
        _, body = _run(
            "wave.update_account",
            {"account_id": "a1", "sequence": "4", "name": "Savings"},
            _ok("accountPatch", account={"id": "a1"}),
        )
        assert "accountPatch(input: $input)" in body["query"]
        assert body["variables"]["input"] == {
            "id": "a1",
            "sequence": 4,
            "name": "Savings",
        }

    def test_archive(self):
        result, body = _run(
            "wave.archive_account", {"account_id": "a1"}, _ok("accountArchive")
        )
        assert "accountArchive(input: $input)" in body["query"]
        assert result == {"archived": True, "account_id": "a1"}


# ---- products ---------------------------------------------------------------


class TestProducts:
    def test_list(self):
        result, body = _run(
            "wave.list_products",
            {"business_id": "b1", "is_sold": True},
            _conn("products", [{"id": "p1", "unitPrice": "9.50", "isSold": True}]),
        )
        assert (
            "products(page: $page, pageSize: $pageSize, isSold: $isSold)"
            in (body["query"])
        )
        assert result["products"][0]["unit_price"] == "9.50"

    def test_get(self):
        result, body = _run(
            "wave.get_product",
            {"business_id": "b1", "product_id": "p1"},
            {"business": {"product": {"id": "p1", "incomeAccount": {"id": "a1"}}}},
        )
        assert body["variables"]["id"] == "p1"
        assert result["product"]["income_account"] == {"id": "a1"}

    def test_create(self):
        _, body = _run(
            "wave.create_product",
            {
                "business_id": "b1",
                "name": "Widget",
                "unit_price": 12.5,
                "default_sales_tax_ids": ["t1"],
            },
            _ok("productCreate", product={"id": "p1"}),
        )
        assert body["variables"]["input"] == {
            "businessId": "b1",
            "name": "Widget",
            "unitPrice": "12.5",
            "defaultSalesTaxIds": ["t1"],
        }

    def test_update(self):
        _, body = _run(
            "wave.update_product",
            {"product_id": "p1", "unit_price": 3},
            _ok("productPatch", product={"id": "p1"}),
        )
        assert body["variables"]["input"] == {"id": "p1", "unitPrice": "3"}

    def test_archive(self):
        result, body = _run(
            "wave.archive_product",
            {"product_id": "p1"},
            _ok("productArchive", product={"id": "p1", "isArchived": True}),
        )
        assert "productArchive(input: $input)" in body["query"]
        assert result["product"]["is_archived"] is True


# ---- sales taxes ------------------------------------------------------------


class TestSalesTaxes:
    def test_list(self):
        result, body = _run(
            "wave.list_sales_taxes",
            {"business_id": "b1"},
            _conn("salesTaxes", [{"id": "t1", "abbreviation": "GST"}]),
        )
        assert "salesTaxes(page: $page, pageSize: $pageSize)" in body["query"]
        assert result["sales_taxes"][0]["abbreviation"] == "GST"

    def test_get(self):
        result, _ = _run(
            "wave.get_sales_tax",
            {"business_id": "b1", "sales_tax_id": "t1"},
            {"business": {"salesTax": {"id": "t1", "rates": [{"rate": "0.05"}]}}},
        )
        assert result["sales_tax"]["rates"] == [{"rate": "0.05"}]

    def test_create(self):
        _, body = _run(
            "wave.create_sales_tax",
            {
                "business_id": "b1",
                "name": "GST",
                "abbreviation": "GST",
                "rate": 0.05,
                "is_recoverable": True,
            },
            _ok("salesTaxCreate", salesTax={"id": "t1"}),
        )
        assert body["variables"]["input"] == {
            "businessId": "b1",
            "name": "GST",
            "abbreviation": "GST",
            "rate": "0.05",
            "isRecoverable": True,
        }

    def test_update_rates(self):
        _, body = _run(
            "wave.update_sales_tax",
            {
                "sales_tax_id": "t1",
                "rates": [{"effective": "2026-01-01", "rate": 0.06}],
            },
            _ok("salesTaxPatch", salesTax={"id": "t1"}),
        )
        assert body["variables"]["input"]["rates"] == [
            {"effective": "2026-01-01", "rate": 0.06}
        ]

    def test_archive(self):
        result, body = _run(
            "wave.archive_sales_tax",
            {"sales_tax_id": "t1"},
            _ok("salesTaxArchive", salesTax={"id": "t1"}),
        )
        assert body["variables"]["input"] == {"id": "t1"}
        assert result["sales_tax"]["id"] == "t1"


# ---- vendors ----------------------------------------------------------------


class TestVendors:
    def test_list(self):
        result, body = _run(
            "wave.list_vendors",
            {"business_id": "b1", "email": "v@x.com"},
            _conn("vendors", [{"id": "v1", "displayId": "V-1"}]),
        )
        assert body["variables"]["email"] == "v@x.com"
        assert result["vendors"][0]["display_id"] == "V-1"

    def test_get(self):
        result, body = _run(
            "wave.get_vendor",
            {"business_id": "b1", "vendor_id": "v1"},
            {"business": {"vendor": {"id": "v1", "name": "Supplier"}}},
        )
        assert "vendor(id: $id)" in body["query"]
        assert result["vendor"]["name"] == "Supplier"


# ---- invoice lifecycle ------------------------------------------------------


class TestInvoiceLifecycle:
    def test_get(self):
        result, body = _run(
            "wave.get_invoice",
            {"business_id": "b1", "invoice_id": "i1"},
            {
                "business": {
                    "invoice": {
                        "id": "i1",
                        "pdfUrl": "https://x/pdf",
                        "items": [{"unitPrice": "5"}],
                        "payments": [{"id": "pay1"}],
                    }
                }
            },
        )
        assert "invoice(id: $id)" in body["query"]
        assert result["invoice"]["pdf_url"] == "https://x/pdf"
        assert result["invoice"]["items"][0]["unit_price"] == "5"
        assert result["invoice"]["payments"][0]["id"] == "pay1"

    def test_update(self):
        _, body = _run(
            "wave.update_invoice",
            {
                "invoice_id": "i1",
                "due_date": "2026-06-01",
                "items": [{"product_id": "p1", "taxes": [{"sales_tax_id": "t1"}]}],
            },
            _ok("invoicePatch", invoice={"id": "i1"}),
        )
        input_obj = body["variables"]["input"]
        assert input_obj["id"] == "i1"
        assert input_obj["dueDate"] == "2026-06-01"
        assert input_obj["items"] == [
            {"productId": "p1", "quantity": 1, "taxes": [{"salesTaxId": "t1"}]}
        ]

    def test_update_empty_taxes_removes_tax(self):
        _, body = _run(
            "wave.update_invoice",
            {"invoice_id": "i1", "items": [{"product_id": "p1", "taxes": []}]},
            _ok("invoicePatch", invoice={"id": "i1"}),
        )
        assert body["variables"]["input"]["items"][0]["taxes"] == []

    @pytest.mark.parametrize(
        "capability,mutation",
        [
            ("wave.clone_invoice", "invoiceClone"),
            ("wave.approve_invoice", "invoiceApprove"),
        ],
    )
    def test_actions(self, capability, mutation):
        result, body = _run(
            capability,
            {"invoice_id": "i1"},
            _ok(mutation, invoice={"id": "i2", "status": "SAVED"}),
        )
        assert f"{mutation}(input: $input)" in body["query"]
        assert body["variables"]["input"] == {"invoiceId": "i1"}
        assert result["invoice"]["id"] == "i2"

    def test_delete(self):
        result, body = _run(
            "wave.delete_invoice", {"invoice_id": "i1"}, _ok("invoiceDelete")
        )
        assert body["variables"]["input"] == {"invoiceId": "i1"}
        assert result == {"deleted": True, "invoice_id": "i1"}

    def test_send(self):
        result, body = _run(
            "wave.send_invoice",
            {
                "invoice_id": "i1",
                "to": ["a@x.com"],
                "attach_pdf": True,
                "subject": "Hi",
            },
            _ok("invoiceSend", invoice={"id": "i1", "lastSentVia": "WAVE"}),
        )
        assert body["variables"]["input"] == {
            "invoiceId": "i1",
            "to": ["a@x.com"],
            "attachPDF": True,
            "subject": "Hi",
        }
        assert result["invoice"]["last_sent_via"] == "WAVE"

    def test_send_needs_recipient(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.send_invoice", {"invoice_id": "i1", "to": []}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_mark_sent(self):
        _, body = _run(
            "wave.mark_invoice_sent",
            {"invoice_id": "i1", "send_method": "GMAIL"},
            _ok("invoiceMarkSent", invoice={"id": "i1"}),
        )
        assert body["variables"]["input"] == {"invoiceId": "i1", "sendMethod": "GMAIL"}


# ---- invoice payments -------------------------------------------------------


class TestInvoicePayments:
    def test_get(self):
        result, body = _run(
            "wave.get_invoice_payment",
            {"business_id": "b1", "invoice_payment_id": "pay1"},
            {"business": {"invoicePayment": {"id": "pay1", "paymentMethod": "CASH"}}},
        )
        assert "invoicePayment(id: $id)" in body["query"]
        assert "paymentDetails" not in body["query"]
        assert result["invoice_payment"]["payment_method"] == "CASH"

    def test_record(self):
        result, body = _run(
            "wave.record_invoice_payment",
            {
                "invoice_id": "i1",
                "payment_account_id": "a1",
                "amount": 100,
                "payment_date": "2026-05-01",
                "payment_method": "CHEQUE",
                "exchange_rate": 1.35,
            },
            _ok("invoicePaymentCreateManual", invoicePayment={"id": "pay1"}),
        )
        assert body["variables"]["input"] == {
            "invoiceId": "i1",
            "paymentAccountId": "a1",
            "amount": "100",
            "paymentDate": "2026-05-01",
            "paymentMethod": "CHEQUE",
            "exchangeRate": "1.35",
        }
        assert result["invoice_payment"]["id"] == "pay1"

    def test_record_requires_exchange_rate(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.record_invoice_payment",
                {
                    "invoice_id": "i1",
                    "payment_account_id": "a1",
                    "amount": 100,
                    "payment_date": "2026-05-01",
                    "payment_method": "CHEQUE",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "exchange_rate" in exc.value.message

    def test_update(self):
        _, body = _run(
            "wave.update_invoice_payment",
            {"invoice_payment_id": "pay1", "amount": 50, "memo": "fixed"},
            _ok("invoicePaymentPatch", invoicePayment={"id": "pay1"}),
        )
        assert body["variables"]["input"] == {
            "id": "pay1",
            "amount": "50",
            "memo": "fixed",
        }

    def test_delete(self):
        result, body = _run(
            "wave.delete_invoice_payment",
            {"invoice_payment_id": "pay1"},
            _ok("invoicePaymentDelete"),
        )
        assert body["variables"]["input"] == {"id": "pay1"}
        assert result["deleted"] is True

    def test_send_receipt(self):
        result, body = _run(
            "wave.send_invoice_payment_receipt",
            {
                "invoice_id": "i1",
                "invoice_payment_id": "pay1",
                "to": "a@x.com",
                "attach_pdf": True,
            },
            _ok("invoicePaymentReceiptSend"),
        )
        assert body["variables"]["input"] == {
            "invoiceId": "i1",
            "invoicePaymentId": "pay1",
            "to": ["a@x.com"],
            "attachPdf": True,
        }
        assert result == {"sent": True, "invoice_payment_id": "pay1"}


# ---- money transactions -----------------------------------------------------


def _txn(**overrides) -> dict:
    return {
        "date": "2026-05-01",
        "description": "Coffee",
        "anchor": {"account_id": "bank", "amount": 4.5, "direction": "WITHDRAWAL"},
        "line_items": [{"account_id": "meals", "amount": 4.5, "balance": "INCREASE"}],
        **overrides,
    }


class TestMoneyTransactions:
    def test_create_with_external_id(self):
        result, body = _run(
            "wave.create_money_transaction",
            {"business_id": "b1", **_txn(external_id="ext-1")},
            _ok("moneyTransactionCreate", transaction={"id": "tx1"}),
        )
        assert "moneyTransactionCreate(input: $input)" in body["query"]
        assert body["variables"]["input"] == {
            "businessId": "b1",
            "externalId": "ext-1",
            "date": "2026-05-01",
            "description": "Coffee",
            "anchor": {"accountId": "bank", "amount": "4.5", "direction": "WITHDRAWAL"},
            "lineItems": [
                {"accountId": "meals", "amount": "4.5", "balance": "INCREASE"}
            ],
        }
        assert result == {"transaction_id": "tx1", "external_id": "ext-1"}

    def test_create_generates_external_id(self):
        result, body = _run(
            "wave.create_money_transaction",
            {"business_id": "b1", **_txn()},
            _ok("moneyTransactionCreate", transaction={"id": "tx1"}),
        )
        generated = body["variables"]["input"]["externalId"]
        assert len(generated) == 36
        assert result["external_id"] == generated

    def test_create_rejects_empty_external_id(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.create_money_transaction",
                {"business_id": "b1", **_txn(external_id="")},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_requires_line_items(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.create_money_transaction",
                {"business_id": "b1", **_txn(line_items=[])},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk(self):
        result, body = _run(
            "wave.create_money_transactions",
            {
                "business_id": "b1",
                "transactions": [_txn(external_id="e1"), _txn(external_id="e2")],
            },
            _ok("moneyTransactionsCreate", transactions=[{"id": "t1"}, {"id": "t2"}]),
        )
        input_obj = body["variables"]["input"]
        assert input_obj["businessId"] == "b1"
        assert [t["externalId"] for t in input_obj["transactions"]] == ["e1", "e2"]
        assert result["transactions"] == [
            {"transaction_id": "t1", "external_id": "e1"},
            {"transaction_id": "t2", "external_id": "e2"},
        ]

    def test_bulk_keeps_unconfirmed_external_ids(self):
        result, _ = _run(
            "wave.create_money_transactions",
            {
                "business_id": "b1",
                "transactions": [_txn(external_id="e1"), _txn(external_id="e2")],
            },
            _ok("moneyTransactionsCreate", transactions=[{"id": "t1"}]),
        )
        assert result["transactions"] == [
            {"transaction_id": "t1", "external_id": "e1"},
            {"transaction_id": None, "external_id": "e2"},
        ]


# ---- estimates --------------------------------------------------------------


class TestEstimates:
    def test_list(self):
        result, body = _run(
            "wave.list_estimates",
            {"business_id": "b1", "status": "ACTIVE", "sort": "TOTAL_DESC"},
            _conn("estimates", [{"id": "e1", "estimateNumber": "EST-1"}]),
        )
        assert "$status: EstimateListStatusFilter" in body["query"]
        assert "$sort: EstimateSort!" in body["query"]
        assert result["estimates"][0]["estimate_number"] == "EST-1"

    def test_list_amount_due(self):
        _, body = _run(
            "wave.list_estimates",
            {"business_id": "b1", "amount_due": 0},
            _conn("estimates", []),
        )
        assert "amountDue: $amountDue" in body["query"]
        assert body["variables"]["amountDue"] == "0"

    def test_get(self):
        result, body = _run(
            "wave.get_estimate",
            {"business_id": "b1", "estimate_id": "e1"},
            {"business": {"estimate": {"id": "e1", "depositStatus": "DISABLED"}}},
        )
        assert "estimate(id: $id, embedDepositPayments: true)" in body["query"]
        assert result["estimate"]["deposit_status"] == "DISABLED"

    def test_get_payment(self):
        result, body = _run(
            "wave.get_estimate_payment",
            {"business_id": "b1", "estimate_payment_id": "ep1"},
            {"business": {"estimatePayment": {"id": "ep1", "amount": "20"}}},
        )
        assert "estimatePayment(id: $id)" in body["query"]
        assert result["estimate_payment"]["amount"] == "20"

    def test_create(self):
        result, body = _run(
            "wave.create_estimate",
            {
                "business_id": "b1",
                "customer_id": "c1",
                "items": [{"product_id": "p1", "unit_price": 10, "quantity": 2}],
                "deposit_status": "ENABLED_OPTIONAL",
                "deposit_unit": "PERCENTAGE",
                "deposit_value": 25,
            },
            _ok("estimateCreate", estimate={"id": "e1"}),
        )
        input_obj = body["variables"]["input"]
        assert input_obj["items"] == [
            {"productId": "p1", "quantity": 2, "unitPrice": "10"}
        ]
        assert "taxes" not in input_obj["items"][0]
        assert input_obj["depositStatus"] == "ENABLED_OPTIONAL"
        assert input_obj["depositValue"] == "25"
        assert result["estimate"]["id"] == "e1"

    def test_create_requires_items(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.create_estimate",
                {"business_id": "b1", "customer_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, body = _run(
            "wave.update_estimate",
            {
                "estimate_id": "e1",
                "customer_id": "c1",
                "status": "DRAFT",
                "title": "Quote",
                "estimate_date": "2026-05-01",
                "due_date": "2026-06-01",
                "currency": "USD",
                "exchange_rate": 1,
                "memo": "thanks",
            },
            _ok("estimatePatch", estimate={"id": "e1"}),
        )
        assert body["variables"]["input"] == {
            "id": "e1",
            "customerId": "c1",
            "status": "DRAFT",
            "title": "Quote",
            "estimateDate": "2026-05-01",
            "dueDate": "2026-06-01",
            "currency": "USD",
            "exchangeRate": "1",
            "memo": "thanks",
        }

    def test_update_items_keep_name_and_empty_taxes(self):
        _, body = _run(
            "wave.update_estimate",
            {
                "estimate_id": "e1",
                "customer_id": "c1",
                "status": "DRAFT",
                "title": "Quote",
                "estimate_date": "2026-05-01",
                "due_date": "2026-06-01",
                "currency": "USD",
                "exchange_rate": 1,
                "items": [
                    {"product_id": "p1", "name": "Hours", "unit_price": 5, "taxes": []}
                ],
            },
            _ok("estimatePatch", estimate={"id": "e1"}),
        )
        assert body["variables"]["input"]["items"] == [
            {
                "productId": "p1",
                "quantity": 1,
                "unitPrice": "5",
                "name": "Hours",
                "taxes": [],
            }
        ]

    @pytest.mark.parametrize(
        "capability,mutation",
        [
            ("wave.clone_estimate", "estimateClone"),
            ("wave.approve_estimate", "estimateApprove"),
            ("wave.mark_estimate_accepted", "estimateMarkAccepted"),
            ("wave.reset_estimate_acceptance", "estimateResetAcceptance"),
            (
                "wave.send_estimate_acceptance_email",
                "estimateSendAcceptanceCustomerEmail",
            ),
        ],
    )
    def test_actions(self, capability, mutation):
        result, body = _run(
            capability,
            {"estimate_id": "e1"},
            _ok(mutation, estimate={"id": "e1", "status": "APPROVED"}),
        )
        assert f"{mutation}(input: $input)" in body["query"]
        assert body["variables"]["input"] == {"estimateId": "e1"}
        assert result["estimate"]["status"] == "APPROVED"

    def test_delete(self):
        result, body = _run(
            "wave.delete_estimate", {"estimate_id": "e1"}, _ok("estimateDelete")
        )
        assert "estimateDelete(input: $input)" in body["query"]
        assert result == {"deleted": True, "estimate_id": "e1"}

    def test_convert(self):
        result, body = _run(
            "wave.convert_estimate_to_invoice",
            {"estimate_id": "e1"},
            _ok("convertEstimateToInvoice", invoiceId="i9"),
        )
        assert "invoiceId" in body["query"]
        assert result == {"estimate_id": "e1", "invoice_id": "i9"}

    def test_generate_pdf(self):
        result, _ = _run(
            "wave.generate_estimate_pdf",
            {"estimate_id": "e1"},
            _ok("estimateGeneratePdf", pdfUrl="https://x/e1.pdf"),
        )
        assert result == {"estimate_id": "e1", "pdf_url": "https://x/e1.pdf"}

    def test_mark_sent(self):
        _, body = _run(
            "wave.mark_estimate_sent",
            {
                "estimate_id": "e1",
                "send_method": "OUTLOOK",
                "sent_at": "2026-05-01T00:00:00Z",
            },
            _ok("estimateMarkSent", estimate={"id": "e1"}),
        )
        assert body["variables"]["input"] == {
            "estimateId": "e1",
            "sendMethod": "OUTLOOK",
            "sentAt": "2026-05-01T00:00:00Z",
        }

    def test_send(self):
        _, body = _run(
            "wave.send_estimate",
            {"estimate_id": "e1", "to": ["a@x.com"], "hide_grand_total": True},
            _ok("estimateSend", estimate={"id": "e1"}),
        )
        assert body["variables"]["input"] == {
            "estimateId": "e1",
            "to": ["a@x.com"],
            "attachPDF": False,
            "hideGrandTotal": True,
        }

    def test_record_deposit(self):
        result, body = _run(
            "wave.record_estimate_deposit_payment",
            {
                "estimate_id": "e1",
                "amount": 25,
                "payment_date": "2026-05-02",
                "payment_method": "BANK_TRANSFER",
                "payment_account_id": "a1",
            },
            _ok("estimateDepositPaymentCreateManual", estimatePayment={"id": "ep1"}),
        )
        assert body["variables"]["input"] == {
            "estimateId": "e1",
            "amount": "25",
            "paymentDate": "2026-05-02",
            "paymentMethod": "BANK_TRANSFER",
            "paymentAccountId": "a1",
        }
        assert result["estimate_payment"]["id"] == "ep1"

    def test_update_deposit(self):
        _, body = _run(
            "wave.update_estimate_deposit_payment",
            {"estimate_id": "e1", "estimate_payment_id": "ep1", "memo": "late"},
            _ok("estimateDepositPaymentUpdateManual", estimatePayment={"id": "ep1"}),
        )
        assert body["variables"]["input"] == {
            "id": "ep1",
            "estimateId": "e1",
            "memo": "late",
        }

    def test_update_deposit_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "wave.update_estimate_deposit_payment",
                {"estimate_id": "e1", "estimate_payment_id": "ep1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_payment(self):
        result, body = _run(
            "wave.delete_estimate_payment",
            {"estimate_payment_id": "ep1"},
            _ok("estimatePaymentDelete"),
        )
        assert body["variables"]["input"] == {"id": "ep1"}
        assert result == {"deleted": True, "estimate_payment_id": "ep1"}

    def test_send_deposit_receipt(self):
        result, body = _run(
            "wave.send_estimate_deposit_receipt",
            {"estimate_id": "e1", "estimate_payment_id": "ep1", "to": ["a@x.com"]},
            _ok("estimateDepositPaymentReceiptSend"),
        )
        assert body["variables"]["input"] == {
            "estimateId": "e1",
            "estimatePaymentId": "ep1",
            "to": ["a@x.com"],
        }
        assert result == {"sent": True, "estimate_payment_id": "ep1"}
