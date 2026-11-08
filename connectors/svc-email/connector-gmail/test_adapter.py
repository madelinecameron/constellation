"""Tests for the Gmail (Google API v1) adapter."""

import base64

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from clawband_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import (
    GMAIL_BASE,
    GmailAdapter,
    _decode_body,
    _extract_body,
    _headers_to_dict,
)


def _adapter_with(session) -> GmailAdapter:
    adapter = GmailAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=GMAIL_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK", "expires_in": 3600}
    base.update(overrides)
    return base


# ---- module helpers --------------------------------------------------------


class TestHelpers:
    def test_decode_base64url_no_padding(self):
        # "Hi" -> "SGk" (no padding)
        assert _decode_body("SGk") == "Hi"

    def test_decode_handles_trailing_newline(self):
        encoded = base64.urlsafe_b64encode(b"hi\n").decode().rstrip("=")
        assert _decode_body(encoded) == "hi\n"

    def test_decode_empty(self):
        assert _decode_body("") == ""
        assert _decode_body(None) == ""

    def test_extract_body_prefers_text_plain(self):
        plain = base64.urlsafe_b64encode(b"plain body").decode().rstrip("=")
        html = base64.urlsafe_b64encode(b"<p>html</p>").decode().rstrip("=")
        payload = {
            "mimeType": "multipart/alternative",
            "parts": [
                {"mimeType": "text/html", "body": {"data": html}},
                {"mimeType": "text/plain", "body": {"data": plain}},
            ],
        }
        body, ctype = _extract_body(payload)
        assert body == "plain body"
        assert ctype == "text/plain"

    def test_extract_body_falls_back_to_html(self):
        html = base64.urlsafe_b64encode(b"<p>hi</p>").decode().rstrip("=")
        payload = {
            "mimeType": "text/html",
            "body": {"data": html},
        }
        body, ctype = _extract_body(payload)
        assert body == "<p>hi</p>"
        assert ctype == "text/html"

    def test_extract_body_walks_nested_parts(self):
        nested = base64.urlsafe_b64encode(b"deep text").decode().rstrip("=")
        payload = {
            "mimeType": "multipart/mixed",
            "parts": [
                {
                    "mimeType": "multipart/alternative",
                    "parts": [{"mimeType": "text/plain", "body": {"data": nested}}],
                }
            ],
        }
        body, ctype = _extract_body(payload)
        assert body == "deep text"
        assert ctype == "text/plain"

    def test_headers_to_dict_lowercases(self):
        out = _headers_to_dict(
            [{"name": "Subject", "value": "Hi"}, {"name": "From", "value": "a@b"}]
        )
        assert out["subject"] == "Hi"
        assert out["from"] == "a@b"


# ---- list_messages ---------------------------------------------------------


class TestListMessages:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "messages": [{"id": "m1", "threadId": "t1"}],
                        "nextPageToken": "nptoken",
                        "resultSizeEstimate": 42,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.list_messages", {"q": "from:alice"}, _credentials()
        )
        assert result["messages"][0]["id"] == "m1"
        assert result["next_page_token"] == "nptoken"

        params = session.request.call_args.kwargs["params"]
        # Convert list-of-tuples to dict for assertion.
        keys = {k for k, _ in params}
        assert "q" in keys and "maxResults" in keys
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_label_ids_repeated(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.list_messages",
            {"label_ids": ["INBOX", "UNREAD"]},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        label_values = [v for k, v in params if k == "labelIds"]
        assert sorted(label_values) == ["INBOX", "UNREAD"]

    def test_max_results_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.list_messages",
            {"max_results": 9999},
            _credentials(),
        )
        params = dict(session.request.call_args.kwargs["params"])
        assert params["maxResults"] == "500"


# ---- get_message -----------------------------------------------------------


