"""Tests for the Trello adapter."""

import pytest
from adapter import TrelloAdapter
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


CREDS = {"api_key": "test-key", "token": "test-token"}
EXPECTED_AUTH = 'OAuth oauth_consumer_key="test-key", oauth_token="test-token"'


def _assert_auth_header(session):
    """Every Trello request must carry the OAuth Authorization header and never
    leak credentials into the query string."""
    kwargs = session.request.call_args[1]
    assert kwargs["headers"]["Authorization"] == EXPECTED_AUTH
    params = kwargs.get("params") or {}
    assert "key" not in params
    assert "token" not in params


def _adapter_with(session) -> TrelloAdapter:
    adapter = TrelloAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="https://api.trello.com/1",
        session=bound,
        max_retries=0,
        backoff_base=0,
        backoff_max=0,
    )
    return adapter


def _ok(json_data):
    return FakeResponse(200, json_body=json_data)


class TestAuthHeader:
    """Credentials must travel in the Authorization header, never the URL."""

    def test_get_uses_header(self):
        session = fake_session([_ok([])])
        adapter = _adapter_with(session)
        adapter.execute("trello.list_boards", {}, CREDS)
        _assert_auth_header(session)

    def test_post_uses_header(self):
        session = fake_session([_ok({"id": "new1"})])
        adapter = _adapter_with(session)
        adapter.execute("trello.create_card", {"list_id": "l1", "name": "T"}, CREDS)
        _assert_auth_header(session)

    def test_put_uses_header(self):
        session = fake_session([_ok({"id": "c1"})])
        adapter = _adapter_with(session)
        adapter.execute("trello.update_card", {"card_id": "c1", "name": "X"}, CREDS)
        _assert_auth_header(session)

    def test_archive_uses_header(self):
        session = fake_session([_ok({"id": "c1", "closed": True})])
        adapter = _adapter_with(session)
        adapter.execute("trello.archive_card", {"card_id": "c1"}, CREDS)
        _assert_auth_header(session)


