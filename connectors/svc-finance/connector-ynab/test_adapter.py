"""Tests for the YNAB adapter."""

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

from adapter import YNAB_BASE, YNABAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> YNABAdapter:
    adapter = YNABAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=YNAB_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


# ---- Capability declarations ------------------------------------------------


class TestCapabilities:
    def test_every_capability_has_a_handler_and_scope(self):
        ids = {c["capability_id"] for c in CAPABILITIES}
        scoped = {
            cap
            for opt in CAPABILITIES[0]["scope_options"]
            for cap in opt["capabilities"]
        }
        assert ids == scoped
        adapter = _adapter_with(fake_session([]))
        for cap in ids:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap, {}, {})
            assert "unknown capability" not in exc.value.message

    def test_writes_are_not_reads(self):
        write_scopes = {"ynab_write", "ynab_manage"}
        writes = {
            cap
            for opt in CAPABILITIES[0]["scope_options"]
            if opt["scope"] in write_scopes
            for cap in opt["capabilities"]
        }
        for c in CAPABILITIES:
            assert (c["effect"] != "read") == (c["capability_id"] in writes)

    def test_flag_color_can_be_cleared(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        items = caps["ynab.update_transactions"]["parameter_schema"]["properties"]
        flag = items["transactions"]["items"]["properties"]["flag_color"]
        assert "" in flag["enum"] and None in flag["enum"]
        assert "null" in flag["type"]


# ---- user -------------------------------------------------------------------


class TestGetUser:
    def test_returns_user_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"user": {"id": "u1"}}})]
        )
        result = _adapter_with(session).execute("ynab.get_user", {}, _credentials())
        assert result == {"user": {"id": "u1"}}
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/user")


# ---- list_budgets / get_budget ---------------------------------------------


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"user": {"id": "u1"}}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "ynab.get_user"
        assert session.request.call_count == 1
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{YNAB_BASE}/user"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [
                FakeResponse(
                    401, json_body={"error": {"id": "401", "name": "unauthorized"}}
                )
            ]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "ynab.get_user")
        assert not cap.get("destructive")


