"""Tests for the Splitwise adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, SplitwiseAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> SplitwiseAdapter:
    adapter = SplitwiseAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


# ---- Auth -------------------------------------------------------------------


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("splitwise.get_current_user", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_bearer_header(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 1}})])
        adapter = _adapter_with(session)
        adapter.execute("splitwise.get_current_user", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        assert headers["Accept"] == "application/json"


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 1}})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "splitwise.get_current_user"
        session.request.assert_called_once()
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/get_current_user",
        )

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "splitwise.get_current_user"
        )
        assert not cap.get("destructive")


# ---- Identity / reference --------------------------------------------------


class TestIdentity:
    def test_get_current_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {
                            "id": 42,
                            "first_name": "Mads",
                            "email": "m@example.com",
                            "default_currency": "USD",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.get_current_user", {}, _credentials())
        assert result["user"]["id"] == 42
        url = session.request.call_args.args[1]
        assert url.endswith("/get_current_user")

    def test_list_categories_flattened(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "categories": [
                            {
                                "id": 1,
                                "name": "Food and drink",
                                "icon": "food.png",
                                "subcategories": [
                                    {"id": 11, "name": "Groceries", "icon": "g.png"},
                                    {
                                        "id": 12,
                                        "name": "Dining out",
                                        "icon": "d.png",
                                    },
                                ],
                            },
                            {
                                "id": 2,
                                "name": "Utilities",
                                "subcategories": [],
                            },
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.list_categories", {}, _credentials())
        names = [c["name"] for c in result["categories"]]
        assert "Food and drink" in names
        assert "Food and drink / Groceries" in names
        assert "Food and drink / Dining out" in names
        assert "Utilities" in names

    def test_list_currencies(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "currencies": [
                            {"currency_code": "USD", "unit": "$"},
                            {"currency_code": "EUR", "unit": "€"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.list_currencies", {}, _credentials())
        assert result["currencies"][0]["currency_code"] == "USD"


class TestUsers:
    def test_get_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"user": {"id": 7, "first_name": "Alex"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.get_user", {"user_id": 7}, _credentials())
        assert result["user"]["first_name"] == "Alex"
        assert session.request.call_args.args[0] == "GET"
        assert session.request.call_args.args[1].endswith("/get_user/7")

    def test_update_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"user": {"id": 42, "first_name": "M"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.update_user",
            {"user_id": 42, "first_name": "M", "locale": "en"},
            _credentials(),
        )
        assert result["user"]["id"] == 42
        assert result["errors"] == {}
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1].endswith("/update_user/42")
        assert session.request.call_args.kwargs["json"] == {
            "first_name": "M",
            "locale": "en",
        }

    def test_update_user_unwrapped_response(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 42, "first_name": "M"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.update_user",
            {"user_id": 42, "first_name": "M"},
            _credentials(),
        )
        assert result["user"] == {"id": 42, "first_name": "M"}

    def test_update_user_null_user_with_errors(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"user": None, "errors": {"base": ["Email taken"]}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.update_user",
            {"user_id": 42, "email": "x@example.com"},
            _credentials(),
        )
        assert result == {"user": {}, "errors": {"base": ["Email taken"]}}

    def test_update_user_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("splitwise.update_user", {"user_id": 42}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_user_ignores_password(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 42}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "splitwise.update_user",
            {"user_id": 42, "last_name": "L", "password": "hunter2"},
            _credentials(),
        )
        assert "password" not in session.request.call_args.kwargs["json"]


# ---- Groups -----------------------------------------------------------------


class TestGroups:
    def test_list_groups(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "groups": [
                            {
                                "id": 1,
                                "name": "Apartment 4B",
                                "group_type": "apartment",
                            },
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.list_groups", {}, _credentials())
        assert result["groups"][0]["name"] == "Apartment 4B"

    def test_get_group(self):
        session = fake_session(
            [FakeResponse(200, json_body={"group": {"id": 1, "name": "G"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.get_group", {"group_id": 1}, _credentials())
        assert result["group"]["id"] == 1
        url = session.request.call_args.args[1]
        assert url.endswith("/get_group/1")

    def test_create_group(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"group": {"id": 99, "name": "Trip"}, "errors": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.create_group",
            {"name": "Trip", "group_type": "trip", "simplify_by_default": True},
            _credentials(),
        )
        assert result["group"]["id"] == 99
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "Trip"
        assert body["group_type"] == "trip"
        assert body["simplify_by_default"] is True

    def test_create_group_flattens_users(self):
        session = fake_session(
            [FakeResponse(200, json_body={"group": {"id": 99}, "errors": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "splitwise.create_group",
            {
                "name": "Trip",
                "users": [
                    {"first_name": "Alan", "last_name": "T", "email": "a@example.org"},
                    {"user_id": 5823, "paid_share": "1.00"},
                ],
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "name": "Trip",
            "users__0__first_name": "Alan",
            "users__0__last_name": "T",
            "users__0__email": "a@example.org",
            "users__1__user_id": 5823,
        }

    def test_create_group_user_needs_id_or_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.create_group",
                {"name": "Trip", "users": [{"first_name": "Alan"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_group_confirmed(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "errors": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.delete_group",
            {"group_id": 1},
            _credentials(),
        )
        assert result["success"] is True
        url = session.request.call_args.args[1]
        assert url.endswith("/delete_group/1")

    def test_undelete_group(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.undelete_group", {"group_id": 3}, _credentials()
        )
        assert result == {"success": True, "errors": {}}
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1].endswith("/undelete_group/3")
        assert session.request.call_args.kwargs["json"] == {}

    def test_undelete_group_failure_errors_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": False,
                        "errors": [
                            "You do not have permission to undelete this group."
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.undelete_group", {"group_id": 3}, _credentials()
        )
        assert result == {
            "success": False,
            "errors": {"base": ["You do not have permission to undelete this group."]},
        }

    def test_add_user_to_group_needs_user_or_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.add_user_to_group", {"group_id": 1}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_user_to_group_by_email(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"success": True, "user": {"id": 5}, "errors": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.add_user_to_group",
            {"group_id": 1, "email": "a@b.co", "first_name": "A"},
            _credentials(),
        )
        assert result["success"] is True
        body = session.request.call_args.kwargs["json"]
        assert body == {"group_id": 1, "first_name": "A", "email": "a@b.co"}


# ---- Friends ----------------------------------------------------------------


class TestFriends:
    def test_list_friends(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "friends": [
                            {"id": 7, "first_name": "Alex", "balance": []},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("splitwise.list_friends", {}, _credentials())
        assert result["friends"][0]["first_name"] == "Alex"

    def test_get_friend(self):
        session = fake_session([FakeResponse(200, json_body={"friend": {"id": 7}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.get_friend", {"friend_id": 7}, _credentials()
        )
        assert result["friend"]["id"] == 7

    def test_create_friend(self):
        session = fake_session(
            [FakeResponse(200, json_body={"friend": {"id": 8, "first_name": "Sam"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.create_friend",
            {"email": "sam@example.com", "first_name": "Sam"},
            _credentials(),
        )
        assert result["friend"]["id"] == 8
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1].endswith("/create_friend")
        assert session.request.call_args.kwargs["json"] == {
            "user_email": "sam@example.com",
            "user_first_name": "Sam",
        }

    def test_create_friend_requires_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.create_friend", {"first_name": "Sam"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_friends_flattens_users(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"users": [{"id": 8}, {"id": 9}], "errors": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.create_friends",
            {
                "users": [
                    {"email": "a@example.com", "first_name": "A"},
                    {"email": "b@example.com", "last_name": "B"},
                ]
            },
            _credentials(),
        )
        assert [u["id"] for u in result["users"]] == [8, 9]
        assert session.request.call_args.args[1].endswith("/create_friends")
        assert session.request.call_args.kwargs["json"] == {
            "users__0__first_name": "A",
            "users__0__email": "a@example.com",
            "users__1__last_name": "B",
            "users__1__email": "b@example.com",
        }

    def test_create_friends_rejects_missing_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.create_friends",
                {"users": [{"first_name": "A"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_friends_rejects_empty_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("splitwise.create_friends", {"users": []}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_delete_friend(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "errors": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.delete_friend", {"friend_id": 7}, _credentials()
        )
        assert result["success"] is True
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1].endswith("/delete_friend/7")
        assert session.request.call_args.kwargs["json"] == {}


# ---- Expenses ---------------------------------------------------------------


class TestExpenses:
    def test_list_expenses_filters(self):
        session = fake_session([FakeResponse(200, json_body={"expenses": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "splitwise.list_expenses",
            {
                "group_id": 1,
                "dated_after": "2026-01-01T00:00:00Z",
                "limit": 50,
                "offset": 100,
            },
            _credentials(),
        )
        query = session.request.call_args.kwargs["params"]
        assert query["group_id"] == "1"
        assert query["limit"] == "50"
        assert query["offset"] == "100"
        assert query["dated_after"] == "2026-01-01T00:00:00Z"

    def test_list_expenses_limit_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"expenses": []})])
        adapter = _adapter_with(session)
        adapter.execute("splitwise.list_expenses", {"limit": 5000}, _credentials())
        assert session.request.call_args.kwargs["params"]["limit"] == "100"

    def test_get_expense(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"expense": {"id": 10, "cost": "23.45"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.get_expense", {"expense_id": 10}, _credentials()
        )
        assert result["expense"]["cost"] == "23.45"

    def test_create_expense_split_equally(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "expenses": [{"id": 50, "cost": "30.00"}],
                        "errors": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.create_expense",
            {
                "cost": "30.00",
                "description": "Pizza",
                "group_id": 1,
                "split_equally": True,
                "currency_code": "USD",
            },
            _credentials(),
        )
        assert result["expenses"][0]["id"] == 50
        body = session.request.call_args.kwargs["json"]
        assert body["cost"] == "30.00"
        assert body["split_equally"] is True
        assert body["group_id"] == 1
        assert body["currency_code"] == "USD"

    def test_create_expense_split_equally_requires_group(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.create_expense",
                {
                    "cost": "10.00",
                    "description": "Coffee",
                    "split_equally": True,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_expense_custom_split(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"expenses": [{"id": 51}], "errors": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "splitwise.create_expense",
            {
                "cost": "20.00",
                "description": "Lunch",
                "users": [
                    {"user_id": 1, "paid_share": "20.00", "owed_share": "10.00"},
                    {"user_id": 2, "paid_share": "0.00", "owed_share": "10.00"},
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["users"][0]["paid_share"] == "20.00"
        assert body["group_id"] == 0  # default for non-group expense

    def test_create_expense_unbalanced_shares_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.create_expense",
                {
                    "cost": "20.00",
                    "description": "Lunch",
                    "users": [
                        {"user_id": 1, "paid_share": "20.00", "owed_share": "5.00"},
                        {"user_id": 2, "paid_share": "0.00", "owed_share": "10.00"},
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_expense_requires_split_or_users(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.create_expense",
                {"cost": "10.00", "description": "X"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_expense_partial(self):
        session = fake_session(
            [FakeResponse(200, json_body={"expenses": [{"id": 50}], "errors": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "splitwise.update_expense",
            {"expense_id": 50, "description": "Updated"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["description"] == "Updated"
        # Partial update: no cost, no users, no enforced group_id default.
        assert "cost" not in body
        assert "group_id" not in body
        url = session.request.call_args.args[1]
        assert url.endswith("/update_expense/50")

    def test_delete_expense_confirmed(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "errors": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.delete_expense",
            {"expense_id": 50},
            _credentials(),
        )
        assert result["success"] is True

    def test_undelete_expense(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "errors": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.undelete_expense",
            {"expense_id": 50},
            _credentials(),
        )
        assert result["success"] is True


# ---- record_payment wrapper -------------------------------------------------


class TestRecordPayment:
    def test_builds_payment_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"expenses": [{"id": 99, "payment": True}], "errors": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.record_payment",
            {
                "from_user_id": 1,
                "to_user_id": 2,
                "cost": "50.00",
                "group_id": 7,
            },
            _credentials(),
        )
        assert result["expenses"][0]["id"] == 99
        body = session.request.call_args.kwargs["json"]
        assert body["payment"] is True
        assert body["cost"] == "50.00"
        assert body["currency_code"] == "USD"
        assert body["group_id"] == 7
        assert body["users"][0] == {
            "user_id": 1,
            "paid_share": "50.00",
            "owed_share": "0.00",
        }
        assert body["users"][1] == {
            "user_id": 2,
            "paid_share": "0.00",
            "owed_share": "50.00",
        }

    def test_rejects_same_payer_payee(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "splitwise.record_payment",
                {"from_user_id": 1, "to_user_id": 1, "cost": "10.00"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- Comments / notifications ----------------------------------------------


class TestComments:
    def test_list_comments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"comments": [{"id": 1, "content": "thx"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.list_comments", {"expense_id": 10}, _credentials()
        )
        assert result["comments"][0]["content"] == "thx"
        params = session.request.call_args.kwargs["params"]
        assert params["expense_id"] == "10"

    def test_create_comment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"comment": {"id": 2, "content": "noted"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.create_comment",
            {"expense_id": 10, "content": "noted"},
            _credentials(),
        )
        assert result["comment"]["id"] == 2
        body = session.request.call_args.kwargs["json"]
        assert body == {"expense_id": 10, "content": "noted"}

    def test_delete_comment(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"comment": {"id": 2, "deleted_at": "2026-05-01"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.delete_comment", {"comment_id": 2}, _credentials()
        )
        assert result["comment"]["deleted_at"] == "2026-05-01"
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1].endswith("/delete_comment/2")
        assert session.request.call_args.kwargs["json"] == {}


class TestNotifications:
    def test_get_notifications(self):
        session = fake_session(
            [FakeResponse(200, json_body={"notifications": [{"id": 1}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "splitwise.get_notifications",
            {"updated_after": "2026-05-01T00:00:00Z", "limit": 5},
            _credentials(),
        )
        assert result["notifications"][0]["id"] == 1
        params = session.request.call_args.kwargs["params"]
        assert params["updated_after"] == "2026-05-01T00:00:00Z"
        assert params["limit"] == "5"


class TestCapabilityDeclarations:
    def test_every_capability_in_scope_option(self):
        from capabilities import _SCOPE_OPTIONS, CAPABILITIES

        listed = {c for opt in _SCOPE_OPTIONS for c in opt["capabilities"]}
        declared = {c["capability_id"] for c in CAPABILITIES}
        assert declared == listed

    def test_every_capability_has_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in str(exc.value)


class TestUnknownCapability:
    def test_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("splitwise.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST
