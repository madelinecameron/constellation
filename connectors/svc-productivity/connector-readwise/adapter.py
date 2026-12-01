"""Readwise + Reader connector adapter — pure business logic, no gRPC/proto.

One token (FlowAPIKey) authorizes two API surfaces sharing the same host:

  - Readwise v2 (highlights / books / tags / review / export):
      https://readwise.io/api/v2/...
  - Readwise Reader v3 (read-later documents / tags):
      https://readwise.io/api/v3/...

Auth header is ``Authorization: Token <token>`` (literal "Token", NOT "Bearer";
sending Bearer returns 401).

Provider quirks worth knowing (see SCHEMA.md / spec):
  - v2 rate limits: 240 req/min general, 20 req/min on GET /highlights/ and
    GET /books/.
  - v3 rate limits: 50 req/min on save/ and update/; 20 req/min on list/,
    tags/, bulk_update/ and delete/.
  - v2 paginates with classic ``next`` / ``previous`` URLs; v3 uses
    ``nextPageCursor`` echoed back as ``pageCursor=...``.
  - ``/api/v2/export/`` is the canonical full-sync surface.
  - ``save_document`` returns 201 for new, 200 for existing (URL dedupe).
  - Reader tags are library-wide; Readwise tags are book-scoped — different
    surfaces, not cross-referenceable.
  - No webhooks. Polling ``updated_after`` is the only delta mechanism.

Docs: https://readwise.io/api_deets  /  https://readwise.io/reader_api
"""

from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE_V2 = "https://readwise.io/api/v2"
API_BASE_V3 = "https://readwise.io/api/v3"
SAVED_USING = "constellation"


