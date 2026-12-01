"""Tests for the Monday.com adapter."""

import functools
import json
import pathlib

import pytest
from graphql import build_schema, parse, validate
from graphql.execution.values import get_variable_values

from adapter import API_VERSION, MondayAdapter
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session


CREDS = {"access_token": "test-token", "token_type": "Bearer"}

SCHEMA_PATH = pathlib.Path(__file__).parent / "schema" / f"monday-{API_VERSION}.graphql"


@functools.cache
def _monday_schema():
    return build_schema(SCHEMA_PATH.read_text())


def _assert_valid_operation(query, variables):
    schema = _monday_schema()
    document = parse(query)
    errors = [e.message for e in validate(schema, document)]
    assert not errors, errors
    operation = document.definitions[0]
    coerced = get_variable_values(
        schema, operation.variable_definitions or [], variables or {}
    )
    assert not isinstance(coerced, list), [e.message for e in coerced]


@pytest.fixture(autouse=True)
def validate_against_monday_schema(monkeypatch):
    original = MondayAdapter._graphql

    def checked(self, query, credentials, variables=None, idempotency_key=None):
        _assert_valid_operation(query, variables)
        return original(self, query, credentials, variables, idempotency_key)

    monkeypatch.setattr(MondayAdapter, "_graphql", checked)


def _adapter_with(session) -> MondayAdapter:
    adapter = MondayAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="",
        session=bound,
        max_retries=0,
        backoff_base=0,
        backoff_max=0,
    )
    return adapter


