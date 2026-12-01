"""Tests for the Outlook (Microsoft Graph) adapter.

Drives the adapter end-to-end by injecting a fake requests.Session into the
GraphClient that the adapter constructs. No network calls.
"""

import base64
import time

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    OAuth2Client,
    OAuth2Token,
)
from constellation_connector.microsoft_graph import GRAPH_BASE, GraphClient
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import OutlookAdapter


# ---- Test plumbing ----------------------------------------------------------


def _build_graph(session) -> GraphClient:
    """Construct a GraphClient with a fake session, bypassing the network."""
    token = OAuth2Token(access_token="tkn", expires_at=time.time() + 3600)
    oauth = OAuth2Client(token=token)
    http = HTTPClient(
        base_url=GRAPH_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return GraphClient(oauth=oauth, http=http)


def _adapter_with(session) -> OutlookAdapter:
    """Wire an adapter so its GraphClient uses our fake session."""
    adapter = OutlookAdapter(client_id="cid", client_secret="csec")
    adapter._graph_client_factory = lambda **_kw: _build_graph(session)
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "tkn", "token_type": "Bearer", "expires_in": 3600}
    base.update(overrides)
    return base


# ---- Capability dispatch ----------------------------------------------------


class TestExecuteDispatch:
    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- list_messages ----------------------------------------------------------


class TestListMessages:
    def test_returns_stripped_messages(self):
        body = load_fixture(__file__, "list_messages.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute("outlook.list_messages", {}, _credentials())

        assert len(result["messages"]) == 2
        first = result["messages"][0]
        assert first["id"] == "AAMkADk1...0001"
        assert first["subject"] == "Q4 Roadmap Review"
        assert first["from"] == {"name": "Alice Roberts", "email": "alice@example.com"}
        assert first["to"] == [{"name": "Mads", "email": "mads@example.com"}]
        assert first["is_read"] is False
        assert "next_link" in result

    def test_default_query(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook.list_messages", {}, _credentials())

        kwargs = session.request.call_args.kwargs
        params = kwargs["params"]
        assert params["$top"] == "50"
        assert params["$orderby"] == "receivedDateTime DESC"
        # Default folder is inbox.
        url = session.request.call_args.args[1]
        assert "/me/mailFolders/inbox/messages" in url

    def test_custom_folder_and_top(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_messages",
            {"folder_id": "sentitems", "top": 10},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/mailFolders/sentitems/messages" in url
        assert session.request.call_args.kwargs["params"]["$top"] == "10"

    def test_top_clamped_to_max(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook.list_messages", {"top": 9999}, _credentials())
        assert session.request.call_args.kwargs["params"]["$top"] == "200"

    def test_search_quoted(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_messages",
            {"search": "from:alice@example.com"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["$search"] == '"from:alice@example.com"'
        assert "$filter" not in params  # search wins over filter

    def test_filter_when_no_search(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_messages",
            {"filter": "isRead eq false"},
            _credentials(),
        )
        assert (
            session.request.call_args.kwargs["params"]["$filter"] == "isRead eq false"
        )


# ---- get_message ------------------------------------------------------------


class TestGetMessage:
    def test_returns_full_body(self):
        body = load_fixture(__file__, "get_message.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "outlook.get_message",
            {"message_id": "AAMkADk1...0001"},
            _credentials(),
        )
        msg = result["message"]
        assert msg["id"] == "AAMkADk1...0001"
        assert msg["body"]["content_type"] == "html"
        assert "<p>" in msg["body"]["content"]
        assert msg["bcc"] == []

    def test_missing_message_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.get_message", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_body_format_text_sets_prefer_header(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.get_message",
            {"message_id": "abc", "body_format": "text"},
            _credentials(),
        )
        prefer = session.request.call_args.kwargs["headers"]["Prefer"]
        assert 'outlook.body-content-type="text"' in prefer

    def test_404_propagates_as_not_found(self):
        session = fake_session([FakeResponse(404, text="not there")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.get_message",
                {"message_id": "missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- send_message -----------------------------------------------------------


class TestSendMessage:
    def test_minimal_send(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "outlook.send_message",
            {
                "to": ["alice@example.com"],
                "subject": "hi",
                "body": "hello world",
            },
            _credentials(),
        )

        assert result == {"sent": True}
        body = session.request.call_args.kwargs["json"]
        assert body["message"]["subject"] == "hi"
        assert body["message"]["body"]["contentType"] == "Text"
        assert body["message"]["toRecipients"] == [
            {"emailAddress": {"address": "alice@example.com"}}
        ]
        assert body["saveToSentItems"] is True

    def test_html_with_cc_bcc(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.send_message",
            {
                "to": ["a@x.com"],
                "cc": ["b@x.com"],
                "bcc": ["c@x.com"],
                "subject": "s",
                "body": "<b>hi</b>",
                "body_type": "HTML",
                "save_to_sent_items": False,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["message"]["body"]["contentType"] == "HTML"
        assert body["message"]["ccRecipients"] == [
            {"emailAddress": {"address": "b@x.com"}}
        ]
        assert body["message"]["bccRecipients"] == [
            {"emailAddress": {"address": "c@x.com"}}
        ]
        assert body["saveToSentItems"] is False

    def test_no_recipients(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.send_message",
                {"to": [], "subject": "s", "body": "b"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bad_body_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.send_message",
                {
                    "to": ["a@x.com"],
                    "subject": "s",
                    "body": "b",
                    "body_type": "Markdown",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- reply_message ----------------------------------------------------------


class TestReplyMessage:
    def test_reply(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.reply_message",
            {"message_id": "id1", "comment": "thanks"},
            _credentials(),
        )
        assert result == {"replied": True}
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/id1/reply")
        assert session.request.call_args.kwargs["json"] == {"comment": "thanks"}

    def test_reply_all(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.reply_message",
            {"message_id": "id2", "reply_all": True},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/id2/replyAll")


# ---- delete_message / move_message ----------------------------------------


class TestDeleteMessage:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_message", {"message_id": "abc"}, _credentials()
        )
        assert result == {"deleted": True, "message_id": "abc"}


class TestMoveMessage:
    def test_move_returns_new_message(self):
        moved = {
            "id": "newid",
            "subject": "moved",
            "from": {"emailAddress": {"name": "X", "address": "x@y.com"}},
            "toRecipients": [],
            "parentFolderId": "archive",
        }
        session = fake_session([FakeResponse(201, json_body=moved)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.move_message",
            {"message_id": "old", "destination_folder_id": "archive"},
            _credentials(),
        )
        assert result["message"]["id"] == "newid"
        assert session.request.call_args.kwargs["json"] == {"destinationId": "archive"}

    def test_missing_destination(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.move_message",
                {"message_id": "a"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- list_folders -----------------------------------------------------------


class TestListFolders:
    def test_returns_stripped_folders(self):
        body = load_fixture(__file__, "list_folders.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.list_folders", {}, _credentials())
        assert result["folders"][0]["display_name"] == "Inbox"
        assert result["folders"][0]["unread_item_count"] == 5

    def test_include_hidden(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_folders", {"include_hidden": True}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert params["includeHiddenFolders"] == "true"


# ---- delta_messages ---------------------------------------------------------


class TestDeltaMessages:
    def test_first_call_uses_default_path(self):
        body = load_fixture(__file__, "delta_messages.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.delta_messages", {}, _credentials())
        assert len(result["messages"]) == 1
        assert "deltatoken=NEW_TOKEN_123" in result["next_delta_link"]
        url = session.request.call_args.args[1]
        assert "/me/mailFolders/inbox/messages/delta" in url

    def test_marks_removed_messages(self):
        page = {
            "value": [
                {"id": "m1", "subject": "Hi"},
                {"id": "m2", "@removed": {"reason": "deleted"}},
            ],
            "@odata.deltaLink": f"{GRAPH_BASE}/me/mailFolders/inbox/messages/delta",
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.delta_messages", {}, _credentials())
        assert "removed" not in result["messages"][0]
        assert result["messages"][1]["id"] == "m2"
        assert result["messages"][1]["removed"] is True
        assert result["messages"][1]["removed_reason"] == "deleted"

    def test_subsequent_call_uses_delta_link(self):
        body = load_fixture(__file__, "delta_messages.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        delta_url = (
            "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages/delta"
            "?$deltatoken=OLD_TOKEN"
        )
        adapter.execute(
            "outlook.delta_messages",
            {"delta_link": delta_url},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == delta_url


# ---- Auth / token errors ----------------------------------------------------


class TestAuthErrors:
    def test_401_becomes_invalid_token(self):
        session = fake_session([FakeResponse(401, text="bad token")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.list_messages", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


def test_capabilities_module_loads():
    """Capabilities that change the mailbox are not declared read-only."""
    import json

    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("outlook.") for i in ids)

    expected_changes = {
        "outlook.copy_message",
        "outlook.send_message",
        "outlook.reply_message",
        "outlook.forward_message",
        "outlook.create_draft",
        "outlook.update_message",
        "outlook.send_draft",
        "outlook.delete_message",
        "outlook.delete_message_permanent",
        "outlook.move_message",
        "outlook.create_folder",
        "outlook.delete_folder",
        "outlook.add_attachment",
        "outlook.create_reply_draft",
        "outlook.create_forward_draft",
        "outlook.purge_message",
        "outlook.delete_attachment",
        "outlook.update_folder",
        "outlook.move_folder",
        "outlook.copy_folder",
        "outlook.create_search_folder",
        "outlook.create_rule",
        "outlook.update_rule",
        "outlook.delete_rule",
        "outlook.create_category",
        "outlook.update_category",
        "outlook.delete_category",
        "outlook.create_focused_override",
        "outlook.update_focused_override",
        "outlook.delete_focused_override",
        "outlook.update_mailbox_settings",
        "outlook.send_mime_message",
        "outlook.create_mime_draft",
        "outlook.add_item_attachment",
        "outlook.update_search_folder",
        "outlook.create_message_extension",
        "outlook.update_message_extension",
        "outlook.delete_message_extension",
        "outlook.set_message_extended_property",
        "outlook.create_note",
        "outlook.update_note",
        "outlook.delete_note",
        "outlook.add_note_attachment",
        "outlook.delete_note_attachment",
        "outlook.purge_folder",
        "outlook.set_folder_extended_property",
        "outlook.create_shared_draft",
        "outlook.update_shared_message",
        "outlook.move_shared_message",
        "outlook.copy_shared_message",
        "outlook.delete_shared_message",
        "outlook.create_shared_folder",
        "outlook.add_shared_attachment",
        "outlook.send_shared_message",
        "outlook.reply_shared_message",
        "outlook.forward_shared_message",
        "outlook.send_shared_draft",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid in expected_changes:
            assert cap["effect"] in ("write", "destructive"), cid
        else:
            assert cap["effect"] == "read", cid
    json.dumps(CAPABILITIES)


def test_capabilities_x_enum_from_targets_exist():
    """x-enum-from references must point to existing sibling capability_ids."""
    from capabilities import CAPABILITIES

    ids = {c["capability_id"] for c in CAPABILITIES}

    def walk(node):
        if isinstance(node, dict):
            target = node.get("x-enum-from")
            if isinstance(target, str):
                assert target in ids, f"x-enum-from references unknown id: {target}"
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(CAPABILITIES)


# ---- forward_message --------------------------------------------------------


class TestForwardMessage:
    def test_forward(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.forward_message",
            {
                "message_id": "id1",
                "to": ["alice@example.com"],
                "comment": "fyi",
            },
            _credentials(),
        )
        assert result == {"forwarded": True, "message_id": "id1"}
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/id1/forward")
        body = session.request.call_args.kwargs["json"]
        assert body["toRecipients"] == [
            {"emailAddress": {"address": "alice@example.com"}}
        ]
        assert body["comment"] == "fyi"

    def test_forward_missing_recipients(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.forward_message",
                {"message_id": "id1", "to": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- copy_message -----------------------------------------------------------


class TestCopyMessage:
    def test_copy(self):
        copied = {
            "id": "newid",
            "subject": "copied",
            "from": {"emailAddress": {"name": "X", "address": "x@y.com"}},
            "toRecipients": [],
            "parentFolderId": "archive",
        }
        session = fake_session([FakeResponse(201, json_body=copied)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.copy_message",
            {"message_id": "old", "destination_folder_id": "archive"},
            _credentials(),
        )
        assert result["message"]["id"] == "newid"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/old/copy")
        assert session.request.call_args.kwargs["json"] == {"destinationId": "archive"}

    def test_copy_missing_destination(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.copy_message",
                {"message_id": "old"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- create_draft -----------------------------------------------------------


class TestCreateDraft:
    def test_create_draft(self):
        created = {
            "id": "draftid",
            "subject": "WIP",
            "from": None,
            "toRecipients": [{"emailAddress": {"name": "A", "address": "a@x.com"}}],
            "body": {"contentType": "Text", "content": "hello"},
        }
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_draft",
            {
                "to": ["a@x.com"],
                "subject": "WIP",
                "body": "hello",
            },
            _credentials(),
        )
        assert result["message"]["id"] == "draftid"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages")
        body = session.request.call_args.kwargs["json"]
        assert body["subject"] == "WIP"
        assert body["body"] == {"contentType": "Text", "content": "hello"}
        assert body["toRecipients"] == [{"emailAddress": {"address": "a@x.com"}}]

    def test_create_draft_bad_body_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_draft",
                {"body_type": "Markdown"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- update_message ---------------------------------------------------------


class TestUpdateMessage:
    def test_patch_is_read_and_categories(self):
        updated = {
            "id": "mid",
            "subject": "s",
            "isRead": True,
            "categories": ["Pinned"],
        }
        session = fake_session([FakeResponse(200, json_body=updated)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.update_message",
            {
                "message_id": "mid",
                "is_read": True,
                "categories": ["Pinned"],
                "flag": "flagged",
            },
            _credentials(),
        )
        assert result["message"]["id"] == "mid"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/mid")
        assert session.request.call_args.args[0] == "PATCH"
        body = session.request.call_args.kwargs["json"]
        assert body["isRead"] is True
        assert body["categories"] == ["Pinned"]
        assert body["flag"] == {"flagStatus": "flagged"}

    def test_no_fields_is_error(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.update_message",
                {"message_id": "mid"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- send_draft -------------------------------------------------------------


class TestSendDraft:
    def test_send_draft(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.send_draft",
            {"message_id": "draftid"},
            _credentials(),
        )
        assert result == {"sent": True, "message_id": "draftid"}
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/draftid/send")

    def test_send_draft_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.send_draft",
                {},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- delete_message_permanent ----------------------------------------------


class TestDeleteMessagePermanent:
    def test_hard_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_message_permanent",
            {"message_id": "abc"},
            _credentials(),
        )
        assert result == {"deleted": True, "permanent": True, "message_id": "abc"}
        assert session.request.call_args.args[0] == "DELETE"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/abc")

    def test_404_propagates(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.delete_message_permanent",
                {"message_id": "missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- folder CRUD ------------------------------------------------------------


class TestCreateFolder:
    def test_create_at_root(self):
        created = {
            "id": "fid",
            "displayName": "Notes",
            "parentFolderId": "root",
            "childFolderCount": 0,
        }
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_folder",
            {"display_name": "Notes"},
            _credentials(),
        )
        assert result["folder"]["id"] == "fid"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/mailFolders")
        assert session.request.call_args.kwargs["json"] == {"displayName": "Notes"}

    def test_create_under_parent(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "fid", "displayName": "sub"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.create_folder",
            {
                "display_name": "sub",
                "parent_folder_id": "parent123",
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/mailFolders/parent123/childFolders" in url

    def test_missing_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_folder",
                {},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteFolder:
    def test_delete_folder(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_folder",
            {"folder_id": "fid"},
            _credentials(),
        )
        assert result == {"deleted": True, "folder_id": "fid"}
        assert session.request.call_args.args[0] == "DELETE"

    def test_delete_folder_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.delete_folder",
                {"folder_id": "missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- attachments ------------------------------------------------------------


class TestListAttachments:
    def test_list(self):
        page = {
            "value": [
                {
                    "id": "att1",
                    "name": "report.pdf",
                    "contentType": "application/pdf",
                    "size": 1024,
                    "isInline": False,
                    "@odata.type": "#microsoft.graph.fileAttachment",
                },
                {
                    "id": "att2",
                    "name": "logo.png",
                    "contentType": "image/png",
                    "size": 256,
                    "isInline": True,
                    "@odata.type": "#microsoft.graph.fileAttachment",
                },
            ]
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_attachments",
            {"message_id": "mid"},
            _credentials(),
        )
        assert [a["name"] for a in result["attachments"]] == ["report.pdf", "logo.png"]
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/mid/attachments")

    def test_missing_message_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_attachments",
                {},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestGetAttachment:
    def test_get(self):
        att = {
            "id": "att1",
            "name": "report.pdf",
            "contentType": "application/pdf",
            "size": 1024,
            "isInline": False,
            "@odata.type": "#microsoft.graph.fileAttachment",
            "contentBytes": "ZmFrZS1ieXRlcw==",
        }
        session = fake_session([FakeResponse(200, json_body=att)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_attachment",
            {"message_id": "mid", "attachment_id": "att1"},
            _credentials(),
        )
        assert result["attachment"]["content_bytes"] == "ZmFrZS1ieXRlcw=="
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/mid/attachments/att1")

    def test_missing_attachment_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.get_attachment",
                {"message_id": "mid"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestAddAttachment:
    def test_add(self):
        created = {
            "id": "att1",
            "name": "report.pdf",
            "contentType": "application/pdf",
            "size": 1024,
            "@odata.type": "#microsoft.graph.fileAttachment",
        }
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.add_attachment",
            {
                "message_id": "mid",
                "name": "report.pdf",
                "content_bytes": "ZmFrZS1ieXRlcw==",
                "content_type": "application/pdf",
            },
            _credentials(),
        )
        assert result["attachment"]["id"] == "att1"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/messages/mid/attachments")
        body = session.request.call_args.kwargs["json"]
        assert body["@odata.type"] == "#microsoft.graph.fileAttachment"
        assert body["name"] == "report.pdf"
        assert body["contentBytes"] == "ZmFrZS1ieXRlcw=="
        assert body["contentType"] == "application/pdf"

    def test_missing_content_bytes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.add_attachment",
                {"message_id": "mid", "name": "x.pdf"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- shared helpers for request assertions ----------------------------------


def _last_call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


# ---- path escaping and link validation --------------------------------------


class TestPathSafety:
    def test_message_id_is_url_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.get_message", {"message_id": "a/b?c#d"}, _credentials()
        )
        _, url, _ = _last_call(session)
        assert url.endswith("/me/messages/a%2Fb%3Fc%23d")

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.get_folder", {"folder_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delta_link_must_be_graph(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.delta_messages",
                {"delta_link": "https://evil.example.com/v1.0/me/messages/delta"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_messages_follows_next_link(self):
        link = f"{GRAPH_BASE}/me/mailFolders/inbox/messages?$skip=50"
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook.list_messages", {"next_link": link}, _credentials())
        _, url, kwargs = _last_call(session)
        assert url == link
        assert not kwargs.get("params")

    def test_list_folders_rejects_foreign_next_link(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_folders",
                {"next_link": "https://graph.microsoft.com.evil.io/v1.0/me"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_attachments_follows_next_link(self):
        link = f"{GRAPH_BASE}/me/messages/mid/attachments?$skiptoken=x"
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_attachments",
            {"message_id": "mid", "next_link": link},
            _credentials(),
        )
        assert _last_call(session)[1] == link

    @pytest.mark.parametrize(
        "capability,params,link",
        [
            (
                "outlook.list_messages",
                {},
                f"{GRAPH_BASE}/me/mailfolders('AAMkAD')/messages?$skip=10",
            ),
            ("outlook.list_messages", {}, f"{GRAPH_BASE}/me/messages?$skip=10"),
            (
                "outlook.delta_messages",
                {},
                f"{GRAPH_BASE}/me/mailFolders('AQMk')/messages/delta?$skiptoken=s",
            ),
            ("outlook.list_folders", {}, f"{GRAPH_BASE}/me/mailFolders?$skip=50"),
            (
                "outlook.list_child_folders",
                {"folder_id": "f1"},
                f"{GRAPH_BASE}/me/mailFolders/f1/childFolders?$skip=50",
            ),
            (
                "outlook.delta_folders",
                {},
                f"{GRAPH_BASE}/me/mailFolders/delta?$deltatoken=T",
            ),
            ("outlook.delta_notes", {}, f"{GRAPH_BASE}/me/notes/delta?$deltatoken=T"),
            (
                "outlook.list_shared_messages",
                {"mailbox": "support@contoso.com"},
                f"{GRAPH_BASE}/users('support%40contoso.com')/messages?$skip=5",
            ),
        ],
    )
    def test_accepts_links_for_own_collection(self, capability, params, link):
        key = "delta_link" if "delta" in capability else "next_link"
        page = {"value": [], "@odata.deltaLink": link}
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        adapter.execute(capability, {**params, key: link}, _credentials())
        assert _last_call(session)[1] == link

    @pytest.mark.parametrize(
        "capability,params,link",
        [
            (
                "outlook.delta_notes",
                {},
                f"{GRAPH_BASE}/users/ceo@corp.com/messages/delta",
            ),
            ("outlook.delta_notes", {}, f"{GRAPH_BASE}/me/messages/delta"),
            ("outlook.list_messages", {}, f"{GRAPH_BASE}/users/ceo@corp.com/messages"),
            (
                "outlook.list_messages",
                {},
                f"{GRAPH_BASE}/me/messages/../../users/x/messages",
            ),
            (
                "outlook.list_messages",
                {},
                f"{GRAPH_BASE}/me/messages/%2e%2e/%2e%2e/users/x/messages",
            ),
            ("outlook.list_messages", {}, f"{GRAPH_BASE}/me/mailboxSettings"),
            ("outlook.list_folders", {}, f"{GRAPH_BASE}/me/messages"),
            ("outlook.list_notes", {}, f"{GRAPH_BASE}/me/notes/n1/attachments"),
            (
                "outlook.list_attachments",
                {"message_id": "mid"},
                f"{GRAPH_BASE}/me/messages/mid",
            ),
            ("outlook.delta_folders", {}, f"{GRAPH_BASE}/me/messages/delta"),
            (
                "outlook.list_messages",
                {},
                "https://graph.microsoft.com/beta/me/messages",
            ),
            (
                "outlook.list_messages",
                {},
                "https://graph.microsoft.com:8443/v1.0/me/messages",
            ),
            (
                "outlook.list_shared_messages",
                {"mailbox": "support@contoso.com"},
                f"{GRAPH_BASE}/users/ceo@corp.com/messages",
            ),
            (
                "outlook.list_shared_messages",
                {"mailbox": "support@contoso.com"},
                f"{GRAPH_BASE}/me/messages",
            ),
            (
                "outlook.delta_shared_messages",
                {"mailbox": "support@contoso.com"},
                f"{GRAPH_BASE}/users/support@contoso.com/mailFolders/inbox/messages",
            ),
        ],
    )
    def test_rejects_links_to_other_paths(self, capability, params, link):
        key = "delta_link" if "delta" in capability else "next_link"
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {**params, key: link}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- user -------------------------------------------------------------------


class TestGetMe:
    def test_get_me(self):
        me = {
            "id": "uid",
            "displayName": "Mads",
            "mail": "mads@example.com",
            "userPrincipalName": "mads@example.com",
        }
        session = fake_session([FakeResponse(200, json_body=me)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.get_me", {}, _credentials())
        method, url, _ = _last_call(session)
        assert method == "GET"
        assert url == f"{GRAPH_BASE}/me"
        assert result["user"]["id"] == "uid"
        assert result["user"]["email"] == "mads@example.com"
        assert result["user"]["display_name"] == "Mads"

    def test_get_me_401(self):
        session = fake_session([FakeResponse(401, text="expired")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.get_me", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "outlook.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me")

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": {}})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "outlook.get_me")
        assert not cap.get("destructive")


# ---- message actions --------------------------------------------------------


class TestGetMessageMime:
    def test_returns_raw_text(self):
        mime = "From: a@example.com\r\nSubject: hi\r\n\r\nbody"
        session = fake_session([FakeResponse(200, text=mime)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_message_mime", {"message_id": "mid"}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/messages/mid/$value")
        assert kwargs["headers"]["Authorization"] == "Bearer tkn"
        assert "ImmutableId" in kwargs["headers"]["Prefer"]
        assert result == {"message_id": "mid", "mime": mime}


class TestCreateReplyDraft:
    def test_reply(self):
        draft = {"id": "d1", "subject": "RE: hi", "isDraft": True}
        session = fake_session([FakeResponse(201, json_body=draft)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_reply_draft",
            {"message_id": "mid", "comment": "thanks"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/messages/mid/createReply")
        assert kwargs["json"] == {"comment": "thanks"}
        assert result["message"]["id"] == "d1"
        assert result["message"]["subject"] == "RE: hi"

    def test_reply_all(self):
        session = fake_session([FakeResponse(201, json_body={"id": "d2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.create_reply_draft",
            {"message_id": "mid", "reply_all": True},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url.endswith("/me/messages/mid/createReplyAll")
        assert kwargs["json"] is None


class TestCreateForwardDraft:
    def test_forward(self):
        session = fake_session([FakeResponse(201, json_body={"id": "f1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_forward_draft",
            {"message_id": "mid", "to": ["bob@example.com"], "comment": "fyi"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url.endswith("/me/messages/mid/createForward")
        assert kwargs["json"] == {
            "toRecipients": [{"emailAddress": {"address": "bob@example.com"}}],
            "comment": "fyi",
        }
        assert result["message"]["id"] == "f1"


class TestPurgeMessage:
    def test_purge(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.purge_message", {"message_id": "mid"}, _credentials()
        )
        method, url, _ = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/messages/mid/permanentDelete")
        assert result == {"deleted": True, "permanent": True, "message_id": "mid"}


class TestDeleteAttachment:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_attachment",
            {"message_id": "mid", "attachment_id": "att1"},
            _credentials(),
        )
        method, url, _ = _last_call(session)
        assert method == "DELETE"
        assert url.endswith("/me/messages/mid/attachments/att1")
        assert result == {"deleted": True, "attachment_id": "att1"}


# ---- folders ----------------------------------------------------------------


class TestFolderOps:
    def test_get_folder(self):
        folder = {"id": "fid", "displayName": "Inbox", "unreadItemCount": 3}
        session = fake_session([FakeResponse(200, json_body=folder)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_folder", {"folder_id": "inbox"}, _credentials()
        )
        assert _last_call(session)[1].endswith("/me/mailFolders/inbox")
        assert result["folder"]["display_name"] == "Inbox"
        assert result["folder"]["unread_item_count"] == 3

    def test_list_child_folders(self):
        page = {
            "value": [{"id": "c1", "displayName": "Receipts"}],
            "@odata.nextLink": f"{GRAPH_BASE}/me/mailFolders/p/childFolders?$skip=1",
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_child_folders",
            {"folder_id": "p", "top": 10, "include_hidden": True},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url.endswith("/me/mailFolders/p/childFolders")
        assert kwargs["params"] == {"$top": "10", "includeHiddenFolders": "true"}
        assert result["folders"][0]["display_name"] == "Receipts"
        assert result["next_link"].endswith("$skip=1")

    def test_update_folder(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "fid", "displayName": "New"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.update_folder",
            {"folder_id": "fid", "display_name": "New"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/mailFolders/fid")
        assert kwargs["json"] == {"displayName": "New"}
        assert result["folder"]["display_name"] == "New"

    @pytest.mark.parametrize("action", ["move", "copy"])
    def test_move_and_copy_folder(self, action):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "fid2", "parentFolderId": "dest"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"outlook.{action}_folder",
            {"folder_id": "fid", "destination_folder_id": "dest"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"/me/mailFolders/fid/{action}")
        assert kwargs["json"] == {"destinationId": "dest"}
        assert result["folder"]["parent_folder_id"] == "dest"

    def test_delta_folders(self):
        page = {
            "value": [{"id": "f1", "displayName": "Inbox"}],
            "@odata.deltaLink": f"{GRAPH_BASE}/me/mailFolders/delta?$deltatoken=T",
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.delta_folders", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/mailFolders/delta")
        assert result["folders"][0]["id"] == "f1"
        assert result["next_delta_link"].endswith("$deltatoken=T")

    def test_delta_folders_marks_removed(self):
        page = {
            "value": [
                {"id": "f1", "displayName": "Inbox"},
                {"id": "f2", "@removed": {"reason": "deleted"}},
            ],
            "@odata.deltaLink": f"{GRAPH_BASE}/me/mailFolders/delta?$deltatoken=T",
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.delta_folders", {}, _credentials())
        assert "removed" not in result["folders"][0]
        assert result["folders"][1]["id"] == "f2"
        assert result["folders"][1]["removed"] is True
        assert result["folders"][1]["removed_reason"] == "deleted"

    def test_create_search_folder(self):
        created = {
            "id": "sf1",
            "displayName": "Invoices",
            "filterQuery": "contains(subject, 'invoice')",
            "sourceFolderIds": ["inbox"],
            "includeNestedFolders": True,
        }
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_search_folder",
            {
                "display_name": "Invoices",
                "filter_query": "contains(subject, 'invoice')",
                "source_folder_ids": ["inbox"],
            },
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url.endswith("/me/mailFolders/searchfolders/childFolders")
        assert kwargs["json"]["@odata.type"] == "microsoft.graph.mailSearchFolder"
        assert kwargs["json"]["sourceFolderIds"] == ["inbox"]
        assert kwargs["json"]["includeNestedFolders"] is True
        assert result["folder"]["filter_query"] == "contains(subject, 'invoice')"

    def test_create_search_folder_needs_sources(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_search_folder",
                {"display_name": "x", "filter_query": "isRead eq false"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- Inbox rules ------------------------------------------------------------


_RULE = {
    "id": "r1",
    "displayName": "From boss",
    "sequence": 2,
    "isEnabled": True,
    "hasError": False,
    "isReadOnly": False,
    "conditions": {
        "fromAddresses": [
            {"emailAddress": {"name": "Boss", "address": "boss@example.com"}}
        ],
        "withinSizeRange": {"minimumSize": 10, "maximumSize": 100},
    },
    "actions": {"moveToFolder": "fid", "stopProcessingRules": True},
}


class TestRules:
    def test_list_rules(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_RULE]})])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.list_rules", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/mailFolders/inbox/messageRules")
        rule = result["rules"][0]
        assert rule["display_name"] == "From boss"
        assert rule["conditions"]["from_addresses"] == [
            {"name": "Boss", "email": "boss@example.com"}
        ]
        assert rule["conditions"]["min_size_kb"] == 10
        assert rule["actions"] == {
            "move_to_folder_id": "fid",
            "stop_processing_rules": True,
        }

    def test_get_rule(self):
        session = fake_session([FakeResponse(200, json_body=_RULE)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.get_rule", {"rule_id": "r1"}, _credentials())
        assert _last_call(session)[1].endswith("/messageRules/r1")
        assert result["rule"]["sequence"] == 2

    def test_create_rule_maps_fields(self):
        session = fake_session([FakeResponse(201, json_body=_RULE)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.create_rule",
            {
                "display_name": "From boss",
                "conditions": {
                    "from_addresses": ["boss@example.com"],
                    "subject_contains": ["urgent"],
                    "max_size_kb": 100,
                },
                "actions": {"move_to_folder_id": "fid", "forward_to": ["me@x.com"]},
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/mailFolders/inbox/messageRules")
        assert kwargs["json"] == {
            "displayName": "From boss",
            "isEnabled": True,
            "sequence": 1,
            "conditions": {
                "fromAddresses": [{"emailAddress": {"address": "boss@example.com"}}],
                "subjectContains": ["urgent"],
                "withinSizeRange": {"maximumSize": 100},
            },
            "actions": {
                "moveToFolder": "fid",
                "forwardTo": [{"emailAddress": {"address": "me@x.com"}}],
            },
        }

    def test_create_rule_requires_actions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_rule", {"display_name": "x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_rule_rejects_unknown_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_rule",
                {"display_name": "x", "actions": {"launch_missiles": True}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_rule_rejects_size_in_actions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_rule",
                {"display_name": "x", "actions": {"min_size_kb": 1}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_null_size_bounds_send_no_range(self):
        session = fake_session([FakeResponse(200, json_body=_RULE)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.update_rule",
            {
                "rule_id": "r1",
                "conditions": {"min_size_kb": None, "subject_contains": ["x"]},
            },
            _credentials(),
        )
        assert _last_call(session)[2]["json"]["conditions"] == {
            "subjectContains": ["x"]
        }

    def test_update_rule(self):
        session = fake_session([FakeResponse(200, json_body=_RULE)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.update_rule",
            {"rule_id": "r1", "is_enabled": False, "sequence": 3},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/messageRules/r1")
        assert kwargs["json"] == {"isEnabled": False, "sequence": 3}

    def test_update_rule_needs_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.update_rule", {"rule_id": "r1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete_rule(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_rule", {"rule_id": "r1"}, _credentials()
        )
        method, url, _ = _last_call(session)
        assert method == "DELETE"
        assert url.endswith("/messageRules/r1")
        assert result == {"deleted": True, "rule_id": "r1"}


# ---- categories -------------------------------------------------------------


class TestCategories:
    def test_list(self):
        page = {"value": [{"id": "c1", "displayName": "Red", "color": "preset0"}]}
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.list_categories", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/outlook/masterCategories")
        assert result["categories"] == [
            {"id": "c1", "display_name": "Red", "color": "preset0"}
        ]

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "displayName": "Red"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_category", {"category_id": "c1"}, _credentials()
        )
        assert _last_call(session)[1].endswith("/me/outlook/masterCategories/c1")
        assert result["category"]["display_name"] == "Red"

    def test_create(self):
        created = {"id": "c2", "displayName": "Taxes", "color": "preset4"}
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_category",
            {"display_name": "Taxes", "color": "preset4"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert kwargs["json"] == {"displayName": "Taxes", "color": "preset4"}
        assert result["category"]["id"] == "c2"

    def test_update_color(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c2", "color": "preset9"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.update_category",
            {"category_id": "c2", "color": "preset9"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/masterCategories/c2")
        assert kwargs["json"] == {"color": "preset9"}

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_category", {"category_id": "c2"}, _credentials()
        )
        assert _last_call(session)[0] == "DELETE"
        assert result == {"deleted": True, "category_id": "c2"}


# ---- Focused Inbox overrides ------------------------------------------------


class TestFocusedOverrides:
    def test_list(self):
        page = {
            "value": [
                {
                    "id": "o1",
                    "classifyAs": "focused",
                    "senderEmailAddress": {"name": "A", "address": "a@example.com"},
                }
            ]
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.list_focused_overrides", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/inferenceClassification/overrides")
        assert result["overrides"] == [
            {
                "id": "o1",
                "classify_as": "focused",
                "sender": {"name": "A", "email": "a@example.com"},
            }
        ]

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body={"id": "o2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.create_focused_override",
            {"sender_email": "b@example.com", "classify_as": "other"},
            _credentials(),
        )
        method, _, kwargs = _last_call(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "classifyAs": "other",
            "senderEmailAddress": {"address": "b@example.com"},
        }

    def test_create_invalid_classification(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_focused_override",
                {"sender_email": "b@example.com", "classify_as": "spam"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "o2", "classifyAs": "focused"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.update_focused_override",
            {"override_id": "o2", "classify_as": "focused"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/inferenceClassification/overrides/o2")
        assert kwargs["json"] == {"classifyAs": "focused"}
        assert result["override"]["classify_as"] == "focused"

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_focused_override", {"override_id": "o2"}, _credentials()
        )
        assert _last_call(session)[0] == "DELETE"
        assert result == {"deleted": True, "override_id": "o2"}


# ---- mailbox settings -------------------------------------------------------


class TestMailboxSettings:
    def test_get(self):
        settings = {
            "timeZone": "Pacific Standard Time",
            "language": {"locale": "en-US", "displayName": "English (United States)"},
            "automaticRepliesSetting": {
                "status": "scheduled",
                "externalAudience": "all",
                "internalReplyMessage": "away",
                "scheduledStartDateTime": {
                    "dateTime": "2026-11-01T09:00:00",
                    "timeZone": "UTC",
                },
            },
            "workingHours": {
                "daysOfWeek": ["monday"],
                "startTime": "08:00:00.0000000",
                "timeZone": {"name": "Pacific Standard Time"},
            },
        }
        session = fake_session([FakeResponse(200, json_body=settings)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.get_mailbox_settings", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/mailboxSettings")
        out = result["settings"]
        assert out["time_zone"] == "Pacific Standard Time"
        assert out["language"]["locale"] == "en-US"
        assert out["automatic_replies"]["status"] == "scheduled"
        assert out["automatic_replies"]["scheduled_start"] == {
            "date_time": "2026-11-01T09:00:00",
            "time_zone": "UTC",
        }
        assert out["working_hours"]["time_zone"] == "Pacific Standard Time"

    def test_update_automatic_replies(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.update_mailbox_settings",
            {
                "automatic_replies_status": "scheduled",
                "automatic_replies_internal_message": "out",
                "automatic_replies_start": "2026-11-01T09:00:00",
                "automatic_replies_end": "2026-11-08T17:00:00",
                "time_zone": "UTC",
                "working_days": ["monday", "tuesday"],
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/mailboxSettings")
        assert kwargs["json"] == {
            "automaticRepliesSetting": {
                "status": "scheduled",
                "internalReplyMessage": "out",
                "scheduledStartDateTime": {
                    "dateTime": "2026-11-01T09:00:00",
                    "timeZone": "UTC",
                },
                "scheduledEndDateTime": {
                    "dateTime": "2026-11-08T17:00:00",
                    "timeZone": "UTC",
                },
            },
            "timeZone": "UTC",
            "workingHours": {"daysOfWeek": ["monday", "tuesday"]},
        }

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.update_mailbox_settings", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_supported_languages(self):
        page = {"value": [{"locale": "da-DK", "displayName": "Danish (Denmark)"}]}
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.list_supported_languages", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/outlook/supportedLanguages")
        assert result["languages"] == [
            {"locale": "da-DK", "display_name": "Danish (Denmark)"}
        ]

    def test_supported_time_zones_iana(self):
        page = {"value": [{"alias": "Europe/Copenhagen", "displayName": "CET"}]}
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_supported_time_zones",
            {"time_zone_standard": "Iana"},
            _credentials(),
        )
        assert _last_call(session)[1].endswith(
            "/me/outlook/supportedTimeZones"
            "(TimeZoneStandard=microsoft.graph.timeZoneStandard'Iana')"
        )
        assert result["time_zones"][0]["alias"] == "Europe/Copenhagen"

    def test_supported_time_zones_rejects_bad_standard(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_supported_time_zones",
                {"time_zone_standard": "x')/../../users"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- MailTips ---------------------------------------------------------------


class TestMailTips:
    def test_get_mail_tips(self):
        page = {
            "value": [
                {
                    "emailAddress": {"address": "bob@example.com"},
                    "automaticReplies": {"message": "On vacation"},
                    "mailboxFull": False,
                }
            ]
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_mail_tips",
            {"email_addresses": ["bob@example.com"]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/getMailTips")
        assert kwargs["json"] == {
            "EmailAddresses": ["bob@example.com"],
            "MailTipsOptions": "automaticReplies,mailboxFullStatus",
        }
        tip = result["mail_tips"][0]
        assert tip["email"] == "bob@example.com"
        assert tip["automatic_replies_message"] == "On vacation"
        assert tip["mailbox_full"] is False

    def test_requires_addresses(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.get_mail_tips", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- MIME ---------------------------------------------------------------------


_MIME = "From: a@example.com\r\nTo: b@example.com\r\nSubject: hi\r\n\r\nbody"
_MIME_B64 = base64.b64encode(_MIME.encode()).decode()


class TestMime:
    def test_send_mime_encodes_raw(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.send_mime_message", {"mime": _MIME}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/sendMail")
        assert kwargs["data"] == _MIME_B64
        assert kwargs["headers"]["Content-Type"] == "text/plain"
        assert kwargs["headers"]["Authorization"] == "Bearer tkn"
        assert "ImmutableId" in kwargs["headers"]["Prefer"]
        assert "json" not in kwargs
        assert result == {"sent": True}

    def test_send_mime_passes_base64_through(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.send_mime_message", {"mime_base64": _MIME_B64}, _credentials()
        )
        assert _last_call(session)[2]["data"] == _MIME_B64

    def test_send_mime_rejects_bad_base64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.send_mime_message", {"mime_base64": "@@@"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("params", [{}, {"mime": "x", "mime_base64": "eA=="}])
    def test_send_mime_needs_exactly_one_source(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.send_mime_message", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_mime_draft(self):
        created = {"id": "d1", "subject": "hi", "body": {"contentType": "text"}}
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_mime_draft", {"mime": _MIME}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/messages")
        assert kwargs["data"] == _MIME_B64
        assert kwargs["headers"]["Content-Type"] == "text/plain"
        assert "ImmutableId" in kwargs["headers"]["Prefer"]
        assert result["message"]["id"] == "d1"
        assert result["message"]["body"]["content_type"] == "text"


# ---- item attachments ---------------------------------------------------------


class TestAddItemAttachment:
    def test_event(self):
        created = {
            "@odata.type": "#microsoft.graph.itemAttachment",
            "id": "att1",
            "name": "Holiday event",
            "size": 2473,
        }
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.add_item_attachment",
            {
                "message_id": "mid",
                "name": "Holiday event",
                "item_type": "event",
                "subject": "Gifts",
                "start": "2026-12-02T18:00:00",
                "end": "2026-12-02T19:00:00",
                "time_zone": "Pacific Standard Time",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/messages/mid/attachments")
        body = kwargs["json"]
        assert body["@odata.type"] == "#microsoft.graph.itemAttachment"
        assert body["item"] == {
            "@odata.type": "microsoft.graph.event",
            "subject": "Gifts",
            "start": {
                "dateTime": "2026-12-02T18:00:00",
                "timeZone": "Pacific Standard Time",
            },
            "end": {
                "dateTime": "2026-12-02T19:00:00",
                "timeZone": "Pacific Standard Time",
            },
        }
        assert result["attachment"]["id"] == "att1"

    def test_message(self):
        session = fake_session([FakeResponse(201, json_body={"id": "a"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.add_item_attachment",
            {
                "message_id": "mid",
                "name": "fwd",
                "item_type": "message",
                "subject": "s",
                "body": "<b>x</b>",
                "body_type": "HTML",
                "to": ["b@example.com"],
            },
            _credentials(),
        )
        item = _last_call(session)[2]["json"]["item"]
        assert item["@odata.type"] == "microsoft.graph.message"
        assert item["body"] == {"contentType": "HTML", "content": "<b>x</b>"}
        assert item["toRecipients"] == [{"emailAddress": {"address": "b@example.com"}}]

    def test_contact(self):
        session = fake_session([FakeResponse(201, json_body={"id": "a"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.add_item_attachment",
            {
                "message_id": "mid",
                "name": "card",
                "item_type": "contact",
                "given_name": "Ada",
                "surname": "Lovelace",
                "email_addresses": ["ada@example.com"],
            },
            _credentials(),
        )
        item = _last_call(session)[2]["json"]["item"]
        assert item == {
            "@odata.type": "microsoft.graph.contact",
            "givenName": "Ada",
            "surname": "Lovelace",
            "emailAddresses": [{"address": "ada@example.com"}],
        }

    def test_event_requires_start(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.add_item_attachment",
                {"message_id": "mid", "name": "e", "item_type": "event"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.add_item_attachment",
                {"message_id": "mid", "name": "e", "item_type": "task"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- search folder update -----------------------------------------------------


class TestUpdateSearchFolder:
    def test_update(self):
        updated = {
            "id": "sf1",
            "displayName": "Analytics",
            "filterQuery": "contains(subject, 'Analytics')",
            "sourceFolderIds": ["inbox"],
            "includeNestedFolders": False,
        }
        session = fake_session([FakeResponse(200, json_body=updated)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.update_search_folder",
            {
                "folder_id": "sf1",
                "filter_query": "contains(subject, 'Analytics')",
                "include_nested_folders": False,
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/mailFolders/sf1")
        assert kwargs["json"] == {
            "@odata.type": "microsoft.graph.mailSearchFolder",
            "filterQuery": "contains(subject, 'Analytics')",
            "includeNestedFolders": False,
        }
        assert result["folder"]["filter_query"] == "contains(subject, 'Analytics')"
        assert result["folder"]["include_nested_folders"] is False

    def test_update_needs_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.update_search_folder", {"folder_id": "sf1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# ---- open extensions ----------------------------------------------------------


_EXTENSION = {
    "@odata.type": "#microsoft.graph.openTypeExtension",
    "id": "Microsoft.OutlookServices.OpenTypeExtension.com.contoso.referral",
    "extensionName": "com.contoso.referral",
    "companyName": "Wingtip",
    "dealValue": 500050,
}


class TestMessageExtensions:
    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_EXTENSION)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_message_extension",
            {"message_id": "mid", "extension_name": "com.contoso.referral"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/messages/mid/extensions/com.contoso.referral")
        assert not kwargs.get("params")
        assert result["extension"] == {
            "id": _EXTENSION["id"],
            "extension_name": "com.contoso.referral",
            "data": {"companyName": "Wingtip", "dealValue": 500050},
        }

    def test_get_missing_is_not_found(self):
        session = fake_session([FakeResponse(404, text="ErrorItemNotFound")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.get_message_extension",
                {"message_id": "mid", "extension_name": "com.contoso.none"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body=_EXTENSION)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_message_extension",
            {
                "message_id": "mid",
                "extension_name": "com.contoso.referral",
                "data": {"companyName": "Wingtip", "dealValue": 500050},
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/messages/mid/extensions")
        assert kwargs["json"] == {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": "com.contoso.referral",
            "companyName": "Wingtip",
            "dealValue": 500050,
        }
        assert result["extension"]["data"]["companyName"] == "Wingtip"

    @pytest.mark.parametrize(
        "data",
        [
            {},
            {"id": "x"},
            {"extensionName": "y"},
            {"@odata.type": "z"},
            {"a": None},
            {"a": {"nested": 1}},
            {"a": [1, None]},
        ],
    )
    def test_create_rejects_reserved_or_empty_data(self, data):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_message_extension",
                {"message_id": "mid", "extension_name": "n", "data": data},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_accepts_primitive_arrays(self):
        session = fake_session([FakeResponse(201, json_body=_EXTENSION)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.create_message_extension",
            {
                "message_id": "mid",
                "extension_name": "com.contoso.referral",
                "data": {"topPicks": ["a", "b"], "active": True},
            },
            _credentials(),
        )
        body = _last_call(session)[2]["json"]
        assert body["topPicks"] == ["a", "b"]
        assert body["active"] is True

    def test_update_handles_empty_response(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.update_message_extension",
            {
                "message_id": "mid",
                "extension_name": "com.contoso/referral",
                "data": {"dealValue": 1},
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/messages/mid/extensions/com.contoso%2Freferral")
        assert kwargs["json"] == {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "dealValue": 1,
        }
        assert result["extension"]["data"] == {"dealValue": 1}

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_message_extension",
            {"message_id": "mid", "extension_name": "com.contoso.referral"},
            _credentials(),
        )
        method, url, _ = _last_call(session)
        assert method == "DELETE"
        assert url.endswith("/me/messages/mid/extensions/com.contoso.referral")
        assert result == {"deleted": True, "extension_name": "com.contoso.referral"}


# ---- extended properties ------------------------------------------------------


_PROP_ID = "String {66f5a359-4659-4830-9070-00047ec6ac6e} Name Color"


class TestExtendedProperties:
    def test_get_single_value(self):
        msg = {
            "id": "mid",
            "singleValueExtendedProperties": [{"id": _PROP_ID, "value": "Green"}],
        }
        session = fake_session([FakeResponse(200, json_body=msg)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_message_extended_properties",
            {"message_id": "mid", "property_ids": [_PROP_ID, "String {g} Name O'k"]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/messages/mid")
        assert kwargs["params"]["$expand"] == (
            f"singleValueExtendedProperties($filter=id eq '{_PROP_ID}'"
            " or id eq 'String {g} Name O''k')"
        )
        assert result == {
            "message_id": "mid",
            "properties": [{"id": _PROP_ID, "value": "Green"}],
        }

    def test_get_multi_value(self):
        msg = {"id": "mid", "multiValueExtendedProperties": []}
        session = fake_session([FakeResponse(200, json_body=msg)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.get_message_extended_properties",
            {
                "message_id": "mid",
                "property_ids": ["StringArray {g} Name T"],
                "multi_value": True,
            },
            _credentials(),
        )
        assert _last_call(session)[2]["params"]["$expand"].startswith(
            "multiValueExtendedProperties($filter="
        )

    def test_set_single_value(self):
        session = fake_session([FakeResponse(200, json_body={"id": "mid"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.set_message_extended_property",
            {"message_id": "mid", "property_id": _PROP_ID, "value": "Green"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/messages/mid")
        assert kwargs["json"] == {
            "singleValueExtendedProperties": [{"id": _PROP_ID, "value": "Green"}]
        }
        assert result["property"] == {"id": _PROP_ID, "value": "Green"}

    def test_set_multi_value(self):
        session = fake_session([FakeResponse(200, json_body={"id": "mid"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.set_message_extended_property",
            {
                "message_id": "mid",
                "property_id": "StringArray {g} Name T",
                "values": ["a", "b"],
            },
            _credentials(),
        )
        assert _last_call(session)[2]["json"] == {
            "multiValueExtendedProperties": [
                {"id": "StringArray {g} Name T", "value": ["a", "b"]}
            ]
        }

    def test_set_needs_exactly_one_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.set_message_extended_property",
                {"message_id": "mid", "property_id": _PROP_ID},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- notes --------------------------------------------------------------------


_NOTE = {
    "id": "n1",
    "changeKey": "CQAAABYAAABE",
    "createdDateTime": "2026-01-20T10:30:00Z",
    "lastModifiedDateTime": "2026-01-20T10:30:00Z",
    "categories": [],
    "subject": "Project Ideas",
    "body": {"contentType": "html", "content": "<p>Ideas</p>"},
    "bodyPreview": "Ideas",
    "isDeleted": False,
    "hasAttachments": False,
}


class TestNotes:
    def test_list(self):
        page = {
            "value": [_NOTE],
            "@odata.nextLink": f"{GRAPH_BASE}/me/notes?$skiptoken=abc",
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_notes",
            {"top": 20, "filter": "startsWith(subject, 'Pro')"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/notes")
        assert kwargs["params"] == {
            "$top": "20",
            "$orderby": "lastModifiedDateTime desc",
            "$filter": "startsWith(subject, 'Pro')",
        }
        note = result["notes"][0]
        assert note["id"] == "n1"
        assert note["preview"] == "Ideas"
        assert note["change_key"] == "CQAAABYAAABE"
        assert "body" not in note
        assert result["next_link"].endswith("$skiptoken=abc")

    def test_list_follows_next_link(self):
        link = f"{GRAPH_BASE}/me/notes?$skiptoken=abc"
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook.list_notes", {"next_link": link}, _credentials())
        assert _last_call(session)[1] == link

    def test_list_rejects_foreign_next_link(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_notes",
                {"next_link": "https://evil.example.com/v1.0/me/notes"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_NOTE)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.get_note", {"note_id": "n1"}, _credentials())
        method, url, _ = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/notes/n1")
        assert result["note"]["body"] == {
            "content_type": "html",
            "content": "<p>Ideas</p>",
        }

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body=_NOTE)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_note",
            {"subject": "Project Ideas", "body": "<p>Ideas</p>", "body_type": "html"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/notes")
        assert kwargs["json"] == {
            "subject": "Project Ideas",
            "body": {"contentType": "html", "content": "<p>Ideas</p>"},
        }
        assert result["note"]["id"] == "n1"

    def test_create_rejects_bad_body_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.create_note",
                {"body": "x", "body_type": "HTML"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_with_change_key(self):
        session = fake_session([FakeResponse(200, json_body=_NOTE)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.update_note",
            {"note_id": "n1", "subject": "New", "change_key": "CQAAABYAAABE"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/notes/n1")
        assert kwargs["json"] == {"subject": "New"}
        assert kwargs["headers"]["If-Match"] == '"CQAAABYAAABE"'

    def test_update_conflict_is_bad_request(self):
        session = fake_session([FakeResponse(412, text="precondition failed")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.update_note",
                {"note_id": "n1", "subject": "New", "change_key": "old"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_needs_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook.update_note", {"note_id": "n1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_note", {"note_id": "n1"}, _credentials()
        )
        method, url, _ = _last_call(session)
        assert method == "DELETE"
        assert url.endswith("/me/notes/n1")
        assert result == {"deleted": True, "note_id": "n1"}

    def test_delta_marks_removed(self):
        page = {
            "value": [_NOTE, {"@removed": {"reason": "deleted"}, "id": "n2"}],
            "@odata.deltaLink": f"{GRAPH_BASE}/me/notes/delta?$deltatoken=T",
        }
        session = fake_session([FakeResponse(200, json_body=page)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook.delta_notes", {}, _credentials())
        assert _last_call(session)[1].endswith("/me/notes/delta")
        assert result["notes"][0]["body"]["content"] == "<p>Ideas</p>"
        assert result["notes"][1]["id"] == "n2"
        assert result["notes"][1]["removed"] is True
        assert result["notes"][1]["removed_reason"] == "deleted"
        assert "removed" not in result["notes"][0]
        assert result["next_delta_link"].endswith("$deltatoken=T")

    def test_delta_rejects_foreign_link(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.delta_notes",
                {"delta_link": "https://evil.example.com/delta"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


_NOTE_ATTACHMENT = {
    "@odata.type": "#microsoft.graph.fileAttachment",
    "id": "na1",
    "name": "screenshot.png",
    "contentType": "image/png",
    "size": 12456,
    "isInline": True,
    "contentId": "screenshot-001",
}


class TestNoteAttachments:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"value": [_NOTE_ATTACHMENT]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_note_attachments", {"note_id": "n1"}, _credentials()
        )
        method, url, _ = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/notes/n1/attachments")
        att = result["attachments"][0]
        assert att["id"] == "na1"
        assert att["content_id"] == "screenshot-001"
        assert att["is_inline"] is True

    def test_add(self):
        session = fake_session([FakeResponse(201, json_body=_NOTE_ATTACHMENT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.add_note_attachment",
            {
                "note_id": "n1",
                "name": "screenshot.png",
                "content_type": "image/png",
                "content_bytes": "iVBORw0KGgo=",
                "content_id": "screenshot-001",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/notes/n1/attachments")
        assert kwargs["json"] == {
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": "screenshot.png",
            "contentType": "image/png",
            "contentBytes": "iVBORw0KGgo=",
            "contentId": "screenshot-001",
            "isInline": True,
        }
        assert result["attachment"]["content_id"] == "screenshot-001"

    def test_add_rejects_non_image(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.add_note_attachment",
                {
                    "note_id": "n1",
                    "name": "a.pdf",
                    "content_type": "application/pdf",
                    "content_bytes": "eA==",
                    "content_id": "c",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_note_attachment",
            {"note_id": "n1", "attachment_id": "na1"},
            _credentials(),
        )
        method, url, _ = _last_call(session)
        assert method == "DELETE"
        assert url.endswith("/me/notes/n1/attachments/na1")
        assert result == {"deleted": True, "attachment_id": "na1"}


# ---- folder purge, folder extended properties, cross-folder ------------------


class TestFolderPurgeAndProperties:
    def test_purge_folder(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.purge_folder", {"folder_id": "f/1"}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/mailFolders/f%2F1/permanentDelete")
        assert kwargs.get("json") is None
        assert result == {"deleted": True, "permanent": True, "folder_id": "f/1"}

    def test_get_folder_extended_properties(self):
        folder = {
            "id": "f1",
            "singleValueExtendedProperties": [{"id": _PROP_ID, "value": "Blue"}],
        }
        session = fake_session([FakeResponse(200, json_body=folder)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_folder_extended_properties",
            {"folder_id": "f1", "property_ids": [_PROP_ID]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/mailFolders/f1")
        assert kwargs["params"] == {
            "$select": "id",
            "$expand": f"singleValueExtendedProperties($filter=id eq '{_PROP_ID}')",
        }
        assert result == {
            "folder_id": "f1",
            "properties": [{"id": _PROP_ID, "value": "Blue"}],
        }

    def test_get_folder_extended_properties_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.get_folder_extended_properties",
                {"folder_id": "f1", "property_ids": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_folder_extended_property_multi(self):
        session = fake_session([FakeResponse(200, json_body={"id": "f1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.set_folder_extended_property",
            {"folder_id": "f1", "property_id": "StringArray {g} Name T", "values": [1]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith("/me/mailFolders/f1")
        assert kwargs["json"] == {
            "multiValueExtendedProperties": [
                {"id": "StringArray {g} Name T", "value": ["1"]}
            ]
        }
        assert result == {
            "folder_id": "f1",
            "property": {"id": "StringArray {g} Name T", "value": ["1"]},
        }

    def test_set_folder_extended_property_needs_one_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.set_folder_extended_property",
                {"folder_id": "f1", "property_id": _PROP_ID},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_messages_all_folders(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_messages",
            {"all_folders": True, "folder_id": "sentitems"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith("/me/messages")
        assert kwargs["params"]["$orderby"] == "receivedDateTime DESC"

    def test_create_draft_in_folder(self):
        session = fake_session([FakeResponse(201, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_draft",
            {"subject": "Hi", "folder_id": "f1"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/me/mailFolders/f1/messages")
        assert kwargs["json"] == {"subject": "Hi"}
        assert result["message"]["id"] == "d1"


# ---- shared mailboxes ---------------------------------------------------------


_SHARED = "support@contoso.com"
_SHARED_ROOT = "/users/support@contoso.com"


class TestSharedMailboxReads:
    def test_list_messages(self):
        body = load_fixture(__file__, "list_messages.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_shared_messages",
            {"mailbox": _SHARED, "folder_id": "sentitems", "top": 5},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith(f"{_SHARED_ROOT}/mailFolders/sentitems/messages")
        assert kwargs["params"]["$top"] == "5"
        assert result["messages"][0]["subject"] == "Q4 Roadmap Review"

    def test_list_messages_all_folders(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_shared_messages",
            {"mailbox": _SHARED, "all_folders": True},
            _credentials(),
        )
        assert _last_call(session)[1].endswith(f"{_SHARED_ROOT}/messages")

    def test_get_message(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "body": {"content": "x"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.get_shared_message",
            {"mailbox": _SHARED, "message_id": "m1", "body_format": "text"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith(f"{_SHARED_ROOT}/messages/m1")
        assert 'outlook.body-content-type="text"' in kwargs["headers"]["Prefer"]
        assert result["message"]["body"]["content"] == "x"

    def test_delta_messages(self):
        link = (
            f"{GRAPH_BASE}{_SHARED_ROOT}/mailFolders/inbox/messages/delta?$deltatoken=t"
        )
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"value": [{"id": "m1"}], "@odata.deltaLink": link},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delta_shared_messages", {"mailbox": _SHARED}, _credentials()
        )
        method, url, _ = _last_call(session)
        assert method == "GET"
        assert url.endswith(f"{_SHARED_ROOT}/mailFolders/inbox/messages/delta")
        assert result["messages"][0]["id"] == "m1"
        assert result["next_delta_link"] == link

    def test_list_folders(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"value": [{"id": "f1", "displayName": "Inbox"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.list_shared_folders",
            {"mailbox": _SHARED, "include_hidden": True},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url.endswith(f"{_SHARED_ROOT}/mailFolders")
        assert kwargs["params"]["includeHiddenFolders"] == "true"
        assert result["folders"][0]["display_name"] == "Inbox"

    def test_list_child_folders(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.list_shared_child_folders",
            {"mailbox": _SHARED, "folder_id": "f1"},
            _credentials(),
        )
        assert _last_call(session)[1].endswith(
            f"{_SHARED_ROOT}/mailFolders/f1/childFolders"
        )

    def test_list_and_get_attachments(self):
        att = {"id": "a1", "name": "r.pdf", "contentBytes": "eA=="}
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [att]}),
                FakeResponse(200, json_body=att),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "outlook.list_shared_attachments",
            {"mailbox": _SHARED, "message_id": "m1"},
            _credentials(),
        )
        assert _last_call(session)[1].endswith(
            f"{_SHARED_ROOT}/messages/m1/attachments"
        )
        got = adapter.execute(
            "outlook.get_shared_attachment",
            {"mailbox": _SHARED, "message_id": "m1", "attachment_id": "a1"},
            _credentials(),
        )
        assert _last_call(session)[1].endswith(
            f"{_SHARED_ROOT}/messages/m1/attachments/a1"
        )
        assert listed["attachments"][0]["name"] == "r.pdf"
        assert got["attachment"]["content_bytes"] == "eA=="

    def test_user_object_id_mailbox(self):
        oid = "4562bcc8-c436-4f95-b7c0-4f8ce89dca5e"
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook.list_shared_folders", {"mailbox": oid}, _credentials())
        assert _last_call(session)[1].endswith(f"/users/{oid}/mailFolders")

    @pytest.mark.parametrize(
        "mailbox",
        ["", "me", "a@b/../x", "a@b?x=1", "evil.com#@x", "a b@c", "../users", "x@y@z"],
    )
    def test_rejects_bad_mailbox(self, mailbox):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_shared_folders", {"mailbox": mailbox}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_access_denied_is_not_invalid_token(self):
        denied = (
            '{"error":{"code":"ErrorAccessDenied",'
            '"message":"Access is denied. Check credentials and try again."}}'
        )
        session = fake_session([FakeResponse(403, text=denied)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_shared_messages", {"mailbox": _SHARED}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert _SHARED in exc.value.message

    def test_shared_401_stays_invalid_token(self):
        bad = '{"error":{"code":"InvalidAuthenticationToken","message":"expired"}}'
        session = fake_session([FakeResponse(401, text=bad)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.send_shared_draft",
                {"mailbox": _SHARED, "message_id": "m1"},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN

    def test_next_link_must_stay_on_graph(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.list_shared_messages",
                {"mailbox": _SHARED, "next_link": "https://evil.example/v1.0/users"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSharedMailboxWrites:
    def test_create_draft(self):
        session = fake_session([FakeResponse(201, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_shared_draft",
            {"mailbox": _SHARED, "subject": "Hi", "to": ["a@example.com"]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/messages")
        assert kwargs["json"] == {
            "subject": "Hi",
            "toRecipients": [{"emailAddress": {"address": "a@example.com"}}],
        }
        assert result["message"]["id"] == "d1"

    def test_update_message(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "isRead": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.update_shared_message",
            {"mailbox": _SHARED, "message_id": "m1", "is_read": True},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "PATCH"
        assert url.endswith(f"{_SHARED_ROOT}/messages/m1")
        assert kwargs["json"] == {"isRead": True}
        assert result["message"]["is_read"] is True

    @pytest.mark.parametrize(
        "capability,action",
        [
            ("outlook.move_shared_message", "move"),
            ("outlook.copy_shared_message", "copy"),
        ],
    )
    def test_move_and_copy(self, capability, action):
        session = fake_session([FakeResponse(201, json_body={"id": "m2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability,
            {
                "mailbox": _SHARED,
                "message_id": "m1",
                "destination_folder_id": "archive",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/messages/m1/{action}")
        assert kwargs["json"] == {"destinationId": "archive"}
        assert result["message"]["id"] == "m2"

    def test_delete_message(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.delete_shared_message",
            {"mailbox": _SHARED, "message_id": "m1"},
            _credentials(),
        )
        method, url, _ = _last_call(session)
        assert method == "DELETE"
        assert url.endswith(f"{_SHARED_ROOT}/messages/m1")
        assert result == {"deleted": True, "message_id": "m1"}

    def test_create_folder(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "f2", "displayName": "Escalations"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.create_shared_folder",
            {
                "mailbox": _SHARED,
                "display_name": "Escalations",
                "parent_folder_id": "inbox",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/mailFolders/inbox/childFolders")
        assert kwargs["json"] == {"displayName": "Escalations"}
        assert result["folder"]["id"] == "f2"

    def test_add_attachment(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "a1", "name": "r.pdf"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.add_shared_attachment",
            {
                "mailbox": _SHARED,
                "message_id": "d1",
                "name": "r.pdf",
                "content_bytes": "eA==",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/messages/d1/attachments")
        assert kwargs["json"]["contentBytes"] == "eA=="


class TestSharedMailboxSend:
    def test_send_message(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.send_shared_message",
            {
                "mailbox": _SHARED,
                "to": ["a@example.com"],
                "subject": "S",
                "body": "B",
                "save_to_sent_items": False,
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/sendMail")
        assert kwargs["json"]["saveToSentItems"] is False
        assert kwargs["json"]["message"]["subject"] == "S"
        assert result == {"sent": True}

    def test_send_requires_recipient(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook.send_shared_message",
                {"mailbox": _SHARED, "to": [], "subject": "S", "body": "B"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_reply_all(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook.reply_shared_message",
            {
                "mailbox": _SHARED,
                "message_id": "m1",
                "reply_all": True,
                "comment": "ok",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/messages/m1/replyAll")
        assert kwargs["json"] == {"comment": "ok"}

    def test_forward(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.forward_shared_message",
            {"mailbox": _SHARED, "message_id": "m1", "to": ["b@example.com"]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/messages/m1/forward")
        assert kwargs["json"] == {
            "toRecipients": [{"emailAddress": {"address": "b@example.com"}}]
        }
        assert result == {"forwarded": True, "message_id": "m1"}

    def test_send_draft(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook.send_shared_draft",
            {"mailbox": _SHARED, "message_id": "d1"},
            _credentials(),
        )
        method, url, _ = _last_call(session)
        assert method == "POST"
        assert url.endswith(f"{_SHARED_ROOT}/messages/d1/send")
        assert result == {"sent": True, "message_id": "d1"}


# ---- capability declarations ------------------------------------------------


class TestCapabilityDeclarations:
    def test_every_capability_has_handler_and_scope_option(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        option_caps = {
            c for opt in CAPABILITIES[0]["scope_options"] for c in opt["capabilities"]
        }
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in option_caps, cid
            try:
                adapter.execute(cid, {"__probe__": True}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in str(e), cid
            except Exception:
                pass