class TestGetMessage:
    def test_full_format(self):
        body = load_fixture(__file__, "get_message_full.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_message",
            {"message_id": "1822c45ab12345fe"},
            _credentials(),
        )
        msg = result["message"]
        assert msg["id"] == "1822c45ab12345fe"
        assert msg["subject"] == "Q4 Roadmap Review"
        assert msg["from"] == "Alice Roberts <alice@example.com>"
        # Body should be the decoded text/plain part.
        assert msg["body"].startswith("Hi Mads")
        assert msg["content_type"] == "text/plain"
        assert msg["label_ids"] == ["INBOX", "UNREAD", "IMPORTANT"]
        assert msg["history_id"] == "999111"

    def test_metadata_format(self):
        body = load_fixture(__file__, "get_message_metadata.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.get_message",
            {
                "message_id": "1822c45ab12345fe",
                "format": "metadata",
                "metadata_headers": ["Subject", "From"],
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        # `format=metadata` and two repeated metadataHeaders entries.
        formats = [v for k, v in params if k == "format"]
        headers = [v for k, v in params if k == "metadataHeaders"]
        assert formats == ["metadata"]
        assert headers == ["Subject", "From"]

    def test_message_id_is_path_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.get_message", {"message_id": "../labels/x"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{GMAIL_BASE}/users/me/messages/..%2Flabels%2Fx"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.get_message", {"message_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.get_message", {"message_id": "x"}, _credentials())
        assert exc.value.code == NOT_FOUND


# ---- read_subjects ---------------------------------------------------------


class TestReadSubjects:
    def test_batches_metadata(self):
        listing = {"messages": [{"id": "m1"}, {"id": "m2"}]}
        meta = load_fixture(__file__, "get_message_metadata.json")
        session = fake_session(
            [
                FakeResponse(200, json_body=listing),
                FakeResponse(200, json_body=meta),
                FakeResponse(200, json_body={**meta, "id": "m2"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.read_subjects",
            {"max_results": 2, "query": "is:unread"},
            _credentials(),
        )
        assert len(result["messages"]) == 2
        assert result["messages"][0]["subject"] == "Q4 Roadmap Review"
        assert result["messages"][0]["from"].startswith("Alice")
        # The list call uses q=
        first = session.request.call_args_list[0]
        params = first.kwargs["params"]
        kvs = dict((k, v) for k, v in params)
        assert kvs.get("q") == "is:unread"


# ---- read_body -------------------------------------------------------------


class TestReadBody:
    def test_decodes_text_plain(self):
        body = load_fixture(__file__, "get_message_full.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.read_body",
            {"message_id": "1822c45ab12345fe"},
            _credentials(),
        )
        assert result["id"] == "1822c45ab12345fe"
        assert result["body"].startswith("Hi Mads")
        assert result["content_type"] == "text/plain"
        assert result["subject"] == "Q4 Roadmap Review"

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.read_body", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- send ------------------------------------------------------------------


class TestSend:
    def test_minimal_text(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "newmsg",
                        "threadId": "newth",
                        "labelIds": ["SENT"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.send",
            {"to": "alice@example.com", "subject": "hi", "body": "hello"},
            _credentials(),
        )
        assert result == {"id": "newmsg", "thread_id": "newth", "label_ids": ["SENT"]}
        body = session.request.call_args.kwargs["json"]
        # Decode the base64url to confirm RFC 2822 envelope.
        raw = body["raw"]
        decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode()
        assert "To: alice@example.com" in decoded
        assert "Subject: hi" in decoded
        assert "hello" in decoded

    def test_html_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "x", "threadId": "y"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.send",
            {
                "to": "a@x.com",
                "subject": "s",
                "body": "<b>hi</b>",
                "content_type": "text/html",
                "thread_id": "T1",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["threadId"] == "T1"
        raw = body["raw"]
        decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode()
        assert "Content-Type: text/html" in decoded
        assert "<b>hi</b>" in decoded

    def test_header_with_line_break_is_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.send",
                {
                    "to": "a@b.com",
                    "subject": "s",
                    "body": "b",
                    "in_reply_to": "<a@b>\r\nBcc: evil@x.com",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.send",
                {"to": "x@y.com", "subject": "s"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- trash / untrash / delete ----------------------------------------------


class TestTrashUntrashDelete:
    def test_trash(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "m1", "threadId": "t1", "labelIds": ["TRASH"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.trash_message", {"message_id": "m1"}, _credentials()
        )
        assert result["label_ids"] == ["TRASH"]
        url = session.request.call_args.args[1]
        assert url.endswith("/users/me/messages/m1/trash")

    def test_untrash(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "labelIds": ["INBOX"]})]
        )
        adapter = _adapter_with(session)
        adapter.execute("gmail.untrash_message", {"message_id": "m1"}, _credentials())
        url = session.request.call_args.args[1]
        assert url.endswith("/users/me/messages/m1/untrash")

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.delete_message", {"message_id": "m1"}, _credentials()
        )
        assert result == {"deleted": True, "message_id": "m1"}


# ---- labels ----------------------------------------------------------------


class TestLabels:
    def test_modify_add_remove(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "m1",
                        "threadId": "t1",
                        "labelIds": ["INBOX", "Label_42"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.modify_labels",
            {
                "message_id": "m1",
                "add_labels": ["Label_42"],
                "remove_labels": ["UNREAD"],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"addLabelIds": ["Label_42"], "removeLabelIds": ["UNREAD"]}

    def test_modify_requires_changes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.modify_labels",
                {"message_id": "m1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "labels": [
                            {"id": "INBOX", "name": "INBOX", "type": "system"},
                            {"id": "Label_1", "name": "Custom", "type": "user"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.list_labels", {}, _credentials())
        names = [label["name"] for label in result["labels"]]
        assert "INBOX" in names and "Custom" in names

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "Label_99", "name": "Receipts", "type": "user"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.create_label",
            {
                "name": "Receipts",
                "label_list_visibility": "labelShow",
                "message_list_visibility": "show",
            },
            _credentials(),
        )
        assert result["id"] == "Label_99"
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "Receipts"
        assert body["labelListVisibility"] == "labelShow"

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.delete_label", {"label_id": "Label_99"}, _credentials()
        )
        assert result == {"deleted": True, "label_id": "Label_99"}


class TestLabelDetails:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "Label_1",
                        "name": "Receipts",
                        "type": "user",
                        "messagesTotal": 12,
                        "messagesUnread": 2,
                        "color": {"textColor": "#000000", "backgroundColor": "#16a766"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_label", {"label_id": "Label_1"}, _credentials()
        )
        label = result["label"]
        assert label["messages_total"] == 12
        assert label["messages_unread"] == 2
        assert label["background_color"] == "#16a766"
        call = session.request.call_args
        assert call.args == ("GET", f"{GMAIL_BASE}/users/me/labels/Label_1")

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "Label_1", "name": "Bills"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.update_label",
            {
                "label_id": "Label_1",
                "name": "Bills",
                "text_color": "#ffffff",
                "background_color": "#000000",
            },
            _credentials(),
        )
        assert result["label"]["name"] == "Bills"
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GMAIL_BASE}/users/me/labels/Label_1")
        assert call.kwargs["json"] == {
            "name": "Bills",
            "color": {"textColor": "#ffffff", "backgroundColor": "#000000"},
        }

    def test_update_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.update_label", {"label_id": "L"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_color_needs_both(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.create_label",
                {"name": "x", "text_color": "#000000"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- history ---------------------------------------------------------------


class TestHistory:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "history": [{"id": "999112", "messages": [{"id": "m1"}]}],
                        "historyId": "999113",
                        "nextPageToken": "ntok",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.history",
            {"start_history_id": "999111", "history_types": ["messageAdded"]},
            _credentials(),
        )
        assert result["history_id"] == "999113"
        assert result["next_page_token"] == "ntok"
        params = session.request.call_args.kwargs["params"]
        kvs = list(params)
        assert ("startHistoryId", "999111") in kvs
        assert ("historyTypes", "messageAdded") in kvs

    def test_missing_start_history_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.history", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- threads ---------------------------------------------------------------


class TestThreads:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "threads": [{"id": "t1", "snippet": "hi", "historyId": "5"}],
                        "nextPageToken": "np",
                        "resultSizeEstimate": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.list_threads",
            {"q": "is:unread", "label_ids": ["INBOX"], "include_spam_trash": True},
            _credentials(),
        )
        assert result["threads"] == [{"id": "t1", "snippet": "hi", "history_id": "5"}]
        assert result["next_page_token"] == "np"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/threads"
        params = list(call.kwargs["params"])
        assert ("q", "is:unread") in params
        assert ("labelIds", "INBOX") in params
        assert ("includeSpamTrash", "true") in params
        assert ("maxResults", "50") in params

    def test_get(self):
        msg = load_fixture(__file__, "get_message_full.json")
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "t1", "historyId": "9", "messages": [msg]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_thread",
            {"thread_id": "t1", "format": "metadata", "metadata_headers": ["Subject"]},
            _credentials(),
        )
        thread = result["thread"]
        assert thread["id"] == "t1"
        assert thread["messages"][0]["subject"] == "Q4 Roadmap Review"
        call = session.request.call_args
        assert call.args[1] == f"{GMAIL_BASE}/users/me/threads/t1"
        params = list(call.kwargs["params"])
        assert ("format", "metadata") in params
        assert ("metadataHeaders", "Subject") in params

    def test_modify(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "t1",
                        "messages": [{"id": "m1", "labelIds": ["Label_1"]}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.modify_thread_labels",
            {"thread_id": "t1", "add_labels": ["Label_1"], "remove_labels": ["INBOX"]},
            _credentials(),
        )
        assert result["messages"] == [{"id": "m1", "label_ids": ["Label_1"]}]
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/threads/t1/modify"
        assert call.kwargs["json"] == {
            "addLabelIds": ["Label_1"],
            "removeLabelIds": ["INBOX"],
        }

    def test_modify_requires_changes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.modify_thread_labels", {"thread_id": "t1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("action", ["trash", "untrash"])
    def test_trash_untrash(self, action):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t1", "messages": [{"id": "m1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"gmail.{action}_thread", {"thread_id": "t1"}, _credentials()
        )
        assert result["id"] == "t1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/threads/t1/{action}"

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.delete_thread", {"thread_id": "t1"}, _credentials()
        )
        assert result == {"deleted": True, "thread_id": "t1"}
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/threads/t1"


# ---- drafts ----------------------------------------------------------------


def _decode_raw(raw: str) -> str:
    return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode()


class TestDrafts:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "drafts": [
                            {"id": "d1", "message": {"id": "m1", "threadId": "t1"}}
                        ],
                        "nextPageToken": "np",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.list_drafts", {"q": "to:bob", "max_results": 5}, _credentials()
        )
        assert result["drafts"] == [
            {"id": "d1", "message_id": "m1", "thread_id": "t1", "label_ids": []}
        ]
        assert result["next_page_token"] == "np"
        call = session.request.call_args
        assert call.args[1] == f"{GMAIL_BASE}/users/me/drafts"
        params = list(call.kwargs["params"])
        assert ("q", "to:bob") in params and ("maxResults", "5") in params

    def test_get(self):
        msg = load_fixture(__file__, "get_message_full.json")
        session = fake_session(
            [FakeResponse(200, json_body={"id": "d1", "message": msg})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.get_draft", {"draft_id": "d1"}, _credentials())
        assert result["id"] == "d1"
        assert result["message"]["subject"] == "Q4 Roadmap Review"
        call = session.request.call_args
        assert call.args[1] == f"{GMAIL_BASE}/users/me/drafts/d1"
        assert call.kwargs["params"] == {"format": "full"}

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "d1",
                        "message": {
                            "id": "m1",
                            "threadId": "t1",
                            "labelIds": ["DRAFT"],
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.create_draft",
            {
                "to": "bob@example.com",
                "subject": "Re: plan",
                "body": "draft text",
                "thread_id": "t1",
                "in_reply_to": "<abc@mail>",
            },
            _credentials(),
        )
        assert result == {
            "id": "d1",
            "message_id": "m1",
            "thread_id": "t1",
            "label_ids": ["DRAFT"],
        }
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/drafts"
        message = call.kwargs["json"]["message"]
        assert message["threadId"] == "t1"
        decoded = _decode_raw(message["raw"])
        assert "To: bob@example.com" in decoded
        assert "In-Reply-To: <abc@mail>" in decoded
        assert "draft text" in decoded

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "d1", "message": {"id": "m2"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.update_draft",
            {
                "draft_id": "d1",
                "subject": "new",
                "body": "<b>x</b>",
                "content_type": "text/html",
            },
            _credentials(),
        )
        assert result["message_id"] == "m2"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/drafts/d1"
        body = call.kwargs["json"]
        assert body["id"] == "d1"
        assert "Content-Type: text/html" in _decode_raw(body["message"]["raw"])

    def test_update_requires_draft_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.update_draft", {"subject": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_content_field(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.update_draft",
                {"draft_id": "d1", "thread_id": "t1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_send(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "m1", "threadId": "t1", "labelIds": ["SENT"]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.send_draft", {"draft_id": "d1"}, _credentials())
        assert result == {"id": "m1", "thread_id": "t1", "label_ids": ["SENT"]}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/drafts/send"
        assert call.kwargs["json"] == {"id": "d1"}

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.delete_draft", {"draft_id": "d1"}, _credentials()
        )
        assert result == {"deleted": True, "draft_id": "d1"}
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/drafts/d1"


# ---- bulk / insert / attachments -------------------------------------------


class TestBulkInsertAttachments:
    def test_batch_modify(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.batch_modify_messages",
            {"message_ids": ["m1", "m2"], "remove_labels": ["UNREAD"]},
            _credentials(),
        )
        assert result == {"modified": True, "count": 2}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/messages/batchModify"
        assert call.kwargs["json"] == {
            "ids": ["m1", "m2"],
            "addLabelIds": [],
            "removeLabelIds": ["UNREAD"],
        }

    def test_batch_modify_rejects_too_many(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.batch_modify_messages",
                {"message_ids": [str(i) for i in range(1001)], "add_labels": ["X"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_batch_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.batch_delete_messages", {"message_ids": ["m1"]}, _credentials()
        )
        assert result == {"deleted": True, "count": 1}
        call = session.request.call_args
        assert call.args[1] == f"{GMAIL_BASE}/users/me/messages/batchDelete"
        assert call.kwargs["json"] == {"ids": ["m1"]}

    def test_batch_delete_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.batch_delete_messages", {"message_ids": []}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_insert(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "m9", "threadId": "t9", "labelIds": ["INBOX"]}
                )
            ]
        )
        adapter = _adapter_with(session)
        raw = "From: a@x.com\r\nSubject: hi\r\n\r\nbody"
        result = adapter.execute(
            "gmail.insert_message",
            {
                "raw_message": raw,
                "label_ids": ["INBOX"],
                "internal_date_source": "dateHeader",
                "never_mark_spam": True,
            },
            _credentials(),
        )
        assert result == {"id": "m9", "thread_id": "t9", "label_ids": ["INBOX"]}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/messages"
        assert _decode_raw(call.kwargs["json"]["raw"]) == raw
        assert call.kwargs["json"]["labelIds"] == ["INBOX"]
        assert call.kwargs["params"] == [("internalDateSource", "dateHeader")]

    def test_import(self):
        session = fake_session([FakeResponse(200, json_body={"id": "m9"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.import_message",
            {
                "raw_message": "Subject: x\r\n\r\ny",
                "never_mark_spam": True,
                "process_for_calendar": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{GMAIL_BASE}/users/me/messages/import"
        assert call.kwargs["params"] == [
            ("neverMarkSpam", "true"),
            ("processForCalendar", "true"),
        ]

    def test_insert_requires_raw(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.insert_message", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_attachment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"size": 3, "data": "SGk_"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_attachment",
            {"message_id": "m1", "attachment_id": "ANGjd"},
            _credentials(),
        )
        assert result == {
            "message_id": "m1",
            "attachment_id": "ANGjd",
            "size": 3,
            "data": "SGk_",
        }
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{GMAIL_BASE}/users/me/messages/m1/attachments/ANGjd"

    def test_get_message_lists_attachments(self):
        msg = {
            "id": "m1",
            "payload": {
                "mimeType": "multipart/mixed",
                "parts": [
                    {"partId": "0", "mimeType": "text/plain", "body": {"data": "SGk"}},
                    {
                        "partId": "1",
                        "mimeType": "application/pdf",
                        "filename": "a.pdf",
                        "body": {"attachmentId": "ATT1", "size": 1234},
                    },
                ],
            },
        }
        session = fake_session([FakeResponse(200, json_body=msg)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_message", {"message_id": "m1"}, _credentials()
        )
        assert result["message"]["attachments"] == [
            {
                "attachment_id": "ATT1",
                "part_id": "1",
                "filename": "a.pdf",
                "mime_type": "application/pdf",
                "size": 1234,
            }
        ]


# ---- mailbox ---------------------------------------------------------------


class TestMailbox:
    def test_profile(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "emailAddress": "me@example.com",
                        "messagesTotal": 10,
                        "threadsTotal": 4,
                        "historyId": "77",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.get_profile", {}, _credentials())
        assert result == {
            "email_address": "me@example.com",
            "messages_total": 10,
            "threads_total": 4,
            "history_id": "77",
        }
        call = session.request.call_args
        assert call.args == ("GET", f"{GMAIL_BASE}/users/me/profile")

    def test_watch(self):
        session = fake_session(
            [FakeResponse(200, json_body={"historyId": "88", "expiration": "1700"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.watch_mailbox",
            {
                "topic_name": "projects/p/topics/gmail",
                "label_ids": ["INBOX"],
                "label_filter_behavior": "include",
            },
            _credentials(),
        )
        assert result == {"history_id": "88", "expiration": "1700"}
        call = session.request.call_args
        assert call.args == ("POST", f"{GMAIL_BASE}/users/me/watch")
        assert call.kwargs["json"] == {
            "topicName": "projects/p/topics/gmail",
            "labelIds": ["INBOX"],
            "labelFilterBehavior": "include",
        }

    def test_watch_requires_topic(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.watch_mailbox", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_stop(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        assert adapter.execute("gmail.stop_watch", {}, _credentials()) == {
            "stopped": True
        }
        call = session.request.call_args
        assert call.args == ("POST", f"{GMAIL_BASE}/users/me/stop")


# ---- settings --------------------------------------------------------------

SETTINGS_URL = f"{GMAIL_BASE}/users/me/settings"


class TestSettings:
    @pytest.mark.parametrize(
        "cid,path,key,upstream,expected",
        [
            (
                "gmail.get_auto_forwarding",
                "autoForwarding",
                "auto_forwarding",
                {"enabled": True, "emailAddress": "f@x.com", "disposition": "archive"},
                {"enabled": True, "email_address": "f@x.com", "disposition": "archive"},
            ),
            (
                "gmail.get_imap",
                "imap",
                "imap",
                {"enabled": True, "autoExpunge": False, "maxFolderSize": 0},
                {"enabled": True, "auto_expunge": False, "max_folder_size": 0},
            ),
            (
                "gmail.get_pop",
                "pop",
                "pop",
                {"accessWindow": "disabled"},
                {"access_window": "disabled"},
            ),
            (
                "gmail.get_vacation",
                "vacation",
                "vacation",
                {"enableAutoReply": False, "responseSubject": "Away"},
                {"enable_auto_reply": False, "response_subject": "Away"},
            ),
        ],
    )
    def test_get(self, cid, path, key, upstream, expected):
        session = fake_session([FakeResponse(200, json_body=upstream)])
        adapter = _adapter_with(session)
        result = adapter.execute(cid, {}, _credentials())
        assert result == {key: expected}
        assert session.request.call_args.args == ("GET", f"{SETTINGS_URL}/{path}")

    def test_update_vacation_merges_current(self):
        current = {
            "enableAutoReply": False,
            "responseSubject": "Old",
            "restrictToContacts": True,
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=current),
                FakeResponse(
                    200,
                    json_body={
                        **current,
                        "enableAutoReply": True,
                        "responseSubject": "Away",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.update_vacation",
            {
                "enable_auto_reply": True,
                "response_subject": "Away",
                "end_time": 1700000000000,
            },
            _credentials(),
        )
        assert result["vacation"]["enable_auto_reply"] is True
        get_call, put_call = session.request.call_args_list
        assert get_call.args == ("GET", f"{SETTINGS_URL}/vacation")
        assert put_call.args == ("PUT", f"{SETTINGS_URL}/vacation")
        assert put_call.kwargs["json"] == {
            "enableAutoReply": True,
            "responseSubject": "Away",
            "restrictToContacts": True,
            "endTime": 1700000000000,
        }

    def test_update_imap(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"enabled": False, "maxFolderSize": 0}),
                FakeResponse(200, json_body={"enabled": True, "maxFolderSize": 0}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.update_imap",
            {"enabled": True, "expunge_behavior": "trash"},
            _credentials(),
        )
        assert result == {"imap": {"enabled": True, "max_folder_size": 0}}
        put_call = session.request.call_args_list[1]
        assert put_call.args == ("PUT", f"{SETTINGS_URL}/imap")
        assert put_call.kwargs["json"] == {
            "enabled": True,
            "maxFolderSize": 0,
            "expungeBehavior": "trash",
        }

    def test_update_pop(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"accessWindow": "disabled"}),
                FakeResponse(
                    200, json_body={"accessWindow": "allMail", "disposition": "archive"}
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.update_pop",
            {"access_window": "allMail", "disposition": "archive"},
            _credentials(),
        )
        put_call = session.request.call_args_list[1]
        assert put_call.args == ("PUT", f"{SETTINGS_URL}/pop")
        assert put_call.kwargs["json"] == {
            "accessWindow": "allMail",
            "disposition": "archive",
        }

    def test_update_without_fields_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.update_pop", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_language(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"displayLanguage": "en"}),
                FakeResponse(200, json_body={"displayLanguage": "de"}),
            ]
        )
        adapter = _adapter_with(session)
        assert adapter.execute("gmail.get_language", {}, _credentials()) == {
            "display_language": "en"
        }
        result = adapter.execute(
            "gmail.update_language", {"display_language": "de"}, _credentials()
        )
        assert result == {"display_language": "de"}
        put_call = session.request.call_args
        assert put_call.args == ("PUT", f"{SETTINGS_URL}/language")
        assert put_call.kwargs["json"] == {"displayLanguage": "de"}


class TestFilters:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "filter": [
                            {
                                "id": "f1",
                                "criteria": {"from": "boss@x.com"},
                                "action": {"addLabelIds": ["IMPORTANT"]},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.list_filters", {}, _credentials())
        assert result["filters"] == [
            {
                "id": "f1",
                "criteria": {"from": "boss@x.com"},
                "action": {"add_label_ids": ["IMPORTANT"]},
            }
        ]
        assert session.request.call_args.args == ("GET", f"{SETTINGS_URL}/filters")

    def test_list_empty(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        assert adapter.execute("gmail.list_filters", {}, _credentials()) == {
            "filters": []
        }

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "f1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_filter", {"filter_id": "f1"}, _credentials()
        )
        assert result == {"filter": {"id": "f1"}}
        assert session.request.call_args.args == ("GET", f"{SETTINGS_URL}/filters/f1")

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "f2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.create_filter",
            {
                "criteria": {"from": "news@x.com", "has_attachment": True},
                "action": {"add_label_ids": ["Label_1"], "remove_label_ids": ["INBOX"]},
            },
            _credentials(),
        )
        assert result == {"filter": {"id": "f2"}}
        call = session.request.call_args
        assert call.args == ("POST", f"{SETTINGS_URL}/filters")
        assert call.kwargs["json"] == {
            "criteria": {"from": "news@x.com", "hasAttachment": True},
            "action": {"addLabelIds": ["Label_1"], "removeLabelIds": ["INBOX"]},
        }

    def test_create_requires_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.create_filter",
                {"criteria": {"from": "a@b.com"}, "action": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.delete_filter", {"filter_id": "f1"}, _credentials()
        )
        assert result == {"deleted": True, "filter_id": "f1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{SETTINGS_URL}/filters/f1",
        )


class TestForwardingAndSendAs:
    def test_list_forwarding(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "forwardingAddresses": [
                            {
                                "forwardingEmail": "f@x.com",
                                "verificationStatus": "accepted",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.list_forwarding_addresses", {}, _credentials())
        assert result == {
            "forwarding_addresses": [
                {"forwarding_email": "f@x.com", "verification_status": "accepted"}
            ]
        }

    def test_get_forwarding_escapes_email(self):
        session = fake_session(
            [FakeResponse(200, json_body={"forwardingEmail": "f@x.com"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gmail.get_forwarding_address",
            {"forwarding_email": "f@x.com"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "GET",
            f"{SETTINGS_URL}/forwardingAddresses/f%40x.com",
        )

    def test_list_send_as_scrubs_smtp_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "sendAs": [
                            {
                                "sendAsEmail": "me@x.com",
                                "displayName": "Me",
                                "signature": "<b>Me</b>",
                                "smtpMsa": {
                                    "host": "smtp.x.com",
                                    "password": "hunter2",
                                },
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gmail.list_send_as", {}, _credentials())
        alias = result["send_as"][0]
        assert alias["send_as_email"] == "me@x.com"
        assert alias["smtp_msa"] == {"host": "smtp.x.com"}
        assert "hunter2" not in str(result)

    def test_get_send_as(self):
        session = fake_session(
            [FakeResponse(200, json_body={"sendAsEmail": "me@x.com"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_send_as", {"send_as_email": "me@x.com"}, _credentials()
        )
        assert result == {"send_as": {"send_as_email": "me@x.com"}}
        assert session.request.call_args.args == (
            "GET",
            f"{SETTINGS_URL}/sendAs/me%40x.com",
        )

    def test_update_send_as(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"sendAsEmail": "me@x.com", "signature": "Bye"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.update_send_as",
            {"send_as_email": "me@x.com", "signature": "Bye", "display_name": "Mads"},
            _credentials(),
        )
        assert result["send_as"]["signature"] == "Bye"
        call = session.request.call_args
        assert call.args == ("PATCH", f"{SETTINGS_URL}/sendAs/me%40x.com")
        assert call.kwargs["json"] == {"displayName": "Mads", "signature": "Bye"}

    def test_update_send_as_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.update_send_as", {"send_as_email": "me@x.com"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestSmime:
    BASE = f"{SETTINGS_URL}/sendAs/me%40x.com/smimeInfo"

    def test_list_scrubs_key_material(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "smimeInfo": [
                            {
                                "id": "s1",
                                "issuerCn": "CA",
                                "isDefault": True,
                                "pem": "-----BEGIN CERTIFICATE-----",
                                "pkcs12": "SECRETKEY",
                                "encryptedKeyPassword": "pw",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.list_smime_info", {"send_as_email": "me@x.com"}, _credentials()
        )
        assert result == {
            "smime_info": [
                {
                    "id": "s1",
                    "issuer_cn": "CA",
                    "is_default": True,
                    "pem": "-----BEGIN CERTIFICATE-----",
                }
            ]
        }
        assert session.request.call_args.args == ("GET", self.BASE)

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "s1", "pkcs12": "K"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.get_smime_info",
            {"send_as_email": "me@x.com", "smime_id": "s1"},
            _credentials(),
        )
        assert result == {"smime_info": {"id": "s1"}}
        assert session.request.call_args.args == ("GET", f"{self.BASE}/s1")

    def test_insert(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "s2", "encryptedKeyPassword": "pw"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.insert_smime_info",
            {
                "send_as_email": "me@x.com",
                "pkcs12": "UEtDUw",
                "encrypted_key_password": "pw",
            },
            _credentials(),
        )
        assert result == {"smime_info": {"id": "s2"}}
        call = session.request.call_args
        assert call.args == ("POST", self.BASE)
        assert call.kwargs["json"] == {"pkcs12": "UEtDUw", "encryptedKeyPassword": "pw"}

    def test_insert_requires_pkcs12(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gmail.insert_smime_info", {"send_as_email": "me@x.com"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.delete_smime_info",
            {"send_as_email": "me@x.com", "smime_id": "s1"},
            _credentials(),
        )
        assert result == {"deleted": True, "smime_id": "s1"}
        assert session.request.call_args.args == ("DELETE", f"{self.BASE}/s1")

    def test_set_default(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gmail.set_default_smime_info",
            {"send_as_email": "me@x.com", "smime_id": "s1"},
            _credentials(),
        )
        assert result == {"default": True, "smime_id": "s1"}
        assert session.request.call_args.args == ("POST", f"{self.BASE}/s1/setDefault")


# ---- dispatch --------------------------------------------------------------


class TestDispatch:
    def test_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gmail.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verify_gets_profile_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"emailAddress": "me@example.com"})]
        )
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "gmail.get_profile"
        assert session.request.call_count == 1
        assert session.request.call_args.args == (
            "GET",
            f"{GMAIL_BASE}/users/me/profile",
        )

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_refresh_failure_is_invalid_token_without_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)

        result = adapter.verify({"access_token": "old", "expires_at": 0})

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 0

    def test_probe_capability_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "gmail.get_profile")
        assert not cap.get("destructive", False)


def test_capabilities_module_loads():
    """Destructive capabilities declare the SDK flag."""
    import json

    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("gmail.") for i in ids)

    expected_destructive = {
        "gmail.send",
        "gmail.trash_message",
        "gmail.untrash_message",
        "gmail.delete_message",
        "gmail.modify_labels",
        "gmail.create_label",
        "gmail.delete_label",
        "gmail.modify_thread_labels",
        "gmail.trash_thread",
        "gmail.untrash_thread",
        "gmail.delete_thread",
        "gmail.create_draft",
        "gmail.update_draft",
        "gmail.send_draft",
        "gmail.delete_draft",
        "gmail.batch_modify_messages",
        "gmail.batch_delete_messages",
        "gmail.insert_message",
        "gmail.import_message",
        "gmail.watch_mailbox",
        "gmail.stop_watch",
        "gmail.update_label",
        "gmail.update_imap",
        "gmail.update_pop",
        "gmail.update_language",
        "gmail.update_vacation",
        "gmail.create_filter",
        "gmail.delete_filter",
        "gmail.update_send_as",
        "gmail.insert_smime_info",
        "gmail.delete_smime_info",
        "gmail.set_default_smime_info",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid in expected_destructive:
            assert cap.get("destructive") is True, f"{cid} missing destructive"
        else:
            assert cap.get("destructive") is not True
    json.dumps(CAPABILITIES)


def test_every_capability_is_dispatched_and_scoped():
    from capabilities import CAPABILITIES, _SCOPE_OPTIONS

    ids = {c["capability_id"] for c in CAPABILITIES}
    scoped = {cid for opt in _SCOPE_OPTIONS for cid in opt["capabilities"]}
    assert ids == scoped

    adapter = _adapter_with(fake_session([]))
    for cid in ids:
        try:
            adapter.execute(cid, {}, _credentials())
        except ExecutionError as e:
            assert "unknown capability" not in e.message, cid
        except Exception:
            pass

    for cap in CAPABILITIES:
        scopes = {
            opt["scope"]
            for opt in _SCOPE_OPTIONS
            if cap["capability_id"] in opt["capabilities"]
        }
        assert set(cap["required_scopes"]) <= scopes, cap["capability_id"]


def test_param_descriptions_follow_ui_copy_rules():
    from capabilities import CAPABILITIES

    def walk(schema):
        for name, prop in (schema.get("properties") or {}).items():
            yield name, prop
            yield from walk(prop)
        if isinstance(schema.get("items"), dict):
            yield from walk(schema["items"])

    for cap in CAPABILITIES:
        for name, prop in walk(cap["parameter_schema"]):
            desc = prop.get("description")
            if desc is None:
                continue
            assert len(desc) <= 100, (cap["capability_id"], name)
            assert "\u2014" not in desc and "\u2013" not in desc, (
                cap["capability_id"],
                name,
            )


def test_permanent_deletes_require_full_mail_scope():
    from capabilities import CAPABILITIES, SCOPE_GMAIL_FULL

    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    for cid in (
        "gmail.delete_message",
        "gmail.delete_thread",
        "gmail.batch_delete_messages",
    ):
        assert by_id[cid]["required_scopes"] == [SCOPE_GMAIL_FULL], cid


def test_imap_max_folder_size_matches_gmail_legal_values():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    prop = by_id["gmail.update_imap"]["parameter_schema"]["properties"][
        "max_folder_size"
    ]
    assert prop["enum"] == [0, 1000, 2000, 5000, 10000]