class TestListBudgets:
    def test_returns_budgets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "plans": [
                                {
                                    "id": "b1",
                                    "name": "Personal",
                                    "last_modified_on": "2026-04-23T12:00:00+00:00",
                                    "currency_format": {"iso_code": "USD"},
                                    "first_month": "2024-01-01",
                                    "last_month": "2026-04-01",
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ynab.list_budgets", {}, _credentials())
        assert result["budgets"][0]["name"] == "Personal"
        assert result["budgets"][0]["currency_format"] == "USD"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_include_accounts_and_default(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "plans": [
                                {"id": "b1", "accounts": [{"id": "a1", "balance": 5}]}
                            ],
                            "default_plan": {"id": "b1", "name": "Personal"},
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.list_budgets", {"include_accounts": True}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{YNAB_BASE}/plans"
        assert kwargs["params"] == {"include_accounts": "true"}
        assert result["budgets"][0]["accounts"][0]["balance"] == 5
        assert result["default_budget"]["name"] == "Personal"
        assert "accounts" not in result["default_budget"]


class TestGetBudgetSettings:
    def test_returns_formats(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "settings": {
                                "date_format": {"format": "MM/DD/YYYY"},
                                "currency_format": {"iso_code": "USD"},
                            }
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.get_budget_settings", {"budget_id": "last-used"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/last-used/settings"
        assert result["settings"]["currency_format"]["iso_code"] == "USD"


class TestGetBudget:
    def test_with_delta(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "plan": {"id": "b1", "name": "Personal"},
                            "server_knowledge": 12345,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.get_budget",
            {"budget_id": "b1", "last_knowledge_of_server": 1000},
            _credentials(),
        )
        assert result["server_knowledge"] == 12345
        assert result["budget"]["name"] == "Personal"
        assert session.request.call_args.args[1] == f"{YNAB_BASE}/plans/b1"
        params = session.request.call_args.kwargs["params"]
        assert params["last_knowledge_of_server"] == "1000"


# ---- list_accounts / categories / payees -----------------------------------


class TestListAccounts:
    def test_returns_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "accounts": [
                                {
                                    "id": "a1",
                                    "name": "Chase Checking",
                                    "type": "checking",
                                    "on_budget": True,
                                    "closed": False,
                                    "balance": 1234500,
                                    "cleared_balance": 1234500,
                                    "uncleared_balance": 0,
                                    "deleted": False,
                                }
                            ],
                            "server_knowledge": 7,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.list_accounts",
            {"budget_id": "b1", "last_knowledge_of_server": 5},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/plans/b1/accounts")
        assert kwargs["params"] == {"last_knowledge_of_server": "5"}
        assert result["accounts"][0]["balance"] == 1234500
        assert result["server_knowledge"] == 7


class TestGetAccount:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "account": {
                                "id": "a1",
                                "name": "Checking",
                                "balance": 100,
                                "direct_import_linked": True,
                            }
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.get_account", {"budget_id": "b1", "account_id": "a1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/plans/b1/accounts/a1")
        assert result["account"]["direct_import_linked"] is True


class TestCreateAccount:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "data": {"account": {"id": "a9", "name": "Cash", "balance": 0}}
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_account",
            {"budget_id": "b1", "name": "Cash", "type": "cash", "balance": 0},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/accounts")
        assert kwargs["json"] == {
            "account": {"name": "Cash", "type": "cash", "balance": 0}
        }
        assert result["account"]["id"] == "a9"

    def test_create_is_not_retried_on_5xx(self):
        session = fake_session([FakeResponse(503, text="busy")] * 2)
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "ynab.create_account",
                {"budget_id": "b1", "name": "Cash", "type": "cash", "balance": 0},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_balance_must_be_integer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_account",
                {"budget_id": "b1", "name": "Cash", "type": "cash", "balance": "12.5"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestListCategories:
    def test_groups_with_categories(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "category_groups": [
                                {
                                    "id": "g1",
                                    "name": "Bills",
                                    "hidden": False,
                                    "deleted": False,
                                    "categories": [
                                        {
                                            "id": "c1",
                                            "category_group_id": "g1",
                                            "name": "Rent",
                                            "budgeted": 2000000,
                                            "activity": -2000000,
                                            "balance": 0,
                                            "deleted": False,
                                        }
                                    ],
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.list_categories", {"budget_id": "b1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/plans/b1/categories")
        assert kwargs["params"] == {}
        assert result["category_groups"][0]["categories"][0]["name"] == "Rent"


class TestCategoryReads:
    def test_get_category(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "category": {"id": "c1", "name": "Rent", "note": "due 1st"}
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.get_category",
            {"budget_id": "b1", "category_id": "c1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/plans/b1/categories/c1")
        assert result["category"]["note"] == "due 1st"

    def test_get_month_category(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"category": {"id": "c1"}}})]
        )
        _adapter_with(session).execute(
            "ynab.get_month_category",
            {"budget_id": "b1", "month": "2026-04-01", "category_id": "c1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/months/2026-04-01/categories/c1"

    @pytest.mark.parametrize("month", ["../x", "2026-04-15", "2026-04-01\n"])
    def test_bad_month_rejected(self, month):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "ynab.get_month_category",
                {"budget_id": "b1", "month": month, "category_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestCategoryWrites:
    def test_create_category(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "data": {
                            "category": {"id": "c2", "name": "Gym"},
                            "server_knowledge": 9,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_category",
            {
                "budget_id": "b1",
                "name": "Gym",
                "category_group_id": "g1",
                "goal_target": 50000,
                "goal_frequency": "monthly",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/categories")
        assert kwargs["json"] == {
            "category": {
                "name": "Gym",
                "category_group_id": "g1",
                "goal_target": 50000,
                "goal_frequency": "monthly",
            }
        }
        assert result["category"]["id"] == "c2"
        assert result["server_knowledge"] == 9

    def test_create_requires_group(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_category",
                {"budget_id": "b1", "name": "Gym"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_category_remove_goal(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"category": {"id": "c1"}}})]
        )
        _adapter_with(session).execute(
            "ynab.update_category",
            {"budget_id": "b1", "category_id": "c1", "note": "n", "remove_goal": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{YNAB_BASE}/plans/b1/categories/c1")
        assert kwargs["json"] == {"category": {"note": "n", "goal_target": None}}

    def test_update_category_requires_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.update_category",
                {"budget_id": "b1", "category_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_month_category(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "category": {"id": "c1", "budgeted": 250000},
                            "server_knowledge": 3,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.update_month_category",
            {
                "budget_id": "b1",
                "month": "current",
                "category_id": "c1",
                "budgeted": 250000,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"{YNAB_BASE}/plans/b1/months/current/categories/c1"
        assert kwargs["json"] == {"category": {"budgeted": 250000}}
        assert result["category"]["budgeted"] == 250000

    def test_create_category_group(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"data": {"category_group": {"id": "g2", "name": "Fun"}}},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_category_group",
            {"budget_id": "b1", "name": "Fun"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/category_groups")
        assert kwargs["json"] == {"category_group": {"name": "Fun"}}
        assert result["category_group"]["id"] == "g2"

    def test_update_category_group(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"category_group": {"id": "g2"}}})]
        )
        _adapter_with(session).execute(
            "ynab.update_category_group",
            {"budget_id": "b1", "category_group_id": "g2", "name": "Play"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{YNAB_BASE}/plans/b1/category_groups/g2")
        assert kwargs["json"] == {"category_group": {"name": "Play"}}


class TestListPayees:
    def test_returns_payees(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "payees": [
                                {
                                    "id": "p1",
                                    "name": "Whole Foods",
                                    "transfer_account_id": None,
                                    "deleted": False,
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.list_payees",
            {"budget_id": "b1", "last_knowledge_of_server": 9},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/plans/b1/payees")
        assert kwargs["params"] == {"last_knowledge_of_server": "9"}
        assert result["payees"][0]["name"] == "Whole Foods"


class TestPayees:
    def test_get_payee(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": {"payee": {"id": "p1", "name": "WF"}}}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.get_payee", {"budget_id": "b1", "payee_id": "p1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{YNAB_BASE}/plans/b1/payees/p1")
        assert result["payee"]["name"] == "WF"

    def test_create_payee(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "data": {
                            "payee": {"id": "p2", "name": "Gym"},
                            "server_knowledge": 4,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_payee", {"budget_id": "b1", "name": "Gym"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/payees")
        assert kwargs["json"] == {"payee": {"name": "Gym"}}
        assert result == {
            "payee": {
                "id": "p2",
                "name": "Gym",
                "transfer_account_id": None,
                "deleted": None,
            },
            "server_knowledge": 4,
        }

    def test_update_payee(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"payee": {"id": "p2"}}})]
        )
        _adapter_with(session).execute(
            "ynab.update_payee",
            {"budget_id": "b1", "payee_id": "p2", "name": "Gym Co"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{YNAB_BASE}/plans/b1/payees/p2")
        assert kwargs["json"] == {"payee": {"name": "Gym Co"}}

    def test_list_payee_locations_all(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "payee_locations": [
                                {
                                    "id": "l1",
                                    "payee_id": "p1",
                                    "latitude": "40.7",
                                    "longitude": "-74.0",
                                    "deleted": False,
                                }
                            ]
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.list_payee_locations", {"budget_id": "b1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/payee_locations"
        assert result["payee_locations"][0]["latitude"] == "40.7"

    def test_list_payee_locations_by_payee(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"payee_locations": []}})]
        )
        _adapter_with(session).execute(
            "ynab.list_payee_locations",
            {"budget_id": "b1", "payee_id": "p1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/payees/p1/payee_locations"

    def test_get_payee_location(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"payee_location": {"id": "l1"}}})]
        )
        result = _adapter_with(session).execute(
            "ynab.get_payee_location",
            {"budget_id": "b1", "payee_location_id": "l1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/payee_locations/l1"
        assert result["payee_location"]["id"] == "l1"


class TestMonths:
    def test_list_months_with_delta(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "months": [{"month": "2026-04-01", "to_be_budgeted": 1000}],
                            "server_knowledge": 11,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.list_months",
            {"budget_id": "b1", "last_knowledge_of_server": 10},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/months"
        assert kwargs["params"] == {"last_knowledge_of_server": "10"}
        assert result["months"][0]["to_be_budgeted"] == 1000
        assert result["server_knowledge"] == 11

    def test_get_month_with_categories(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "month": {
                                "month": "2026-04-01",
                                "income": 5000000,
                                "categories": [{"id": "c1", "budgeted": 100}],
                            }
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.get_month", {"budget_id": "b1", "month": "2026-04-01"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/months/2026-04-01"
        assert result["month"]["income"] == 5000000
        assert result["month"]["categories"][0]["budgeted"] == 100


class TestMoneyMovements:
    def test_list_all(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "money_movements": [
                                {
                                    "id": "m1",
                                    "from_category_id": "c1",
                                    "to_category_id": "c2",
                                    "amount": 20000,
                                }
                            ],
                            "server_knowledge": 2,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.list_money_movements", {"budget_id": "b1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/money_movements"
        assert result["money_movements"][0]["to_category_id"] == "c2"

    def test_list_by_month(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"money_movement_groups": []}})]
        )
        _adapter_with(session).execute(
            "ynab.list_money_movement_groups",
            {"budget_id": "b1", "month": "current"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/months/current/money_movement_groups"


# ---- list_transactions ------------------------------------------------------


class TestListTransactions:
    def test_default_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "transactions": [
                                {
                                    "id": "t1",
                                    "date": "2026-04-23",
                                    "amount": -12340,
                                    "memo": "lunch",
                                    "cleared": "cleared",
                                    "approved": True,
                                    "account_id": "a1",
                                    "payee_id": "p1",
                                    "category_id": "c1",
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.list_transactions", {"budget_id": "b1"}, _credentials()
        )
        assert result["transactions"][0]["amount"] == -12340
        url = session.request.call_args.args[1]
        assert url == f"{YNAB_BASE}/plans/b1/transactions"

    def test_account_scoped_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"transactions": []}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "ynab.list_transactions",
            {"budget_id": "b1", "account_id": "a1", "since_date": "2026-04-01"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{YNAB_BASE}/plans/b1/accounts/a1/transactions"
        assert session.request.call_args.kwargs["params"]["since_date"] == "2026-04-01"

    def test_month_path_and_until_date(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"transactions": []}})]
        )
        _adapter_with(session).execute(
            "ynab.list_transactions",
            {"budget_id": "b1", "month": "2026-04-01", "until_date": "2026-04-15"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/months/2026-04-01/transactions"
        assert kwargs["params"] == {"until_date": "2026-04-15"}

    def test_month_with_account_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.list_transactions",
                {"budget_id": "b1", "month": "current", "account_id": "a1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_hybrid_and_split_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "transactions": [
                                {
                                    "id": "s1",
                                    "type": "subtransaction",
                                    "parent_transaction_id": "t1",
                                },
                                {
                                    "id": "t2",
                                    "subtransactions": [
                                        {
                                            "id": "st1",
                                            "amount": -100,
                                            "category_id": "c1",
                                        }
                                    ],
                                },
                            ]
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.list_transactions",
            {"budget_id": "b1", "category_id": "c1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "GET",
            f"{YNAB_BASE}/plans/b1/categories/c1/transactions",
        )
        first, second = result["transactions"]
        assert first["parent_transaction_id"] == "t1"
        assert first["subtransactions"] == []
        assert second["subtransactions"][0]["amount"] == -100


# ---- create_transaction -----------------------------------------------------


class TestCreateTransaction:
    def test_minimal(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "transaction": {
                                "id": "newid",
                                "date": "2026-04-23",
                                "amount": -1230,
                                "account_id": "a1",
                            },
                            "duplicate_import_ids": [],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.create_transaction",
            {
                "budget_id": "b1",
                "account_id": "a1",
                "date": "2026-04-23",
                "amount": -1230,
            },
            _credentials(),
        )
        assert result["transaction"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "transaction": {
                "account_id": "a1",
                "date": "2026-04-23",
                "amount": -1230,
            }
        }

    def test_full_payload(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {"transaction": {"id": "x"}, "duplicate_import_ids": []}
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "ynab.create_transaction",
            {
                "budget_id": "b1",
                "account_id": "a1",
                "date": "2026-04-23",
                "amount": -500,
                "payee_name": "Coffee shop",
                "category_id": "c1",
                "memo": "espresso",
                "cleared": "uncleared",
                "approved": True,
                "flag_color": "yellow",
                "import_id": "abc:1",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]["transaction"]
        assert body["payee_name"] == "Coffee shop"
        assert body["import_id"] == "abc:1"
        assert body["flag_color"] == "yellow"

    def test_split(self):
        session = fake_session(
            [FakeResponse(201, json_body={"data": {"transaction": {"id": "x"}}})]
        )
        _adapter_with(session).execute(
            "ynab.create_transaction",
            {
                "budget_id": "b1",
                "account_id": "a1",
                "date": "2026-04-23",
                "amount": -3000,
                "category_id": None,
                "subtransactions": [
                    {"amount": -1000, "category_id": "c1", "extra": "dropped"},
                    {"amount": -2000, "category_id": "c2", "memo": "m"},
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]["transaction"]
        assert body["category_id"] is None
        assert body["subtransactions"] == [
            {"amount": -1000, "category_id": "c1"},
            {"amount": -2000, "category_id": "c2", "memo": "m"},
        ]

    def test_split_requires_integer_amounts(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_transaction",
                {
                    "budget_id": "b1",
                    "account_id": "a1",
                    "date": "2026-04-23",
                    "amount": -3000,
                    "subtransactions": [{"category_id": "c1"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_transaction",
                {"budget_id": "b1", "account_id": "a1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_without_import_id_is_not_retried(self):
        session = fake_session([FakeResponse(502, text="bad gateway")] * 2)
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "ynab.create_transaction",
                {
                    "budget_id": "b1",
                    "account_id": "a1",
                    "date": "2026-04-23",
                    "amount": -1,
                },
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_with_import_id_is_retried(self):
        session = fake_session(
            [
                FakeResponse(502, text="bad gateway"),
                FakeResponse(201, json_body={"data": {"transaction": {"id": "x"}}}),
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_transaction",
            {
                "budget_id": "b1",
                "account_id": "a1",
                "date": "2026-04-23",
                "amount": -1,
                "import_id": "k1",
            },
            _credentials(),
        )
        assert session.request.call_count == 2
        assert result["transaction"]["id"] == "x"


class TestBulkTransactions:
    def test_create_many(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "data": {
                            "transaction_ids": ["n1"],
                            "transactions": [{"id": "n1", "amount": -10}],
                            "duplicate_import_ids": ["dup:1"],
                            "server_knowledge": 20,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_transactions",
            {
                "budget_id": "b1",
                "transactions": [
                    {
                        "account_id": "a1",
                        "date": "2026-04-01",
                        "amount": -10,
                        "import_id": "new:1",
                    },
                    {
                        "account_id": "a1",
                        "date": "2026-04-01",
                        "amount": -20,
                        "import_id": "dup:1",
                    },
                ],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/transactions")
        assert [t["import_id"] for t in kwargs["json"]["transactions"]] == [
            "new:1",
            "dup:1",
        ]
        assert result["transaction_ids"] == ["n1"]
        assert result["duplicate_import_ids"] == ["dup:1"]
        assert result["server_knowledge"] == 20

    def test_create_many_without_import_ids_is_not_retried(self):
        session = fake_session([FakeResponse(504, text="timeout")] * 2)
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "ynab.create_transactions",
                {
                    "budget_id": "b1",
                    "transactions": [
                        {"account_id": "a1", "date": "2026-04-01", "amount": -10},
                    ],
                },
                _credentials(),
            )
        assert session.request.call_count == 1

    def test_create_many_validates_each(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_transactions",
                {"budget_id": "b1", "transactions": [{"account_id": "a1"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_many_requires_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_transactions",
                {"budget_id": "b1", "transactions": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_many(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "transaction_ids": ["t1", "t2"],
                            "transactions": [{"id": "t1"}, {"id": "t2"}],
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.update_transactions",
            {
                "budget_id": "b1",
                "transactions": [
                    {"id": "t1", "approved": True},
                    {"import_id": "YNAB:-100:2026-04-01:1", "memo": "x"},
                ],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{YNAB_BASE}/plans/b1/transactions")
        assert kwargs["json"] == {
            "transactions": [
                {"id": "t1", "approved": True},
                {"import_id": "YNAB:-100:2026-04-01:1", "memo": "x"},
            ]
        }
        assert result["transaction_ids"] == ["t1", "t2"]

    def test_update_many_needs_one_identifier(self):
        adapter = _adapter_with(fake_session([]))
        for item in ({"memo": "x"}, {"id": "t1", "import_id": "i1", "memo": "x"}):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "ynab.update_transactions",
                    {"budget_id": "b1", "transactions": [item]},
                    _credentials(),
                )
            assert exc.value.code == BAD_REQUEST

    def test_import(self):
        session = fake_session(
            [FakeResponse(201, json_body={"data": {"transaction_ids": ["i1", "i2"]}})]
        )
        result = _adapter_with(session).execute(
            "ynab.import_transactions", {"budget_id": "b1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/transactions/import")
        assert "json" not in kwargs
        assert result == {"transaction_ids": ["i1", "i2"]}


# ---- update / delete --------------------------------------------------------


class TestUpdate:
    def test_partial(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"transaction": {"id": "t1"}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "ynab.update_transaction",
            {
                "budget_id": "b1",
                "transaction_id": "t1",
                "memo": "updated",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{YNAB_BASE}/plans/b1/transactions/t1")
        assert kwargs["json"] == {"transaction": {"memo": "updated"}}

    def test_clears_flag_and_memo(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"transaction": {"id": "t1"}}})]
        )
        _adapter_with(session).execute(
            "ynab.update_transaction",
            {"budget_id": "b1", "transaction_id": "t1", "flag_color": "", "memo": None},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"transaction": {"flag_color": "", "memo": None}}

    def test_import_id_rejected(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "ynab.update_transaction",
                {"budget_id": "b1", "transaction_id": "t1", "import_id": "k2"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.update_transaction",
                {"budget_id": "b1", "transaction_id": "t1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDelete:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ynab.delete_transaction",
            {"budget_id": "b1", "transaction_id": "t1"},
            _credentials(),
        )
        assert result == {"deleted": True, "transaction_id": "t1"}
        assert session.request.call_args.args[0] == "DELETE"
        assert (
            session.request.call_args.args[1] == f"{YNAB_BASE}/plans/b1/transactions/t1"
        )

    def test_path_segments_are_escaped(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "ynab.delete_transaction",
            {"budget_id": "b1", "transaction_id": "../../user?x=1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{YNAB_BASE}/plans/b1/transactions/..%2F..%2Fuser%3Fx%3D1"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.delete_transaction",
                {"budget_id": "..", "transaction_id": "t1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- scheduled transactions -------------------------------------------------


class TestScheduledTransactions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "scheduled_transactions": [
                                {
                                    "id": "s1",
                                    "date_next": "2026-05-01",
                                    "frequency": "monthly",
                                    "amount": -2000000,
                                }
                            ],
                            "server_knowledge": 5,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.list_scheduled_transactions", {"budget_id": "b1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/scheduled_transactions"
        assert result["scheduled_transactions"][0]["frequency"] == "monthly"
        assert result["server_knowledge"] == 5

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": {"scheduled_transaction": {"id": "s1"}}},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.get_scheduled_transaction",
            {"budget_id": "b1", "scheduled_transaction_id": "s1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{YNAB_BASE}/plans/b1/scheduled_transactions/s1"
        assert result["scheduled_transaction"]["id"] == "s1"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "data": {
                            "scheduled_transaction": {
                                "id": "s2",
                                "frequency": "monthly",
                            }
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.create_scheduled_transaction",
            {
                "budget_id": "b1",
                "account_id": "a1",
                "date": "2026-05-01",
                "amount": -2000000,
                "payee_name": "Landlord",
                "frequency": "monthly",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{YNAB_BASE}/plans/b1/scheduled_transactions")
        assert kwargs["json"] == {
            "scheduled_transaction": {
                "account_id": "a1",
                "date": "2026-05-01",
                "amount": -2000000,
                "payee_name": "Landlord",
                "frequency": "monthly",
            }
        }
        assert result["scheduled_transaction"]["id"] == "s2"

    def test_create_requires_date(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ynab.create_scheduled_transaction",
                {"budget_id": "b1", "account_id": "a1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": {"scheduled_transaction": {"id": "s1"}}}
                )
            ]
        )
        _adapter_with(session).execute(
            "ynab.update_scheduled_transaction",
            {
                "budget_id": "b1",
                "scheduled_transaction_id": "s1",
                "account_id": "a1",
                "date": "2026-06-01",
                "memo": "rent",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "PUT",
            f"{YNAB_BASE}/plans/b1/scheduled_transactions/s1",
        )
        assert kwargs["json"] == {
            "scheduled_transaction": {
                "account_id": "a1",
                "date": "2026-06-01",
                "memo": "rent",
            }
        }

    def test_delete(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": {"scheduled_transaction": {"id": "s1"}}}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "ynab.delete_scheduled_transaction",
            {"budget_id": "b1", "scheduled_transaction_id": "s1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "DELETE",
            f"{YNAB_BASE}/plans/b1/scheduled_transactions/s1",
        )
        assert result == {"deleted": True, "scheduled_transaction_id": "s1"}


# ---- Auth -------------------------------------------------------------------


class TestAuth:
    def test_missing_access_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ynab.list_budgets", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_404_propagates(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ynab.get_budget", {"budget_id": "x"}, _credentials())
        assert exc.value.code == NOT_FOUND