class TestGraphQLErrors:
    def test_401_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(401, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_boards", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_raises_rate_limited(self):
        adapter = _adapter_with(fake_session([FakeResponse(429, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_boards", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream_error(self):
        adapter = _adapter_with(fake_session([FakeResponse(500, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_boards", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_graphql_error_raises_upstream(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"errors": [{"message": "Some GraphQL error"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_boards", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_graphql_not_found_error(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"errors": [{"message": "Resource not found"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_boards", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListBoards:
    def test_returns_boards(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "boards": [
                                {
                                    "id": "123",
                                    "name": "My Board",
                                    "description": "A test board",
                                    "board_kind": "public",
                                    "state": "active",
                                    "columns": [
                                        {
                                            "id": "status",
                                            "title": "Status",
                                            "type": "color",
                                        }
                                    ],
                                    "groups": [
                                        {"id": "new_group", "title": "New Group"}
                                    ],
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_boards", {"limit": 10}, CREDS)
        assert len(result["boards"]) == 1
        assert result["boards"][0]["name"] == "My Board"
        assert result["boards"][0]["id"] == "123"


class TestGetBoard:
    def test_returns_board_details(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "boards": [
                                {
                                    "id": "456",
                                    "name": "Sprint Board",
                                    "description": "Sprint tracking",
                                    "board_kind": "public",
                                    "state": "active",
                                    "columns": [],
                                    "groups": [],
                                    "owners": [
                                        {
                                            "id": "1",
                                            "name": "Admin",
                                            "email": "admin@example.com",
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
        result = adapter.execute("monday.get_board", {"board_id": "456"}, CREDS)
        assert result["board"]["name"] == "Sprint Board"

    def test_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"boards": []}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.get_board", {"board_id": "999"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_missing_board_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.get_board", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListItems:
    def test_returns_items(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "boards": [
                                {
                                    "items_page": {
                                        "items": [
                                            {
                                                "id": "item1",
                                                "name": "Fix bug",
                                                "state": "active",
                                                "group": {
                                                    "id": "g1",
                                                    "title": "To Do",
                                                },
                                                "column_values": [
                                                    {
                                                        "id": "status",
                                                        "text": "Working",
                                                        "value": None,
                                                        "type": "color",
                                                    }
                                                ],
                                                "created_at": "2026-01-01T00:00:00Z",
                                                "updated_at": "2026-01-02T00:00:00Z",
                                            }
                                        ]
                                    }
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.list_items", {"board_id": "123", "limit": 10}, CREDS
        )
        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "Fix bug"


class TestCreateItem:
    def test_creates_item(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "create_item": {
                                "id": "new1",
                                "name": "New Task",
                                "created_at": "2026-03-29T00:00:00Z",
                                "column_values": [],
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_item",
            {"board_id": "123", "item_name": "New Task"},
            CREDS,
        )
        assert result["item"]["id"] == "new1"
        assert result["item"]["name"] == "New Task"

    def test_creates_item_with_column_values(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "create_item": {
                                "id": "new2",
                                "name": "Task with values",
                                "created_at": "2026-03-29T00:00:00Z",
                                "column_values": [],
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_item",
            {
                "board_id": "123",
                "item_name": "Task with values",
                "column_values": {"status": {"label": "Done"}},
                "group_id": "g1",
            },
            CREDS,
        )
        assert result["item"]["id"] == "new2"

        call_body = session.request.call_args[1]["json"]
        variables = call_body["variables"]
        assert variables["group_id"] == "g1"
        assert json.loads(variables["column_values"]) == {"status": {"label": "Done"}}

    def test_missing_required_params(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.create_item", {"board_id": "123"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateItem:
    def test_updates_item(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "change_multiple_column_values": {
                                "id": "item1",
                                "name": "Updated Task",
                                "column_values": [
                                    {
                                        "id": "status",
                                        "text": "Done",
                                        "value": None,
                                        "type": "color",
                                    }
                                ],
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.update_item",
            {
                "board_id": "123",
                "item_id": "item1",
                "column_values": {"status": {"label": "Done"}},
            },
            CREDS,
        )
        assert result["item"]["name"] == "Updated Task"


class TestDeleteItem:
    def test_deletes_item(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"delete_item": {"id": "item1"}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.delete_item", {"item_id": "item1"}, CREDS)
        assert result["deleted_item_id"] == "item1"

    def test_missing_item_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.delete_item", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListUpdates:
    def test_returns_updates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "items": [
                                {
                                    "updates": [
                                        {
                                            "id": "u1",
                                            "body": "<p>Looking good</p>",
                                            "text_body": "Looking good",
                                            "created_at": "2026-03-28T00:00:00Z",
                                            "creator": {
                                                "id": "1",
                                                "name": "User",
                                                "email": "user@example.com",
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_updates", {"item_id": "item1"}, CREDS)
        assert len(result["updates"]) == 1
        assert result["updates"][0]["text_body"] == "Looking good"


class TestCreateUpdate:
    def test_creates_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "create_update": {
                                "id": "u2",
                                "body": "New comment",
                                "created_at": "2026-03-29T00:00:00Z",
                                "creator": {"id": "1", "name": "Bot"},
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_update",
            {"item_id": "item1", "body": "New comment"},
            CREDS,
        )
        assert result["update"]["id"] == "u2"

    def test_missing_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.create_update", {"item_id": "item1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPriorityLabel:
    """Monday has no top-level priority field; priority is just one of many
    status-style columns whose ids and labels are defined per board. We probe
    `column_values` for a column whose id is/contains ``priority`` and map
    the recognised labels to the canonical set."""

    @pytest.mark.parametrize(
        "native,expected",
        [
            ("Critical", "urgent"),
            ("Urgent", "urgent"),
            ("High", "high"),
            ("Medium", "normal"),
            ("Normal", "normal"),
            ("Low", "low"),
            ("None", "none"),
            ("", "none"),
            ("Blocker", None),  # non-standard label
            (None, None),
        ],
    )
    def test_label_priority(self, native, expected):
        from adapter import _label_priority

        assert _label_priority(native) == expected

    def test_get_item_attaches_label_from_priority_column(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "items": [
                                {
                                    "id": "i1",
                                    "name": "Ship",
                                    "column_values": [
                                        {
                                            "id": "priority",
                                            "type": "color",
                                            "text": "High",
                                            "value": '{"index":2}',
                                        },
                                        {
                                            "id": "status",
                                            "type": "color",
                                            "text": "Working on it",
                                        },
                                    ],
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.get_item", {"item_id": "i1"}, CREDS)
        assert result["item"]["priority_label"] == "high"

    def test_get_item_no_priority_column_no_label(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "items": [
                                {
                                    "id": "i1",
                                    "column_values": [
                                        {
                                            "id": "status",
                                            "type": "color",
                                            "text": "Done",
                                        },
                                    ],
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.get_item", {"item_id": "i1"}, CREDS)
        assert "priority_label" not in result["item"]

    def test_get_item_unknown_label_no_priority_label(self):
        """A board with a priority column but a non-standard label leaves
        ``priority_label`` off — the raw column is still in
        ``column_values``."""
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "items": [
                                {
                                    "id": "i1",
                                    "column_values": [
                                        {
                                            "id": "priority",
                                            "type": "color",
                                            "text": "Blocker",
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
        result = adapter.execute("monday.get_item", {"item_id": "i1"}, CREDS)
        assert "priority_label" not in result["item"]

    def test_list_items_labels_each(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "boards": [
                                {
                                    "items_page": {
                                        "items": [
                                            {
                                                "id": "i1",
                                                "column_values": [
                                                    {
                                                        "id": "priority",
                                                        "type": "color",
                                                        "text": "Critical",
                                                    }
                                                ],
                                            },
                                            {
                                                "id": "i2",
                                                "column_values": [
                                                    {
                                                        "id": "priority_1",
                                                        "type": "color",
                                                        "text": "Low",
                                                    }
                                                ],
                                            },
                                        ]
                                    }
                                }
                            ]
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_items", {"board_id": "b1"}, CREDS)
        assert result["items"][0]["priority_label"] == "urgent"
        assert result["items"][1]["priority_label"] == "low"


def _gql_ok(data: dict) -> FakeResponse:
    return FakeResponse(200, json_body={"data": data})


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([_gql_ok({"me": {"id": "u1", "name": "Anna"}})])
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "monday.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == "https://api.monday.com/v2"
        assert "me {" in call.kwargs["json"]["query"]

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "monday.get_me")
        assert not cap.get("destructive")


class TestSelfAndDirectory:
    def test_get_me(self):
        session = fake_session([_gql_ok({"me": {"id": "u1", "name": "Anna"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.get_me", {}, CREDS)
        assert result["user"]["name"] == "Anna"

    def test_list_users(self):
        session = fake_session([_gql_ok({"users": [{"id": "u1", "name": "Anna"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_users", {}, CREDS)
        assert result["users"][0]["id"] == "u1"

    def test_get_me_derives_legacy_flags(self):
        result, session = _run(
            "monday.get_me",
            {},
            {"me": {"id": "u1", "status": "ACTIVE", "user_config": {"kind": "admin"}}},
        )
        _, _, body, _ = _sent(session)
        assert "is_admin" not in body["query"]
        assert "user_config { kind }" in body["query"]
        assert result["user"]["is_admin"] is True
        assert result["user"]["enabled"] is True

    def test_list_users_derives_legacy_flags(self):
        result, session = _run(
            "monday.list_users",
            {"ids": [1]},
            {
                "users": [
                    {"id": "1", "status": "INACTIVE", "user_config": {"kind": "guest"}}
                ]
            },
        )
        _, _, body, _ = _sent(session)
        assert " enabled" not in body["query"]
        assert result["users"][0]["enabled"] is False
        assert result["users"][0]["is_admin"] is False

    def test_list_teams(self):
        session = fake_session([_gql_ok({"teams": [{"id": "t1", "name": "Eng"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_teams", {}, CREDS)
        assert result["teams"][0]["name"] == "Eng"

    def test_list_workspaces(self):
        session = fake_session(
            [_gql_ok({"workspaces": [{"id": "w1", "name": "Main"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_workspaces", {}, CREDS)
        assert result["workspaces"][0]["id"] == "w1"


class TestBoardWrites:
    def test_create_board(self):
        session = fake_session([_gql_ok({"create_board": {"id": "b1", "name": "B"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_board",
            {"board_name": "B", "board_kind": "public"},
            CREDS,
        )
        assert result["board"]["id"] == "b1"

    def test_create_board_missing_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.create_board", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_archive_board(self):
        session = fake_session([_gql_ok({"archive_board": {"id": "b1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.archive_board", {"board_id": "b1"}, CREDS)
        assert result["archived_board_id"] == "b1"

    def test_duplicate_board(self):
        session = fake_session(
            [_gql_ok({"duplicate_board": {"board": {"id": "b2", "name": "B copy"}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.duplicate_board", {"board_id": "b1"}, CREDS)
        assert result["board"]["id"] == "b2"


class TestColumnsAndGroups:
    def test_list_columns(self):
        session = fake_session(
            [_gql_ok({"boards": [{"columns": [{"id": "c1", "title": "Status"}]}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_columns", {"board_id": "b1"}, CREDS)
        assert result["columns"][0]["id"] == "c1"

    def test_create_column(self):
        session = fake_session(
            [
                _gql_ok(
                    {"create_column": {"id": "c1", "title": "Status", "type": "status"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_column",
            {"board_id": "b1", "title": "Status", "column_type": "status"},
            CREDS,
        )
        assert result["column"]["id"] == "c1"

    def test_list_groups(self):
        session = fake_session(
            [_gql_ok({"boards": [{"groups": [{"id": "g1", "title": "Backlog"}]}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_groups", {"board_id": "b1"}, CREDS)
        assert result["groups"][0]["title"] == "Backlog"

    def test_create_group(self):
        session = fake_session(
            [_gql_ok({"create_group": {"id": "g1", "title": "New"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_group",
            {"board_id": "b1", "group_name": "New"},
            CREDS,
        )
        assert result["group"]["id"] == "g1"

    def test_delete_group(self):
        session = fake_session([_gql_ok({"delete_group": {"id": "g1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.delete_group",
            {"board_id": "b1", "group_id": "g1"},
            CREDS,
        )
        assert result["deleted_group_id"] == "g1"

    def test_duplicate_group(self):
        session = fake_session(
            [_gql_ok({"duplicate_group": {"id": "g2", "title": "Copy"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.duplicate_group",
            {"board_id": "b1", "group_id": "g1", "add_to_top": True},
            CREDS,
        )
        assert result["group"]["id"] == "g2"


class TestItemsExtra:
    def test_list_items_by_column_values(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "items_page_by_column_values": {
                            "items": [{"id": "i1", "name": "X"}]
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.list_items_by_column_values",
            {"board_id": "b1", "column_id": "status", "column_value": "Done"},
            CREDS,
        )
        assert result["items"][0]["id"] == "i1"

    def test_archive_item(self):
        session = fake_session([_gql_ok({"archive_item": {"id": "i1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.archive_item", {"item_id": "i1"}, CREDS)
        assert result["archived_item_id"] == "i1"

    def test_move_item_to_group(self):
        session = fake_session([_gql_ok({"move_item_to_group": {"id": "i1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.move_item_to_group",
            {"item_id": "i1", "group_id": "g2"},
            CREDS,
        )
        assert result["moved_item_id"] == "i1"

    def test_move_item_to_board(self):
        session = fake_session([_gql_ok({"move_item_to_board": {"id": "i1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.move_item_to_board",
            {"item_id": "i1", "board_id": "b2", "group_id": "topics"},
            CREDS,
        )
        assert result["moved_item_id"] == "i1"
        _, _, body, _ = _sent(session)
        assert "$group_id: ID!" in body["query"]
        assert body["variables"]["group_id"] == "topics"

    def test_move_item_to_board_requires_group(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.move_item_to_board", {"item_id": "i1", "board_id": "b2"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_subitems(self):
        session = fake_session(
            [_gql_ok({"items": [{"subitems": [{"id": "s1", "name": "Sub"}]}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_subitems", {"item_id": "i1"}, CREDS)
        assert result["subitems"][0]["id"] == "s1"

    def test_create_subitem(self):
        session = fake_session(
            [_gql_ok({"create_subitem": {"id": "s1", "name": "Sub"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_subitem",
            {"parent_item_id": "i1", "item_name": "Sub"},
            CREDS,
        )
        assert result["subitem"]["id"] == "s1"


class TestUpdatesExtra:
    def test_delete_update(self):
        session = fake_session([_gql_ok({"delete_update": {"id": "u1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.delete_update", {"update_id": "u1"}, CREDS)
        assert result["deleted_update_id"] == "u1"

    def test_like_update(self):
        session = fake_session([_gql_ok({"like_update": {"id": "u1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.like_update", {"update_id": "u1"}, CREDS)
        assert result["liked_update_id"] == "u1"


class TestNotificationsAndTags:
    def test_create_notification(self):
        session = fake_session(
            [_gql_ok({"create_notification": {"id": "n1", "text": "Hi"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_notification",
            {
                "user_id": "u1",
                "target_id": "i1",
                "target_type": "Project",
                "text": "Hi",
            },
            CREDS,
        )
        assert result["notification"]["id"] == "n1"

    def test_list_tags(self):
        session = fake_session([_gql_ok({"tags": [{"id": "t1", "name": "Bug"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_tags", {}, CREDS)
        assert result["tags"][0]["name"] == "Bug"


class TestWebhooks:
    def test_list(self):
        session = fake_session(
            [_gql_ok({"webhooks": [{"id": "w1", "event": "create_item"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("monday.list_webhooks", {"board_id": "b1"}, CREDS)
        assert result["webhooks"][0]["id"] == "w1"

    def test_create(self):
        session = fake_session(
            [_gql_ok({"create_webhook": {"id": "w1", "board_id": "b1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "monday.create_webhook",
            {"board_id": "b1", "url": "https://hook", "event": "create_item"},
            CREDS,
        )
        assert result["webhook"]["id"] == "w1"

    def test_delete(self):
        session = fake_session([_gql_ok({"delete_webhook": {"id": "w1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("monday.delete_webhook", {"webhook_id": "w1"}, CREDS)
        assert result["deleted_webhook_id"] == "w1"


def _sent(session, index=-1):
    call = session.request.call_args_list[index]
    method, url = call.args[0], call.args[1]
    return method, url, call.kwargs["json"], call.kwargs["headers"]


def _run(capability, params, data):
    session = fake_session([_gql_ok(data)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, CREDS)
    return result, session


# (capability, params, response data, operation, expected variables, result)
NEW_CAPABILITY_CASES = [
    (
        "monday.get_account",
        {},
        {"account": {"id": "a1", "name": "Acme"}},
        "account {",
        {},
        {"account": {"id": "a1", "name": "Acme"}},
    ),
    (
        "monday.invite_users",
        {"emails": ["a@x.io"], "user_role": "GUEST"},
        {"invite_users": {"invited_users": [{"id": "u9"}], "errors": []}},
        "invite_users(",
        {"emails": ["a@x.io"], "user_role": "GUEST"},
        {"result": {"invited_users": [{"id": "u9"}], "errors": []}},
    ),
    (
        "monday.activate_users",
        {"user_ids": [1, 2]},
        {"activate_users": {"activated_users": [{"id": "1"}]}},
        "activate_users(",
        {"user_ids": ["1", "2"]},
        {"result": {"activated_users": [{"id": "1"}]}},
    ),
    (
        "monday.deactivate_users",
        {"user_ids": ["1"]},
        {"deactivate_users": {"deactivated_users": [{"id": "1"}]}},
        "deactivate_users(",
        {"user_ids": ["1"]},
        {"result": {"deactivated_users": [{"id": "1"}]}},
    ),
    (
        "monday.update_users_role",
        {"user_ids": ["1"], "new_role": "ADMIN"},
        {"update_users_role": {"updated_users": [{"id": "1"}]}},
        "update_users_role(",
        {"user_ids": ["1"], "new_role": "ADMIN"},
        {"result": {"updated_users": [{"id": "1"}]}},
    ),
    (
        "monday.update_users",
        {"user_updates": [{"user_id": 5, "attributes": {"title": "CTO"}}]},
        {"update_multiple_users": {"updated_users": [{"id": "5"}]}},
        "update_multiple_users(",
        {
            "user_updates": [
                {"user_id": "5", "user_attribute_updates": {"title": "CTO"}}
            ]
        },
        {"result": {"updated_users": [{"id": "5"}]}},
    ),
    (
        "monday.update_users_email_domain",
        {"new_domain": "new.io", "user_ids": ["1"]},
        {"update_email_domain": {"updated_users": []}},
        "update_email_domain(",
        {"input": {"new_domain": "new.io", "user_ids": ["1"]}},
        {"result": {"updated_users": []}},
    ),
    (
        "monday.clear_users_department",
        {"user_ids": ["1"]},
        {"clear_users_department": {"cleared_users": [{"id": "1"}]}},
        "clear_users_department(",
        {"user_ids": ["1"]},
        {"result": {"cleared_users": [{"id": "1"}]}},
    ),
    (
        "monday.create_team",
        {"name": "Eng", "subscriber_ids": [1], "allow_empty_team": True},
        {"create_team": {"id": "t1", "name": "Eng"}},
        "create_team(",
        {
            "input": {"name": "Eng", "subscriber_ids": ["1"]},
            "options": {"allow_empty_team": True},
        },
        {"team": {"id": "t1", "name": "Eng"}},
    ),
    (
        "monday.delete_team",
        {"team_id": 7},
        {"delete_team": {"id": "7"}},
        "delete_team(",
        {"team_id": "7"},
        {"deleted_team_id": "7"},
    ),
    (
        "monday.add_users_to_team",
        {"team_id": "7", "user_ids": ["1"]},
        {"add_users_to_team": {"successful_users": [{"id": "1"}]}},
        "add_users_to_team(",
        {"team_id": "7", "user_ids": ["1"]},
        {"result": {"successful_users": [{"id": "1"}]}},
    ),
    (
        "monday.remove_users_from_team",
        {"team_id": "7", "user_ids": ["1"]},
        {"remove_users_from_team": {"successful_users": [{"id": "1"}]}},
        "remove_users_from_team(",
        {"team_id": "7", "user_ids": ["1"]},
        {"result": {"successful_users": [{"id": "1"}]}},
    ),
    (
        "monday.assign_team_owners",
        {"team_id": "7", "user_ids": ["1"]},
        {"assign_team_owners": {"team": {"id": "7"}, "errors": []}},
        "assign_team_owners(",
        {"team_id": "7", "user_ids": ["1"]},
        {"result": {"team": {"id": "7"}, "errors": []}},
    ),
    (
        "monday.remove_team_owners",
        {"team_id": "7", "user_ids": ["1"]},
        {"remove_team_owners": {"team": {"id": "7"}, "errors": []}},
        "remove_team_owners(",
        {"team_id": "7", "user_ids": ["1"]},
        {"result": {"team": {"id": "7"}, "errors": []}},
    ),
    (
        "monday.create_workspace",
        {"name": "Ops", "kind": "closed"},
        {"create_workspace": {"id": "w1"}},
        "create_workspace(",
        {"name": "Ops", "kind": "closed"},
        {"workspace": {"id": "w1"}},
    ),
    (
        "monday.update_workspace",
        {"workspace_id": 3, "name": "Ops 2"},
        {"update_workspace": {"id": "3", "name": "Ops 2"}},
        "update_workspace(",
        {"id": "3", "attributes": {"name": "Ops 2"}},
        {"workspace": {"id": "3", "name": "Ops 2"}},
    ),
    (
        "monday.delete_workspace",
        {"workspace_id": "3"},
        {"delete_workspace": {"id": "3"}},
        "delete_workspace(",
        {"workspace_id": "3"},
        {"deleted_workspace_id": "3"},
    ),
    (
        "monday.add_users_to_workspace",
        {"workspace_id": "3", "user_ids": [1], "kind": "owner"},
        {"add_users_to_workspace": [{"id": "1"}]},
        "add_users_to_workspace(",
        {"workspace_id": "3", "user_ids": ["1"], "kind": "owner"},
        {"users": [{"id": "1"}]},
    ),
    (
        "monday.delete_users_from_workspace",
        {"workspace_id": "3", "user_ids": [1]},
        {"delete_users_from_workspace": [{"id": "1"}]},
        "delete_users_from_workspace(",
        {"workspace_id": "3", "user_ids": ["1"]},
        {"users": [{"id": "1"}]},
    ),
    (
        "monday.add_teams_to_workspace",
        {"workspace_id": "3", "team_ids": [9]},
        {"add_teams_to_workspace": [{"id": "9"}]},
        "add_teams_to_workspace(",
        {"workspace_id": "3", "team_ids": ["9"]},
        {"teams": [{"id": "9"}]},
    ),
    (
        "monday.delete_teams_from_workspace",
        {"workspace_id": "3", "team_ids": [9]},
        {"delete_teams_from_workspace": [{"id": "9"}]},
        "delete_teams_from_workspace(",
        {"workspace_id": "3", "team_ids": ["9"]},
        {"teams": [{"id": "9"}]},
    ),
    (
        "monday.list_folders",
        {"workspace_ids": [3], "limit": 10},
        {"folders": [{"id": "f1"}]},
        "folders(",
        {"workspace_ids": ["3"], "limit": 10},
        {"folders": [{"id": "f1"}]},
    ),
    (
        "monday.create_folder",
        {"name": "Q3", "workspace_id": 3, "color": "DONE_GREEN"},
        {"create_folder": {"id": "f1"}},
        "create_folder(",
        {"name": "Q3", "workspace_id": "3", "color": "DONE_GREEN"},
        {"folder": {"id": "f1"}},
    ),
    (
        "monday.update_folder",
        {"folder_id": "f1", "name": "Q4"},
        {"update_folder": {"id": "f1", "name": "Q4"}},
        "update_folder(",
        {"folder_id": "f1", "name": "Q4"},
        {"folder": {"id": "f1", "name": "Q4"}},
    ),
    (
        "monday.delete_folder",
        {"folder_id": "f1"},
        {"delete_folder": {"id": "f1"}},
        "delete_folder(",
        {"folder_id": "f1"},
        {"deleted_folder_id": "f1"},
    ),
    (
        "monday.delete_board",
        {"board_id": 11},
        {"delete_board": {"id": "11"}},
        "delete_board(",
        {"board_id": "11"},
        {"deleted_board_id": "11"},
    ),
    (
        "monday.change_board_kind",
        {"board_id": "11", "kind": "private"},
        {"change_board_kind": {"id": "11", "board_kind": "private"}},
        "change_board_kind(",
        {"board_id": "11", "kind": "PRIVATE"},
        {"board": {"id": "11", "board_kind": "private"}},
    ),
    (
        "monday.set_board_permission",
        {"board_id": "11", "basic_role_name": "viewer"},
        {"set_board_permission": {"edit_permissions": "viewer"}},
        "set_board_permission(",
        {"board_id": "11", "basic_role_name": "viewer"},
        {"result": {"edit_permissions": "viewer"}},
    ),
    (
        "monday.update_users_board_role",
        {"board_id": "11", "user_ids": [1], "role_name": "editor"},
        {"update_users_board_role": {"successful_user_ids": ["1"]}},
        "update_users_board_role(",
        {"board_id": "11", "user_ids": ["1"], "role_name": "editor"},
        {"result": {"successful_user_ids": ["1"]}},
    ),
    (
        "monday.update_teams_board_role",
        {"board_id": "11", "team_ids": [9], "role_name": "contributor"},
        {"update_teams_board_role": {"successful_team_ids": ["9"]}},
        "update_teams_board_role(",
        {"board_id": "11", "team_ids": ["9"], "role_name": "contributor"},
        {"result": {"successful_team_ids": ["9"]}},
    ),
    (
        "monday.add_users_to_board",
        {"board_id": "11", "user_ids": [1], "kind": "owner"},
        {"add_users_to_board": [{"id": "1"}]},
        "add_users_to_board(",
        {"board_id": "11", "user_ids": ["1"], "kind": "owner"},
        {"users": [{"id": "1"}]},
    ),
    (
        "monday.delete_subscribers_from_board",
        {"board_id": "11", "user_ids": [1]},
        {"delete_subscribers_from_board": [{"id": "1"}]},
        "delete_subscribers_from_board(",
        {"board_id": "11", "user_ids": ["1"]},
        {"users": [{"id": "1"}]},
    ),
    (
        "monday.add_teams_to_board",
        {"board_id": "11", "team_ids": [9]},
        {"add_teams_to_board": [{"id": "9"}]},
        "add_teams_to_board(",
        {"board_id": "11", "team_ids": ["9"]},
        {"teams": [{"id": "9"}]},
    ),
    (
        "monday.delete_teams_from_board",
        {"board_id": "11", "team_ids": [9]},
        {"delete_teams_from_board": {"id": "9"}},
        "delete_teams_from_board(",
        {"board_id": "11", "team_ids": ["9"]},
        {"teams": [{"id": "9"}]},
    ),
    (
        "monday.list_board_activity_logs",
        {"board_id": "11", "from": "2026-01-01T00:00:00Z", "item_ids": [5]},
        {"boards": [{"activity_logs": [{"id": "l1", "event": "update_name"}]}]},
        "activity_logs(",
        {"ids": ["11"], "from": "2026-01-01T00:00:00Z", "item_ids": ["5"]},
        {"activity_logs": [{"id": "l1", "event": "update_name"}]},
    ),
    (
        "monday.list_views",
        {"board_id": "11"},
        {"boards": [{"views": [{"id": "v1", "name": "Main"}]}]},
        "views(",
        {"ids": ["11"]},
        {"views": [{"id": "v1", "name": "Main"}]},
    ),
    (
        "monday.create_view",
        {"board_id": "11", "type": "TABLE", "name": "Mine", "tags": ["x"]},
        {"create_view": {"id": "v2"}},
        "create_view(",
        {"board_id": "11", "type": "TABLE", "name": "Mine", "tags": ["x"]},
        {"view": {"id": "v2"}},
    ),
    (
        "monday.update_view",
        {"board_id": "11", "view_id": "v2", "type": "TABLE", "name": "Ours"},
        {"update_view": {"id": "v2", "name": "Ours"}},
        "update_view(",
        {"board_id": "11", "view_id": "v2", "type": "TABLE", "name": "Ours"},
        {"view": {"id": "v2", "name": "Ours"}},
    ),
    (
        "monday.delete_view",
        {"board_id": "11", "view_id": "v2"},
        {"delete_view": {"id": "v2"}},
        "delete_view(",
        {"board_id": "11", "view_id": "v2"},
        {"view": {"id": "v2"}},
    ),
    (
        "monday.duplicate_view",
        {"board_id": "11", "view_id": "v2"},
        {"duplicate_view": {"id": "v3"}},
        "duplicate_view(",
        {"board_id": "11", "view_id": "v2"},
        {"view": {"id": "v3"}},
    ),
    (
        "monday.restore_view",
        {"board_id": "11", "view_id": "v2"},
        {"restore_view": {"id": "v2"}},
        "restore_view(",
        {"board_id": "11", "view_id": "v2"},
        {"view": {"id": "v2"}},
    ),
    (
        "monday.change_column_value",
        {
            "board_id": "11",
            "item_id": "5",
            "column_id": "status",
            "value": {"label": "Done"},
        },
        {"change_column_value": {"id": "5"}},
        "change_column_value(",
        {
            "board_id": "11",
            "item_id": "5",
            "column_id": "status",
            "value": '{"label": "Done"}',
        },
        {"item": {"id": "5"}},
    ),
    (
        "monday.change_simple_column_value",
        {"board_id": "11", "item_id": "5", "column_id": "text", "value": "hi"},
        {"change_simple_column_value": {"id": "5"}},
        "change_simple_column_value(",
        {"board_id": "11", "item_id": "5", "column_id": "text", "value": "hi"},
        {"item": {"id": "5"}},
    ),
    (
        "monday.change_column_title",
        {"board_id": "11", "column_id": "text", "title": "Notes"},
        {"change_column_title": {"id": "text", "title": "Notes"}},
        "change_column_title(",
        {"board_id": "11", "column_id": "text", "title": "Notes"},
        {"column": {"id": "text", "title": "Notes"}},
    ),
    (
        "monday.change_column_metadata",
        {
            "board_id": "11",
            "column_id": "text",
            "column_property": "description",
            "value": "Free text",
        },
        {"change_column_metadata": {"id": "text"}},
        "change_column_metadata(",
        {"column_property": "description", "value": "Free text"},
        {"column": {"id": "text"}},
    ),
    (
        "monday.update_column",
        {
            "board_id": "11",
            "column_id": "status",
            "column_type": "status",
            "revision": "abc",
            "width": 200,
            "settings": {"labels": {"1": "Done"}},
        },
        {"update_column": {"id": "status", "revision": "def"}},
        "update_column(",
        {
            "id": "status",
            "revision": "abc",
            "width": 200,
            "settings": '{"labels": {"1": "Done"}}',
        },
        {"column": {"id": "status", "revision": "def"}},
    ),
    (
        "monday.delete_column",
        {"board_id": "11", "column_id": "text"},
        {"delete_column": {"id": "text"}},
        "delete_column(",
        {"board_id": "11", "column_id": "text"},
        {"deleted_column_id": "text"},
    ),
    (
        "monday.update_group",
        {
            "board_id": "11",
            "group_id": "g1",
            "group_attribute": "title",
            "new_value": "Done",
        },
        {"update_group": {"id": "g1", "title": "Done"}},
        "update_group(",
        {"group_id": "g1", "group_attribute": "title", "new_value": "Done"},
        {"group": {"id": "g1", "title": "Done"}},
    ),
    (
        "monday.archive_group",
        {"board_id": "11", "group_id": "g1"},
        {"archive_group": {"id": "g1", "archived": True}},
        "archive_group(",
        {"board_id": "11", "group_id": "g1"},
        {"archived_group_id": "g1"},
    ),
    (
        "monday.list_items_by_ids",
        {"ids": [5, 6], "exclude_nonactive": True},
        {"items": [{"id": "5"}, {"id": "6"}]},
        "items(ids: $ids",
        {"ids": ["5", "6"], "limit": 2, "exclude_nonactive": True},
        {"items": [{"id": "5"}, {"id": "6"}]},
    ),
    (
        "monday.duplicate_item",
        {"board_id": "11", "item_id": "5", "with_updates": True},
        {"duplicate_item": {"id": "7"}},
        "duplicate_item(",
        {"board_id": "11", "item_id": "5", "with_updates": True},
        {"item": {"id": "7"}},
    ),
    (
        "monday.change_item_position",
        {"item_id": "5", "relative_to": "6", "position_relative_method": "after_at"},
        {"change_item_position": {"id": "5"}},
        "change_item_position(",
        {"item_id": "5", "relative_to": "6", "position_relative_method": "after_at"},
        {"item": {"id": "5"}},
    ),
    (
        "monday.clear_item_updates",
        {"item_id": "5"},
        {"clear_item_updates": {"id": "5"}},
        "clear_item_updates(",
        {"item_id": "5"},
        {"cleared_item_id": "5"},
    ),
    (
        "monday.set_item_description",
        {"item_id": "5", "markdown": "# Hi"},
        {"set_item_description_content": {"success": True}},
        "set_item_description_content(",
        {"item_id": "5", "markdown": "# Hi"},
        {"result": {"success": True}},
    ),
    (
        "monday.list_assets",
        {"ids": [42]},
        {"assets": [{"id": "42", "name": "a.pdf"}]},
        "assets(",
        {"ids": ["42"]},
        {"assets": [{"id": "42", "name": "a.pdf"}]},
    ),
    (
        "monday.list_board_updates",
        {"limit": 5, "from_date": "2026-01-01", "to_date": "2026-02-01"},
        {"updates": [{"id": "u1"}]},
        "updates(limit",
        {"limit": 5, "from_date": "2026-01-01", "to_date": "2026-02-01"},
        {"updates": [{"id": "u1"}]},
    ),
    (
        "monday.list_replies",
        {"board_ids": [11], "limit": 10},
        {"replies": [{"id": "r1"}]},
        "replies(",
        {"board_ids": ["11"], "limit": 10},
        {"replies": [{"id": "r1"}]},
    ),
    (
        "monday.edit_update",
        {"update_id": "u1", "body": "<p>new</p>"},
        {"edit_update": {"id": "u1", "body": "<p>new</p>"}},
        "edit_update(",
        {"id": "u1", "body": "<p>new</p>"},
        {"update": {"id": "u1", "body": "<p>new</p>"}},
    ),
    (
        "monday.unlike_update",
        {"update_id": "u1"},
        {"unlike_update": {"id": "u1"}},
        "unlike_update(",
        {"update_id": "u1"},
        {"unliked_update_id": "u1"},
    ),
    (
        "monday.pin_update",
        {"update_id": "u1", "item_id": "5"},
        {"pin_to_top": {"id": "u1"}},
        "pin_to_top(",
        {"id": "u1", "item_id": "5"},
        {"update": {"id": "u1"}},
    ),
    (
        "monday.unpin_update",
        {"update_id": "u1"},
        {"unpin_from_top": {"id": "u1"}},
        "unpin_from_top(",
        {"id": "u1"},
        {"update": {"id": "u1"}},
    ),
    (
        "monday.list_notifications",
        {"unread_only": True, "limit": 10},
        {"notifications": [{"id": "n1"}]},
        "notifications(",
        {"filter_read": True, "limit": 10},
        {"notifications": [{"id": "n1"}]},
    ),
    (
        "monday.create_or_get_tag",
        {"tag_name": "urgent"},
        {"create_or_get_tag": {"id": "3", "name": "urgent"}},
        "create_or_get_tag(",
        {"tag_name": "urgent"},
        {"tag": {"id": "3", "name": "urgent"}},
    ),
    (
        "monday.list_docs",
        {"workspace_ids": [3], "order_by": "used_at"},
        {"docs": [{"id": "d1"}]},
        "docs(",
        {"workspace_ids": ["3"], "order_by": "used_at"},
        {"docs": [{"id": "d1"}]},
    ),
    (
        "monday.delete_doc",
        {"doc_id": "77"},
        {"delete_doc": '{"success": true, "id": 77}'},
        "delete_doc(",
        {"docId": "77"},
        {"result": {"success": True, "id": 77}},
    ),
    (
        "monday.duplicate_doc",
        {"doc_id": "77", "duplicate_type": "duplicate_doc_with_content"},
        {"duplicate_doc": {"id": 78}},
        "duplicate_doc(",
        {"docId": "77", "duplicateType": "duplicate_doc_with_content"},
        {"result": {"id": 78}},
    ),
    (
        "monday.update_doc_name",
        {"doc_id": "77", "name": "Spec"},
        {"update_doc_name": {"name": "Spec"}},
        "update_doc_name(",
        {"docId": "77", "name": "Spec"},
        {"result": {"name": "Spec"}},
    ),
    (
        "monday.add_doc_markdown",
        {"doc_id": "77", "markdown": "# T", "after_block_id": "b1"},
        {"add_content_to_doc_from_markdown": {"success": True, "block_ids": ["b2"]}},
        "add_content_to_doc_from_markdown(",
        {"docId": "77", "markdown": "# T", "afterBlockId": "b1"},
        {"result": {"success": True, "block_ids": ["b2"]}},
    ),
    (
        "monday.import_doc_from_html",
        {"workspace_id": 3, "html": "<h1>T</h1>", "kind": "private"},
        {"import_doc_from_html": {"success": True, "doc_id": "80"}},
        "import_doc_from_html(",
        {"workspaceId": "3", "html": "<h1>T</h1>", "kind": "private"},
        {"result": {"success": True, "doc_id": "80"}},
    ),
    (
        "monday.export_doc_markdown",
        {"doc_id": "77", "block_ids": ["b1"]},
        {"export_markdown_from_doc": {"success": True, "markdown": "# T"}},
        "export_markdown_from_doc(",
        {"docId": "77", "blockIds": ["b1"]},
        {"result": {"success": True, "markdown": "# T"}},
    ),
    (
        "monday.get_doc_version_history",
        {"object_id": "900", "since": "2026-01-01T00:00:00Z"},
        {"doc_version_history": {"doc_id": "900", "restoring_points": []}},
        "doc_version_history(",
        {"doc_id": "900", "since": "2026-01-01T00:00:00Z"},
        {"history": {"doc_id": "900", "restoring_points": []}},
    ),
    (
        "monday.list_doc_blocks",
        {"doc_id": "77", "limit": 50},
        {"docs": [{"id": "77", "blocks": [{"id": "b1"}]}]},
        "blocks(",
        {"ids": ["77"], "limit": 50},
        {"blocks": [{"id": "b1"}]},
    ),
    (
        "monday.create_doc_block",
        {
            "doc_id": "77",
            "type": "normal_text",
            "content": {"deltaFormat": [{"insert": "hi"}]},
        },
        {"create_doc_block": {"id": "b9"}},
        "create_doc_block(",
        {
            "doc_id": "77",
            "type": "normal_text",
            "content": '{"deltaFormat": [{"insert": "hi"}]}',
        },
        {"block": {"id": "b9"}},
    ),
    (
        "monday.update_doc_block",
        {"block_id": "b9", "content": {"deltaFormat": []}},
        {"update_doc_block": {"id": "b9"}},
        "update_doc_block(",
        {"block_id": "b9", "content": '{"deltaFormat": []}'},
        {"block": {"id": "b9"}},
    ),
    (
        "monday.delete_doc_block",
        {"block_id": "b9"},
        {"delete_doc_block": {"id": "b9"}},
        "delete_doc_block(",
        {"block_id": "b9"},
        {"deleted_block_id": "b9"},
    ),
    (
        "monday.update_board_hierarchy",
        {
            "board_id": 11,
            "workspace_id": 3,
            "position_object_id": 15,
            "position_object_type": "Overview",
            "position_is_after": True,
        },
        {"update_board_hierarchy": {"success": True, "board": {"id": "11"}}},
        "update_board_hierarchy(",
        {
            "board_id": "11",
            "attributes": {
                "workspace_id": "3",
                "position": {
                    "object_id": "15",
                    "object_type": "Overview",
                    "is_after": True,
                },
            },
        },
        {"result": {"success": True, "board": {"id": "11"}}},
    ),
    (
        "monday.create_board_export",
        {
            "board_id": 11,
            "include_subitems": True,
            "header_row": "TITLE",
            "columns_order": ["name", "status"],
            "time_zone": "Europe/Oslo",
        },
        {"create_board_export": {"__typename": "ExportAsyncJob", "job_id": "j1"}},
        "... on ExportAsyncJob { job_id }",
        {
            "board_id": "11",
            "export_options": {
                "include_subitems": True,
                "header_row": "TITLE",
                "columns_order": ["name", "status"],
            },
            "time_zone": "Europe/Oslo",
        },
        {"export": {"__typename": "ExportAsyncJob", "job_id": "j1"}},
    ),
    (
        "monday.get_board_export_status",
        {"job_id": "j1"},
        {"export_job_status": {"status": "COMPLETED", "download_url": "https://x"}},
        "export_job_status(",
        {"job_id": "j1"},
        {"export_job": {"status": "COMPLETED", "download_url": "https://x"}},
    ),
    (
        "monday.create_view_table",
        {
            "board_id": 11,
            "name": "Mine",
            "sort": [{"column_id": "date", "direction": "asc"}],
            "settings": {"columns": {"column_properties": []}},
        },
        {"create_view_table": {"id": "v1", "name": "Mine"}},
        "create_view_table(",
        {
            "board_id": "11",
            "name": "Mine",
            "sort": [{"column_id": "date", "direction": "asc"}],
            "settings": {"columns": {"column_properties": []}},
        },
        {"view": {"id": "v1", "name": "Mine"}},
    ),
    (
        "monday.update_view_table",
        {"board_id": 11, "view_id": 5, "name": "Renamed"},
        {"update_view_table": {"id": "5", "name": "Renamed"}},
        "update_view_table(",
        {"board_id": "11", "view_id": "5", "name": "Renamed"},
        {"view": {"id": "5", "name": "Renamed"}},
    ),
    (
        "monday.get_view_schema",
        {"type": "TABLE", "mutation_type": "CREATE"},
        {"get_view_schema_by_type": '{"schema": {"type": "object"}}'},
        "get_view_schema_by_type(",
        {"type": "TABLE", "mutationType": "CREATE"},
        {"schema": {"schema": {"type": "object"}}},
    ),
    (
        "monday.get_column_type_schema",
        {"column_type": "status"},
        {"get_column_type_schema": {"schema": {"type": "object"}}},
        "get_column_type_schema(",
        {"type": "status"},
        {"schema": {"schema": {"type": "object"}}},
    ),
    (
        "monday.create_doc_blocks",
        {
            "doc_id": 77,
            "blocks": [{"page_break_block": {}}],
            "after_block_id": "b1",
        },
        {"create_doc_blocks": [{"id": "b2", "type": "page break"}]},
        "create_doc_blocks(",
        {
            "docId": "77",
            "blocksInput": [{"page_break_block": {}}],
            "afterBlockId": "b1",
        },
        {"blocks": [{"id": "b2", "type": "page break"}]},
    ),
    (
        "monday.get_doc_version_diff",
        {"object_id": 9, "date": "2026-02-01T00:00:00Z", "prev_date": "2026-01-01"},
        {"doc_version_diff": {"doc_id": "9", "blocks": []}},
        "doc_version_diff(",
        {"doc_id": "9", "date": "2026-02-01T00:00:00Z", "prev_date": "2026-01-01"},
        {"diff": {"doc_id": "9", "blocks": []}},
    ),
    (
        "monday.update_item_assets",
        {
            "board_id": 1,
            "item_id": 2,
            "column_id": "files",
            "files": [
                {"file_type": "asset", "name": "a.pdf", "asset_id": 5},
                {"file_type": "link", "name": "Spec", "link": "https://x.io/s"},
            ],
        },
        {"update_assets_on_item": {"id": "2", "assets": [{"id": "5"}]}},
        "update_assets_on_item(",
        {
            "board_id": "1",
            "item_id": "2",
            "column_id": "files",
            "files": [
                {"fileType": "asset", "name": "a.pdf", "assetId": "5"},
                {"fileType": "link", "name": "Spec", "linkToFile": "https://x.io/s"},
            ],
        },
        {"item": {"id": "2", "assets": [{"id": "5"}]}},
    ),
    (
        "monday.create_dashboard",
        {
            "name": "Perf",
            "workspace_id": -1,
            "board_ids": [1, 2],
            "kind": "PUBLIC",
            "folder_id": 4,
        },
        {"create_dashboard": {"id": "d1", "name": "Perf"}},
        "create_dashboard(",
        {
            "name": "Perf",
            "workspace_id": "-1",
            "board_ids": ["1", "2"],
            "kind": "PUBLIC",
            "board_folder_id": "4",
        },
        {"dashboard": {"id": "d1", "name": "Perf"}},
    ),
    (
        "monday.update_dashboard",
        {"dashboard_id": 5, "name": "Q4"},
        {"update_dashboard": {"id": "5", "name": "Q4"}},
        "update_dashboard(",
        {"id": "5", "name": "Q4"},
        {"dashboard": {"id": "5", "name": "Q4"}},
    ),
    (
        "monday.update_dashboard_hierarchy",
        {"dashboard_id": 5, "folder_id": 8},
        {"update_overview_hierarchy": {"success": True}},
        "update_overview_hierarchy(",
        {"overview_id": "5", "attributes": {"folder_id": "8"}},
        {"result": {"success": True}},
    ),
    (
        "monday.delete_dashboard",
        {"dashboard_id": 5},
        {"delete_dashboard": True},
        "delete_dashboard(",
        {"id": "5"},
        {"deleted": True},
    ),
    (
        "monday.create_widget",
        {
            "parent_kind": "DASHBOARD",
            "parent_id": 5,
            "kind": "NUMBER",
            "name": "Cost",
            "settings": {"prefix": "Total"},
        },
        {"create_widget": {"id": 9, "kind": "NUMBER"}},
        "create_widget(",
        {
            "parent": {"kind": "DASHBOARD", "id": "5"},
            "kind": "NUMBER",
            "name": "Cost",
            "settings": {"prefix": "Total"},
        },
        {"widget": {"id": 9, "kind": "NUMBER"}},
    ),
    (
        "monday.delete_widget",
        {"widget_id": 9},
        {"delete_widget": True},
        "delete_widget(",
        {"id": "9"},
        {"deleted": True},
    ),
    (
        "monday.get_widgets_schema",
        {"widget_type": "CHART"},
        {
            "all_widgets_schema": [
                {"widget_type": "BATTERY", "schema": {}},
                {"widget_type": "CHART", "schema": {"type": "object"}},
            ]
        },
        "all_widgets_schema",
        {},
        {"schemas": [{"widget_type": "CHART", "schema": {"type": "object"}}]},
    ),
    (
        "monday.list_departments",
        {"ids": [4]},
        {"departments": [{"id": "4", "name": "Eng"}]},
        "departments(ids: $ids)",
        {"ids": ["4"]},
        {"departments": [{"id": "4", "name": "Eng"}]},
    ),
    (
        "monday.create_department",
        {"name": "Eng", "reserved_seats": 3},
        {"create_department": {"id": "4"}},
        "create_department(",
        {"data": {"name": "Eng", "reserved_seats": 3}},
        {"department": {"id": "4"}},
    ),
    (
        "monday.update_department",
        {"department_id": 4, "reserved_seats": 0},
        {"update_department": {"id": "4"}},
        "update_department(",
        {"department_id": "4", "data": {"reserved_seats": 0}},
        {"department": {"id": "4"}},
    ),
    (
        "monday.delete_department",
        {"department_id": 4},
        {"delete_department": {"id": "4"}},
        "delete_department(",
        {"department_id": "4"},
        {"department": {"id": "4"}},
    ),
    (
        "monday.assign_department_members",
        {"department_id": 4, "user_ids": [1]},
        {"assign_department_members": {"successful_users": [{"id": "1"}]}},
        "assign_department_members(",
        {"department_id": "4", "user_ids": ["1"]},
        {"result": {"successful_users": [{"id": "1"}]}},
    ),
    (
        "monday.assign_department_owner",
        {"department_id": 4, "user_id": 1},
        {"assign_department_owner": {"owner": {"id": "1"}}},
        "assign_department_owner(",
        {"department_id": "4", "user_id": "1"},
        {"result": {"owner": {"id": "1"}}},
    ),
    (
        "monday.unassign_department_owners",
        {"department_id": 4, "user_ids": [1]},
        {"unassign_department_owners": {"unassigned_users": [{"id": "1"}]}},
        "unassign_department_owners(",
        {"department_id": "4", "user_ids": ["1"]},
        {"result": {"unassigned_users": [{"id": "1"}]}},
    ),
    (
        "monday.list_favorites",
        {},
        {"favorites": [{"id": "f1", "object": {"id": "1", "type": "Board"}}]},
        "favorites {",
        {},
        {"favorites": [{"id": "f1", "object": {"id": "1", "type": "Board"}}]},
    ),
    (
        "monday.create_favorite",
        {
            "object_id": 1,
            "object_type": "Board",
            "name": "Tasks",
            "after_object_id": 9,
            "after_object_type": "Dashboard",
        },
        {"create_favorite": {"favorite": {"id": "f1"}}},
        "create_favorite(",
        {
            "input": {
                "object": {"id": "1", "type": "Board"},
                "name": "Tasks",
                "newPosition": {"prevObject": {"id": "9", "type": "Dashboard"}},
            }
        },
        {"favorite": {"id": "f1"}},
    ),
    (
        "monday.update_favorite_position",
        {
            "object_id": 1,
            "object_type": "Board",
            "before_object_id": 9,
            "before_object_type": "Folder",
        },
        {"update_favorite_position": {"favorite": {"id": "f1"}}},
        "update_favorite_position(",
        {
            "input": {
                "object": {"id": "1", "type": "Board"},
                "newPosition": {"nextObject": {"id": "9", "type": "Folder"}},
            }
        },
        {"favorite": {"id": "f1"}},
    ),
    (
        "monday.delete_favorite",
        {"object_id": 1, "object_type": "Board"},
        {"delete_favorite": {"success": True}},
        "delete_favorite(",
        {"input": {"object": {"id": "1", "type": "Board"}}},
        {"deleted": True},
    ),
    (
        "monday.search_items",
        {
            "query": "Q1",
            "limit": 5,
            "board_ids": [11],
            "created_after": "2026-01-01T00:00:00Z",
        },
        {"search": {"items": {"results": [{"id": "5"}]}}},
        "items(query: $query, limit: $limit, date_range: $date_range, board_ids: $board_ids)",
        {
            "query": "Q1",
            "limit": 5,
            "board_ids": ["11"],
            "date_range": {"created_after": "2026-01-01T00:00:00Z"},
        },
        {"results": [{"id": "5"}]},
    ),
    (
        "monday.search_boards",
        {"query": "Ops", "workspace_ids": [3]},
        {"search": {"boards": {"results": [{"id": "1"}]}}},
        "boards(query: $query, workspace_ids: $workspace_ids)",
        {"query": "Ops", "workspace_ids": ["3"]},
        {"results": [{"id": "1"}]},
    ),
    (
        "monday.search_docs",
        {"query": "Spec", "ids": [7]},
        {"search": {"docs": {"results": []}}},
        "docs(query: $query, ids: $ids)",
        {"query": "Spec", "ids": ["7"]},
        {"results": []},
    ),
    (
        "monday.search_users",
        {"query": "Ada", "strategy": "SPEED"},
        {"search": {"users": {"results": [{"id": "u1"}]}}},
        "users(query: $query, strategy: $strategy)",
        {"query": "Ada", "strategy": "SPEED"},
        {"results": [{"id": "u1"}]},
    ),
    (
        "monday.search_workspaces",
        {"query": "Main"},
        {"search": {"workspaces": {"results": [{"id": "3"}]}}},
        "workspaces(query: $query)",
        {"query": "Main"},
        {"results": [{"id": "3"}]},
    ),
    (
        "monday.search_updates",
        {"query": "blocked", "creator_ids": [1]},
        {"search": {"updates": {"results": [{"id": "up1"}]}}},
        "updates(query: $query, creator_ids: $creator_ids)",
        {"query": "blocked", "creator_ids": ["1"]},
        {"results": [{"id": "up1"}]},
    ),
    (
        "monday.search_timeline_items",
        {"query": "kickoff", "type": "email", "item_ids": [5]},
        {"search": {"timeline_items": {"results": [{"id": "t1"}]}}},
        "timeline_items(query: $query, item_ids: $item_ids, type: $type)",
        {"query": "kickoff", "type": "email", "item_ids": ["5"]},
        {"results": [{"id": "t1"}]},
    ),
    (
        "monday.aggregate_board",
        {
            "board_id": 11,
            "select": [
                {"type": "FUNCTION", "function": {"function": "COUNT_ITEMS"}, "as": "n"}
            ],
            "group_by": [{"column_id": "status"}],
            "filter": {"rules": [{"column_id": "status", "compare_value": [1]}]},
        },
        {
            "aggregate": {
                "results": [{"entries": [{"alias": "n", "value": {"result": 4}}]}]
            }
        },
        "aggregate(query: $query)",
        {
            "query": {
                "from": {"type": "TABLE", "id": "11"},
                "select": [
                    {
                        "type": "FUNCTION",
                        "function": {"function": "COUNT_ITEMS"},
                        "as": "n",
                    }
                ],
                "group_by": [{"column_id": "status"}],
                "query": {"rules": [{"column_id": "status", "compare_value": [1]}]},
            }
        },
        {"results": [{"entries": [{"alias": "n", "value": {"result": 4}}]}]},
    ),
    (
        "monday.list_account_roles",
        {},
        {"account_roles": [{"id": "1", "name": "Admin"}]},
        "account_roles {",
        {},
        {"roles": [{"id": "1", "name": "Admin"}]},
    ),
    (
        "monday.list_user_configs",
        {"kinds": ["guest"]},
        {"user_configs": [{"kind": "guest", "role_id": "3"}]},
        "user_configs(",
        {"kinds": ["guest"]},
        {"user_configs": [{"kind": "guest", "role_id": "3"}]},
    ),
    (
        "monday.list_user_activity_logs",
        {
            "user_id": 1,
            "from_date": "2026-10-01T00:00:00Z",
            "to_date": "2026-10-20T00:00:00Z",
            "board_ids": [11],
            "cursor": "c1",
        },
        {
            "users": [
                {"id": "1", "activity_logs": {"cursor": "c2", "logs": [{"id": "l1"}]}}
            ]
        },
        "activity_logs(",
        {
            "ids": ["1"],
            "from": "2026-10-01T00:00:00Z",
            "to": "2026-10-20T00:00:00Z",
            "board_ids": ["11"],
            "cursor": "c1",
            "limit": 50,
        },
        {"logs": [{"id": "l1"}], "cursor": "c2"},
    ),
    (
        "monday.get_api_versions",
        {},
        {"version": {"value": "2026-10"}, "versions": [{"value": "2026-07"}]},
        "versions {",
        {},
        {"version": {"value": "2026-10"}, "versions": [{"value": "2026-07"}]},
    ),
    (
        "monday.get_complexity",
        {},
        {"complexity": {"before": 100, "after": 99}},
        "complexity {",
        {},
        {"complexity": {"before": 100, "after": 99}},
    ),
    (
        "monday.list_update_viewers",
        {"update_id": 8, "page": 2},
        {"updates": [{"id": "8", "viewers": [{"user_id": "1", "medium": "web"}]}]},
        "viewers(",
        {"ids": ["8"], "page": 2, "limit": 100},
        {"viewers": [{"user_id": "1", "medium": "web"}]},
    ),
    (
        "monday.get_board_mute_settings",
        {"board_ids": [11]},
        {"mute_board_settings": [{"board_id": "11", "mute_state": "NOT_MUTED"}]},
        "mute_board_settings(",
        {"board_ids": ["11"]},
        {"settings": [{"board_id": "11", "mute_state": "NOT_MUTED"}]},
    ),
    (
        "monday.update_board_mute_settings",
        {"board_id": 11, "mute_state": "CUSTOM_SETTINGS", "enabled": ["IM_ASSIGNED"]},
        {"update_mute_board_settings": [{"board_id": "11"}]},
        "update_mute_board_settings(",
        {"board_id": "11", "mute_state": "CUSTOM_SETTINGS", "enabled": ["IM_ASSIGNED"]},
        {"settings": [{"board_id": "11"}]},
    ),
    (
        "monday.get_notification_settings",
        {"user_id": "12", "channels": ["Email"]},
        {"notifications_settings": [{"kind": "mention"}]},
        "notifications_settings(",
        {"scope_type": "User", "scope_id": 12, "channels": ["Email"]},
        {"settings": [{"kind": "mention"}]},
    ),
    (
        "monday.use_template",
        {
            "template_id": "123",
            "destination_workspace_id": "9",
            "board_kind": "private",
            "board_owner_ids": ["4"],
            "destination_name": "Sprint",
        },
        {"use_template": {"process_id": "p1"}},
        "use_template(",
        {
            "template_id": 123,
            "destination_workspace_id": 9,
            "board_kind": "private",
            "board_owner_ids": [4],
            "destination_name": "Sprint",
        },
        {"installation": {"process_id": "p1"}},
    ),
    (
        "monday.get_template_installation_status",
        {"process_id": "p1"},
        {"template_installation_status": {"status": "COMPLETE", "board_ids": ["7"]}},
        "template_installation_status(",
        {"process_id": "p1"},
        {"installation": {"status": "COMPLETE", "board_ids": ["7"]}},
    ),
    (
        "monday.list_audit_logs",
        {"user_id": 4, "events": ["login"], "start_time": "2026-10-01T00:00:00Z"},
        {
            "audit_logs": {
                "logs": [{"event": "login"}],
                "pagination": {"has_more_pages": False},
            }
        },
        "audit_logs(",
        {
            "limit": 25,
            "user_id": "4",
            "events": ["login"],
            "start_time": "2026-10-01T00:00:00Z",
        },
        {"logs": [{"event": "login"}], "pagination": {"has_more_pages": False}},
    ),
    (
        "monday.list_audit_events",
        {},
        {"audit_event_catalogue": [{"name": "login"}]},
        "audit_event_catalogue {",
        {},
        {"events": [{"name": "login"}]},
    ),
    (
        "monday.get_platform_api_usage",
        {},
        {"platform_api": {"daily_limit": {"base": 1000, "total": 1000}}},
        "platform_api {",
        {},
        {"platform_api": {"daily_limit": {"base": 1000, "total": 1000}}},
    ),
    (
        "monday.list_notetaker_meetings",
        {"search": "sync", "access": "OWN", "limit": 5},
        {
            "notetaker": {
                "meetings": {
                    "meetings": [{"title": "Sync"}],
                    "page_info": {"has_next_page": True, "cursor": "c2"},
                }
            }
        },
        "notetaker {",
        {"limit": 5, "filters": {"search": "sync", "access": "OWN"}},
        {"meetings": [{"title": "Sync"}], "cursor": "c2"},
    ),
    (
        "monday.list_enrollable_sequences",
        {"board_id": 11},
        {"allowed_sequences_to_enroll": [{"id": "s1", "title": "Onboard"}]},
        "allowed_sequences_to_enroll(",
        {"board_id": "11"},
        {"sequences": [{"id": "s1", "title": "Onboard"}]},
    ),
    (
        "monday.enroll_items_in_sequence",
        {"sequence_id": "s1", "board_id": 11, "item_ids": [1, 2]},
        {"enroll_items_to_sequence": {"succeeded_item_ids": ["1"]}},
        "enroll_items_to_sequence(",
        {"input": {"sequence_id": "s1", "board_id": "11", "item_ids": ["1", "2"]}},
        {"result": {"succeeded_item_ids": ["1"]}},
    ),
    (
        "monday.run_ai_prompt",
        {"prompt": "Hi", "model": "MONDAY_FAST", "temperature": 0, "max_tokens": 20},
        {"run_prompt": {"content": "Hello"}},
        "run_prompt(",
        {
            "prompt": "Hi",
            "config": {"model": "MONDAY_FAST", "temperature": 0.0, "max_tokens": 20},
        },
        {"content": "Hello"},
    ),
    (
        "monday.get_board_validations",
        {"board_id": 11},
        {"validations": {"required_column_ids": ["text"], "rules": '{"r1": {}}'}},
        "validations(id: $id, type: board)",
        {"id": "11"},
        {"validations": {"required_column_ids": ["text"], "rules": {"r1": {}}}},
    ),
    (
        "monday.add_required_column",
        {"board_id": 11, "column_id": "text"},
        {"add_required_column": {"required_column_ids": ["text"]}},
        "add_required_column(",
        {"id": "11", "column_id": "text"},
        {"required_columns": {"required_column_ids": ["text"]}},
    ),
    (
        "monday.remove_required_column",
        {"board_id": 11, "column_id": "text"},
        {"remove_required_column": {"required_column_ids": []}},
        "remove_required_column(",
        {"id": "11", "column_id": "text"},
        {"required_columns": {"required_column_ids": []}},
    ),
    (
        "monday.create_validation_rule",
        {
            "board_id": 11,
            "then": {
                "operator": "AND",
                "groups": [{"operator": "IS_NOT_EMPTY", "column_id": "status"}],
            },
        },
        {"create_validation_rule": {"id": "r1"}},
        "create_validation_rule(",
        {
            "id": "11",
            "rule": {
                "then": {
                    "operator": "AND",
                    "groups": [{"operator": "IS_NOT_EMPTY", "column_id": "status"}],
                }
            },
        },
        {"rule": {"id": "r1"}},
    ),
    (
        "monday.update_validation_rule",
        {
            "board_id": 11,
            "rule_id": "r1",
            "then": {"groups": [{"operator": "IS_NOT_EMPTY", "column_id": "date"}]},
            "if": {"groups": [{"operator": "IS_NOT_EMPTY", "column_id": "status"}]},
        },
        {"update_validation_rule": {"id": "r1"}},
        "update_validation_rule(",
        {
            "id": "11",
            "rule_id": "r1",
            "rule": {
                "then": {"groups": [{"operator": "IS_NOT_EMPTY", "column_id": "date"}]},
                "if": {"groups": [{"operator": "IS_NOT_EMPTY", "column_id": "status"}]},
            },
        },
        {"rule": {"id": "r1"}},
    ),
    (
        "monday.delete_validation_rule",
        {"board_id": 11, "rule_id": "r1"},
        {"delete_validation_rule": {"id": "r1"}},
        "delete_validation_rule(",
        {"id": "11", "rule_id": "r1"},
        {"deleted_rule_id": "r1"},
    ),
    (
        "monday.get_form",
        {"form_token": "abc"},
        {"form": {"id": 1, "title": "Survey"}},
        "form(formToken: $formToken)",
        {"formToken": "abc"},
        {"form": {"id": 1, "title": "Survey"}},
    ),
    (
        "monday.create_form",
        {
            "workspace_id": "9",
            "folder_id": "3",
            "board_name": "Responses",
            "board_kind": "public",
            "owner_ids": ["5"],
        },
        {"create_form": {"boardId": "77", "token": "tok"}},
        "create_form(",
        {
            "destination_workspace_id": "9",
            "destination_folder_id": "3",
            "destination_name": "Responses",
            "board_kind": "public",
            "board_owner_ids": ["5"],
        },
        {"form": {"boardId": "77", "token": "tok"}},
    ),
    (
        "monday.update_form",
        {"form_token": "abc", "title": "New", "question_order": ["q2", "q1"]},
        {"update_form": {"title": "New"}},
        "update_form(formToken: $formToken, input: $input)",
        {
            "formToken": "abc",
            "input": {"title": "New", "questions": [{"id": "q2"}, {"id": "q1"}]},
        },
        {"form": {"title": "New"}},
    ),
    (
        "monday.update_form_settings",
        {"form_token": "abc", "accessibility": {"language": "en"}},
        {"update_form_settings": {"id": 1}},
        "update_form_settings(formToken: $formToken, settings: $settings)",
        {"formToken": "abc", "settings": {"accessibility": {"language": "en"}}},
        {"form": {"id": 1}},
    ),
    (
        "monday.activate_form",
        {"form_token": "abc"},
        {"activate_form": True},
        "activate_form(formToken: $formToken)",
        {"formToken": "abc"},
        {"success": True},
    ),
    (
        "monday.deactivate_form",
        {"form_token": "abc"},
        {"deactivate_form": True},
        "deactivate_form(formToken: $formToken)",
        {"formToken": "abc"},
        {"success": True},
    ),
    (
        "monday.set_form_password",
        {"form_token": "abc", "password": "s3cret"},
        {"set_form_password": {"id": 1, "title": "Survey"}},
        "set_form_password(",
        {"formToken": "abc", "input": {"password": "s3cret"}},
        {"form": {"id": 1, "title": "Survey"}},
    ),
    (
        "monday.shorten_form_url",
        {"form_token": "abc"},
        {"shorten_form_url": {"enabled": True, "url": "https://wkf.ms/x"}},
        "shorten_form_url(",
        {"formToken": "abc"},
        {"link": {"enabled": True, "url": "https://wkf.ms/x"}},
    ),
    (
        "monday.create_form_question",
        {
            "form_token": "abc",
            "title": "Pick one",
            "type": "SingleSelect",
            "required": True,
            "options": ["A", "B"],
        },
        {"create_form_question": {"id": "q9"}},
        "create_form_question(formToken: $formToken, question: $question)",
        {
            "formToken": "abc",
            "question": {
                "title": "Pick one",
                "type": "SingleSelect",
                "required": True,
                "options": [{"label": "A"}, {"label": "B"}],
            },
        },
        {"question": {"id": "q9"}},
    ),
    (
        "monday.update_form_question",
        {"form_token": "abc", "question_id": "q1", "type": "Name", "visible": False},
        {"update_form_question": {"id": "q1"}},
        "update_form_question(",
        {
            "formToken": "abc",
            "questionId": "q1",
            "question": {"type": "Name", "visible": False},
        },
        {"question": {"id": "q1"}},
    ),
    (
        "monday.delete_form_question",
        {"form_token": "abc", "question_id": "q1"},
        {"delete_question": True},
        "delete_question(formToken: $formToken, questionId: $questionId)",
        {"formToken": "abc", "questionId": "q1"},
        {"success": True},
    ),
    (
        "monday.create_form_tag",
        {"form_token": "abc", "name": "LANG"},
        {"create_form_tag": {"id": "t1", "name": "LANG", "columnId": "text"}},
        "create_form_tag(formToken: $formToken, tag: $tag)",
        {"formToken": "abc", "tag": {"name": "LANG"}},
        {"tag": {"id": "t1", "name": "LANG", "columnId": "text"}},
    ),
    (
        "monday.delete_form_tag",
        {"form_token": "abc", "tag_id": "t1", "delete_column": True},
        {"delete_form_tag": True},
        "delete_form_tag(",
        {
            "formToken": "abc",
            "tagId": "t1",
            "options": {"deleteAssociatedColumn": True},
        },
        {"success": True},
    ),
    (
        "monday.list_managed_columns",
        {"states": ["active"]},
        {"managed_column": [{"id": "mc1", "title": "Status"}]},
        "managed_column(id: $id, state: $state)",
        {"state": ["active"]},
        {"managed_columns": [{"id": "mc1", "title": "Status"}]},
    ),
    (
        "monday.create_status_managed_column",
        {
            "title": "Project status",
            "labels": [
                {"label": "Done", "color": "done_green", "index": 1, "is_done": True}
            ],
        },
        {"create_status_managed_column": {"id": "mc1"}},
        "create_status_managed_column(",
        {
            "title": "Project status",
            "settings": {
                "labels": [
                    {
                        "label": "Done",
                        "color": "done_green",
                        "index": 1,
                        "is_done": True,
                    }
                ]
            },
        },
        {"managed_column": {"id": "mc1"}},
    ),
    (
        "monday.create_dropdown_managed_column",
        {"title": "Domains", "labels": [{"label": "R&D"}]},
        {"create_dropdown_managed_column": {"id": "mc2"}},
        "$settings: CreateDropdownColumnSettingsInput",
        {"title": "Domains", "settings": {"labels": [{"label": "R&D"}]}},
        {"managed_column": {"id": "mc2"}},
    ),
    (
        "monday.update_status_managed_column",
        {
            "managed_column_id": "mc1",
            "revision": 0,
            "labels": [{"id": 2, "label": "Doing", "color": "bright_blue", "index": 2}],
        },
        {"update_status_managed_column": {"id": "mc1", "revision": 1}},
        "$settings: UpdateStatusColumnSettingsInput",
        {
            "id": "mc1",
            "revision": 0,
            "settings": {
                "labels": [
                    {"id": 2, "label": "Doing", "color": "bright_blue", "index": 2}
                ]
            },
        },
        {"managed_column": {"id": "mc1", "revision": 1}},
    ),
    (
        "monday.update_dropdown_managed_column",
        {"managed_column_id": "mc2", "revision": 3, "title": "Areas"},
        {"update_dropdown_managed_column": {"id": "mc2"}},
        "update_dropdown_managed_column(",
        {"id": "mc2", "revision": 3, "title": "Areas"},
        {"managed_column": {"id": "mc2"}},
    ),
    (
        "monday.activate_managed_column",
        {"managed_column_id": "mc1"},
        {"activate_managed_column": {"id": "mc1", "state": "active"}},
        "activate_managed_column(id: $id)",
        {"id": "mc1"},
        {"managed_column": {"id": "mc1", "state": "active"}},
    ),
    (
        "monday.deactivate_managed_column",
        {"managed_column_id": "mc1"},
        {"deactivate_managed_column": {"id": "mc1", "state": "inactive"}},
        "deactivate_managed_column(id: $id)",
        {"id": "mc1"},
        {"managed_column": {"id": "mc1", "state": "inactive"}},
    ),
    (
        "monday.delete_managed_column",
        {"managed_column_id": "mc1"},
        {"delete_managed_column": {"id": "mc1", "state": "deleted"}},
        "delete_managed_column(id: $id)",
        {"id": "mc1"},
        {"managed_column": {"id": "mc1", "state": "deleted"}},
    ),
    (
        "monday.attach_status_managed_column",
        {"board_id": 11, "managed_column_id": "mc1", "title": "Status"},
        {"attach_status_managed_column": {"id": "status_1", "type": "status"}},
        "attach_status_managed_column(",
        {"board_id": "11", "managed_column_id": "mc1", "title": "Status"},
        {"column": {"id": "status_1", "type": "status"}},
    ),
    (
        "monday.attach_dropdown_managed_column",
        {
            "board_id": 11,
            "managed_column_id": "mc2",
            "limit_select": True,
            "label_limit_count": 2,
        },
        {"attach_dropdown_managed_column": {"id": "dropdown_1"}},
        "settings: $settings",
        {
            "board_id": "11",
            "managed_column_id": "mc2",
            "settings": {"limit_select": True, "label_limit_count": 2},
        },
        {"column": {"id": "dropdown_1"}},
    ),
    (
        "monday.list_object_types",
        {},
        {
            "object_types_unique_keys": [
                {"object_type_unique_key": "service::portal-object"}
            ]
        },
        "object_types_unique_keys",
        {},
        {"object_types": [{"object_type_unique_key": "service::portal-object"}]},
    ),
    (
        "monday.list_objects",
        {"workspace_ids": [5], "state": "ACTIVE", "limit": 10},
        {"objects": [{"id": "1", "name": "Campaign"}]},
        "objects(",
        {"workspace_ids": ["5"], "state": "ACTIVE", "limit": 10},
        {"objects": [{"id": "1", "name": "Campaign"}]},
    ),
    (
        "monday.create_object",
        {
            "name": "Campaign",
            "object_type_unique_key": "service::portal-object",
            "privacy_kind": "PUBLIC",
            "workspace_id": 5,
            "owner_ids": [7],
            "relations": [{"kind": "DEPENDENCY", "target_id": "9"}],
        },
        {"create_object": {"id": "1"}},
        "create_object(",
        {
            "name": "Campaign",
            "object_type_unique_key": "service::portal-object",
            "privacy_kind": "PUBLIC",
            "workspace_id": "5",
            "owner_ids": ["7"],
            "relations": [{"kind": "DEPENDENCY", "target_id": "9"}],
        },
        {"object": {"id": "1"}},
    ),
    (
        "monday.update_object",
        {"object_id": "1", "privacy_kind": "PRIVATE"},
        {"update_object": {"id": "1", "privacy_kind": "PRIVATE"}},
        "update_object(id: $id, input: $input)",
        {"id": "1", "input": {"privacy_kind": "PRIVATE"}},
        {"object": {"id": "1", "privacy_kind": "PRIVATE"}},
    ),
    (
        "monday.add_subscribers_to_object",
        {"object_id": "1", "user_ids": [7, 8], "kind": "OWNER"},
        {"add_subscribers_to_object": {"id": "1"}},
        "add_subscribers_to_object(",
        {"id": "1", "user_ids": ["7", "8"], "kind": "OWNER"},
        {"object": {"id": "1"}},
    ),
    (
        "monday.archive_object",
        {"object_id": "1"},
        {"archive_object": {"id": "1", "state": "ARCHIVED"}},
        "archive_object(id: $id)",
        {"id": "1"},
        {"object": {"id": "1", "state": "ARCHIVED"}},
    ),
    (
        "monday.delete_object",
        {"object_id": "1"},
        {"delete_object": {"id": "1", "state": "DELETED"}},
        "delete_object(id: $id)",
        {"id": "1"},
        {"object": {"id": "1", "state": "DELETED"}},
    ),
    (
        "monday.list_object_relations",
        {"object_id": "1", "direction": "INCOMING"},
        {"object_relations": [{"id": "27", "kind": "dependency"}]},
        "object_relations(",
        {"object_id": "1", "direction": "INCOMING"},
        {"relations": [{"id": "27", "kind": "dependency"}]},
    ),
    (
        "monday.create_object_relations",
        {"object_id": "1", "relations": [{"kind": "ALIAS", "target_id": "9"}]},
        {"create_object_relations": [{"id": "28"}]},
        "create_object_relations(",
        {"source_object_id": "1", "relations": [{"kind": "ALIAS", "target_id": "9"}]},
        {"relations": [{"id": "28"}]},
    ),
    (
        "monday.delete_object_relations",
        {"object_id": "1", "relation_id": "27"},
        {"delete_object_relation": 1},
        "delete_object_relation(",
        {"source_object_id": "1", "relation_id": "27"},
        {"deleted_count": 1},
    ),
    (
        "monday.list_object_schemas",
        {"names": ["project_tracker"], "page": 2},
        {"get_object_schemas": [{"id": "1", "name": "project_tracker"}]},
        "get_object_schemas(",
        {"names": ["project_tracker"], "page": 2, "limit": 25},
        {"object_schemas": [{"id": "1", "name": "project_tracker"}]},
    ),
    (
        "monday.create_object_schema",
        {"name": "project_tracker", "description": "Std"},
        {"create_object_schema": {"id": "1", "revision": 0}},
        "create_object_schema(",
        {"name": "project_tracker", "description": "Std"},
        {"object_schema": {"id": "1", "revision": 0}},
    ),
    (
        "monday.update_object_schema",
        {"object_schema_id": "1", "revision": 0, "description": "New"},
        {"update_object_schema": {"id": "1", "revision": 1}},
        "update_object_schema(",
        {"id": "1", "revision": 0, "description": "New"},
        {"object_schema": {"id": "1", "revision": 1}},
    ),
    (
        "monday.delete_object_schema",
        {"object_schema_name": "project_tracker"},
        {"delete_object_schema": {"id": "1"}},
        "delete_object_schema(id: $id, name: $name)",
        {"name": "project_tracker"},
        {"object_schema": {"id": "1"}},
    ),
    (
        "monday.create_object_schema_columns",
        {
            "object_schema_id": "1",
            "columns": [
                {
                    "type": "status",
                    "title": "Phase",
                    "policy": {"can_override": ["title"], "cannot_delete": False},
                }
            ],
        },
        {"create_object_schema_columns": {"id": "1"}},
        "$columns: [CreateObjectSchemaColumnInput!]!",
        {
            "object_schema_id": "1",
            "columns": [
                {
                    "type": "status",
                    "title": "Phase",
                    "policy": {"can_override": ["title"], "cannot_delete": False},
                }
            ],
        },
        {"object_schema": {"id": "1"}},
    ),
    (
        "monday.update_object_schema_columns",
        {"object_schema_id": "1", "columns": [{"column_id": "c1", "title": "Stage"}]},
        {"update_object_schema_columns": {"id": "1"}},
        "$columns: [UpdateObjectSchemaColumnInput!]!",
        {"object_schema_id": "1", "columns": [{"column_id": "c1", "title": "Stage"}]},
        {"object_schema": {"id": "1"}},
    ),
    (
        "monday.delete_object_schema_columns",
        {"object_schema_id": "1", "column_ids": ["c1"]},
        {
            "bulk_object_schema_column_actions": [
                {"action": "DELETE_OBJECT_SCHEMA_COLUMNS", "object_schema": {"id": "1"}}
            ]
        },
        "bulk_object_schema_column_actions(",
        {
            "object_schema_id": "1",
            "actions": [
                {
                    "action": "DELETE_OBJECT_SCHEMA_COLUMNS",
                    "delete_object_schema_columns": {"column_ids": ["c1"]},
                }
            ],
        },
        {"object_schema": {"id": "1"}},
    ),
    (
        "monday.set_object_schema_column_state",
        {"object_schema_id": "1", "column_id": "c1", "action": "DEACTIVATE"},
        {"set_object_schema_column_active_state": {"id": "1"}},
        "set_object_schema_column_active_state(",
        {"object_schema_id": "1", "column_id": "c1", "action": "DEACTIVATE"},
        {"object_schema": {"id": "1"}},
    ),
    (
        "monday.bulk_object_schema_column_actions",
        {
            "object_schema_id": "1",
            "actions": [
                {"action": "DELETE_OBJECT_SCHEMA_COLUMNS", "column_ids": [5]},
                {
                    "action": "UPDATE_OBJECT_SCHEMA_COLUMNS",
                    "columns": [{"column_id": "c1"}],
                },
            ],
        },
        {
            "bulk_object_schema_column_actions": [
                {"action": "DELETE_OBJECT_SCHEMA_COLUMNS"}
            ]
        },
        "bulk_object_schema_column_actions(",
        {
            "object_schema_id": "1",
            "actions": [
                {
                    "action": "DELETE_OBJECT_SCHEMA_COLUMNS",
                    "delete_object_schema_columns": {"column_ids": ["5"]},
                },
                {
                    "action": "UPDATE_OBJECT_SCHEMA_COLUMNS",
                    "update_object_schema_columns": {"columns": [{"column_id": "c1"}]},
                },
            ],
        },
        {"results": [{"action": "DELETE_OBJECT_SCHEMA_COLUMNS"}]},
    ),
    (
        "monday.connect_board_to_object_schema",
        {"object_schema_id": "1", "board_id": 11},
        {"connect_board_to_object_schema": {"id": "11", "object_schema_id": "1"}},
        "connect_board_to_object_schema(",
        {"object_schema_id": "1", "board_id": "11"},
        {"board": {"id": "11", "object_schema_id": "1"}},
    ),
    (
        "monday.detach_boards_from_object_schema",
        {"board_ids": [11, 12]},
        {"detach_boards_from_object_schema": [{"board_id": "11", "success": True}]},
        "detach_boards_from_object_schema(board_ids: $board_ids)",
        {"board_ids": ["11", "12"]},
        {"results": [{"board_id": "11", "success": True}]},
    ),
    (
        "monday.list_articles",
        {"object_ids": [123], "workspace_ids": [9]},
        {"articles": [{"metadata": {"object_id": "123"}, "blocks": []}]},
        "articles(",
        {"object_ids": ["123"], "workspace_ids": ["9"], "limit": 25},
        {"articles": [{"metadata": {"object_id": "123"}, "blocks": []}]},
    ),
    (
        "monday.list_article_blocks",
        {"article_id": "123", "page": 2, "limit": 10},
        {"article_blocks": [{"id": "b1"}]},
        "article_blocks(object_id: $object_id, limit: $limit, page: $page)",
        {"object_id": "123", "page": 2, "limit": 10},
        {"blocks": [{"id": "b1"}]},
    ),
    (
        "monday.search_knowledge_base",
        {"query": "reset password", "limit": 3},
        {"knowledge_base_search": {"answer": "Go to settings", "raw_snippets": []}},
        "knowledge_base_search(query: $query, limit: $limit)",
        {"query": "reset password", "limit": 3},
        {"result": {"answer": "Go to settings", "raw_snippets": []}},
    ),
    (
        "monday.create_article",
        {"workspace_id": 9, "name": "Getting started"},
        {"create_article": {"object_id": "123", "state": "draft"}},
        "create_article(",
        {"workspace_id": "9", "name": "Getting started"},
        {"article": {"object_id": "123", "state": "draft"}},
    ),
    (
        "monday.publish_article",
        {"article_id": "123", "privacy_kind": "PRIVATE", "add_subscriber_ids": [7]},
        {"publish_article": {"object_id": "123", "privacy_kind": "PRIVATE"}},
        "publish_article(",
        {"object_id": "123", "privacy_kind": "PRIVATE", "add_subscriber_ids": ["7"]},
        {"article": {"object_id": "123", "privacy_kind": "PRIVATE"}},
    ),
    (
        "monday.delete_article",
        {"article_id": "123"},
        {"delete_article": {"object_id": "123", "state": "deleted"}},
        "delete_article(object_id: $object_id)",
        {"object_id": "123"},
        {"article": {"object_id": "123", "state": "deleted"}},
    ),
    (
        "monday.create_portfolio",
        {"name": "Portfolio", "privacy": "private", "workspace_id": "12"},
        {"create_portfolio": {"success": True, "message": "ok"}},
        "create_portfolio(",
        {
            "boardName": "Portfolio",
            "boardPrivacy": "private",
            "destinationWorkspaceId": 12,
        },
        {"result": {"success": True, "message": "ok"}},
    ),
    (
        "monday.create_project",
        {"name": "Q1", "workspace_id": 5, "resource_planner": True},
        {"create_project": {"success": True}},
        "create_project(input: $input)",
        {
            "input": {
                "name": "Q1",
                "board_kind": "public",
                "workspace_id": "5",
                "companions": ["resource_planner"],
            }
        },
        {"result": {"success": True}},
    ),
    (
        "monday.convert_board_to_project",
        {
            "board_id": 11,
            "status_column_id": "status",
            "owner_column_id": "person",
            "timeline_column_id": "timeline",
        },
        {"convert_board_to_project": {"success": True, "projectId": "11"}},
        "convert_board_to_project(input: $input)",
        {
            "input": {
                "board_id": "11",
                "column_mappings": {
                    "project_status": "status",
                    "project_owner": "person",
                    "project_timeline": "timeline",
                },
            }
        },
        {"result": {"success": True, "projectId": "11"}},
    ),
    (
        "monday.connect_project_to_portfolio",
        {"project_board_id": 11, "portfolio_board_id": 22},
        {"connect_project_to_portfolio": {"success": True, "portfolio_item_id": "9"}},
        "connect_project_to_portfolio(",
        {"projectBoardId": "11", "portfolioBoardId": "22"},
        {"result": {"success": True, "portfolio_item_id": "9"}},
    ),
    (
        "monday.list_directory_resources",
        {"limit": 10, "cursor": "c1"},
        {
            "get_directory_resources": {
                "id": "d",
                "cursor": "c2",
                "resources": [{"id": "1"}],
            }
        },
        "get_directory_resources(",
        {"limit": 10, "cursor": "c1"},
        {"resources": [{"id": "1"}], "cursor": "c2"},
    ),
    (
        "monday.update_directory_resource_attributes",
        {"attribute": "SKILLS", "resource_ids": [1, 2], "values": ["React"]},
        {"update_directory_resources_attributes": {"success": True}},
        "update_directory_resources_attributes(",
        {"attribute": "SKILLS", "resource_ids": ["1", "2"], "values": ["React"]},
        {"success": True},
    ),
    (
        "monday.list_custom_activities",
        {},
        {"custom_activity": [{"id": "ca1", "name": "Call"}]},
        "custom_activity {",
        {},
        {"custom_activities": [{"id": "ca1", "name": "Call"}]},
    ),
    (
        "monday.create_custom_activity",
        {"name": "Call", "color": "SLATE_BLUE", "icon_id": "TRIPOD"},
        {"create_custom_activity": {"id": "ca1"}},
        "create_custom_activity(",
        {"name": "Call", "color": "SLATE_BLUE", "icon_id": "TRIPOD"},
        {"custom_activity": {"id": "ca1"}},
    ),
    (
        "monday.delete_custom_activity",
        {"custom_activity_id": "ca1"},
        {"delete_custom_activity": {"id": "ca1", "name": "Call"}},
        "delete_custom_activity(id: $id)",
        {"id": "ca1"},
        {"custom_activity": {"id": "ca1", "name": "Call"}},
    ),
    (
        "monday.get_item_timeline",
        {"item_id": 55, "limit": 5, "cursor": "c1", "skip_connected_items": True},
        {
            "timeline": {
                "timeline_items_page": {
                    "cursor": "c2",
                    "timeline_items": [{"id": "t1"}],
                }
            }
        },
        "timeline_items_page(limit: $limit, cursor: $cursor)",
        {"id": "55", "limit": 5, "cursor": "c1", "skipConnectedItems": True},
        {"timeline_items": [{"id": "t1"}], "cursor": "c2"},
    ),
    (
        "monday.get_timeline_item",
        {"timeline_item_id": "t1"},
        {"timeline_item": {"id": "t1", "title": "Call"}},
        "timeline_item(id: $id)",
        {"id": "t1"},
        {"timeline_item": {"id": "t1", "title": "Call"}},
    ),
    (
        "monday.create_timeline_item",
        {
            "item_id": 55,
            "custom_activity_id": "ca1",
            "title": "Intro call",
            "timestamp": "2026-10-01T10:00:00Z",
            "summary": "Kickoff",
            "start_time": "2026-10-01T10:00:00Z",
            "end_time": "2026-10-01T10:30:00Z",
        },
        {"create_timeline_item": {"id": "t2"}},
        "create_timeline_item(",
        {
            "item_id": "55",
            "custom_activity_id": "ca1",
            "title": "Intro call",
            "timestamp": "2026-10-01T10:00:00Z",
            "summary": "Kickoff",
            "time_range": {
                "start_timestamp": "2026-10-01T10:00:00Z",
                "end_timestamp": "2026-10-01T10:30:00Z",
            },
        },
        {"timeline_item": {"id": "t2"}},
    ),
    (
        "monday.delete_timeline_item",
        {"timeline_item_id": "t2"},
        {"delete_timeline_item": {"id": "t2"}},
        "delete_timeline_item(id: $id)",
        {"id": "t2"},
        {"deleted_timeline_item_id": "t2"},
    ),
    (
        "monday.list_work_schedules",
        {"name": "Standard", "limit": 10},
        {"work_schedules": {"work_schedules": [{"id": "ws1"}], "cursor": "c2"}},
        "work_schedules(ids: $ids, limit: $limit, name: $name, cursor: $cursor)",
        {"name": "Standard", "limit": 10},
        {"work_schedules": [{"id": "ws1"}], "cursor": "c2"},
    ),
    (
        "monday.list_time_off_schedules",
        {"ids": [3]},
        {"time_offs": {"time_offs": [{"id": "3"}], "cursor": None}},
        "time_offs(",
        {"ids": ["3"]},
        {"time_offs": [{"id": "3"}], "cursor": None},
    ),
    (
        "monday.get_resource_availability",
        {"user_ids": [7]},
        {"resources_availability": {"default_work_schedule_id": "ws1"}},
        "resources_availability(user_ids: $user_ids, team_ids: $team_ids)",
        {"user_ids": ["7"]},
        {"availability": {"default_work_schedule_id": "ws1"}},
    ),
    (
        "monday.get_availability_defaults",
        {},
        {"account_availability_defaults": {"work_schedule": {"id": "ws1"}}},
        "account_availability_defaults",
        {},
        {"defaults": {"work_schedule": {"id": "ws1"}}},
    ),
    (
        "monday.list_user_pto",
        {"user_ids": [7]},
        {"user_pto": [{"user_id": "7", "entries": []}]},
        "user_pto(user_ids: $user_ids)",
        {"user_ids": ["7"]},
        {"user_pto": [{"user_id": "7", "entries": []}]},
    ),
    (
        "monday.create_work_schedules",
        {
            "schedules": [
                {
                    "name": "Std",
                    "days": [
                        {"week_day": "MONDAY", "is_active": True, "start_time": "09:00"}
                    ],
                }
            ]
        },
        {"create_work_schedule": [{"success": True, "work_schedule": {"id": "ws1"}}]},
        "create_work_schedule(inputs: $inputs)",
        {
            "inputs": [
                {
                    "name": "Std",
                    "days": [
                        {"week_day": "MONDAY", "is_active": True, "start_time": "09:00"}
                    ],
                }
            ]
        },
        {"results": [{"success": True, "work_schedule": {"id": "ws1"}}]},
    ),
    (
        "monday.update_work_schedule",
        {"work_schedule_id": "ws1", "name": "Summer"},
        {"update_work_schedule": {"success": True}},
        "update_work_schedule(id: $id, input: $input)",
        {"id": "ws1", "input": {"name": "Summer"}},
        {"result": {"success": True}},
    ),
    (
        "monday.delete_work_schedules",
        {"work_schedule_ids": ["ws1"]},
        {"delete_work_schedule": [{"id": "ws1", "success": True}]},
        "delete_work_schedule(ids: $ids)",
        {"ids": ["ws1"]},
        {"results": [{"id": "ws1", "success": True}]},
    ),
    (
        "monday.assign_work_schedule",
        {"work_schedule_id": "ws1", "user_ids": [7], "team_ids": [8]},
        {"assign_work_schedule": {"users": [{"user_id": "7", "success": True}]}},
        "assign_work_schedule(input: $input)",
        {"input": {"user_ids": ["7"], "team_ids": ["8"], "work_schedule_id": "ws1"}},
        {"result": {"users": [{"user_id": "7", "success": True}]}},
    ),
    (
        "monday.unassign_work_schedule",
        {"team_ids": [8]},
        {"unassign_work_schedule": {"teams": [{"team_id": "8", "success": True}]}},
        "unassign_work_schedule(user_ids: $user_ids, team_ids: $team_ids)",
        {"team_ids": ["8"]},
        {"result": {"teams": [{"team_id": "8", "success": True}]}},
    ),
    (
        "monday.create_time_off_schedules",
        {
            "schedules": [
                {
                    "name": "Holidays",
                    "entries": [
                        {"name": "NYD", "start": "2027-01-01", "end": "2027-01-01"}
                    ],
                }
            ]
        },
        {"create_time_off": [{"success": True}]},
        "create_time_off(inputs: $inputs)",
        {
            "inputs": [
                {
                    "name": "Holidays",
                    "entries": [
                        {"name": "NYD", "start": "2027-01-01", "end": "2027-01-01"}
                    ],
                }
            ]
        },
        {"results": [{"success": True}]},
    ),
    (
        "monday.update_time_off_schedule",
        {"time_off_id": "to1", "name": "Global"},
        {"update_time_off": {"success": True}},
        "update_time_off(id: $id, input: $input)",
        {"id": "to1", "input": {"name": "Global"}},
        {"result": {"success": True}},
    ),
    (
        "monday.delete_time_off_schedules",
        {"time_off_ids": ["to1"]},
        {"delete_time_off": [{"id": "to1", "success": True}]},
        "delete_time_off(ids: $ids)",
        {"ids": ["to1"]},
        {"results": [{"id": "to1", "success": True}]},
    ),
    (
        "monday.assign_time_off_schedule",
        {"time_off_id": "to1", "user_ids": [7]},
        {"assign_time_off": {"users": []}},
        "assign_time_off(input: $input)",
        {"input": {"user_ids": ["7"], "time_off_id": "to1"}},
        {"result": {"users": []}},
    ),
    (
        "monday.unassign_time_off_schedule",
        {"user_ids": [7]},
        {"unassign_time_off": {"users": []}},
        "unassign_time_off(",
        {"user_ids": ["7"]},
        {"result": {"users": []}},
    ),
    (
        "monday.create_time_off_entries",
        {
            "entries": [
                {
                    "time_off_id": 4,
                    "name": "NYD",
                    "start": "2027-01-01",
                    "end": "2027-01-01",
                }
            ]
        },
        {"create_time_off_entry": [{"success": True}]},
        "$inputs: [CreateTimeOffEntryInput!]!",
        {
            "inputs": [
                {
                    "time_off_id": "4",
                    "name": "NYD",
                    "start": "2027-01-01",
                    "end": "2027-01-01",
                }
            ]
        },
        {"results": [{"success": True}]},
    ),
    (
        "monday.update_time_off_entries",
        {"entries": [{"id": 9, "name": "Xmas Eve"}]},
        {"update_time_off_entry": [{"success": True}]},
        "$inputs: [UpdateTimeOffEntryInput!]!",
        {"inputs": [{"id": "9", "name": "Xmas Eve"}]},
        {"results": [{"success": True}]},
    ),
    (
        "monday.delete_time_off_entries",
        {"entry_ids": [9]},
        {"delete_time_off_entry": [{"id": "9", "success": True}]},
        "delete_time_off_entry(ids: $ids)",
        {"ids": ["9"]},
        {"results": [{"id": "9", "success": True}]},
    ),
    (
        "monday.create_pto_entries",
        {"entries": [{"user_id": 7, "start": "2026-08-01", "end": "2026-08-05"}]},
        {"create_pto_entry": [{"success": True}]},
        "$inputs: [CreatePtoEntryInput!]!",
        {"inputs": [{"user_id": "7", "start": "2026-08-01", "end": "2026-08-05"}]},
        {"results": [{"success": True}]},
    ),
    (
        "monday.update_pto_entries",
        {"entries": [{"id": 12, "end": "2026-08-06"}]},
        {"update_pto_entry": [{"success": True}]},
        "$inputs: [UpdatePtoEntryInput!]!",
        {"inputs": [{"id": "12", "end": "2026-08-06"}]},
        {"results": [{"success": True}]},
    ),
    (
        "monday.delete_pto_entries",
        {"entry_ids": [12]},
        {"delete_pto_entry": [{"id": "12", "success": True}]},
        "delete_pto_entry(ids: $ids)",
        {"ids": ["12"]},
        {"results": [{"id": "12", "success": True}]},
    ),
    (
        "monday.bulk_archive_items",
        {"board_id": 11, "item_ids": [1, 2]},
        {"bulk_archive_items": {"job_id": "j1"}},
        "bulk_archive_items(board_id: $board_id, item_ids: $item_ids)",
        {"board_id": "11", "item_ids": ["1", "2"]},
        {"job_id": "j1"},
    ),
    (
        "monday.bulk_delete_items",
        {"board_id": 11, "item_ids": ["3"]},
        {"bulk_delete_items": {"job_id": "j2"}},
        "bulk_delete_items(board_id: $board_id, item_ids: $item_ids)",
        {"board_id": "11", "item_ids": ["3"]},
        {"job_id": "j2"},
    ),
    (
        "monday.get_job_status",
        {"job_id": "j1"},
        {"job_status": {"id": "j1", "status": "COMPLETED"}},
        "job_status(job_id: $job_id)",
        {"job_id": "j1"},
        {"job": {"id": "j1", "status": "COMPLETED"}},
    ),
    (
        "monday.get_items_history",
        {
            "board_id": 11,
            "at_timestamps": ["2026-09-01"],
            "column_ids": ["status"],
            "item_ids": [5],
            "limit": 10,
            "after": "c1",
        },
        {
            "items_history": {
                "results": [{"item_id": "5", "entries": []}],
                "after": "c2",
                "earliest_available": "2026-01-01",
                "range_limit_reason": None,
            }
        },
        "items_history(query: $query)",
        {
            "query": {
                "from": {"type": "TABLE", "id": "11"},
                "at_timestamps": ["2026-09-01"],
                "limit": 10,
                "select": [
                    {
                        "type": "COLUMN",
                        "as": "status",
                        "column": {"column_id": "status"},
                    }
                ],
                "query": {"ids": ["5"]},
                "after": "c1",
            }
        },
        {
            "items": [{"item_id": "5", "entries": []}],
            "after": "c2",
            "earliest_available": "2026-01-01",
            "range_limit_reason": None,
        },
    ),
    (
        "monday.create_status_column",
        {
            "board_id": 11,
            "title": "Stage",
            "column_id": "stage",
            "after_column_id": "name",
            "labels": [{"label": "Done", "color": "done_green", "index": 1}],
        },
        {"create_status_column": {"id": "stage", "revision": "r1"}},
        "create_status_column(",
        {
            "board_id": "11",
            "title": "Stage",
            "id": "stage",
            "after_column_id": "name",
            "defaults": {
                "labels": [{"label": "Done", "color": "done_green", "index": 1}]
            },
        },
        {"column": {"id": "stage", "revision": "r1"}},
    ),
    (
        "monday.update_status_column",
        {
            "board_id": 11,
            "column_id": "stage",
            "revision": "r1",
            "labels": [
                {"id": 1, "label": "Shipped", "color": "done_green", "index": 1}
            ],
        },
        {"update_status_column": {"id": "stage", "revision": "r2"}},
        "update_status_column(",
        {
            "board_id": "11",
            "id": "stage",
            "revision": "r1",
            "settings": {
                "labels": [
                    {"id": 1, "label": "Shipped", "color": "done_green", "index": 1}
                ]
            },
        },
        {"column": {"id": "stage", "revision": "r2"}},
    ),
    (
        "monday.create_dropdown_column",
        {
            "board_id": 11,
            "title": "Region",
            "labels": [{"label": "EMEA"}, {"label": "APAC"}],
            "limit_select": True,
            "label_limit_count": 1,
        },
        {"create_dropdown_column": {"id": "dropdown_1"}},
        "create_dropdown_column(",
        {
            "board_id": "11",
            "title": "Region",
            "defaults": {
                "labels": [{"label": "EMEA"}, {"label": "APAC"}],
                "limit_select": True,
                "label_limit_count": 1,
            },
        },
        {"column": {"id": "dropdown_1"}},
    ),
    (
        "monday.update_dropdown_column",
        {"board_id": 11, "column_id": "dropdown_1", "revision": "r1", "title": "Area"},
        {"update_dropdown_column": {"id": "dropdown_1", "title": "Area"}},
        "update_dropdown_column(",
        {"board_id": "11", "id": "dropdown_1", "revision": "r1", "title": "Area"},
        {"column": {"id": "dropdown_1", "title": "Area"}},
    ),
    (
        "monday.update_notification_setting",
        {
            "setting_kind": "mentions",
            "channel": "Email",
            "enabled": False,
            "user_id": 7,
        },
        {"update_notification_setting": [{"kind": "mentions"}]},
        "update_notification_setting(",
        {
            "scope_type": "User",
            "scope_id": 7,
            "setting_kind": "mentions",
            "channel": "Email",
            "enabled": False,
        },
        {"settings": [{"kind": "mentions"}]},
    ),
    (
        "monday.delete_doc_blocks",
        {"block_ids": ["b1", "b2"]},
        {"delete_doc_blocks": [{"id": "b1"}, {"id": "b2"}]},
        "delete_doc_blocks(block_ids: $block_ids)",
        {"block_ids": ["b1", "b2"]},
        {"deleted_block_ids": ["b1", "b2"]},
    ),
    (
        "monday.update_article_block",
        {"block_id": "ab1", "content": {"deltaFormat": [{"insert": "Hi"}]}},
        {"update_article_block": {"id": "ab1", "type": "normal_text"}},
        "update_article_block(block_id: $block_id, content: $content)",
        {"block_id": "ab1", "content": '{"deltaFormat": [{"insert": "Hi"}]}'},
        {"block": {"id": "ab1", "type": "normal_text"}},
    ),
    (
        "monday.publish_object",
        {"object_id": 42},
        {"publish_object": {"success": True}},
        "publish_object(id: $id)",
        {"id": "42"},
        {"success": True},
    ),
    (
        "monday.unpublish_object",
        {"object_id": 42},
        {"unpublish_object": {"success": False}},
        "unpublish_object(id: $id)",
        {"id": "42"},
        {"success": False},
    ),
    (
        "monday.list_board_automations",
        {"board_id": 11, "limit": 10, "cursor": "c1"},
        {
            "board_automations": {
                "cursor": "c2",
                "items": [{"id": "a1", "title": "Notify"}],
            }
        },
        "board_automations(",
        {"board_ids": ["11"], "limit": 10, "cursor": "c1"},
        {"automations": [{"id": "a1", "title": "Notify"}], "cursor": "c2"},
    ),
    (
        "monday.delete_board_automation",
        {"board_id": 11, "automation_id": "a1"},
        {"delete_board_automation": {"is_success": True}},
        "delete_board_automation(id: $id, board_id: $board_id)",
        {"id": "a1", "board_id": "11"},
        {"deleted": True},
    ),
    (
        "monday.list_board_dependencies",
        {
            "board_id": 11,
            "limit": 50,
            "page": 2,
            "include_items_without_predecessors": False,
        },
        {
            "board_dependencies": {
                "total_count": 1,
                "items": [{"item_id": "5", "predecessors": []}],
            }
        },
        "board_dependencies(",
        {
            "board_id": "11",
            "limit": 50,
            "page": 2,
            "include_items_without_predecessors": False,
        },
        {"items": [{"item_id": "5", "predecessors": []}], "total_count": 1},
    ),
    (
        "monday.get_item_dependencies",
        {"board_id": 11, "item_id": 5},
        {
            "item_dependency": {
                "item_id": "5",
                "predecessors": [
                    {"source_item_id": "4", "dependency_type": "FS", "lag": 0}
                ],
            }
        },
        "item_dependency(board_id: $board_id, item_id: $item_id)",
        {"board_id": "11", "item_id": "5"},
        {
            "dependency": {
                "item_id": "5",
                "predecessors": [
                    {"source_item_id": "4", "dependency_type": "FS", "lag": 0}
                ],
            }
        },
    ),
    (
        "monday.list_sprints",
        {"sprint_ids": [9]},
        {"sprints": [{"id": "9", "name": "Sprint 1", "state": "ACTIVE"}]},
        "sprints(ids: $ids)",
        {"ids": ["9"]},
        {"sprints": [{"id": "9", "name": "Sprint 1", "state": "ACTIVE"}]},
    ),
]


class TestNewCapabilities:
    @pytest.mark.parametrize(
        "capability,params,data,operation,variables,expected",
        NEW_CAPABILITY_CASES,
        ids=[c[0] for c in NEW_CAPABILITY_CASES],
    )
    def test_request_and_shape(
        self, capability, params, data, operation, variables, expected
    ):
        result, session = _run(capability, params, data)
        method, url, body, headers = _sent(session)
        assert method == "POST"
        assert url == "https://api.monday.com/v2"
        assert headers["Authorization"] == "test-token"
        assert headers["API-Version"] == "2026-10"
        assert operation in body["query"]
        sent_vars = body.get("variables") or {}
        for key, value in variables.items():
            assert sent_vars[key] == value, key
        assert result == expected

    @pytest.mark.parametrize(
        "capability",
        [
            "monday.activate_users",
            "monday.create_team",
            "monday.add_users_to_team",
            "monday.update_workspace",
            "monday.delete_folder",
            "monday.update_board",
            "monday.change_column_value",
            "monday.update_column",
            "monday.update_group",
            "monday.list_items_by_ids",
            "monday.duplicate_item",
            "monday.change_item_position",
            "monday.edit_update",
            "monday.list_replies",
            "monday.create_or_get_tag",
            "monday.create_doc",
            "monday.create_doc_block",
            "monday.export_doc_markdown",
            "monday.list_views",
            "monday.update_users",
        ],
    )
    def test_missing_required_params(self, capability):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_required_message_names_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.update_group", {"board_id": "1"}, CREDS)
        assert "board_id, group_id, group_attribute, and new_value are required" in (
            exc.value.message
        )

    def test_idempotency_key_sent_as_header(self):
        _, session = _run(
            "monday.duplicate_item",
            {"board_id": "1", "item_id": "2", "idempotency_key": "k-1"},
            {"duplicate_item": {"id": "3"}},
        )
        _, _, _, headers = _sent(session)
        assert headers["Idempotency-Key"] == "k-1"

    def test_no_idempotency_header_by_default(self):
        _, session = _run(
            "monday.duplicate_item",
            {"board_id": "1", "item_id": "2"},
            {"duplicate_item": {"id": "3"}},
        )
        _, _, _, headers = _sent(session)
        assert "Idempotency-Key" not in headers

    def test_update_board_parses_json_result(self):
        result, session = _run(
            "monday.update_board",
            {"board_id": "1", "board_attribute": "name", "new_value": "New"},
            {"update_board": '{"success": true, "undo_data": null}'},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["board_attribute"] == "name"
        assert result == {"result": {"success": True, "undo_data": None}}

    def test_create_doc_in_workspace(self):
        result, session = _run(
            "monday.create_doc",
            {"workspace_id": 3, "name": "Spec", "kind": "private"},
            {"create_doc": {"id": "d1"}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["location"] == {
            "workspace": {"workspace_id": "3", "name": "Spec", "kind": "private"}
        }
        assert result == {"doc": {"id": "d1"}}

    def test_create_doc_in_item_column(self):
        _, session = _run(
            "monday.create_doc",
            {"item_id": 5, "column_id": "doc"},
            {"create_doc": {"id": "d2"}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["location"] == {
            "board": {"item_id": "5", "column_id": "doc"}
        }

    def test_create_doc_item_needs_column(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.create_doc", {"item_id": "5"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_change_item_position_needs_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.change_item_position", {"item_id": "5"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_change_item_position_to_group_top(self):
        _, session = _run(
            "monday.change_item_position",
            {"item_id": "5", "group_id": "g2", "group_top": False},
            {"change_item_position": {"id": "5"}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"] == {
            "item_id": "5",
            "group_id": "g2",
            "group_top": False,
        }

    def test_update_users_rejects_empty_attributes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.update_users",
                {"user_updates": [{"user_id": "1", "attributes": {}}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_users_role_needs_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.update_users_role", {"user_ids": ["1"]}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_workspace_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.update_workspace", {"workspace_id": "3"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_folder_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.update_folder", {"folder_id": "f1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_board_updates_date_range_must_be_paired(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.list_board_updates", {"from_date": "2026-01-01"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_board_updates_scoped_to_board(self):
        result, session = _run(
            "monday.list_board_updates",
            {"board_id": "11", "board_updates_only": True},
            {"boards": [{"updates": [{"id": "u1"}]}]},
        )
        _, _, body, _ = _sent(session)
        assert "boards(ids: $board_ids)" in body["query"]
        assert body["variables"]["board_ids"] == ["11"]
        assert body["variables"]["board_updates_only"] is True
        assert result == {"updates": [{"id": "u1"}]}

    def test_list_views_board_not_found(self):
        adapter = _adapter_with(fake_session([_gql_ok({"boards": []})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_views", {"board_id": "1"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_list_doc_blocks_doc_not_found(self):
        adapter = _adapter_with(fake_session([_gql_ok({"docs": []})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_doc_blocks", {"doc_id": "1"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_change_column_value_labels_priority(self):
        result, _ = _run(
            "monday.change_column_value",
            {
                "board_id": "1",
                "item_id": "2",
                "column_id": "priority",
                "value": {"label": "High"},
                "create_labels_if_missing": True,
            },
            {
                "change_column_value": {
                    "id": "2",
                    "column_values": [
                        {"id": "priority", "text": "High", "type": "status"}
                    ],
                }
            },
        )
        assert result["item"]["priority_label"] == "high"


class TestDeclaredParamsHonoured:
    def test_list_boards_forwards_filters(self):
        _, session = _run(
            "monday.list_boards",
            {
                "limit": 10,
                "page": 2,
                "ids": [1],
                "workspace_ids": [3],
                "state": "archived",
            },
            {"boards": []},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"] == {
            "limit": 10,
            "page": 2,
            "ids": ["1"],
            "workspace_ids": ["3"],
            "state": "archived",
        }

    def test_list_items_returns_cursor_and_forwards_query_params(self):
        query_params = {"rules": [{"column_id": "status", "compare_value": [1]}]}
        result, session = _run(
            "monday.list_items",
            {"board_id": "1", "query_params": query_params},
            {"boards": [{"items_page": {"cursor": "c1", "items": [{"id": "5"}]}}]},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["query_params"] == query_params
        assert result == {"items": [{"id": "5"}], "cursor": "c1"}

    def test_list_items_with_cursor_uses_next_items_page(self):
        result, session = _run(
            "monday.list_items",
            {"board_id": "1", "cursor": "c1", "limit": 50},
            {"next_items_page": {"cursor": None, "items": [{"id": "6"}]}},
        )
        _, _, body, _ = _sent(session)
        assert "next_items_page(" in body["query"]
        assert body["variables"] == {"cursor": "c1", "limit": 50}
        assert result == {"items": [{"id": "6"}], "cursor": None}

    def test_list_updates_forwards_page(self):
        _, session = _run(
            "monday.list_updates",
            {"item_id": "5", "page": 3},
            {"items": [{"updates": []}]},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["page"] == 3

    def test_create_group_forwards_color(self):
        _, session = _run(
            "monday.create_group",
            {"board_id": "1", "group_name": "G", "color": "#ff642e"},
            {"create_group": {"id": "g1"}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["group_color"] == "#ff642e"

    def test_create_update_reply_with_parent(self):
        _, session = _run(
            "monday.create_update",
            {"item_id": "5", "body": "reply", "parent_id": "u1"},
            {"create_update": {"id": "u2"}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["parent_id"] == "u1"

    def test_create_item_position_and_labels(self):
        _, session = _run(
            "monday.create_item",
            {
                "board_id": "1",
                "item_name": "X",
                "relative_to": "9",
                "position_relative_method": "before_at",
                "create_labels_if_missing": True,
                "idempotency_key": "abc",
            },
            {"create_item": {"id": "10"}},
        )
        _, _, body, headers = _sent(session)
        assert body["variables"]["relative_to"] == "9"
        assert body["variables"]["position_relative_method"] == "before_at"
        assert body["variables"]["create_labels_if_missing"] is True
        assert headers["Idempotency-Key"] == "abc"


class TestBoardHierarchyAndExports:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.update_board_hierarchy", {"board_id": "1"}),
            (
                "monday.update_board_hierarchy",
                {"board_id": "1", "position_object_id": "2"},
            ),
            ("monday.update_view_table", {"board_id": "1", "view_id": "2"}),
            ("monday.create_board_export", {}),
            ("monday.get_view_schema", {"type": "TABLE"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_export_without_options_sends_board_only(self):
        _, session = _run(
            "monday.create_board_export",
            {"board_id": "11"},
            {"create_board_export": {"download_url": "https://x"}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"] == {"board_id": "11"}
        assert "... on ExportFile { download_url expires_at }" in body["query"]

    def test_export_status_null_is_not_found(self):
        adapter = _adapter_with(fake_session([_gql_ok({"export_job_status": None})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.get_board_export_status", {"job_id": "j"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestBulkBlocksAndAssets:
    def test_create_doc_blocks_caps_batch_size(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.create_doc_blocks",
                {"doc_id": "1", "blocks": [{"divider_block": {}}] * 26},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_item_assets_needs_file_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.update_item_assets",
                {
                    "board_id": "1",
                    "item_id": "2",
                    "column_id": "files",
                    "files": [{"name": "x"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_doc_version_diff_needs_both_dates(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.get_doc_version_diff", {"object_id": "1", "date": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestDashboards:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.create_dashboard", {"name": "x", "workspace_id": "1"}),
            ("monday.update_dashboard", {"dashboard_id": "1"}),
            ("monday.update_dashboard_hierarchy", {"dashboard_id": "1"}),
            ("monday.create_widget", {"parent_kind": "DASHBOARD", "parent_id": "1"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDepartmentsAndFavorites:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.create_department", {}),
            ("monday.update_department", {"department_id": "1"}),
            ("monday.assign_department_members", {"department_id": "1"}),
            ("monday.create_favorite", {"object_id": "1"}),
            (
                "monday.update_favorite_position",
                {"object_id": "1", "object_type": "Board"},
            ),
            (
                "monday.create_favorite",
                {"object_id": "1", "object_type": "Board", "after_object_id": "2"},
            ),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_favorite_into_folder(self):
        _, session = _run(
            "monday.update_favorite_position",
            {"object_id": "1", "object_type": "Board", "folder_id": 7},
            {"update_favorite_position": {"favorite": {"id": "f1"}}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["input"]["newFolder"] == "7"


class TestSearchAndAggregate:
    def test_search_requires_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.search_items", {"board_ids": ["1"]}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_search_declares_only_sent_variables(self):
        _, session = _run(
            "monday.search_users",
            {"query": "Ada"},
            {"search": {"users": {"results": []}}},
        )
        _, _, body, _ = _sent(session)
        assert "query ($query: String!)" in body["query"]
        assert "indexed_data { id name email }" in body["query"]
        assert body["variables"] == {"query": "Ada"}

    def test_aggregate_requires_select(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.aggregate_board", {"board_id": "1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccountMetaAndSettings:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.list_user_activity_logs", {"user_id": "1"}),
            ("monday.list_update_viewers", {}),
            ("monday.get_board_mute_settings", {}),
            (
                "monday.update_board_mute_settings",
                {"board_id": "1", "mute_state": "CUSTOM_SETTINGS"},
            ),
            ("monday.get_notification_settings", {"user_id": "abc"}),
        ],
    )
    def test_rejects_invalid_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_viewers_update_not_found(self):
        adapter = _adapter_with(fake_session([_gql_ok({"updates": []})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.list_update_viewers", {"update_id": "8"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestTemplatesAndAudit:
    def test_use_template_needs_numeric_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.use_template", {"template_id": "abc"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_template_status_null_is_not_found(self):
        adapter = _adapter_with(
            fake_session([_gql_ok({"template_installation_status": None})])
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.get_template_installation_status", {"process_id": "p"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestNotetaker:
    def test_transcript_only_when_requested(self):
        _, session = _run(
            "monday.list_notetaker_meetings",
            {},
            {"notetaker": {"meetings": {"meetings": [], "page_info": {}}}},
        )
        _, _, body, _ = _sent(session)
        assert "transcript" not in body["query"]
        result, session = _run(
            "monday.list_notetaker_meetings",
            {"include_transcript": True},
            {"notetaker": {"meetings": {"meetings": [], "page_info": {}}}},
        )
        _, _, body, _ = _sent(session)
        assert "transcript { text" in body["query"]
        assert result == {"meetings": [], "cursor": None}


class TestSequences:
    def test_enroll_caps_batch_size(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.enroll_items_in_sequence",
                {"sequence_id": "s", "board_id": "1", "item_ids": list(range(51))},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestValidations:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.add_required_column", {"board_id": "1"}),
            ("monday.create_validation_rule", {"board_id": "1"}),
            ("monday.update_validation_rule", {"board_id": "1", "then": {}}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestForms:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.get_form", {}),
            ("monday.create_form", {}),
            ("monday.update_form", {"form_token": "abc"}),
            ("monday.update_form_settings", {"form_token": "abc"}),
            ("monday.set_form_password", {"form_token": "abc"}),
            ("monday.create_form_question", {"form_token": "abc", "title": "x"}),
            ("monday.update_form_question", {"form_token": "abc", "type": "Name"}),
            ("monday.delete_form_tag", {"form_token": "abc"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_set_form_password_does_not_select_password(self):
        result, session = _run(
            "monday.set_form_password",
            {"form_token": "abc", "password": "s3cret"},
            {"set_form_password": {"id": 1, "title": "Survey"}},
        )
        _, _, body, _ = _sent(session)
        assert "password }" not in body["query"]
        assert "s3cret" not in json.dumps(result)


class TestManagedColumns:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.create_status_managed_column", {"title": "x"}),
            ("monday.update_status_managed_column", {"managed_column_id": "mc1"}),
            ("monday.delete_managed_column", {}),
            ("monday.attach_dropdown_managed_column", {"board_id": "1"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_attach_status_sends_no_settings(self):
        _, session = _run(
            "monday.attach_status_managed_column",
            {"board_id": 11, "managed_column_id": "mc1"},
            {"attach_status_managed_column": {"id": "status_1"}},
        )
        _, _, body, _ = _sent(session)
        assert "$settings" not in body["query"]


class TestObjects:
    def test_delete_relations_needs_id_or_delete_all(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.delete_object_relations", {"object_id": "1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_all_relations_omits_relation_id(self):
        result, session = _run(
            "monday.delete_object_relations",
            {"object_id": "1", "delete_all": True},
            {"delete_object_relation": 3},
        )
        _, _, body, _ = _sent(session)
        assert "relation_id" not in body["variables"]
        assert result == {"deleted_count": 3}

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.create_object", {"name": "x", "privacy_kind": "PUBLIC"}),
            ("monday.update_object", {"object_id": "1"}),
            ("monday.add_subscribers_to_object", {"object_id": "1"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestObjectSchemas:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.delete_object_schema", {}),
            ("monday.create_object_schema_columns", {"columns": [{}]}),
            ("monday.update_object_schema", {"object_schema_id": "1"}),
            (
                "monday.bulk_object_schema_column_actions",
                {"object_schema_id": "1", "actions": [{"action": "RENAME"}]},
            ),
        ],
    )
    def test_rejects_bad_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestArticles:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.list_articles", {}),
            ("monday.search_knowledge_base", {}),
            ("monday.publish_article", {"article_id": "1"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPortfolio:
    def test_create_project_rejects_planner_with_template(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.create_project",
                {"name": "Q1", "template_id": "7", "resource_planner": True},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_convert_board_requires_column_mappings(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("monday.convert_board_to_project", {"board_id": "1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestResourceDirectory:
    def test_list_accepts_array_response(self):
        result, _ = _run(
            "monday.list_directory_resources",
            {},
            {"get_directory_resources": [{"cursor": None, "resources": [{"id": "1"}]}]},
        )
        assert result == {"resources": [{"id": "1"}], "cursor": None}

    def test_update_requires_values(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.update_directory_resource_attributes",
                {"attribute": "SKILLS", "resource_ids": ["1"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestTimeline:
    def test_create_timeline_item_needs_both_range_ends(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.create_timeline_item",
                {
                    "item_id": "1",
                    "custom_activity_id": "ca1",
                    "title": "x",
                    "timestamp": "2026-10-01T10:00:00Z",
                    "start_time": "2026-10-01T10:00:00Z",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_custom_activity_requires_icon(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.create_custom_activity",
                {"name": "Call", "color": "GRAY"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestAvailability:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.get_resource_availability", {}),
            ("monday.unassign_work_schedule", {}),
            ("monday.assign_time_off_schedule", {"time_off_id": "to1"}),
            ("monday.update_work_schedule", {"work_schedule_id": "ws1"}),
            ("monday.list_user_pto", {}),
            ("monday.create_pto_entries", {"entries": []}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_by_ids_drops_paging_filters(self):
        _, session = _run(
            "monday.list_work_schedules",
            {"ids": ["ws1"], "name": "x", "cursor": "c"},
            {"work_schedules": {"work_schedules": [], "cursor": None}},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"] == {"ids": ["ws1"]}

    def test_entry_inputs_drop_unknown_keys(self):
        _, session = _run(
            "monday.update_pto_entries",
            {"entries": [{"id": 1, "start": "2026-08-01", "user_id": 5}]},
            {"update_pto_entry": []},
        )
        _, _, body, _ = _sent(session)
        assert body["variables"]["inputs"] == [{"id": "1", "start": "2026-08-01"}]


class TestBulkItemsAndHistory:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.bulk_archive_items", {"board_id": "1"}),
            ("monday.bulk_delete_items", {"item_ids": ["1"]}),
            ("monday.get_job_status", {}),
            ("monday.get_items_history", {"board_id": "1"}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_items_history_defaults_to_all_columns(self):
        _, session = _run(
            "monday.get_items_history",
            {"board_id": "1", "at_timestamps": ["2026-09-01"]},
            {"items_history": {"results": []}},
        )
        _, _, body, _ = _sent(session)
        sent = body["variables"]["query"]
        assert "select" not in sent
        assert sent["limit"] == 50


class TestTypedColumns:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.create_status_column", {"board_id": "1", "title": "Stage"}),
            ("monday.create_dropdown_column", {"board_id": "1", "labels": []}),
            ("monday.update_status_column", {"board_id": "1", "column_id": "s"}),
            (
                "monday.update_dropdown_column",
                {"board_id": "1", "column_id": "d", "revision": "r1"},
            ),
            (
                "monday.update_dropdown_column",
                {
                    "board_id": "1",
                    "column_id": "d",
                    "revision": "r1",
                    "limit_select": True,
                },
            ),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_status_column_sends_idempotency_key(self):
        _, session = _run(
            "monday.create_status_column",
            {
                "board_id": "1",
                "title": "Stage",
                "labels": [{"label": "Done", "color": "done_green", "index": 0}],
                "idempotency_key": "k1",
            },
            {"create_status_column": {"id": "s"}},
        )
        _, _, _, headers = _sent(session)
        assert headers["Idempotency-Key"] == "k1"

    def test_list_columns_returns_revision(self):
        _, session = _run(
            "monday.list_columns",
            {"board_id": "1"},
            {"boards": [{"columns": [{"id": "s", "revision": "r1"}]}]},
        )
        _, _, body, _ = _sent(session)
        assert "revision" in body["query"]


class TestNotificationSettingUpdate:
    def test_requires_enabled(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.update_notification_setting",
                {"setting_kind": "mentions", "channel": "Email"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestBoardAutomations:
    def test_list_without_board_lists_account(self):
        _, session = _run(
            "monday.list_board_automations",
            {"automation_ids": ["a1"]},
            {"board_automations": {"items": []}},
        )
        _, _, body, _ = _sent(session)
        assert "board_ids" not in body["variables"]
        assert body["variables"]["ids"] == ["a1"]

    def test_delete_requires_board(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "monday.delete_board_automation", {"automation_id": "a1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestDependenciesAndSprints:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("monday.list_board_dependencies", {}),
            ("monday.get_item_dependencies", {"board_id": "1"}),
            ("monday.list_sprints", {"sprint_ids": []}),
        ],
    )
    def test_rejects_incomplete_params(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