class ReadwiseAdapter:
    def __init__(self):
        self._http_factory_v2 = lambda session=None: HTTPClient(
            base_url=API_BASE_V2, session=session
        )
        self._http_factory_v3 = lambda session=None: HTTPClient(
            base_url=API_BASE_V3, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "readwise.list_books", credentials, params={"page_size": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Readwise v2 — highlights / books
            "readwise.list_highlights": self._list_highlights,
            "readwise.list_books": self._list_books,
            "readwise.get_book": self._get_book,
            "readwise.export_highlights": self._export_highlights,
            "readwise.create_highlights": self._create_highlights,
            "readwise.update_highlight": self._update_highlight,
            "readwise.delete_highlight": self._delete_highlight,
            "readwise.list_tags": self._list_tags,
            "readwise.add_tag": self._add_tag,
            "readwise.daily_review": self._daily_review,
            "readwise.get_highlight": self._get_highlight,
            "readwise.list_highlight_tags": self._list_highlight_tags,
            "readwise.get_highlight_tag": self._get_highlight_tag,
            "readwise.update_highlight_tag": self._update_highlight_tag,
            "readwise.delete_highlight_tag": self._delete_highlight_tag,
            "readwise.update_book": self._update_book,
            "readwise.get_book_tag": self._get_book_tag,
            "readwise.add_book_tag": self._add_book_tag,
            "readwise.update_book_tag": self._update_book_tag,
            "readwise.delete_book_tag": self._delete_book_tag,
            "readwise.complete_daily_review": self._complete_daily_review,
            # Reader v3 — documents
            "readwise.list_documents": self._list_documents,
            "readwise.get_document": self._get_document,
            "readwise.save_document": self._save_document,
            "readwise.update_document": self._update_document,
            "readwise.delete_document": self._delete_document,
            "readwise.list_document_tags": self._list_document_tags,
            "readwise.bulk_update_documents": self._bulk_update_documents,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing -------------------------------------------------------

    def _headers(self, credentials: dict) -> dict:
        token = credentials.get("access_token") or credentials.get("api_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return {
            "Authorization": f"Token {token}",
            "Accept": "application/json",
        }

    def _http_v2(self, credentials: dict) -> tuple[HTTPClient, dict]:
        return self._http_factory_v2(), self._headers(credentials)

    def _http_v3(self, credentials: dict) -> tuple[HTTPClient, dict]:
        return self._http_factory_v3(), self._headers(credentials)

    # -- v2: highlights / books ----------------------------------------------

    def _list_highlights(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v2(credentials)
        query: dict[str, str] = {}
        if params.get("book_id") is not None:
            query["book_id"] = str(_int_id(params, "book_id"))
        if params.get("updated_after"):
            query["updated__gt"] = str(params["updated_after"])
        if params.get("updated_before"):
            query["updated__lt"] = str(params["updated_before"])
        if params.get("highlighted_after"):
            query["highlighted_at__gt"] = str(params["highlighted_after"])
        if params.get("highlighted_before"):
            query["highlighted_at__lt"] = str(params["highlighted_before"])
        if params.get("page_size") is not None:
            query["page_size"] = str(_clamp(params["page_size"], 1, 1000))
        else:
            query["page_size"] = "1000"
        if params.get("page") is not None:
            query["page"] = str(_clamp(params["page"], 1, 10_000_000))
        payload = http.get_json("/highlights/", params=query, headers=headers) or {}
        return _paginate_v2(payload, "results")

    def _list_books(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v2(credentials)
        query: dict[str, str] = {}
        if params.get("category"):
            query["category"] = str(params["category"])
        if params.get("source"):
            query["source"] = str(params["source"])
        if params.get("updated_after"):
            query["updated__gt"] = str(params["updated_after"])
        if params.get("updated_before"):
            query["updated__lt"] = str(params["updated_before"])
        if params.get("last_highlight_after"):
            query["last_highlight_at__gt"] = str(params["last_highlight_after"])
        if params.get("last_highlight_before"):
            query["last_highlight_at__lt"] = str(params["last_highlight_before"])
        if params.get("search"):
            query["search"] = str(params["search"])
        if params.get("page_size") is not None:
            query["page_size"] = str(_clamp(params["page_size"], 1, 1000))
        if params.get("page") is not None:
            query["page"] = str(_clamp(params["page"], 1, 10_000_000))
        payload = http.get_json("/books/", params=query or None, headers=headers) or {}
        return _paginate_v2(payload, "results")

    def _get_book(self, params: dict, credentials: dict) -> dict:
        book_id = _int_id(params, "book_id")
        http, headers = self._http_v2(credentials)
        payload = http.get_json(f"/books/{book_id}/", headers=headers) or {}
        return {"book": payload}

    def _export_highlights(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v2(credentials)
        query: dict[str, str] = {}
        if params.get("updated_after"):
            query["updatedAfter"] = str(params["updated_after"])
        ids = params.get("ids")
        if ids:
            if not isinstance(ids, list):
                raise ExecutionError(BAD_REQUEST, "ids must be a list of book IDs")
            query["ids"] = ",".join(str(int(i)) for i in ids)
        if params.get("include_deleted"):
            query["includeDeleted"] = "true"
        if params.get("page_cursor"):
            query["pageCursor"] = str(params["page_cursor"])
        payload = http.get_json("/export/", params=query or None, headers=headers) or {}
        return {
            "count": payload.get("count"),
            "nextPageCursor": payload.get("nextPageCursor"),
            "results": payload.get("results", []),
        }

    def _create_highlights(self, params: dict, credentials: dict) -> dict:
        highlights = _required(params, "highlights")
        if not isinstance(highlights, list) or not highlights:
            raise ExecutionError(BAD_REQUEST, "highlights must be a non-empty list")
        if len(highlights) > 100:
            raise ExecutionError(BAD_REQUEST, "highlights list capped at 100 per call")
        # Stamp source_type so users can filter agent-generated highlights
        # in the Readwise UI; spec recommends a constant.
        stamped: list[dict] = []
        for h in highlights:
            if not isinstance(h, dict):
                raise ExecutionError(BAD_REQUEST, "each highlight must be an object")
            if not h.get("text"):
                raise ExecutionError(
                    BAD_REQUEST, "each highlight requires non-empty text"
                )
            entry = dict(h)
            entry.setdefault("source_type", SAVED_USING)
            stamped.append(entry)

        http, headers = self._http_v2(credentials)
        payload = http.post_json(
            "/highlights/", json={"highlights": stamped}, headers=headers
        )
        # Endpoint returns a list (one entry per matched/created book).
        return {"results": payload if isinstance(payload, list) else []}

    def _update_highlight(self, params: dict, credentials: dict) -> dict:
        highlight_id = _int_id(params, "highlight_id")
        http, headers = self._http_v2(credentials)
        body: dict[str, Any] = {}
        for src in ("text", "note", "location", "url", "color"):
            if params.get(src) is not None:
                body[src] = params[src]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_highlight requires at least one of: text, note, location, url, color",
            )
        resp = http.request(
            "PATCH",
            f"/highlights/{highlight_id}/",
            json=body,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"highlight": payload}

    def _delete_highlight(self, params: dict, credentials: dict) -> dict:
        highlight_id = _int_id(params, "highlight_id")
        http, headers = self._http_v2(credentials)
        resp = http.request(
            "DELETE",
            f"/highlights/{highlight_id}/",
            headers=headers,
        )
        return {"ok": 200 <= resp.status_code < 300}

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        book_id = _int_id(params, "book_id")
        http, headers = self._http_v2(credentials)
        payload = (
            http.get_json(
                f"/books/{book_id}/tags/",
                params=_v2_page_query(params) or None,
                headers=headers,
            )
            or {}
        )
        return _paginate_v2(payload, "results")

    def _add_tag(self, params: dict, credentials: dict) -> dict:
        highlight_id = _int_id(params, "highlight_id")
        name = _required(params, "name")
        http, headers = self._http_v2(credentials)
        payload = (
            http.post_json(
                f"/highlights/{highlight_id}/tags/",
                json={"name": name},
                headers=headers,
            )
            or {}
        )
        return {"tag": payload}

    def _daily_review(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v2(credentials)
        payload = http.get_json("/review/", headers=headers) or {}
        return payload

    def _complete_daily_review(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v2(credentials)
        payload = http.post_json("/review/complete/", headers=headers) or {}
        return payload

    def _get_highlight(self, params: dict, credentials: dict) -> dict:
        highlight_id = _int_id(params, "highlight_id")
        http, headers = self._http_v2(credentials)
        payload = http.get_json(f"/highlights/{highlight_id}/", headers=headers) or {}
        return {"highlight": payload}

    def _list_highlight_tags(self, params: dict, credentials: dict) -> dict:
        highlight_id = _int_id(params, "highlight_id")
        http, headers = self._http_v2(credentials)
        payload = (
            http.get_json(
                f"/highlights/{highlight_id}/tags/",
                params=_v2_page_query(params) or None,
                headers=headers,
            )
            or {}
        )
        return _paginate_v2(payload, "results")

    def _get_highlight_tag(self, params: dict, credentials: dict) -> dict:
        path = _highlight_tag_path(params)
        http, headers = self._http_v2(credentials)
        payload = http.get_json(path, headers=headers) or {}
        return {"tag": payload}

    def _update_highlight_tag(self, params: dict, credentials: dict) -> dict:
        path = _highlight_tag_path(params)
        name = _required(params, "name")
        http, headers = self._http_v2(credentials)
        resp = http.request("PATCH", path, json={"name": name}, headers=headers)
        return {"tag": resp.json() if resp.content else {}}

    def _delete_highlight_tag(self, params: dict, credentials: dict) -> dict:
        path = _highlight_tag_path(params)
        http, headers = self._http_v2(credentials)
        resp = http.request("DELETE", path, headers=headers)
        return {"ok": 200 <= resp.status_code < 300}

    def _update_book(self, params: dict, credentials: dict) -> dict:
        book_id = _int_id(params, "book_id")
        body: dict[str, Any] = {}
        for src in ("title_override", "author_override", "category", "cover_image"):
            if params.get(src) is not None:
                body[src] = params[src]
        if params.get("reset_cover_image"):
            if "cover_image" in body:
                raise ExecutionError(
                    BAD_REQUEST, "pass cover_image or reset_cover_image, not both"
                )
            body["cover_image"] = None
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_book requires at least one of: title_override, "
                "author_override, category, cover_image, reset_cover_image",
            )
        http, headers = self._http_v2(credentials)
        resp = http.request("PATCH", f"/books/{book_id}/", json=body, headers=headers)
        return {"book": resp.json() if resp.content else {}}

    def _get_book_tag(self, params: dict, credentials: dict) -> dict:
        path = _book_tag_path(params)
        http, headers = self._http_v2(credentials)
        payload = http.get_json(path, headers=headers) or {}
        return {"tag": payload}

    def _add_book_tag(self, params: dict, credentials: dict) -> dict:
        book_id = _int_id(params, "book_id")
        name = _required(params, "name")
        http, headers = self._http_v2(credentials)
        payload = (
            http.post_json(
                f"/books/{book_id}/tags/", json={"name": name}, headers=headers
            )
            or {}
        )
        return {"tag": payload}

    def _update_book_tag(self, params: dict, credentials: dict) -> dict:
        path = _book_tag_path(params)
        name = _required(params, "name")
        http, headers = self._http_v2(credentials)
        resp = http.request("PATCH", path, json={"name": name}, headers=headers)
        return {"tag": resp.json() if resp.content else {}}

    def _delete_book_tag(self, params: dict, credentials: dict) -> dict:
        path = _book_tag_path(params)
        http, headers = self._http_v2(credentials)
        resp = http.request("DELETE", path, headers=headers)
        return {"ok": 200 <= resp.status_code < 300}

    # -- v3: Reader documents -------------------------------------------------

    def _list_documents(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v3(credentials)
        query = self._build_list_documents_query(params)
        payload = http.get_json("/list/", params=query or None, headers=headers) or {}
        return {
            "count": payload.get("count"),
            "nextPageCursor": payload.get("nextPageCursor"),
            "results": payload.get("results", []),
        }

    def _get_document(self, params: dict, credentials: dict) -> dict:
        doc_id = _required(params, "id")
        http, headers = self._http_v3(credentials)
        query = {"id": str(doc_id)}
        if params.get("with_html_content"):
            query["withHtmlContent"] = "true"
        if params.get("with_raw_source_url"):
            query["withRawSourceUrl"] = "true"
        payload = http.get_json("/list/", params=query, headers=headers) or {}
        results = payload.get("results") or []
        return {"document": results[0] if results else None}

    def _save_document(self, params: dict, credentials: dict) -> dict:
        if params.get("parent_id"):
            _required(params, "content")
            fields = _SAVE_HIGHLIGHT_FIELDS
            extra = sorted(
                k for k in _SAVE_DOCUMENT_FIELDS - fields if params.get(k) is not None
            )
            if extra:
                raise ExecutionError(
                    BAD_REQUEST,
                    "with parent_id, save_document accepts only category, content, "
                    f"notes, tags; drop: {', '.join(extra)}",
                )
        else:
            _required(params, "url")
            fields = _SAVE_DOCUMENT_FIELDS
        http, headers = self._http_v3(credentials)
        body: dict[str, Any] = {"saved_using": SAVED_USING}
        for src in sorted(fields):
            if params.get(src) is not None:
                body[src] = params[src]
        # Allow operator override of saved_using if explicitly passed.
        if params.get("saved_using"):
            body["saved_using"] = params["saved_using"]
        resp = http.request("POST", "/save/", json=body, headers=headers)
        payload = resp.json() if resp.content else {}
        # 201 = new save; 200 = URL already existed in Reader (dedupe).
        return {
            "id": payload.get("id"),
            "url": payload.get("url"),
            "status": resp.status_code,
            "deduplicated": resp.status_code == 200,
        }

    def _update_document(self, params: dict, credentials: dict) -> dict:
        doc_id = _required(params, "id")
        http, headers = self._http_v3(credentials)
        body: dict[str, Any] = {}
        for src in (
            "location",
            "title",
            "author",
            "summary",
            "published_date",
            "image_url",
            "category",
            "language",
            "seen",
            "tags",
            "notes",
        ):
            if params.get(src) is not None:
                body[src] = params[src]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_document requires at least one updatable field",
            )
        resp = http.request(
            "PATCH", f"/update/{_path_id(doc_id)}/", json=body, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"document": payload}

    def _delete_document(self, params: dict, credentials: dict) -> dict:
        doc_id = _required(params, "id")
        http, headers = self._http_v3(credentials)
        resp = http.request("DELETE", f"/delete/{_path_id(doc_id)}/", headers=headers)
        return {"ok": 200 <= resp.status_code < 300}

    def _list_document_tags(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http_v3(credentials)
        query: dict[str, str] = {}
        if params.get("page_cursor"):
            query["pageCursor"] = str(params["page_cursor"])
        payload = http.get_json("/tags/", params=query or None, headers=headers) or {}
        return {
            "count": payload.get("count"),
            "nextPageCursor": payload.get("nextPageCursor"),
            "results": payload.get("results", []),
        }

    def _bulk_update_documents(self, params: dict, credentials: dict) -> dict:
        updates = _required(params, "updates")
        if not isinstance(updates, list) or not updates:
            raise ExecutionError(BAD_REQUEST, "updates must be a non-empty list")
        if len(updates) > 50:
            raise ExecutionError(BAD_REQUEST, "updates list capped at 50 per call")
        cleaned: list[dict] = []
        for item in updates:
            if not isinstance(item, dict) or not item.get("id"):
                raise ExecutionError(BAD_REQUEST, "each update requires an id")
            entry = {
                k: v
                for k, v in item.items()
                if k in _BULK_UPDATE_FIELDS and v is not None
            }
            if len(entry) < 2:
                raise ExecutionError(
                    BAD_REQUEST,
                    f"update for {item['id']} has no updatable fields",
                )
            cleaned.append(entry)
        http, headers = self._http_v3(credentials)
        resp = http.request(
            "PATCH", "/bulk_update/", json={"updates": cleaned}, headers=headers
        )
        payload = resp.json() if resp.content else {}
        results = payload.get("results", []) if isinstance(payload, dict) else []
        return {
            "status": resp.status_code,
            "all_succeeded": resp.status_code == 200
            and all(r.get("success", True) for r in results),
            "results": results,
        }

    # -- Internals ----------------------------------------------------------

    def _build_list_documents_query(self, params: dict) -> dict[str, Any]:
        query: dict[str, Any] = {}
        if params.get("id"):
            query["id"] = str(params["id"])
        if params.get("updated_after"):
            query["updatedAfter"] = str(params["updated_after"])
        if params.get("location"):
            query["location"] = str(params["location"])
        if params.get("category"):
            query["category"] = str(params["category"])
        tags: list[str] = []
        if params.get("tag"):
            tags.append(str(params["tag"]))
        extra = params.get("tags")
        if extra:
            if not isinstance(extra, list):
                raise ExecutionError(BAD_REQUEST, "tags must be a list of tag keys")
            tags.extend(str(t) for t in extra if t not in (None, ""))
        if len(tags) > 5:
            raise ExecutionError(BAD_REQUEST, "Reader accepts at most 5 tag filters")
        if params.get("untagged"):
            if tags:
                raise ExecutionError(
                    BAD_REQUEST, "untagged cannot be combined with tag filters"
                )
            query["tag"] = ""
        elif len(tags) == 1:
            query["tag"] = tags[0]
        elif tags:
            query["tag"] = tags
        if params.get("limit") is not None:
            query["limit"] = str(_clamp(params["limit"], 1, 100))
        if params.get("with_html_content"):
            query["withHtmlContent"] = "true"
        if params.get("with_raw_source_url"):
            query["withRawSourceUrl"] = "true"
        if params.get("page_cursor"):
            query["pageCursor"] = str(params["page_cursor"])
        return query


# ---- Module helpers ---------------------------------------------------------

_SAVE_DOCUMENT_FIELDS = frozenset(
    {
        "url",
        "html",
        "should_clean_html",
        "title",
        "author",
        "image_url",
        "location",
        "category",
        "tags",
        "notes",
        "summary",
        "published_date",
        "language",
        "parent_id",
        "content",
    }
)
_SAVE_HIGHLIGHT_FIELDS = frozenset(
    {"category", "content", "notes", "parent_id", "tags"}
)

_BULK_UPDATE_FIELDS = frozenset(
    {
        "id",
        "title",
        "author",
        "summary",
        "language",
        "published_date",
        "image_url",
        "seen",
        "location",
        "category",
        "tags",
        "notes",
    }
)


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _paginate_v2(payload: dict, results_key: str) -> dict:
    return {
        "count": payload.get("count"),
        "next": payload.get("next"),
        "previous": payload.get("previous"),
        "results": payload.get(results_key, []),
    }


def _int_id(params: dict, name: str) -> int:
    value = _required(params, name)
    if isinstance(value, bool) or (isinstance(value, float) and not value.is_integer()):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _path_id(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid document id: {text}")
    return quote(text, safe="")


def _v2_page_query(params: dict) -> dict[str, str]:
    query: dict[str, str] = {}
    if params.get("page_size") is not None:
        query["page_size"] = str(_clamp(params["page_size"], 1, 1000))
    if params.get("page") is not None:
        query["page"] = str(_clamp(params["page"], 1, 10_000_000))
    return query


def _highlight_tag_path(params: dict) -> str:
    highlight_id = _int_id(params, "highlight_id")
    tag_id = _int_id(params, "tag_id")
    return f"/highlights/{highlight_id}/tags/{tag_id}/"


def _book_tag_path(params: dict) -> str:
    book_id = _int_id(params, "book_id")
    tag_id = _int_id(params, "tag_id")
    return f"/books/{book_id}/tags/{tag_id}/"
