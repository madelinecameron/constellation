"""Tests for the Readwise + Reader adapter."""

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import (
    API_BASE_V2,
    API_BASE_V3,
    SAVED_USING,
    ReadwiseAdapter,
)


def _adapter_with(session) -> ReadwiseAdapter:
    adapter = ReadwiseAdapter()
    bound = session
    adapter._http_factory_v2 = lambda session=None: HTTPClient(
        base_url=API_BASE_V2, session=bound, backoff_base=0, backoff_max=0
    )
    adapter._http_factory_v3 = lambda session=None: HTTPClient(
        base_url=API_BASE_V3, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.list_books", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_uses_token_scheme_not_bearer(self):
        # Readwise rejects "Bearer <token>" with 401. The adapter must send
        # "Token <token>" — verify the header value.
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute("readwise.list_books", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Token TOK"


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"detail": "Invalid token."})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.list_books", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"detail": "Not found."})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.get_book", {"book_id": 999}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.list_books", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestVerify:
    def test_verify_runs_list_books_once(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "readwise.list_books"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE_V2}/books/"
        assert call.kwargs["params"] == {"page_size": "1"}

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401, json_body={"detail": "bad"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "readwise.list_books"
        )
        assert not cap.get("destructive")


class TestHighlights:
    def test_list_highlights_defaults_page_size(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute("readwise.list_highlights", {}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert params["page_size"] == "1000"

    def test_list_highlights_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "next": None,
                        "previous": None,
                        "results": [{"id": 1, "text": "x"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.list_highlights",
            {
                "book_id": 42,
                "updated_after": "2026-05-01T00:00:00Z",
                "highlighted_after": "2026-04-01T00:00:00Z",
                "page": 2,
                "page_size": 50,
            },
            _credentials(),
        )
        assert result["results"][0]["id"] == 1
        assert result["count"] == 1
        params = session.request.call_args.kwargs["params"]
        assert params["book_id"] == "42"
        assert params["updated__gt"] == "2026-05-01T00:00:00Z"
        assert params["highlighted_at__gt"] == "2026-04-01T00:00:00Z"
        assert params["page"] == "2"
        assert params["page_size"] == "50"

    def test_list_books(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "results": [{"id": 7, "title": "Snow Crash"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.list_books",
            {"category": "books", "search": "snow"},
            _credentials(),
        )
        assert result["results"][0]["title"] == "Snow Crash"
        params = session.request.call_args.kwargs["params"]
        assert params == {"category": "books", "search": "snow"}

    def test_get_book(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "title": "Snow Crash"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("readwise.get_book", {"book_id": 7}, _credentials())
        assert result["book"]["id"] == 7
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert "/api/v2/books/7/" in call.args[1]

    def test_get_book_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.get_book", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_export_highlights_cursor(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "nextPageCursor": "abc",
                        "results": [{"user_book_id": 1, "highlights": []}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.export_highlights",
            {
                "updated_after": "2026-05-01T00:00:00Z",
                "ids": [1, 2, 3],
                "page_cursor": "prev",
            },
            _credentials(),
        )
        assert result["nextPageCursor"] == "abc"
        params = session.request.call_args.kwargs["params"]
        assert params["updatedAfter"] == "2026-05-01T00:00:00Z"
        assert params["ids"] == "1,2,3"
        assert params["pageCursor"] == "prev"

    def test_create_highlights_requires_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.create_highlights",
                {"highlights": [{"title": "no text"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_highlights_caps_at_100(self):
        adapter = _adapter_with(fake_session([]))
        too_many = [{"text": "x"} for _ in range(101)]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.create_highlights",
                {"highlights": too_many},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_highlights_stamps_source_type(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1, "title": "x"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.create_highlights",
            {"highlights": [{"text": "hello world"}]},
            _credentials(),
        )
        assert result["results"][0]["id"] == 1
        body = session.request.call_args.kwargs["json"]
        assert body["highlights"][0]["source_type"] == SAVED_USING

    def test_create_highlights_preserves_caller_source_type(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1, "title": "x"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.create_highlights",
            {"highlights": [{"text": "hello", "source_type": "manual"}]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["highlights"][0]["source_type"] == "manual"

    def test_update_highlight_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.update_highlight",
                {"highlight_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_highlight(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1, "note": "n"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.update_highlight",
            {"highlight_id": 1, "note": "n", "color": "yellow"},
            _credentials(),
        )
        assert result["highlight"]["note"] == "n"
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        body = call.kwargs["json"]
        assert body == {"note": "n", "color": "yellow"}

    def test_delete_highlight(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.delete_highlight",
            {"highlight_id": 1},
            _credentials(),
        )
        assert result["ok"] is True
        call = session.request.call_args
        assert call.args[0] == "DELETE"

    def test_list_tags_book_scoped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"id": 5, "name": "ai"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("readwise.list_tags", {"book_id": 42}, _credentials())
        assert result["results"][0]["name"] == "ai"
        assert "/api/v2/books/42/tags/" in session.request.call_args.args[1]

    def test_add_tag(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 9, "name": "later"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.add_tag",
            {"highlight_id": 1, "name": "later"},
            _credentials(),
        )
        assert result["tag"]["name"] == "later"
        body = session.request.call_args.kwargs["json"]
        assert body == {"name": "later"}

    def test_daily_review(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "review_id": 1,
                        "review_url": "https://readwise.io/review/x",
                        "highlights": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("readwise.daily_review", {}, _credentials())
        assert result["review_id"] == 1


class TestReader:
    def test_list_documents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "nextPageCursor": "next",
                        "results": [{"id": "doc1", "title": "An article"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.list_documents",
            {"location": "later", "category": "article", "tag": "ai"},
            _credentials(),
        )
        assert result["nextPageCursor"] == "next"
        params = session.request.call_args.kwargs["params"]
        assert params == {
            "location": "later",
            "category": "article",
            "tag": "ai",
        }

    def test_get_document_with_html(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "results": [{"id": "doc1", "html_content": "<p>hi</p>"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.get_document",
            {"id": "doc1", "with_html_content": True},
            _credentials(),
        )
        assert result["document"]["id"] == "doc1"
        params = session.request.call_args.kwargs["params"]
        assert params == {"id": "doc1", "withHtmlContent": "true"}

    def test_get_document_missing(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.get_document", {"id": "doc1"}, _credentials()
        )
        assert result["document"] is None

    def test_save_document_new(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"id": "doc1", "url": "https://reader/doc1"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.save_document",
            {"url": "https://example.com/x", "location": "later"},
            _credentials(),
        )
        assert result["id"] == "doc1"
        assert result["status"] == 201
        assert result["deduplicated"] is False
        body = session.request.call_args.kwargs["json"]
        assert body["saved_using"] == SAVED_USING
        assert body["url"] == "https://example.com/x"
        assert body["location"] == "later"

    def test_save_document_deduplicated(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "doc1", "url": "https://reader/doc1"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.save_document",
            {"url": "https://example.com/x"},
            _credentials(),
        )
        assert result["status"] == 200
        assert result["deduplicated"] is True

    def test_save_document_caller_can_override_saved_using(self):
        session = fake_session([FakeResponse(201, json_body={"id": "doc1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.save_document",
            {"url": "https://example.com/x", "saved_using": "agent-x"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["saved_using"] == "agent-x"

    def test_update_document_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.update_document", {"id": "doc1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_document(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "doc1", "location": "archive"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.update_document",
            {"id": "doc1", "location": "archive", "title": "T"},
            _credentials(),
        )
        assert result["document"]["location"] == "archive"
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert "/api/v3/update/doc1/" in call.args[1]
        body = call.kwargs["json"]
        assert body == {"location": "archive", "title": "T"}

    def test_delete_document(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.delete_document",
            {"id": "doc1"},
            _credentials(),
        )
        assert result["ok"] is True
        call = session.request.call_args
        assert call.args[0] == "DELETE"

    def test_list_document_tags(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "nextPageCursor": None,
                        "results": [{"key": "ai", "name": "ai", "type": "manual"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("readwise.list_document_tags", {}, _credentials())
        assert result["results"][0]["name"] == "ai"

    def test_list_document_tags_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.list_document_tags",
            {"page_cursor": "abc"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"pageCursor": "abc"}


class TestHighlightCoverage:
    def test_list_highlights_before_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.list_highlights",
            {
                "updated_before": "2026-06-01T00:00:00Z",
                "highlighted_before": "2026-05-01T00:00:00Z",
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["updated__lt"] == "2026-06-01T00:00:00Z"
        assert params["highlighted_at__lt"] == "2026-05-01T00:00:00Z"

    def test_export_include_deleted(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.export_highlights", {"include_deleted": True}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == {"includeDeleted": "true"}

    def test_get_highlight(self):
        session = fake_session([FakeResponse(200, json_body={"id": 5, "text": "t"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.get_highlight", {"highlight_id": 5}, _credentials()
        )
        assert result["highlight"]["text"] == "t"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE_V2}/highlights/5/"

    def test_get_highlight_rejects_non_integer_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.get_highlight", {"highlight_id": "../books"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_non_integral_float_id_rejected(self):
        adapter = _adapter_with(fake_session([]))
        for cap, params in (
            ("readwise.get_highlight", {"highlight_id": 3.9}),
            ("readwise.get_book", {"book_id": 3.9}),
            ("readwise.delete_highlight", {"highlight_id": 3.9}),
            ("readwise.update_highlight", {"highlight_id": "x", "text": "t"}),
            ("readwise.add_tag", {"highlight_id": "x", "name": "t"}),
            ("readwise.list_tags", {"book_id": "x"}),
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap, params, _credentials())
            assert exc.value.code == BAD_REQUEST, cap

    def test_integral_float_id_accepted(self):
        session = fake_session([FakeResponse(200, json_body={"id": 3})])
        adapter = _adapter_with(session)
        adapter.execute("readwise.get_highlight", {"highlight_id": 3.0}, _credentials())
        assert session.request.call_args.args[1] == f"{API_BASE_V2}/highlights/3/"

    def test_list_highlight_tags(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "next": None,
                        "previous": None,
                        "results": [{"id": 3, "name": "ai"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.list_highlight_tags",
            {"highlight_id": 5, "page_size": 10},
            _credentials(),
        )
        assert result["results"][0]["name"] == "ai"
        assert result["next"] is None
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE_V2}/highlights/5/tags/"
        assert call.kwargs["params"] == {"page_size": "10"}

    def test_get_highlight_tag(self):
        session = fake_session([FakeResponse(200, json_body={"id": 3, "name": "ai"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.get_highlight_tag",
            {"highlight_id": 5, "tag_id": 3},
            _credentials(),
        )
        assert result["tag"]["id"] == 3
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE_V2}/highlights/5/tags/3/")

    def test_update_highlight_tag(self):
        session = fake_session([FakeResponse(200, json_body={"id": 3, "name": "ml"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.update_highlight_tag",
            {"highlight_id": 5, "tag_id": 3, "name": "ml"},
            _credentials(),
        )
        assert result["tag"]["name"] == "ml"
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE_V2}/highlights/5/tags/3/")
        assert call.kwargs["json"] == {"name": "ml"}

    def test_update_highlight_tag_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.update_highlight_tag",
                {"highlight_id": 5, "tag_id": 3},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_highlight_tag(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.delete_highlight_tag",
            {"highlight_id": 5, "tag_id": 3},
            _credentials(),
        )
        assert result["ok"] is True
        call = session.request.call_args
        assert call.args == ("DELETE", f"{API_BASE_V2}/highlights/5/tags/3/")


class TestBookCoverage:
    def test_list_books_extra_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.list_books",
            {
                "updated_before": "2026-06-01T00:00:00Z",
                "last_highlight_after": "2026-01-01T00:00:00Z",
                "last_highlight_before": "2026-02-01T00:00:00Z",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "updated__lt": "2026-06-01T00:00:00Z",
            "last_highlight_at__gt": "2026-01-01T00:00:00Z",
            "last_highlight_at__lt": "2026-02-01T00:00:00Z",
        }

    def test_list_tags_always_returns_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"count": 150, "next": "n2", "results": [{"id": 1}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("readwise.list_tags", {"book_id": 7}, _credentials())
        assert result == {
            "count": 150,
            "next": "n2",
            "previous": None,
            "results": [{"id": 1}],
        }
        assert session.request.call_args.kwargs["params"] is None

    def test_list_tags_paging(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"count": 2, "next": "n", "results": [{"id": 1}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.list_tags", {"book_id": 7, "page": 2}, _credentials()
        )
        assert result["next"] == "n"
        assert session.request.call_args.kwargs["params"] == {"page": "2"}

    def test_update_book(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "title": "Override"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.update_book",
            {"book_id": 7, "title_override": "Override", "category": "articles"},
            _credentials(),
        )
        assert result["book"]["title"] == "Override"
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE_V2}/books/7/")
        assert call.kwargs["json"] == {
            "title_override": "Override",
            "category": "articles",
        }

    def test_update_book_reset_cover(self):
        session = fake_session([FakeResponse(200, json_body={"id": 7})])
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.update_book",
            {"book_id": 7, "reset_cover_image": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"cover_image": None}

    def test_update_book_rejects_cover_and_reset(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.update_book",
                {"book_id": 7, "cover_image": "aGk=", "reset_cover_image": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_book_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.update_book", {"book_id": 7}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_book_tag(self):
        session = fake_session([FakeResponse(200, json_body={"id": 2, "name": "x"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.get_book_tag", {"book_id": 7, "tag_id": 2}, _credentials()
        )
        assert result["tag"]["name"] == "x"
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE_V2}/books/7/tags/2/",
        )

    def test_add_book_tag(self):
        session = fake_session([FakeResponse(200, json_body={"id": 2, "name": "x"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.add_book_tag", {"book_id": 7, "name": "x"}, _credentials()
        )
        assert result["tag"]["id"] == 2
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE_V2}/books/7/tags/")
        assert call.kwargs["json"] == {"name": "x"}

    def test_update_book_tag(self):
        session = fake_session([FakeResponse(200, json_body={"id": 2, "name": "y"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.update_book_tag",
            {"book_id": 7, "tag_id": 2, "name": "y"},
            _credentials(),
        )
        assert result["tag"]["name"] == "y"
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE_V2}/books/7/tags/2/")
        assert call.kwargs["json"] == {"name": "y"}

    def test_delete_book_tag(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.delete_book_tag", {"book_id": 7, "tag_id": 2}, _credentials()
        )
        assert result["ok"] is True
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE_V2}/books/7/tags/2/",
        )

    def test_complete_daily_review(self):
        session = fake_session(
            [FakeResponse(200, json_body={"review_id": 1, "review_completed": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("readwise.complete_daily_review", {}, _credentials())
        assert result["review_completed"] is True
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE_V2}/review/complete/",
        )


class TestReaderCoverage:
    def test_list_documents_new_params(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.list_documents",
            {
                "tag": "ai",
                "tags": ["ml"],
                "limit": 500,
                "with_html_content": True,
                "with_raw_source_url": True,
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "tag": ["ai", "ml"],
            "limit": "100",
            "withHtmlContent": "true",
            "withRawSourceUrl": "true",
        }

    def test_list_documents_untagged(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute("readwise.list_documents", {"untagged": True}, _credentials())
        assert session.request.call_args.kwargs["params"] == {"tag": ""}

    def test_list_documents_rejects_more_than_five_tags(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.list_documents",
                {"tags": ["a", "b", "c", "d", "e", "f"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_document_raw_source_url(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 1, "results": [{"id": "d"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.get_document",
            {"id": "d", "with_raw_source_url": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "id": "d",
            "withRawSourceUrl": "true",
        }

    def test_save_document_highlight_on_parent(self):
        session = fake_session([FakeResponse(201, json_body={"id": "h1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.save_document",
            {
                "parent_id": "doc1",
                "content": "a passage",
                "category": "highlight",
                "notes": "n",
            },
            _credentials(),
        )
        assert result["id"] == "h1"
        assert session.request.call_args.kwargs["json"] == {
            "saved_using": SAVED_USING,
            "parent_id": "doc1",
            "content": "a passage",
            "category": "highlight",
            "notes": "n",
        }

    def test_save_document_highlight_rejects_document_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.save_document",
                {
                    "parent_id": "doc1",
                    "content": "a passage",
                    "location": "new",
                    "should_clean_html": False,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "location" in exc.value.message
        assert "should_clean_html" in exc.value.message

    def test_save_document_highlight_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "readwise.save_document", {"parent_id": "doc1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_save_document_requires_url_without_parent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.save_document", {"title": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_save_document_language(self):
        session = fake_session([FakeResponse(201, json_body={"id": "d"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.save_document",
            {"url": "https://example.com/x", "language": "de"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["language"] == "de"

    def test_update_document_new_fields(self):
        session = fake_session([FakeResponse(200, json_body={"id": "doc1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.update_document",
            {"id": "doc1", "seen": False, "tags": ["a"], "notes": "", "language": "en"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "language": "en",
            "seen": False,
            "tags": ["a"],
            "notes": "",
        }

    def test_update_document_encodes_id(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "readwise.update_document",
            {"id": "a/../b", "title": "T"},
            _credentials(),
        )
        assert session.request.call_args.args[1] == f"{API_BASE_V3}/update/a%2F..%2Fb/"

    def test_delete_document_rejects_dot_segment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("readwise.delete_document", {"id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bulk_update_documents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"id": "a", "success": True},
                            {"id": "b", "success": True},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.bulk_update_documents",
            {
                "updates": [
                    {"id": "a", "location": "archive"},
                    {"id": "b", "tags": ["x"], "bogus": 1},
                ]
            },
            _credentials(),
        )
        assert result["all_succeeded"] is True
        assert result["status"] == 200
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE_V3}/bulk_update/")
        assert call.kwargs["json"] == {
            "updates": [
                {"id": "a", "location": "archive"},
                {"id": "b", "tags": ["x"]},
            ]
        }

    def test_bulk_update_documents_partial_failure(self):
        session = fake_session(
            [
                FakeResponse(
                    207,
                    json_body={
                        "results": [
                            {"id": "a", "success": True},
                            {"id": "b", "success": False, "error": "not found"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "readwise.bulk_update_documents",
            {"updates": [{"id": "a", "seen": True}, {"id": "b", "seen": True}]},
            _credentials(),
        )
        assert result["status"] == 207
        assert result["all_succeeded"] is False
        assert result["results"][1]["error"] == "not found"

    def test_bulk_update_documents_validation(self):
        adapter = _adapter_with(fake_session([]))
        for updates in (
            [],
            [{"location": "archive"}],
            [{"id": "a"}],
            [{"id": str(i), "seen": True} for i in range(51)],
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "readwise.bulk_update_documents",
                    {"updates": updates},
                    _credentials(),
                )
            assert exc.value.code == BAD_REQUEST


def test_write_capabilities_are_destructive():
    from capabilities import CAPABILITIES

    reads = {
        "readwise.list_highlights",
        "readwise.list_books",
        "readwise.get_book",
        "readwise.export_highlights",
        "readwise.list_tags",
        "readwise.daily_review",
        "readwise.get_highlight",
        "readwise.list_highlight_tags",
        "readwise.get_highlight_tag",
        "readwise.get_book_tag",
        "readwise.list_documents",
        "readwise.get_document",
        "readwise.list_document_tags",
    }
    for cap in CAPABILITIES:
        expected = cap["capability_id"] not in reads
        assert bool(cap.get("destructive")) is expected, cap["capability_id"]


def test_document_tag_filters_resolve_tag_keys():
    from capabilities import CAPABILITIES

    caps = {c["capability_id"]: c for c in CAPABILITIES}
    props = caps["readwise.list_documents"]["parameter_schema"]["properties"]
    for prop in (props["tag"], props["tags"]["items"]):
        assert prop["x-enum-value-path"] == "$.results[*].key"
        assert prop["x-enum-label-path"] == "$.results[*].name"


def test_write_locations_exclude_shortlist():
    from capabilities import CAPABILITIES

    caps = {c["capability_id"]: c for c in CAPABILITIES}
    for cap_id in ("readwise.save_document", "readwise.update_document"):
        props = caps[cap_id]["parameter_schema"]["properties"]
        assert "shortlist" not in props["location"]["enum"], cap_id
        assert "default" not in props["location"], cap_id
    save = caps["readwise.save_document"]["parameter_schema"]["properties"]
    assert "note" not in save["category"]["enum"]
    assert save["should_clean_html"]["default"] is False


def test_tag_resolvers_signal_more_pages():
    from capabilities import CAPABILITIES

    caps = {c["capability_id"]: c for c in CAPABILITIES}
    for cap_id in ("readwise.get_book_tag", "readwise.get_highlight_tag"):
        tag_id = caps[cap_id]["parameter_schema"]["properties"]["tag_id"]
        assert tag_id["x-enum-has-more-path"] == "$.next", cap_id
    add_tag = caps["readwise.add_tag"]["parameter_schema"]["properties"]["name"]
    assert add_tag["maxLength"] == 127