class TestHTTPErrors:
    def test_401_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(401, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_boards", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(403, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_boards", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        adapter = _adapter_with(fake_session([FakeResponse(404, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.get_board", {"board_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        adapter = _adapter_with(fake_session([FakeResponse(429, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_boards", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        adapter = _adapter_with(fake_session([FakeResponse(500, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_boards", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_boards", {}, {})
        assert exc.value.code == INVALID_TOKEN


class TestListBoards:
    def test_returns_boards(self):
        session = fake_session(
            [
                _ok(
                    [
                        {"id": "b1", "name": "Engineering", "closed": False},
                        {"id": "b2", "name": "Marketing", "closed": False},
                    ]
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_boards", {}, CREDS)
        assert len(result["boards"]) == 2
        assert result["boards"][0]["id"] == "b1"

        # Credentials are carried in the Authorization header, never the URL.
        _assert_auth_header(session)
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["filter"] == "open"


class TestGetBoard:
    def test_returns_board(self):
        session = fake_session(
            [
                _ok(
                    {
                        "id": "b1",
                        "name": "Engineering",
                        "lists": [{"id": "l1", "name": "Backlog"}],
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_board", {"board_id": "b1"}, CREDS)
        assert result["board"]["name"] == "Engineering"
        assert result["board"]["lists"][0]["id"] == "l1"

    def test_missing_board_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.get_board", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListLists:
    def test_returns_lists(self):
        session = fake_session(
            [
                _ok(
                    [
                        {
                            "id": "l1",
                            "name": "Backlog",
                            "closed": False,
                            "idBoard": "b1",
                        },
                        {"id": "l2", "name": "Done", "closed": False, "idBoard": "b1"},
                    ]
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_lists", {"board_id": "b1"}, CREDS)
        assert len(result["lists"]) == 2

    def test_missing_board_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_lists", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListCards:
    def test_by_board(self):
        session = fake_session(
            [_ok([{"id": "c1", "name": "Card One", "idList": "l1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_cards", {"board_id": "b1"}, CREDS)
        assert result["cards"][0]["id"] == "c1"
        args = session.request.call_args[0]
        assert "/boards/b1/cards" in args[1]

    def test_by_list(self):
        session = fake_session(
            [_ok([{"id": "c2", "name": "Card Two", "idList": "l1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_cards", {"list_id": "l1"}, CREDS)
        assert result["cards"][0]["id"] == "c2"
        args = session.request.call_args[0]
        assert "/lists/l1/cards" in args[1]

    def test_neither_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_cards", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetCard:
    def test_returns_card(self):
        session = fake_session(
            [
                _ok(
                    {
                        "id": "c1",
                        "name": "Fix bug",
                        "idBoard": "b1",
                        "idList": "l1",
                        "members": [{"id": "m1", "fullName": "User"}],
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_card", {"card_id": "c1"}, CREDS)
        assert result["card"]["name"] == "Fix bug"

    def test_missing_card_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.get_card", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateCard:
    def test_creates_card(self):
        session = fake_session(
            [_ok({"id": "new1", "name": "Brand new", "idList": "l1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_card",
            {"list_id": "l1", "name": "Brand new", "desc": "details"},
            CREDS,
        )
        assert result["card"]["id"] == "new1"

        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert kwargs["params"]["idList"] == "l1"
        assert kwargs["params"]["name"] == "Brand new"
        assert kwargs["params"]["desc"] == "details"

    def test_creates_card_with_members_and_labels(self):
        session = fake_session([_ok({"id": "new2", "name": "T"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.create_card",
            {
                "list_id": "l1",
                "name": "T",
                "id_members": ["m1", "m2"],
                "id_labels": ["lab1"],
            },
            CREDS,
        )
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["idMembers"] == "m1,m2"
        assert kwargs["params"]["idLabels"] == "lab1"

    def test_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.create_card", {"list_id": "l1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateCard:
    def test_updates_card(self):
        session = fake_session([_ok({"id": "c1", "name": "Renamed"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_card",
            {"card_id": "c1", "name": "Renamed", "due_complete": True},
            CREDS,
        )
        assert result["card"]["name"] == "Renamed"

        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert kwargs["params"]["name"] == "Renamed"
        assert kwargs["params"]["dueComplete"] is True

    def test_updates_card_list_move(self):
        session = fake_session([_ok({"id": "c1", "idList": "l2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_card",
            {"card_id": "c1", "list_id": "l2"},
            CREDS,
        )
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["idList"] == "l2"

    def test_missing_card_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.update_card", {"name": "X"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_no_updatable_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.update_card", {"card_id": "c1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestArchiveCard:
    def test_archives_card(self):
        session = fake_session([_ok({"id": "c1", "closed": True})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.archive_card", {"card_id": "c1"}, CREDS)
        assert result["card"]["closed"] is True

        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert kwargs["params"]["closed"] == "true"

    def test_missing_card_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.archive_card", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAddComment:
    def test_adds_comment(self):
        session = fake_session([_ok({"id": "act1", "data": {"text": "hello"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.add_comment",
            {"card_id": "c1", "text": "hello"},
            CREDS,
        )
        assert result["comment"]["id"] == "act1"

        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert "/cards/c1/actions/comments" in args[1]
        assert kwargs["params"]["text"] == "hello"

    def test_missing_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.add_comment", {"card_id": "c1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBoardMutations:
    def test_create_board(self):
        session = fake_session([_ok({"id": "b1", "name": "New"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_board",
            {"name": "New", "id_organization": "org1", "default_lists": True},
            CREDS,
        )
        assert result["board"]["id"] == "b1"
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["name"] == "New"
        assert kwargs["params"]["idOrganization"] == "org1"
        assert kwargs["params"]["defaultLists"] is True

    def test_update_board(self):
        session = fake_session([_ok({"id": "b1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_board",
            {"board_id": "b1", "name": "X"},
            CREDS,
        )
        assert result["board"]["name"] == "X"
        assert session.request.call_args[0][0] == "PUT"

    def test_delete_board(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.delete_board", {"board_id": "b1"}, CREDS)
        assert result["deleted_board_id"] == "b1"
        assert session.request.call_args[0][0] == "DELETE"


class TestListMutations:
    def test_get_list(self):
        session = fake_session([_ok({"id": "l1", "name": "Backlog"})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_list", {"list_id": "l1"}, CREDS)
        assert result["list"]["name"] == "Backlog"

    def test_create_list(self):
        session = fake_session([_ok({"id": "l1", "name": "Sprint"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_list",
            {"board_id": "b1", "name": "Sprint", "pos": "top"},
            CREDS,
        )
        assert result["list"]["id"] == "l1"
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["idBoard"] == "b1"
        assert kwargs["params"]["pos"] == "top"

    def test_update_list(self):
        session = fake_session([_ok({"id": "l1", "closed": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_list", {"list_id": "l1", "closed": True}, CREDS
        )
        assert result["list"]["closed"] is True
        assert session.request.call_args[0][0] == "PUT"

    def test_archive_all_cards(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.archive_all_cards_in_list",
            {"list_id": "l1"},
            CREDS,
        )
        assert result["archived_list_id"] == "l1"

    def test_move_all_cards(self):
        session = fake_session([_ok([])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.move_all_cards_in_list",
            {"list_id": "l1", "id_board": "b2", "id_list": "l2"},
            CREDS,
        )
        assert result["moved_cards"] == []
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["idBoard"] == "b2"


class TestCardMutationsExtra:
    def test_delete_card(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.delete_card", {"card_id": "c1"}, CREDS)
        assert result["deleted_card_id"] == "c1"
        assert session.request.call_args[0][0] == "DELETE"

    def test_move_card(self):
        session = fake_session([_ok({"id": "c1", "idList": "l2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.move_card",
            {"card_id": "c1", "list_id": "l2", "pos": "top"},
            CREDS,
        )
        assert result["card"]["idList"] == "l2"
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["idList"] == "l2"
        assert kwargs["params"]["pos"] == "top"

    def test_add_member(self):
        session = fake_session([_ok([{"id": "m1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.add_member_to_card",
            {"card_id": "c1", "member_id": "m1"},
            CREDS,
        )
        assert result["members"][0]["id"] == "m1"
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["value"] == "m1"

    def test_remove_member(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.remove_member_from_card",
            {"card_id": "c1", "member_id": "m1"},
            CREDS,
        )
        assert result["removed_member_id"] == "m1"
        assert session.request.call_args[0][0] == "DELETE"

    def test_add_label(self):
        session = fake_session([_ok([{"id": "lab1"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.add_label_to_card",
            {"card_id": "c1", "label_id": "lab1"},
            CREDS,
        )
        kwargs = session.request.call_args[1]
        assert kwargs["params"]["value"] == "lab1"

    def test_remove_label(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.remove_label_from_card",
            {"card_id": "c1", "label_id": "lab1"},
            CREDS,
        )
        assert result["removed_label_id"] == "lab1"


class TestBoardLabels:
    def test_list(self):
        session = fake_session([_ok([{"id": "lab1", "name": "Bug"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_board_labels", {"board_id": "b1"}, CREDS)
        assert result["labels"][0]["name"] == "Bug"

    def test_create(self):
        session = fake_session([_ok({"id": "lab1", "name": "Bug"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_board_label",
            {"board_id": "b1", "name": "Bug", "color": "red"},
            CREDS,
        )
        assert result["label"]["id"] == "lab1"

    def test_update(self):
        session = fake_session([_ok({"id": "lab1", "name": "Defect"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_board_label",
            {"label_id": "lab1", "name": "Defect"},
            CREDS,
        )
        assert result["label"]["name"] == "Defect"

    def test_delete(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_board_label",
            {"label_id": "lab1"},
            CREDS,
        )
        assert result["deleted_label_id"] == "lab1"


class TestComments:
    def test_update_comment(self):
        session = fake_session([_ok({"id": "act1", "data": {"text": "edited"}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_comment",
            {"card_id": "c1", "action_id": "act1", "text": "edited"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert "/cards/c1/actions/act1/comments" in args[1]
        assert kwargs["params"]["text"] == "edited"

    def test_delete_comment(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_comment",
            {"card_id": "c1", "action_id": "act1"},
            CREDS,
        )
        assert result["deleted_action_id"] == "act1"


class TestChecklists:
    def test_list_card_checklists(self):
        session = fake_session([_ok([{"id": "cl1", "name": "Todo"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_card_checklists", {"card_id": "c1"}, CREDS
        )
        assert result["checklists"][0]["id"] == "cl1"

    def test_create_checklist(self):
        session = fake_session([_ok({"id": "cl1", "name": "Tasks"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_checklist",
            {"card_id": "c1", "name": "Tasks"},
            CREDS,
        )
        assert result["checklist"]["id"] == "cl1"

    def test_delete_checklist(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_checklist",
            {"checklist_id": "cl1"},
            CREDS,
        )
        assert result["deleted_checklist_id"] == "cl1"

    def test_create_checklist_item(self):
        session = fake_session([_ok({"id": "ci1", "name": "Step"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_checklist_item",
            {"checklist_id": "cl1", "name": "Step"},
            CREDS,
        )
        assert result["checklist_item"]["id"] == "ci1"

    def test_update_checklist_item(self):
        session = fake_session([_ok({"id": "ci1", "state": "complete"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_checklist_item",
            {"card_id": "c1", "checklist_item_id": "ci1", "state": "complete"},
            CREDS,
        )
        assert result["checklist_item"]["state"] == "complete"
        assert session.request.call_args[0][0] == "PUT"

    def test_delete_checklist_item(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_checklist_item",
            {"card_id": "c1", "checklist_item_id": "ci1"},
            CREDS,
        )
        assert result["deleted_checklist_item_id"] == "ci1"


class TestAttachments:
    def test_list_card_attachments(self):
        session = fake_session([_ok([{"id": "a1", "url": "https://x"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_card_attachments", {"card_id": "c1"}, CREDS
        )
        assert result["attachments"][0]["id"] == "a1"

    def test_create_attachment(self):
        session = fake_session([_ok({"id": "a1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_card_attachment",
            {"card_id": "c1", "url": "https://x"},
            CREDS,
        )
        assert result["attachment"]["id"] == "a1"

    def test_delete_attachment(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_card_attachment",
            {"card_id": "c1", "attachment_id": "a1"},
            CREDS,
        )
        assert result["deleted_attachment_id"] == "a1"


class TestOrganizations:
    def test_list(self):
        session = fake_session([_ok([{"id": "o1", "displayName": "Acme"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_organizations", {}, CREDS)
        assert result["organizations"][0]["id"] == "o1"

    def test_get(self):
        session = fake_session([_ok({"id": "o1", "displayName": "Acme"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_organization", {"organization_id": "o1"}, CREDS
        )
        assert result["organization"]["displayName"] == "Acme"


class TestWebhooks:
    def test_list(self):
        session = fake_session([_ok([{"id": "w1", "idModel": "b1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_webhooks", {}, CREDS)
        assert result["webhooks"][0]["id"] == "w1"

    def test_create(self):
        session = fake_session([_ok({"id": "w1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_webhook",
            {"idModel": "b1", "callbackURL": "https://hook"},
            CREDS,
        )
        assert result["webhook"]["id"] == "w1"

    def test_delete(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_webhook",
            {"webhook_id": "w1"},
            CREDS,
        )
        assert result["deleted_webhook_id"] == "w1"


class TestGetMe:
    def test(self):
        session = fake_session([_ok({"id": "u1", "fullName": "Me"})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_me", {}, CREDS)
        assert result["member"]["fullName"] == "Me"


class TestMembersExtra:
    def test_get_member(self):
        session = fake_session([_ok({"id": "m1", "fullName": "User"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_member", {"member_id_or_username": "m1"}, CREDS
        )
        assert result["member"]["id"] == "m1"


class TestCardActions:
    def test_list(self):
        session = fake_session([_ok([{"id": "act1", "type": "commentCard"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_card_actions", {"card_id": "c1"}, CREDS)
        assert result["actions"][0]["id"] == "act1"


class TestListMembers:
    def test_returns_members(self):
        session = fake_session(
            [_ok([{"id": "m1", "fullName": "User One", "username": "u1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_members", {"board_id": "b1"}, CREDS)
        assert result["members"][0]["fullName"] == "User One"
        _assert_auth_header(session)

    def test_missing_board_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.list_members", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPathSegments:
    def test_id_is_percent_encoded(self):
        session = fake_session([_ok({"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute("trello.get_board", {"board_id": "a/../b?x=1"}, CREDS)
        url = session.request.call_args[0][1]
        assert url == "https://api.trello.com/1/boards/a%2F..%2Fb%3Fx%3D1"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.delete_card", {"card_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_cards_by_list_encodes(self):
        session = fake_session([_ok([])])
        adapter = _adapter_with(session)
        adapter.execute("trello.list_cards", {"list_id": "l/1"}, CREDS)
        assert session.request.call_args[0][1].endswith("/lists/l%2F1/cards")

    @pytest.mark.parametrize(
        "capability,params,key",
        [
            ("trello.delete_board", {"board_id": "b/1"}, "deleted_board_id"),
            (
                "trello.delete_action_reaction",
                {"action_id": "a1", "reaction_id": "r/1"},
                "deleted_reaction_id",
            ),
            (
                "trello.remove_board_member",
                {"board_id": "b1", "member_id": "m/1"},
                "removed_member_id",
            ),
        ],
    )
    def test_echoed_id_is_raw(self, capability, params, key):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, CREDS)
        assert "%2F" in session.request.call_args[0][1]
        assert "/" in result[key] and "%2F" not in result[key]


class TestSearch:
    def test_search_shapes_results(self):
        session = fake_session(
            [_ok({"cards": [{"id": "c1"}], "boards": [{"id": "b1"}], "options": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.search",
            {
                "query": "bug",
                "model_types": ["cards", "boards"],
                "id_boards": ["b1", "b2"],
                "cards_limit": 5,
                "partial": True,
            },
            CREDS,
        )
        method, url = session.request.call_args[0]
        params = session.request.call_args[1]["params"]
        assert method == "GET"
        assert url.endswith("/1/search")
        assert params["query"] == "bug"
        assert params["modelTypes"] == "cards,boards"
        assert params["idBoards"] == "b1,b2"
        assert params["cards_limit"] == 5
        assert params["partial"] == "true"
        assert result["cards"][0]["id"] == "c1"
        assert result["boards"][0]["id"] == "b1"
        assert result["members"] == []
        _assert_auth_header(session)

    def test_search_requires_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.search", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_search_members(self):
        session = fake_session([_ok([{"id": "m1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.search_members",
            {"query": "ann", "board_id": "b1", "limit": 3},
            CREDS,
        )
        method, url = session.request.call_args[0]
        params = session.request.call_args[1]["params"]
        assert method == "GET"
        assert url.endswith("/1/search/members/")
        assert params == {"query": "ann", "idBoard": "b1", "limit": 3}
        assert result["members"][0]["id"] == "m1"


class TestEmoji:
    def test_list_emoji(self):
        session = fake_session([_ok({"trello": [{"name": "Thumbs Up"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.list_emoji", {"locale": "en"}, CREDS)
        method, url = session.request.call_args[0]
        assert method == "GET"
        assert url.endswith("/1/emoji")
        assert session.request.call_args[1]["params"] == {"locale": "en"}
        assert result["emoji"]["trello"][0]["name"] == "Thumbs Up"


class TestCapabilityCatalog:
    def _walk(self, schema):
        for name, prop in schema.get("properties", {}).items():
            yield name, prop
            if isinstance(prop.get("items"), dict):
                yield f"{name}[]", prop["items"]

    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cap["capability_id"]

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_every_capability_is_in_a_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        listed = {c for o in _SCOPE_OPTIONS for c in o["capabilities"]}
        scopes = {o["scope"] for o in _SCOPE_OPTIONS}
        for cap in CAPABILITIES:
            assert cap["capability_id"] in listed, cap["capability_id"]
            assert set(cap["required_scopes"]) <= scopes, cap["capability_id"]

    def _cap(self, capability_id):
        from capabilities import CAPABILITIES

        return next(c for c in CAPABILITIES if c["capability_id"] == capability_id)

    def test_board_membership_filter_enum(self):
        prop = self._cap("trello.list_board_memberships")["parameter_schema"][
            "properties"
        ]["filter"]
        assert prop["enum"] == ["admins", "all", "none", "normal"]
        assert prop["default"] == "all"

    def test_blocked_keys_enum(self):
        prop = self._cap("trello.update_notification_channel_settings")[
            "parameter_schema"
        ]["properties"]["blocked_keys"]
        assert "notification_comment_card" in prop["items"]["enum"]
        assert len(prop["items"]["enum"]) == 10

    def test_webhook_params_match_create_and_update(self):
        create = self._cap("trello.create_webhook")["parameter_schema"]["properties"]
        update = self._cap("trello.update_webhook")["parameter_schema"]["properties"]
        assert {"idModel", "callbackURL"} <= set(create) & set(update)

    @pytest.mark.parametrize(
        "capability_id",
        [
            "trello.star_board",
            "trello.update_board_star",
            "trello.unstar_board",
            "trello.create_saved_search",
            "trello.update_saved_search",
            "trello.delete_saved_search",
            "trello.update_board_background",
            "trello.delete_board_background",
            "trello.update_custom_board_background",
            "trello.delete_custom_board_background",
            "trello.delete_custom_sticker",
        ],
    )
    def test_member_writes_need_account_scope(self, capability_id):
        assert self._cap(capability_id)["required_scopes"] == ["account"]

    def test_writes_are_not_reads(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            if cap["required_scopes"] != ["read"]:
                assert cap["effect"] != "read", cap["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in self._walk(cap["parameter_schema"]):
                desc = prop.get("description")
                if desc is None:
                    continue
                where = f"{cap['capability_id']}.{name}"
                assert len(desc) <= 100, where
                assert "—" not in desc and "–" not in desc, where


class TestActions:
    def test_get_action(self):
        session = fake_session([_ok({"id": "a1", "type": "commentCard"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_action",
            {"action_id": "a1", "member_creator": True},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "GET"
        assert url.endswith("/1/actions/a1")
        assert session.request.call_args[1]["params"] == {"memberCreator": "true"}
        assert result["action"]["type"] == "commentCard"

    @pytest.mark.parametrize(
        "capability,params,suffix",
        [
            ("trello.list_board_actions", {"board_id": "b1"}, "/boards/b1/actions"),
            ("trello.list_list_actions", {"list_id": "l1"}, "/lists/l1/actions"),
            ("trello.list_member_actions", {}, "/members/me/actions"),
            (
                "trello.list_member_actions",
                {"member_id": "bob"},
                "/members/bob/actions",
            ),
            (
                "trello.list_organization_actions",
                {"organization_id": "o1"},
                "/organizations/o1/actions",
            ),
        ],
    )
    def test_list_actions_paths_and_paging(self, capability, params, suffix):
        session = fake_session([_ok([{"id": "a1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability,
            {**params, "filter": "commentCard", "limit": 50, "before": "a9"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "GET"
        assert url.endswith(suffix)
        assert session.request.call_args[1]["params"] == {
            "filter": "commentCard",
            "limit": 50,
            "before": "a9",
        }
        assert result["actions"][0]["id"] == "a1"


class TestReactions:
    def test_list(self):
        session = fake_session([_ok([{"id": "r1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_action_reactions", {"action_id": "a1", "emoji": True}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/actions/a1/reactions")
        assert session.request.call_args[1]["params"] == {"emoji": "true"}
        assert result["reactions"][0]["id"] == "r1"

    def test_get(self):
        session = fake_session([_ok({"id": "r1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_action_reaction",
            {"action_id": "a1", "reaction_id": "r1"},
            CREDS,
        )
        assert session.request.call_args[0][1].endswith("/actions/a1/reactions/r1")
        assert result["reaction"]["id"] == "r1"

    def test_add_sends_json_body(self):
        session = fake_session([_ok({"id": "r1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.add_action_reaction",
            {"action_id": "a1", "short_name": "thumbsup"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "POST"
        assert url.endswith("/actions/a1/reactions")
        assert session.request.call_args[1]["json"] == {"shortName": "thumbsup"}
        assert result["reaction"]["id"] == "r1"

    def test_add_requires_an_emoji(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.add_action_reaction", {"action_id": "a1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_action_reaction",
            {"action_id": "a1", "reaction_id": "r1"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "DELETE"
        assert url.endswith("/actions/a1/reactions/r1")
        assert result["deleted_reaction_id"] == "r1"

    def test_summary(self):
        session = fake_session([_ok([{"count": 2}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_action_reactions_summary", {"action_id": "a1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/actions/a1/reactionsSummary")
        assert result["reactions_summary"][0]["count"] == 2


class TestListCardActionsPaging:
    def test_paging_params_forwarded(self):
        session = fake_session([_ok([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.list_card_actions",
            {"card_id": "c1", "limit": 10, "since": "2026-01-01"},
            CREDS,
        )
        assert session.request.call_args[1]["params"] == {
            "filter": "commentCard",
            "limit": 10,
            "since": "2026-01-01",
        }


class TestCustomFields:
    def test_list_board_custom_fields(self):
        session = fake_session([_ok([{"id": "cf1", "name": "Points"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_board_custom_fields", {"board_id": "b1"}, CREDS
        )
        method, url = session.request.call_args[0]
        assert method == "GET"
        assert url.endswith("/boards/b1/customFields")
        assert result["custom_fields"][0]["name"] == "Points"

    def test_get_custom_field(self):
        session = fake_session([_ok({"id": "cf1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_custom_field", {"custom_field_id": "cf1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/customFields/cf1")
        assert result["custom_field"]["id"] == "cf1"

    def test_create_list_custom_field(self):
        session = fake_session([_ok({"id": "cf1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_custom_field",
            {
                "board_id": "b1",
                "name": "Size",
                "type": "list",
                "display_card_front": True,
                "options": [{"text": "S", "color": "green"}, {"text": "L"}],
            },
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "POST"
        assert url.endswith("/1/customFields")
        assert session.request.call_args[1]["json"] == {
            "idModel": "b1",
            "modelType": "board",
            "name": "Size",
            "type": "list",
            "pos": "bottom",
            "display_cardFront": True,
            "options": [
                {"value": {"text": "S"}, "color": "green"},
                {"value": {"text": "L"}},
            ],
        }
        assert result["custom_field"]["id"] == "cf1"

    def test_update_custom_field(self):
        session = fake_session([_ok({"id": "cf1", "name": "Pts"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_custom_field",
            {"custom_field_id": "cf1", "name": "Pts", "display_card_front": False},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/customFields/cf1")
        assert session.request.call_args[1]["json"] == {
            "name": "Pts",
            "display/cardFront": False,
        }

    def test_update_custom_field_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.update_custom_field", {"custom_field_id": "cf1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_custom_field(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_custom_field", {"custom_field_id": "cf1"}, CREDS
        )
        assert session.request.call_args[0][0] == "DELETE"
        assert result["deleted_custom_field_id"] == "cf1"

    def test_options_crud(self):
        session = fake_session(
            [_ok([{"id": "o1"}]), _ok({"id": "o1"}), _ok({"id": "o2"}), _ok({})]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "trello.list_custom_field_options", {"custom_field_id": "cf1"}, CREDS
        )
        got = adapter.execute(
            "trello.get_custom_field_option",
            {"custom_field_id": "cf1", "option_id": "o1"},
            CREDS,
        )
        added = adapter.execute(
            "trello.add_custom_field_option",
            {"custom_field_id": "cf1", "text": "XL", "pos": "top"},
            CREDS,
        )
        deleted = adapter.execute(
            "trello.delete_custom_field_option",
            {"custom_field_id": "cf1", "option_id": "o2"},
            CREDS,
        )
        calls = session.request.call_args_list
        assert [c[0][0] for c in calls] == ["GET", "GET", "POST", "DELETE"]
        assert calls[0][0][1].endswith("/customFields/cf1/options")
        assert calls[1][0][1].endswith("/customFields/cf1/options/o1")
        assert calls[2][1]["json"] == {"value": {"text": "XL"}, "pos": "top"}
        assert calls[3][0][1].endswith("/customFields/cf1/options/o2")
        assert listed["options"][0]["id"] == "o1"
        assert got["option"]["id"] == "o1"
        assert added["option"]["id"] == "o2"
        assert deleted["deleted_option_id"] == "o2"

    def test_list_card_custom_field_items(self):
        session = fake_session([_ok([{"idCustomField": "cf1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_card_custom_field_items", {"card_id": "c1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/cards/c1/customFieldItems")
        assert result["custom_field_items"][0]["idCustomField"] == "cf1"

    @pytest.mark.parametrize(
        "value,body",
        [
            ({"text": "hi"}, {"value": {"text": "hi"}}),
            ({"number": 3}, {"value": {"number": "3"}}),
            ({"checked": True}, {"value": {"checked": "true"}}),
            ({"option_id": "o1"}, {"idValue": "o1"}),
            ({"clear": True}, {"value": "", "idValue": ""}),
        ],
    )
    def test_set_card_custom_field(self, value, body):
        session = fake_session([_ok({"id": "item1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.set_card_custom_field",
            {"card_id": "c1", "custom_field_id": "cf1", **value},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/cards/c1/customField/cf1/item")
        assert session.request.call_args[1]["json"] == body
        assert result["custom_field_item"]["id"] == "item1"

    def test_set_card_custom_field_rejects_two_values(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.set_card_custom_field",
                {"card_id": "c1", "custom_field_id": "cf1", "text": "a", "number": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_card_custom_fields_bulk(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.set_card_custom_fields",
            {
                "card_id": "c1",
                "items": [
                    {"custom_field_id": "cf1", "text": "x"},
                    {"custom_field_id": "cf2", "option_id": "o1"},
                ],
            },
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/cards/c1/customFields")
        assert session.request.call_args[1]["json"] == {
            "customFieldItems": [
                {"idCustomField": "cf1", "value": {"text": "x"}},
                {"idCustomField": "cf2", "idValue": "o1"},
            ]
        }


class TestChecklistsExtended:
    def test_get_checklist(self):
        session = fake_session([_ok({"id": "cl1", "checkItems": []})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_checklist",
            {"checklist_id": "cl1", "check_items": "all"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "GET"
        assert url.endswith("/checklists/cl1")
        assert session.request.call_args[1]["params"] == {"checkItems": "all"}
        assert result["checklist"]["id"] == "cl1"

    def test_update_checklist(self):
        session = fake_session([_ok({"id": "cl1", "name": "QA"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_checklist",
            {"checklist_id": "cl1", "name": "QA", "pos": "top"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/checklists/cl1")
        assert session.request.call_args[1]["params"] == {"name": "QA", "pos": "top"}
        assert result["checklist"]["name"] == "QA"

    def test_update_checklist_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.update_checklist", {"checklist_id": "cl1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_board_checklists(self):
        session = fake_session([_ok([{"id": "cl1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_board_checklists", {"board_id": "b1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/boards/b1/checklists")
        assert result["checklists"][0]["id"] == "cl1"

    def test_list_and_get_items(self):
        session = fake_session([_ok([{"id": "i1"}]), _ok({"id": "i1"})])
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "trello.list_checklist_items", {"checklist_id": "cl1"}, CREDS
        )
        got = adapter.execute(
            "trello.get_checklist_item",
            {"checklist_id": "cl1", "checklist_item_id": "i1"},
            CREDS,
        )
        calls = session.request.call_args_list
        assert calls[0][0][1].endswith("/checklists/cl1/checkItems")
        assert calls[1][0][1].endswith("/checklists/cl1/checkItems/i1")
        assert listed["checklist_items"][0]["id"] == "i1"
        assert got["checklist_item"]["id"] == "i1"

    def test_card_check_item_states(self):
        session = fake_session([_ok([{"idCheckItem": "i1", "state": "complete"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_card_check_item_states", {"card_id": "c1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/cards/c1/checkItemStates")
        assert result["check_item_states"][0]["state"] == "complete"

    def test_update_checklist_item_moves_and_reminds(self):
        session = fake_session([_ok({"id": "i1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_checklist_item",
            {
                "card_id": "c1",
                "checklist_item_id": "i1",
                "id_checklist": "cl2",
                "due_reminder": 60,
            },
            CREDS,
        )
        params = session.request.call_args[1]["params"]
        assert params["idChecklist"] == "cl2"
        assert params["dueReminder"] == 60

    def test_create_checklist_item_due_reminder(self):
        session = fake_session([_ok({"id": "i1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.create_checklist_item",
            {"checklist_id": "cl1", "name": "Step", "due_reminder": 1440},
            CREDS,
        )
        assert session.request.call_args[1]["params"]["dueReminder"] == 1440


class TestCardsExtended:
    def test_list_card_members(self):
        session = fake_session([_ok([{"id": "m1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_card_members", {"card_id": "c1", "fields": "fullName"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/cards/c1/members")
        assert session.request.call_args[1]["params"] == {"fields": "fullName"}
        assert result["members"][0]["id"] == "m1"

    def test_get_card_attachment(self):
        session = fake_session([_ok({"id": "a1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_card_attachment",
            {"card_id": "c1", "attachment_id": "a1"},
            CREDS,
        )
        assert session.request.call_args[0][1].endswith("/cards/c1/attachments/a1")
        assert result["attachment"]["id"] == "a1"

    def test_sticker_lifecycle(self):
        session = fake_session(
            [
                _ok([{"id": "s1"}]),
                _ok({"id": "s1"}),
                _ok({"id": "s2"}),
                _ok({}),
                _ok({}),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("trello.list_card_stickers", {"card_id": "c1"}, CREDS)
        got = adapter.execute(
            "trello.get_card_sticker", {"card_id": "c1", "sticker_id": "s1"}, CREDS
        )
        added = adapter.execute(
            "trello.add_card_sticker",
            {"card_id": "c1", "image": "taco-cool", "top": 10, "left": 5, "z_index": 1},
            CREDS,
        )
        adapter.execute(
            "trello.update_card_sticker",
            {
                "card_id": "c1",
                "sticker_id": "s2",
                "top": 0,
                "left": 0,
                "z_index": 2,
                "rotate": 45,
            },
            CREDS,
        )
        deleted = adapter.execute(
            "trello.delete_card_sticker", {"card_id": "c1", "sticker_id": "s2"}, CREDS
        )
        calls = session.request.call_args_list
        assert [c[0][0] for c in calls] == ["GET", "GET", "POST", "PUT", "DELETE"]
        assert calls[2][0][1].endswith("/cards/c1/stickers")
        assert calls[2][1]["params"] == {
            "image": "taco-cool",
            "top": 10,
            "left": 5,
            "zIndex": 1,
        }
        assert calls[3][0][1].endswith("/cards/c1/stickers/s2")
        assert calls[3][1]["params"]["rotate"] == 45
        assert listed["stickers"][0]["id"] == "s1"
        assert got["sticker"]["id"] == "s1"
        assert added["sticker"]["id"] == "s2"
        assert deleted["deleted_sticker_id"] == "s2"

    def test_add_sticker_requires_placement(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.add_card_sticker", {"card_id": "c1", "image": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_votes(self):
        session = fake_session([_ok([{"id": "m1"}]), _ok([{"id": "m1"}]), _ok({})])
        adapter = _adapter_with(session)
        listed = adapter.execute("trello.list_card_votes", {"card_id": "c1"}, CREDS)
        adapter.execute(
            "trello.vote_on_card", {"card_id": "c1", "member_id": "m1"}, CREDS
        )
        removed = adapter.execute(
            "trello.remove_card_vote", {"card_id": "c1", "member_id": "m1"}, CREDS
        )
        calls = session.request.call_args_list
        assert calls[0][0][1].endswith("/cards/c1/membersVoted")
        assert calls[1][0][0] == "POST"
        assert calls[1][1]["params"] == {"value": "m1"}
        assert calls[2][0] == (
            "DELETE",
            "https://api.trello.com/1/cards/c1/membersVoted/m1",
        )
        assert listed["members"][0]["id"] == "m1"
        assert removed["removed_vote_member_id"] == "m1"

    def test_create_card_label(self):
        session = fake_session([_ok(["l1", "l2"])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_card_label",
            {"card_id": "c1", "color": "red", "name": "Blocked"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "POST"
        assert url.endswith("/cards/c1/labels")
        assert session.request.call_args[1]["params"] == {
            "color": "red",
            "name": "Blocked",
        }
        assert result["labels"] == ["l1", "l2"]

    def test_get_card_plugin_data(self):
        session = fake_session([_ok([{"idPlugin": "p1", "value": "{}"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_card_plugin_data", {"card_id": "c1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/cards/c1/pluginData")
        assert result["plugin_data"][0]["idPlugin"] == "p1"

    def test_create_card_extended_fields(self):
        session = fake_session([_ok({"id": "c2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.create_card",
            {
                "list_id": "l1",
                "name": "Copy",
                "start": "2026-11-01T00:00:00Z",
                "due_complete": False,
                "id_card_source": "c1",
                "keep_from_source": "checklists,labels",
                "location_name": "HQ",
            },
            CREDS,
        )
        params = session.request.call_args[1]["params"]
        assert params["start"] == "2026-11-01T00:00:00Z"
        assert params["dueComplete"] == "false"
        assert params["idCardSource"] == "c1"
        assert params["keepFromSource"] == "checklists,labels"
        assert params["locationName"] == "HQ"

    def test_update_card_extended_fields(self):
        session = fake_session([_ok({"id": "c1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_card",
            {
                "card_id": "c1",
                "start": "2026-11-01T00:00:00Z",
                "subscribed": True,
                "id_attachment_cover": "a1",
            },
            CREDS,
        )
        params = session.request.call_args[1]["params"]
        assert params == {
            "start": "2026-11-01T00:00:00Z",
            "subscribed": "true",
            "idAttachmentCover": "a1",
        }


class TestBoardMembership:
    def test_list_memberships(self):
        session = fake_session([_ok([{"id": "ms1", "memberType": "admin"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_board_memberships",
            {"board_id": "b1", "filter": "admins", "member": True},
            CREDS,
        )
        assert session.request.call_args[0][1].endswith("/boards/b1/memberships")
        assert session.request.call_args[1]["params"] == {
            "filter": "admins",
            "member": "true",
        }
        assert result["memberships"][0]["id"] == "ms1"

    def test_invite_by_email(self):
        session = fake_session([_ok({"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.invite_board_member",
            {"board_id": "b1", "email": "a@example.com", "full_name": "Ann"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        kwargs = session.request.call_args[1]
        assert method == "PUT"
        assert url.endswith("/boards/b1/members")
        assert kwargs["params"] == {"email": "a@example.com"}
        assert kwargs["json"] == {"fullName": "Ann"}

    def test_add_member_with_role(self):
        session = fake_session([_ok({"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.add_board_member",
            {"board_id": "b1", "member_id": "m1", "type": "observer"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/boards/b1/members/m1")
        assert session.request.call_args[1]["params"] == {"type": "observer"}

    def test_add_member_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.add_board_member", {"board_id": "b1", "member_id": "m1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_member(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.remove_board_member", {"board_id": "b1", "member_id": "m1"}, CREDS
        )
        assert session.request.call_args[0] == (
            "DELETE",
            "https://api.trello.com/1/boards/b1/members/m1",
        )
        assert result["removed_member_id"] == "m1"

    def test_update_membership(self):
        session = fake_session([_ok({"id": "ms1", "memberType": "admin"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_board_membership",
            {"board_id": "b1", "membership_id": "ms1", "type": "admin"},
            CREDS,
        )
        assert session.request.call_args[0][1].endswith("/boards/b1/memberships/ms1")
        assert session.request.call_args[1]["params"] == {"type": "admin"}
        assert result["membership"]["memberType"] == "admin"


class TestBoardExtras:
    @pytest.mark.parametrize(
        "capability,params,method,suffix,key",
        [
            (
                "trello.list_board_stars",
                {"filter": "mine"},
                "GET",
                "/boardStars",
                "board_stars",
            ),
            (
                "trello.list_board_plugins",
                {"filter": "available"},
                "GET",
                "/plugins",
                "plugins",
            ),
            ("trello.list_board_power_ups", {}, "GET", "/boardPlugins", "power_ups"),
        ],
    )
    def test_board_lists(self, capability, params, method, suffix, key):
        session = fake_session([_ok([{"id": "x1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"board_id": "b1", **params}, CREDS)
        assert session.request.call_args[0] == (
            method,
            f"https://api.trello.com/1/boards/b1{suffix}",
        )
        assert session.request.call_args[1]["params"] == (params or None)
        assert result[key][0]["id"] == "x1"

    def test_mark_viewed(self):
        session = fake_session([_ok({"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute("trello.mark_board_viewed", {"board_id": "b1"}, CREDS)
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/boards/b1/markAsViewed",
        )

    def test_regenerate_calendar_key_scrubs_secrets(self):
        session = fake_session(
            [
                _ok(
                    {
                        "id": "b1",
                        "calendarKey": "cal-secret",
                        "myPrefs": {
                            "calendarKey": "cal-secret",
                            "emailKey": "mail-secret",
                            "fullEmail": "x+mail-secret@boards.trello.com",
                            "showSidebar": True,
                        },
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.regenerate_board_calendar_key", {"board_id": "b1"}, CREDS
        )
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/boards/b1/calendarKey/generate",
        )
        _assert_auth_header(session)
        assert result == {
            "board_id": "b1",
            "regenerated": True,
            "board": {"id": "b1", "myPrefs": {"showSidebar": True}},
        }
        assert "secret" not in repr(result)

    def test_regenerate_email_key(self):
        session = fake_session([_ok({"emailKey": "mail-secret", "idEmailList": "l1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.regenerate_board_email_key", {"board_id": "b/1"}, CREDS
        )
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/boards/b%2F1/emailKey/generate",
        )
        assert result["board"] == {"idEmailList": "l1"}

    def test_regenerate_key_empty_response(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.regenerate_board_email_key", {"board_id": "b1"}, CREDS
        )
        assert result == {"board_id": "b1", "regenerated": True, "board": {}}

    def test_regenerate_key_requires_board(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.regenerate_board_calendar_key", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_add_to_collection(self):
        session = fake_session([_ok(["t1"])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.add_board_to_collection", {"board_id": "b1", "tag_id": "t1"}, CREDS
        )
        assert session.request.call_args[0][1].endswith("/boards/b1/idTags")
        assert session.request.call_args[1]["params"] == {"value": "t1"}
        assert result["tags"] == ["t1"]

    def test_my_prefs_calls_each_pref(self):
        session = fake_session(
            [_ok({"emailPosition": "top"}), _ok({"showSidebar": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_board_my_prefs",
            {"board_id": "b1", "email_position": "top", "show_sidebar": False},
            CREDS,
        )
        calls = session.request.call_args_list
        urls = {c[0][1].rsplit("/", 1)[1]: c[1]["params"] for c in calls}
        assert urls == {
            "emailPosition": {"value": "top"},
            "showSidebar": {"value": "false"},
        }
        assert all(c[0][0] == "PUT" for c in calls)
        assert result["my_prefs"] == {
            "emailPosition": {"emailPosition": "top"},
            "showSidebar": {"showSidebar": False},
        }

    def test_my_prefs_scrubs_board_secrets(self):
        session = fake_session(
            [
                _ok(
                    {
                        "idEmailList": "l1",
                        "calendarKey": "cal-secret",
                        "emailKey": "mail-secret",
                        "fullEmail": "x+mail-secret@boards.trello.com",
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_board_my_prefs",
            {"board_id": "b1", "id_email_list": "l1"},
            CREDS,
        )
        assert session.request.call_args[0] == (
            "PUT",
            "https://api.trello.com/1/boards/b1/myPrefs/idEmailList",
        )
        assert result == {"my_prefs": {"idEmailList": {"idEmailList": "l1"}}}
        assert "secret" not in repr(result)

    def test_my_prefs_partial_failure_raises(self):
        session = fake_session(
            [_ok({"emailPosition": "top"}), FakeResponse(400, json_body={})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "trello.update_board_my_prefs",
                {"board_id": "b1", "email_position": "top", "show_sidebar": False},
                CREDS,
            )
        assert len(session.request.call_args_list) == 2

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("trello.get_board", {"board_id": "b1"}),
            ("trello.update_board", {"board_id": "b1", "name": "N"}),
            ("trello.create_board", {"name": "N"}),
            ("trello.mark_board_viewed", {"board_id": "b1"}),
            (
                "trello.add_board_member",
                {"board_id": "b1", "member_id": "m1", "type": "normal"},
            ),
            ("trello.invite_board_member", {"board_id": "b1", "email": "a@x.test"}),
        ],
    )
    def test_board_writes_scrub_secrets(self, capability, params):
        board = {
            "id": "b1",
            "myPrefs": {"emailKey": "mail-secret", "calendarKey": "cal-secret"},
            "fullEmail": "x+mail-secret@boards.trello.com",
        }
        adapter = _adapter_with(fake_session([_ok(board)]))
        result = adapter.execute(capability, params, CREDS)
        assert result["board"] == {"id": "b1", "myPrefs": {}}

    def test_board_lists_scrub_secrets(self):
        boards = [{"id": "b1", "myPrefs": {"emailKey": "mail-secret"}}]
        adapter = _adapter_with(fake_session([_ok(boards)]))
        result = adapter.execute("trello.list_boards", {}, CREDS)
        assert result["boards"] == [{"id": "b1", "myPrefs": {}}]

    def test_my_prefs_requires_a_pref(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.update_board_my_prefs", {"board_id": "b1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBoardExports:
    def test_export_lifecycle(self):
        session = fake_session(
            [
                _ok({"id": "e1"}),
                _ok({"id": "e1", "status": {"stage": "done"}}),
                _ok({"id": "e1"}),
                _ok({}),
            ]
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "trello.create_board_export",
            {"board_id": "b1", "attachments": False},
            CREDS,
        )
        got = adapter.execute(
            "trello.get_board_export", {"board_id": "b1", "export_id": "e1"}, CREDS
        )
        latest = adapter.execute(
            "trello.get_latest_board_export", {"board_id": "b1"}, CREDS
        )
        deleted = adapter.execute(
            "trello.delete_board_export", {"board_id": "b1", "export_id": "e1"}, CREDS
        )
        calls = session.request.call_args_list
        assert calls[0][0] == ("POST", "https://api.trello.com/1/boards/b1/exports")
        assert calls[0][1]["params"] == {"attachments": "false"}
        assert calls[1][0][1].endswith("/boards/b1/exports/e1")
        assert calls[2][0][1].endswith("/boards/b1/exports/mostRecent")
        assert calls[3][0][0] == "DELETE"
        assert created["export"]["id"] == "e1"
        assert got["export"]["status"]["stage"] == "done"
        assert latest["export"]["id"] == "e1"
        assert deleted["deleted_export_id"] == "e1"


class TestBoardAndListFields:
    def test_create_board_from_template_with_prefs(self):
        session = fake_session([_ok({"id": "b2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.create_board",
            {
                "name": "Copy",
                "id_board_source": "b1",
                "keep_from_source": "cards",
                "permission_level": "private",
                "self_join": False,
            },
            CREDS,
        )
        params = session.request.call_args[1]["params"]
        assert params["idBoardSource"] == "b1"
        assert params["keepFromSource"] == "cards"
        assert params["prefs_permissionLevel"] == "private"
        assert params["prefs_selfJoin"] == "false"

    def test_update_board_prefs(self):
        session = fake_session([_ok({"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_board",
            {
                "board_id": "b1",
                "voting": "members",
                "hide_votes": True,
                "subscribed": True,
            },
            CREDS,
        )
        params = session.request.call_args[1]["params"]
        assert params == {
            "prefs/voting": "members",
            "prefs/hideVotes": "true",
            "subscribed": "true",
        }

    def test_create_list_copy_source(self):
        session = fake_session([_ok({"id": "l2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.create_list",
            {"board_id": "b1", "name": "Copy", "id_list_source": "l1"},
            CREDS,
        )
        assert session.request.call_args[1]["params"]["idListSource"] == "l1"

    def test_update_list_subscribed(self):
        session = fake_session([_ok({"id": "l1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_list", {"list_id": "l1", "subscribed": True}, CREDS
        )
        assert session.request.call_args[1]["params"] == {"subscribed": "true"}


class TestMembersExtended:
    def test_update_me(self):
        session = fake_session([_ok({"id": "u1", "fullName": "New"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_me",
            {"full_name": "New", "color_blind": True, "locale": "en-GB"},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/1/members/me")
        assert session.request.call_args[1]["params"] == {
            "fullName": "New",
            "prefs/colorBlind": "true",
            "prefs/locale": "en-GB",
        }
        assert result["member"]["fullName"] == "New"

    def test_update_me_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.update_me", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params,suffix,key",
        [
            ("trello.list_member_cards", {}, "/members/me/cards", "cards"),
            (
                "trello.list_member_cards",
                {"member_id": "bob"},
                "/members/bob/cards",
                "cards",
            ),
            ("trello.list_boards_invited", {}, "/members/me/boardsInvited", "boards"),
            (
                "trello.list_organizations_invited",
                {},
                "/members/me/organizationsInvited",
                "organizations",
            ),
            ("trello.list_member_tokens", {}, "/members/me/tokens", "tokens"),
            ("trello.list_my_board_stars", {}, "/members/me/boardStars", "board_stars"),
            (
                "trello.list_saved_searches",
                {},
                "/members/me/savedSearches",
                "saved_searches",
            ),
            (
                "trello.list_board_backgrounds",
                {},
                "/members/me/boardBackgrounds",
                "board_backgrounds",
            ),
            (
                "trello.list_custom_board_backgrounds",
                {},
                "/members/me/customBoardBackgrounds",
                "board_backgrounds",
            ),
            ("trello.list_custom_emoji", {}, "/members/me/customEmoji", "custom_emoji"),
            (
                "trello.list_custom_stickers",
                {},
                "/members/me/customStickers",
                "custom_stickers",
            ),
            (
                "trello.get_notification_channel_settings",
                {},
                "/members/me/notificationChannelSettings",
                "channel_settings",
            ),
        ],
    )
    def test_member_collections(self, capability, params, suffix, key):
        session = fake_session([_ok([{"id": "x1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, CREDS)
        method, url = session.request.call_args[0]
        assert method == "GET"
        assert url == f"https://api.trello.com/1{suffix}"
        assert result[key][0]["id"] == "x1"

    def test_get_token_uses_connected_token(self):
        session = fake_session([_ok({"id": "t1", "permissions": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_token", {}, CREDS)
        assert session.request.call_args[0][1].endswith("/tokens/test-token")
        assert result["token"]["id"] == "t1"
        _assert_auth_header(session)


class TestBoardStars:
    def test_star_update_unstar(self):
        session = fake_session(
            [_ok({"id": "s1"}), _ok({"id": "s1"}), _ok({"id": "s1", "pos": 1}), _ok({})]
        )
        adapter = _adapter_with(session)
        starred = adapter.execute("trello.star_board", {"board_id": "b1"}, CREDS)
        adapter.execute("trello.get_board_star", {"board_star_id": "s1"}, CREDS)
        adapter.execute(
            "trello.update_board_star", {"board_star_id": "s1", "pos": "top"}, CREDS
        )
        removed = adapter.execute("trello.unstar_board", {"board_star_id": "s1"}, CREDS)
        calls = session.request.call_args_list
        assert calls[0][0] == ("POST", "https://api.trello.com/1/members/me/boardStars")
        assert calls[0][1]["params"] == {"idBoard": "b1", "pos": "bottom"}
        assert calls[1][0] == (
            "GET",
            "https://api.trello.com/1/members/me/boardStars/s1",
        )
        assert calls[2][1]["params"] == {"pos": "top"}
        assert calls[3][0][0] == "DELETE"
        assert starred["board_star"]["id"] == "s1"
        assert removed["deleted_board_star_id"] == "s1"


class TestSavedSearches:
    def test_crud(self):
        session = fake_session(
            [_ok({"id": "q1"}), _ok({"id": "q1"}), _ok({"id": "q1"}), _ok({})]
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "trello.create_saved_search",
            {"name": "Mine", "query": "@me is:open"},
            CREDS,
        )
        adapter.execute("trello.get_saved_search", {"saved_search_id": "q1"}, CREDS)
        adapter.execute(
            "trello.update_saved_search",
            {"saved_search_id": "q1", "name": "Renamed"},
            CREDS,
        )
        deleted = adapter.execute(
            "trello.delete_saved_search", {"saved_search_id": "q1"}, CREDS
        )
        calls = session.request.call_args_list
        assert calls[0][0][0] == "POST"
        assert calls[0][1]["params"] == {
            "name": "Mine",
            "query": "@me is:open",
            "pos": "bottom",
        }
        assert calls[1][0][1].endswith("/members/me/savedSearches/q1")
        assert calls[2][0][0] == "PUT"
        assert calls[2][1]["params"] == {"name": "Renamed"}
        assert calls[3][0][0] == "DELETE"
        assert created["saved_search"]["id"] == "q1"
        assert deleted["deleted_saved_search_id"] == "q1"

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.update_saved_search", {"saved_search_id": "q1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestBackgroundsAndStickers:
    @pytest.mark.parametrize("kind", ["boardBackgrounds", "customBoardBackgrounds"])
    def test_background_get_update_delete(self, kind):
        prefix = "custom_" if kind.startswith("custom") else ""
        session = fake_session([_ok({"id": "bg1"}), _ok({"id": "bg1"}), _ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            f"trello.get_{prefix}board_background", {"background_id": "bg1"}, CREDS
        )
        adapter.execute(
            f"trello.update_{prefix}board_background",
            {"background_id": "bg1", "brightness": "dark", "tile": True},
            CREDS,
        )
        deleted = adapter.execute(
            f"trello.delete_{prefix}board_background", {"background_id": "bg1"}, CREDS
        )
        calls = session.request.call_args_list
        url = f"https://api.trello.com/1/members/me/{kind}/bg1"
        assert [c[0] for c in calls] == [("GET", url), ("PUT", url), ("DELETE", url)]
        assert calls[1][1]["params"] == {"brightness": "dark", "tile": "true"}
        assert deleted["deleted_background_id"] == "bg1"

    def test_custom_emoji_and_stickers(self):
        session = fake_session([_ok({"id": "e1"}), _ok({"id": "s1"}), _ok({})])
        adapter = _adapter_with(session)
        emoji = adapter.execute("trello.get_custom_emoji", {"emoji_id": "e1"}, CREDS)
        sticker = adapter.execute(
            "trello.get_custom_sticker", {"sticker_id": "s1"}, CREDS
        )
        deleted = adapter.execute(
            "trello.delete_custom_sticker", {"sticker_id": "s1"}, CREDS
        )
        calls = session.request.call_args_list
        assert calls[0][0][1].endswith("/members/me/customEmoji/e1")
        assert calls[1][0][1].endswith("/members/me/customStickers/s1")
        assert calls[2][0] == (
            "DELETE",
            "https://api.trello.com/1/members/me/customStickers/s1",
        )
        assert emoji["custom_emoji"]["id"] == "e1"
        assert sticker["custom_sticker"]["id"] == "s1"
        assert deleted["deleted_sticker_id"] == "s1"


class TestNotifications:
    def test_list_with_filters(self):
        session = fake_session([_ok([{"id": "n1", "unread": True}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.list_notifications",
            {"read_filter": "unread", "limit": 20, "before": "n9"},
            CREDS,
        )
        assert session.request.call_args[0][1].endswith("/members/me/notifications")
        assert session.request.call_args[1]["params"] == {
            "read_filter": "unread",
            "limit": 20,
            "before": "n9",
        }
        assert result["notifications"][0]["id"] == "n1"

    def test_get(self):
        session = fake_session([_ok({"id": "n1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.get_notification",
            {"notification_id": "n1", "card": True},
            CREDS,
        )
        assert session.request.call_args[0][1].endswith("/notifications/n1")
        assert session.request.call_args[1]["params"] == {"card": "true"}
        assert result["notification"]["id"] == "n1"

    def test_update_read_state(self):
        session = fake_session([_ok({"id": "n1", "unread": False})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_notification_read_state",
            {"notification_id": "n1", "unread": False},
            CREDS,
        )
        assert session.request.call_args[0][0] == "PUT"
        assert session.request.call_args[1]["params"] == {"unread": "false"}

    def test_update_read_state_requires_unread(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.update_notification_read_state",
                {"notification_id": "n1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_mark_all_read(self):
        session = fake_session([_ok([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.mark_all_notifications_read", {"ids": ["n1", "n2"]}, CREDS
        )
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/notifications/all/read",
        )
        assert session.request.call_args[1]["params"] == {"ids": "n1,n2"}

    def test_mark_card_notifications_read(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute("trello.mark_card_notifications_read", {"card_id": "c1"}, CREDS)
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/cards/c1/markAssociatedNotificationsRead",
        )

    def test_update_channel_settings(self):
        session = fake_session([_ok({"channel": "email", "blockedKeys": ["k"]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.update_notification_channel_settings",
            {"channel": "email", "blocked_keys": ["notification_comment_card"]},
            CREDS,
        )
        method, url = session.request.call_args[0]
        assert method == "PUT"
        assert url.endswith("/members/me/notificationChannelSettings/email")
        assert session.request.call_args[1]["json"] == {
            "blockedKeys": ["notification_comment_card"]
        }
        assert result["channel_settings"]["channel"] == "email"


class TestOrganizationsExtended:
    def test_create(self):
        session = fake_session([_ok({"id": "o1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.create_organization",
            {"display_name": "Acme", "website": "https://acme.test"},
            CREDS,
        )
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/organizations",
        )
        assert session.request.call_args[1]["params"] == {
            "displayName": "Acme",
            "website": "https://acme.test",
        }
        assert result["organization"]["id"] == "o1"

    def test_update_maps_prefs(self):
        session = fake_session([_ok({"id": "o1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_organization",
            {
                "organization_id": "o1",
                "display_name": "Acme Inc",
                "board_visibility_public": "admin",
                "external_members_disabled": True,
            },
            CREDS,
        )
        assert session.request.call_args[0][0] == "PUT"
        assert session.request.call_args[1]["params"] == {
            "displayName": "Acme Inc",
            "prefs/boardVisibilityRestrict/public": "admin",
            "prefs/externalMembersDisabled": "true",
        }

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trello.update_organization", {"organization_id": "o1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.delete_organization", {"organization_id": "o1"}, CREDS
        )
        assert session.request.call_args[0] == (
            "DELETE",
            "https://api.trello.com/1/organizations/o1",
        )
        assert result["deleted_organization_id"] == "o1"

    @pytest.mark.parametrize(
        "capability,params,suffix,key",
        [
            (
                "trello.list_organization_boards",
                {"filter": "open"},
                "/boards",
                "boards",
            ),
            ("trello.list_organization_members", {}, "/members", "members"),
            (
                "trello.list_organization_memberships",
                {"filter": "admin"},
                "/memberships",
                "memberships",
            ),
            ("trello.list_organization_tags", {}, "/tags", "tags"),
            ("trello.list_organization_exports", {}, "/exports", "exports"),
            ("trello.get_organization_plugin_data", {}, "/pluginData", "plugin_data"),
            (
                "trello.list_organization_new_billable_guests",
                {"board_id": "b1"},
                "/newBillableGuests/b1",
                "members",
            ),
        ],
    )
    def test_collections(self, capability, params, suffix, key):
        session = fake_session([_ok([{"id": "x1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"organization_id": "o1", **params}, CREDS)
        assert session.request.call_args[0] == (
            "GET",
            f"https://api.trello.com/1/organizations/o1{suffix}",
        )
        assert result[key][0]["id"] == "x1"

    def test_membership_management(self):
        session = fake_session(
            [_ok({}), _ok({}), _ok({}), _ok({}), _ok({}), _ok({"id": "ms1"})]
        )
        adapter = _adapter_with(session)
        org = {"organization_id": "o1"}
        adapter.execute(
            "trello.invite_organization_member",
            {**org, "email": "a@example.com", "full_name": "Ann"},
            CREDS,
        )
        adapter.execute(
            "trello.update_organization_member",
            {**org, "member_id": "m1", "type": "admin"},
            CREDS,
        )
        adapter.execute(
            "trello.deactivate_organization_member",
            {**org, "member_id": "m1", "deactivated": True},
            CREDS,
        )
        adapter.execute(
            "trello.remove_organization_member", {**org, "member_id": "m1"}, CREDS
        )
        adapter.execute(
            "trello.remove_organization_member_from_all",
            {**org, "member_id": "m2"},
            CREDS,
        )
        got = adapter.execute(
            "trello.get_organization_membership",
            {**org, "membership_id": "ms1"},
            CREDS,
        )
        base = "https://api.trello.com/1/organizations/o1"
        calls = session.request.call_args_list
        assert calls[0][0] == ("PUT", f"{base}/members")
        assert calls[0][1]["params"] == {"email": "a@example.com", "fullName": "Ann"}
        assert calls[1][0] == ("PUT", f"{base}/members/m1")
        assert calls[1][1]["params"] == {"type": "admin"}
        assert calls[2][0] == ("PUT", f"{base}/members/m1/deactivated")
        assert calls[2][1]["params"] == {"value": "true"}
        assert calls[3][0] == ("DELETE", f"{base}/members/m1")
        assert calls[4][0] == ("DELETE", f"{base}/members/m2/all")
        assert calls[5][0] == ("GET", f"{base}/memberships/ms1")
        assert got["membership"]["id"] == "ms1"

    def test_tags_exports_prefs(self):
        session = fake_session(
            [_ok({"id": "t1"}), _ok({}), _ok({"id": "e1"}), _ok({}), _ok({}), _ok({})]
        )
        adapter = _adapter_with(session)
        org = {"organization_id": "o1"}
        tag = adapter.execute(
            "trello.create_organization_tag", {**org, "name": "Q4"}, CREDS
        )
        adapter.execute(
            "trello.delete_organization_tag", {**org, "tag_id": "t1"}, CREDS
        )
        export = adapter.execute(
            "trello.create_organization_export", {**org, "attachments": True}, CREDS
        )
        adapter.execute("trello.delete_organization_logo", org, CREDS)
        adapter.execute("trello.delete_organization_associated_domain", org, CREDS)
        adapter.execute("trello.delete_organization_invite_restrict", org, CREDS)
        base = "https://api.trello.com/1/organizations/o1"
        calls = session.request.call_args_list
        assert calls[0][0] == ("POST", f"{base}/tags")
        assert calls[0][1]["params"] == {"name": "Q4"}
        assert calls[1][0] == ("DELETE", f"{base}/tags/t1")
        assert calls[2][0] == ("POST", f"{base}/exports")
        assert calls[2][1]["params"] == {"attachments": "true"}
        assert calls[3][0] == ("DELETE", f"{base}/logo")
        assert calls[4][0] == ("DELETE", f"{base}/prefs/associatedDomain")
        assert calls[5][0] == ("DELETE", f"{base}/prefs/orgInviteRestrict")
        assert calls[5][1]["params"] is None
        assert tag["tag"]["id"] == "t1"
        assert export["export"]["id"] == "e1"


class TestWebhooksExtended:
    def test_get(self):
        session = fake_session([_ok({"id": "w1", "active": True})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_webhook", {"webhook_id": "w1"}, CREDS)
        assert session.request.call_args[0] == (
            "GET",
            "https://api.trello.com/1/webhooks/w1",
        )
        assert result["webhook"]["active"] is True

    def test_update(self):
        session = fake_session([_ok({"id": "w1", "active": False})])
        adapter = _adapter_with(session)
        adapter.execute(
            "trello.update_webhook",
            {"webhook_id": "w1", "active": False, "callbackURL": "https://h.test/x"},
            CREDS,
        )
        assert session.request.call_args[0][0] == "PUT"
        assert session.request.call_args[1]["params"] == {
            "callbackURL": "https://h.test/x",
            "active": "false",
        }

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trello.update_webhook", {"webhook_id": "w1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetLabel:
    def test_get(self):
        session = fake_session([_ok({"id": "lb1", "color": "red"})])
        adapter = _adapter_with(session)
        result = adapter.execute("trello.get_label", {"label_id": "lb1"}, CREDS)
        assert session.request.call_args[0] == (
            "GET",
            "https://api.trello.com/1/labels/lb1",
        )
        assert result["label"]["color"] == "red"


class TestOneTimeMessages:
    def test_dismiss(self):
        session = fake_session([_ok(["tip-a"])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trello.dismiss_one_time_message", {"message": "tip-a"}, CREDS
        )
        assert session.request.call_args[0] == (
            "POST",
            "https://api.trello.com/1/members/me/oneTimeMessagesDismissed",
        )
        assert session.request.call_args[1]["params"] == {"value": "tip-a"}
        assert result["one_time_messages_dismissed"] == ["tip-a"]


class TestVerify:
    def test_verify_fetches_me_once(self):
        session = fake_session([_ok({"id": "m1"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "trello.get_me"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == (
            "GET",
            "https://api.trello.com/1/members/me",
        )
        _assert_auth_header(session)

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="invalid token")])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "trello.get_me" in by_id
        assert not by_id["trello.get_me"].get("destructive")
