"""Google Docs (v1) provider adapter — pure business logic.

Capability map:
    google_docs.get_token_info      -> GET oauth2.googleapis.com/tokeninfo
    google_docs.create_document     -> POST /v1/documents
    google_docs.get_document        -> GET /v1/documents/{id}
    google_docs.get_text            -> GET /v1/documents/{id} (extracts plain text)
    google_docs.append_text         -> POST /v1/documents/{id}:batchUpdate (insert at end)
    google_docs.replace_text        -> POST /v1/documents/{id}:batchUpdate (replaceAllText)
    google_docs.batch_update        -> POST /v1/documents/{id}:batchUpdate (raw requests)
    google_docs.list_*              -> GET /v1/documents/{id} (shaped views of tabs,
                                       comments, suggestions, named ranges,
                                       segments, objects, dropdown definitions)
    every other write capability    -> POST /v1/documents/{id}:batchUpdate with one
                                       typed request built by _REQUEST_BUILDERS

Notes:
    - The Docs API exposes only the document model (paragraphs, runs, tables,
      images, headers, etc.). File-level operations (create/move/share/delete)
      go through the Drive connector.
    - ``batchUpdate`` is the universal write path. Each entry in ``requests``
      is one mutation (insertText, replaceAllText, deleteContentRange, etc.).
    - Document indexes are 1-based and shift after each insert/delete; that's
      why batchUpdate request order matters. Helper capabilities here cover
      the common cases without callers needing to manage indexes manually.
"""

import os
import re
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    probe_verify,
)
from constellation_connector.google import build_oauth_client

DOCS_BASE = "https://docs.googleapis.com/v1"
TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
_DOCUMENT_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class GoogleDocsAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("GOOGLE_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("GOOGLE_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=DOCS_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "google_docs.get_token_info", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "google_docs.get_token_info": self._get_token_info,
            "google_docs.create_document": self._create_document,
            "google_docs.get_document": self._get_document,
            "google_docs.get_text": self._get_text,
            "google_docs.append_text": self._append_text,
            "google_docs.replace_text": self._replace_text,
            "google_docs.batch_update": self._batch_update,
            "google_docs.list_tabs": self._list_tabs,
            "google_docs.list_comments": self._list_comments,
            "google_docs.list_suggestions": self._list_suggestions,
            "google_docs.list_named_ranges": self._list_named_ranges,
            "google_docs.list_segments": self._list_segments,
            "google_docs.list_objects": self._list_objects,
            "google_docs.list_dropdown_definitions": self._list_dropdown_definitions,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        builder = _REQUEST_BUILDERS.get(capability)
        if builder:
            return self._run_request(builder(params), params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        http = self._http_factory()
        return http, oauth.auth_header()

    # -- Reads ----------------------------------------------------------------

    def _get_token_info(self, params: dict, credentials: dict) -> dict:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        access_token = oauth.get_valid_token().access_token
        http = self._http_factory()
        try:
            info = http.get_json(TOKENINFO_URL, params={"access_token": access_token})
        except ExecutionError as e:
            if e.code == BAD_REQUEST:
                raise ExecutionError(INVALID_TOKEN, e.message) from e
            raise
        return {
            "audience": info.get("aud"),
            "scopes": (info.get("scope") or "").split(),
            "expires_in": info.get("expires_in"),
        }

    def _create_document(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        http, auth = self._http(credentials)
        resp = http.post(
            "/documents",
            json={"title": title},
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return _strip_document_meta(resp)

    def _get_document(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        query = _get_document_query(params)
        http, auth = self._http(credentials)
        kwargs = {"params": query} if query else {}
        resp = http.get_json(f"/documents/{document_id}", headers=auth, **kwargs)
        return {"document": resp}

    def _get_text(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        http, auth = self._http(credentials)
        tab_id = params.get("tab_id")
        if tab_id:
            doc = self._fetch_with_tabs(http, auth, document_id)
            source = _document_tab(doc, tab_id)
        else:
            doc = http.get_json(f"/documents/{document_id}", headers=auth)
            source = doc
        return {
            "document_id": doc.get("documentId"),
            "title": doc.get("title"),
            "text": _extract_text(source),
            "revision_id": doc.get("revisionId"),
        }

    def _fetch_with_tabs(
        self, http: HTTPClient, auth: dict, document_id: str, **extra: str
    ) -> dict:
        return http.get_json(
            f"/documents/{document_id}",
            headers=auth,
            params={"includeTabsContent": "true", **extra},
        )

    def _fetch_tab(self, params: dict, credentials: dict) -> tuple[dict, dict]:
        document_id = _document_id(params)
        http, auth = self._http(credentials)
        doc = self._fetch_with_tabs(http, auth, document_id)
        return doc, _document_tab(doc, params.get("tab_id"))

    def _list_tabs(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        http, auth = self._http(credentials)
        doc = self._fetch_with_tabs(http, auth, document_id)
        return {
            "document_id": doc.get("documentId"),
            "tabs": [_shape_tab(t) for t in _walk_tabs(doc.get("tabs") or [])],
        }

    def _fetch_threads(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        http, auth = self._http(credentials)
        return self._fetch_with_tabs(
            http,
            auth,
            document_id,
            commentsViewMode="COMMENTS_VIEW_MODE_INCLUDED",
            suggestionsViewMode="SUGGESTIONS_INLINE",
        )

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        doc = self._fetch_threads(params, credentials)
        return {
            "document_id": doc.get("documentId"),
            "comments": doc.get("comments") or [],
        }

    def _list_suggestions(self, params: dict, credentials: dict) -> dict:
        doc = self._fetch_threads(params, credentials)
        return {
            "document_id": doc.get("documentId"),
            "suggestions": doc.get("suggestions") or [],
        }

    def _list_named_ranges(self, params: dict, credentials: dict) -> dict:
        doc, tab = self._fetch_tab(params, credentials)
        ranges = []
        for group in (tab.get("namedRanges") or {}).values():
            for nr in group.get("namedRanges") or []:
                ranges.append(
                    {
                        "named_range_id": nr.get("namedRangeId"),
                        "name": nr.get("name") or group.get("name"),
                        "ranges": nr.get("ranges") or [],
                    }
                )
        return {"document_id": doc.get("documentId"), "named_ranges": ranges}

    def _list_segments(self, params: dict, credentials: dict) -> dict:
        doc, tab = self._fetch_tab(params, credentials)
        style = tab.get("documentStyle") or {}
        return {
            "document_id": doc.get("documentId"),
            "headers": [{"header_id": k} for k in tab.get("headers") or {}],
            "footers": [{"footer_id": k} for k in tab.get("footers") or {}],
            "footnotes": [{"footnote_id": k} for k in tab.get("footnotes") or {}],
            "default_header_id": style.get("defaultHeaderId"),
            "default_footer_id": style.get("defaultFooterId"),
        }

    def _list_objects(self, params: dict, credentials: dict) -> dict:
        doc, tab = self._fetch_tab(params, credentials)
        objects = []
        for kind, key, props_key in (
            ("inline", "inlineObjects", "inlineObjectProperties"),
            ("positioned", "positionedObjects", "positionedObjectProperties"),
        ):
            for object_id, obj in (tab.get(key) or {}).items():
                embedded = (obj.get(props_key) or {}).get("embeddedObject") or {}
                image = embedded.get("imageProperties") or {}
                objects.append(
                    {
                        "object_id": object_id,
                        "kind": kind,
                        "title": embedded.get("title"),
                        "description": embedded.get("description"),
                        "is_image": "imageProperties" in embedded,
                        "source_uri": image.get("sourceUri"),
                        "size": embedded.get("size"),
                    }
                )
        return {
            "document_id": doc.get("documentId"),
            "objects": objects,
            "positioned_objects": [o for o in objects if o["kind"] == "positioned"],
            "images": [o for o in objects if o["is_image"]],
        }

    def _list_dropdown_definitions(self, params: dict, credentials: dict) -> dict:
        doc, tab = self._fetch_tab(params, credentials)
        definitions = []
        for def_id, definition in (tab.get("dropdownDefinitions") or {}).items():
            props = definition.get("dropdownDefinitionProperties") or {}
            definitions.append(
                {
                    "dropdown_definition_id": definition.get("dropdownDefinitionId")
                    or def_id,
                    "title": props.get("title"),
                    "options": [
                        {
                            "option_id": o.get("optionId"),
                            "display_value": o.get("displayValue"),
                        }
                        for o in props.get("options") or []
                    ],
                }
            )
        return {
            "document_id": doc.get("documentId"),
            "dropdown_definitions": definitions,
        }

    # -- Writes ---------------------------------------------------------------

    def _append_text(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        text = _required(params, "text")
        http, auth = self._http(credentials)

        # We must look up the document length to insert at the end. Docs API
        # uses 1-based indexes and the body's last segment indicates the end.
        doc = http.get_json(f"/documents/{document_id}", headers=auth)
        end = _document_end_index(doc)
        if not text.endswith("\n") and params.get("ensure_trailing_newline", True):
            text += "\n"

        request_body = {
            "requests": [{"insertText": {"location": {"index": end}, "text": text}}]
        }
        resp = http.post(
            f"/documents/{document_id}:batchUpdate",
            json=request_body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {
            "document_id": resp.get("documentId"),
            "replies": resp.get("replies", []),
            "write_revision_id": resp.get("writeControl", {}).get("requiredRevisionId"),
        }

    def _replace_text(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        find = _required(params, "find")
        replace = params.get("replace", "")
        match_case = bool(params.get("match_case", False))
        http, auth = self._http(credentials)

        replace_all = {
            "containsText": {"text": find, "matchCase": match_case},
            "replaceText": replace,
        }
        if params.get("tab_ids"):
            replace_all["tabsCriteria"] = {"tabIds": list(params["tab_ids"])}
        body = {"requests": [{"replaceAllText": replace_all}]}
        resp = http.post(
            f"/documents/{document_id}:batchUpdate",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        replies = resp.get("replies", [])
        occurrences = (
            (replies[0] or {}).get("replaceAllText", {}).get("occurrencesChanged", 0)
            if replies
            else 0
        )
        return {
            "document_id": resp.get("documentId"),
            "occurrences_changed": occurrences,
        }

    def _batch_update(self, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        requests = params.get("requests")
        if not requests or not isinstance(requests, list):
            raise ExecutionError(
                BAD_REQUEST,
                "requests must be a non-empty list of batchUpdate request objects",
            )
        http, auth = self._http(credentials)
        body = {"requests": requests}
        if params.get("write_control"):
            body["writeControl"] = params["write_control"]
        resp = http.post(
            f"/documents/{document_id}:batchUpdate",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {
            "document_id": resp.get("documentId"),
            "replies": resp.get("replies", []),
            "write_revision_id": resp.get("writeControl", {}).get("requiredRevisionId"),
        }

    def _run_request(self, request: dict, params: dict, credentials: dict) -> dict:
        document_id = _document_id(params)
        http, auth = self._http(credentials)
        body: dict = {"requests": [request]}
        if params.get("required_revision_id"):
            body["writeControl"] = {
                "requiredRevisionId": params["required_revision_id"]
            }
        resp = http.post(
            f"/documents/{document_id}:batchUpdate",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        replies = resp.get("replies") or []
        return {
            "document_id": resp.get("documentId"),
            "reply": (replies[0] or {}) if replies else {},
            "write_revision_id": resp.get("writeControl", {}).get("requiredRevisionId"),
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _strip_document_meta(doc: dict) -> dict:
    return {
        "document_id": doc.get("documentId"),
        "title": doc.get("title"),
        "revision_id": doc.get("revisionId"),
    }


def _document_end_index(doc: dict) -> int:
    """Find the insertion index just before the implicit trailing newline.

    Google Docs always has a trailing structural newline at index N. Inserting
    at N would error; we use N-1 (or 1 for an empty doc).
    """
    body = doc.get("body") or {}
    content = body.get("content") or []
    end = 1
    for el in content:
        if "endIndex" in el:
            end = el["endIndex"]
    return max(1, end - 1)


def _extract_text(doc: dict) -> str:
    """Walk the document model and extract all plain text content."""
    out: list[str] = []
    for element in (doc.get("body") or {}).get("content", []):
        if "paragraph" in element:
            for run in element["paragraph"].get("elements", []):
                tr = run.get("textRun")
                if tr and "content" in tr:
                    out.append(tr["content"])
        elif "table" in element:
            for row in element["table"].get("tableRows", []):
                for cell in row.get("tableCells", []):
                    for inner in cell.get("content", []):
                        if "paragraph" in inner:
                            for run in inner["paragraph"].get("elements", []):
                                tr = run.get("textRun")
                                if tr and "content" in tr:
                                    out.append(tr["content"])
    return "".join(out)


def _document_id(params: dict) -> str:
    document_id = _required(params, "document_id")
    if not isinstance(document_id, str) or not _DOCUMENT_ID_RE.match(document_id):
        raise ExecutionError(BAD_REQUEST, "document_id has invalid characters")
    return document_id


def _bool_param(value: Any) -> str:
    return "true" if value else "false"


_PREVIEW_SUGGESTION_MODES = {
    "PREVIEW_WITHOUT_SUGGESTIONS",
    "PREVIEW_SUGGESTIONS_ACCEPTED",
}


def _get_document_query(params: dict) -> dict:
    query = {}
    include_tabs = params.get("include_tabs_content")
    suggestions = params.get("suggestions_view_mode")
    comments = params.get("comments_view_mode")
    if comments:
        if include_tabs is False:
            raise ExecutionError(
                BAD_REQUEST, "comments_view_mode needs include_tabs_content true"
            )
        include_tabs = True
        if comments == "COMMENTS_VIEW_MODE_INCLUDED":
            if suggestions not in (None, "", "SUGGESTIONS_INLINE"):
                raise ExecutionError(
                    BAD_REQUEST,
                    "COMMENTS_VIEW_MODE_INCLUDED needs suggestions_view_mode "
                    "SUGGESTIONS_INLINE",
                )
            suggestions = "SUGGESTIONS_INLINE"
        elif (
            comments == "COMMENTS_VIEW_MODE_DEFAULT_FOR_CURRENT_ACCESS"
            and suggestions in _PREVIEW_SUGGESTION_MODES
        ):
            raise ExecutionError(
                BAD_REQUEST,
                f"{comments} cannot be combined with suggestions_view_mode "
                f"{suggestions}",
            )
    if include_tabs is not None:
        query["includeTabsContent"] = _bool_param(include_tabs)
    if suggestions:
        query["suggestionsViewMode"] = suggestions
    if comments:
        query["commentsViewMode"] = comments
    return query


def _walk_tabs(tabs: list[dict]):
    for tab in tabs:
        yield tab
        yield from _walk_tabs(tab.get("childTabs") or [])


def _shape_tab(tab: dict) -> dict:
    props = tab.get("tabProperties") or {}
    return {
        "tab_id": props.get("tabId"),
        "title": props.get("title"),
        "parent_tab_id": props.get("parentTabId"),
        "index": props.get("index"),
        "nesting_level": props.get("nestingLevel", 0),
        "icon_emoji": props.get("iconEmoji"),
    }


def _document_tab(doc: dict, tab_id: Optional[str]) -> dict:
    tabs = list(_walk_tabs(doc.get("tabs") or []))
    if not tabs:
        return doc
    if not tab_id:
        return tabs[0].get("documentTab") or {}
    for tab in tabs:
        if (tab.get("tabProperties") or {}).get("tabId") == tab_id:
            return tab.get("documentTab") or {}
    raise ExecutionError(NOT_FOUND, f"tab not found: {tab_id}")


# ---- batchUpdate request builders ------------------------------------------


def _int(params: dict, name: str, minimum: int = 0) -> int:
    value = _required(params, name)
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer >= {minimum}")
    return value


def _segment(params: dict, segment: bool = True) -> dict:
    out = {}
    if segment and params.get("segment_id"):
        out["segmentId"] = params["segment_id"]
    if params.get("tab_id"):
        out["tabId"] = params["tab_id"]
    return out


def _insert_target(params: dict, segment: bool = True) -> dict:
    if params.get("index") is not None:
        return {
            "location": {"index": _int(params, "index"), **_segment(params, segment)}
        }
    return {"endOfSegmentLocation": _segment(params, segment)}


def _range(params: dict, segment: bool = True) -> dict:
    start = _int(params, "start_index")
    end = _int(params, "end_index")
    if end <= start:
        raise ExecutionError(BAD_REQUEST, "end_index must be greater than start_index")
    return {"startIndex": start, "endIndex": end, **_segment(params, segment)}


def _table_start(params: dict) -> dict:
    return {"index": _int(params, "table_start_index"), **_segment(params)}


def _cell_location(params: dict) -> dict:
    return {
        "tableStartLocation": _table_start(params),
        "rowIndex": _int(params, "row_index") if "row_index" in params else 0,
        "columnIndex": _int(params, "column_index") if "column_index" in params else 0,
    }


def _table_range(params: dict) -> dict:
    return {
        "tableCellLocation": _cell_location(params),
        "rowSpan": _int(params, "row_span", minimum=1),
        "columnSpan": _int(params, "column_span", minimum=1),
    }


def _style(params: dict, name: str) -> dict:
    style = _required(params, name)
    if not isinstance(style, dict) or not style:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty object")
    return style


def _fields(params: dict, *styles: dict) -> str:
    if params.get("fields"):
        return params["fields"]
    keys = [k for style in styles for k in style]
    if not keys:
        raise ExecutionError(BAD_REQUEST, "nothing to update")
    return ",".join(keys)


def _styled(params: dict, request_key: str, style_key: str, api_key: str) -> dict:
    style = _style(params, style_key)
    return {
        request_key: {
            "range": _range(params),
            api_key: style,
            "fields": _fields(params, style),
        }
    }


def _one_of(params: dict, *names: str) -> tuple[str, Any]:
    present = [n for n in names if params.get(n) not in (None, "")]
    if len(present) != 1:
        raise ExecutionError(BAD_REQUEST, f"provide exactly one of: {', '.join(names)}")
    return present[0], params[present[0]]


def _thread_ref(params: dict) -> dict:
    name, value = _one_of(params, "comment_id", "suggestion_id")
    return {"commentId" if name == "comment_id" else "suggestionId": value}


def _tabs_criteria(params: dict) -> dict:
    return (
        {"tabsCriteria": {"tabIds": [params["tab_id"]]}} if params.get("tab_id") else {}
    )


def _tab_id_only(params: dict) -> dict:
    return {"tabId": params["tab_id"]} if params.get("tab_id") else {}


def _pt(value: Any) -> dict:
    return {"magnitude": value, "unit": "PT"}


def _build_insert_text(params: dict) -> dict:
    return {"insertText": {"text": _required(params, "text"), **_insert_target(params)}}


def _build_delete_content_range(params: dict) -> dict:
    return {"deleteContentRange": {"range": _range(params)}}


def _build_update_text_style(params: dict) -> dict:
    return _styled(params, "updateTextStyle", "text_style", "textStyle")


def _build_update_paragraph_style(params: dict) -> dict:
    return _styled(params, "updateParagraphStyle", "paragraph_style", "paragraphStyle")


def _build_create_paragraph_bullets(params: dict) -> dict:
    return {
        "createParagraphBullets": {
            "range": _range(params),
            "bulletPreset": params.get("bullet_preset") or "BULLET_DISC_CIRCLE_SQUARE",
        }
    }


def _build_delete_paragraph_bullets(params: dict) -> dict:
    return {"deleteParagraphBullets": {"range": _range(params)}}


def _build_create_named_range(params: dict) -> dict:
    return {
        "createNamedRange": {"name": _required(params, "name"), "range": _range(params)}
    }


def _build_delete_named_range(params: dict) -> dict:
    name, value = _one_of(params, "named_range_id", "name")
    key = "namedRangeId" if name == "named_range_id" else "name"
    return {"deleteNamedRange": {key: value, **_tabs_criteria(params)}}


def _build_replace_named_range_content(params: dict) -> dict:
    name, value = _one_of(params, "named_range_id", "named_range_name")
    key = "namedRangeId" if name == "named_range_id" else "namedRangeName"
    return {
        "replaceNamedRangeContent": {
            key: value,
            "text": _required(params, "text"),
            **_tabs_criteria(params),
        }
    }


def _build_insert_inline_image(params: dict) -> dict:
    request: dict = {"uri": _required(params, "uri"), **_insert_target(params)}
    size = {}
    if params.get("width_pt") is not None:
        size["width"] = _pt(params["width_pt"])
    if params.get("height_pt") is not None:
        size["height"] = _pt(params["height_pt"])
    if size:
        request["objectSize"] = size
    return {"insertInlineImage": request}


def _build_replace_image(params: dict) -> dict:
    return {
        "replaceImage": {
            "imageObjectId": _required(params, "image_object_id"),
            "uri": _required(params, "uri"),
            "imageReplaceMethod": "CENTER_CROP",
            **_tab_id_only(params),
        }
    }


def _build_delete_positioned_object(params: dict) -> dict:
    return {
        "deletePositionedObject": {
            "objectId": _required(params, "object_id"),
            **_tab_id_only(params),
        }
    }


def _build_insert_table(params: dict) -> dict:
    return {
        "insertTable": {
            "rows": _int(params, "rows", minimum=1),
            "columns": _int(params, "columns", minimum=1),
            **_insert_target(params),
        }
    }


def _build_insert_table_row(params: dict) -> dict:
    return {
        "insertTableRow": {
            "tableCellLocation": _cell_location(params),
            "insertBelow": bool(params.get("insert_below", True)),
        }
    }


def _build_insert_table_column(params: dict) -> dict:
    return {
        "insertTableColumn": {
            "tableCellLocation": _cell_location(params),
            "insertRight": bool(params.get("insert_right", True)),
        }
    }


def _build_delete_table_row(params: dict) -> dict:
    return {"deleteTableRow": {"tableCellLocation": _cell_location(params)}}


def _build_delete_table_column(params: dict) -> dict:
    return {"deleteTableColumn": {"tableCellLocation": _cell_location(params)}}


def _build_update_table_column_properties(params: dict) -> dict:
    props = _style(params, "table_column_properties")
    return {
        "updateTableColumnProperties": {
            "tableStartLocation": _table_start(params),
            "columnIndices": list(params.get("column_indices") or []),
            "tableColumnProperties": props,
            "fields": _fields(params, props),
        }
    }


def _build_update_table_cell_style(params: dict) -> dict:
    style = _style(params, "table_cell_style")
    request: dict = {"tableCellStyle": style, "fields": _fields(params, style)}
    if params.get("row_span") or params.get("column_span"):
        request["tableRange"] = _table_range(params)
    else:
        request["tableStartLocation"] = _table_start(params)
    return {"updateTableCellStyle": request}


def _build_update_table_row_style(params: dict) -> dict:
    style = _style(params, "table_row_style")
    return {
        "updateTableRowStyle": {
            "tableStartLocation": _table_start(params),
            "rowIndices": list(params.get("row_indices") or []),
            "tableRowStyle": style,
            "fields": _fields(params, style),
        }
    }


def _build_merge_table_cells(params: dict) -> dict:
    return {"mergeTableCells": {"tableRange": _table_range(params)}}


def _build_unmerge_table_cells(params: dict) -> dict:
    return {"unmergeTableCells": {"tableRange": _table_range(params)}}


def _build_pin_table_header_rows(params: dict) -> dict:
    return {
        "pinTableHeaderRows": {
            "tableStartLocation": _table_start(params),
            "pinnedHeaderRowsCount": _int(params, "pinned_header_rows_count"),
        }
    }


def _build_insert_page_break(params: dict) -> dict:
    return {"insertPageBreak": _insert_target(params, segment=False)}


def _build_insert_section_break(params: dict) -> dict:
    return {
        "insertSectionBreak": {
            "sectionType": params.get("section_type") or "NEXT_PAGE",
            **_insert_target(params, segment=False),
        }
    }


def _build_update_section_style(params: dict) -> dict:
    style = _style(params, "section_style")
    return {
        "updateSectionStyle": {
            "range": _range(params, segment=False),
            "sectionStyle": style,
            "fields": _fields(params, style),
        }
    }


def _build_update_document_style(params: dict) -> dict:
    style = _style(params, "document_style")
    return {
        "updateDocumentStyle": {
            "documentStyle": style,
            "fields": _fields(params, style),
            **_tab_id_only(params),
        }
    }


def _build_update_named_style(params: dict) -> dict:
    named_style: dict = {"namedStyleType": _required(params, "named_style_type")}
    for param, key in (
        ("text_style", "textStyle"),
        ("paragraph_style", "paragraphStyle"),
    ):
        if params.get(param):
            named_style[key] = params[param]
    if params.get("fields"):
        fields = params["fields"]
    else:
        paths = [
            path
            for key in ("textStyle", "paragraphStyle")
            if named_style.get(key)
            for path in (key, *(f"{key}.{field}" for field in named_style[key]))
        ]
        if not paths:
            raise ExecutionError(BAD_REQUEST, "provide text_style or paragraph_style")
        fields = ",".join(["namedStyleType", *paths])
    return {
        "updateNamedStyle": {
            "namedStyle": named_style,
            "fields": fields,
            **_tab_id_only(params),
        }
    }


def _build_header_footer(params: dict, request_key: str) -> dict:
    request: dict = {"type": "DEFAULT"}
    if params.get("section_break_index") is not None:
        request["sectionBreakLocation"] = {
            "index": _int(params, "section_break_index"),
            **_segment(params, segment=False),
        }
    elif params.get("tab_id"):
        request["sectionBreakLocation"] = {"index": 0, "tabId": params["tab_id"]}
    return {request_key: request}


def _build_create_header(params: dict) -> dict:
    return _build_header_footer(params, "createHeader")


def _build_create_footer(params: dict) -> dict:
    return _build_header_footer(params, "createFooter")


def _build_delete_header(params: dict) -> dict:
    return {
        "deleteHeader": {
            "headerId": _required(params, "header_id"),
            **_tab_id_only(params),
        }
    }


def _build_delete_footer(params: dict) -> dict:
    return {
        "deleteFooter": {
            "footerId": _required(params, "footer_id"),
            **_tab_id_only(params),
        }
    }


def _build_create_footnote(params: dict) -> dict:
    return {"createFootnote": _insert_target(params, segment=False)}


def _tab_properties(params: dict, *names: str) -> dict:
    mapping = {
        "title": "title",
        "parent_tab_id": "parentTabId",
        "index": "index",
        "icon_emoji": "iconEmoji",
    }
    return {mapping[n]: params[n] for n in names if params.get(n) not in (None, "")}


def _build_add_tab(params: dict) -> dict:
    props = _tab_properties(params, "title", "parent_tab_id", "index", "icon_emoji")
    return {"addDocumentTab": {"tabProperties": props}}


def _build_delete_tab(params: dict) -> dict:
    return {"deleteTab": {"tabId": _required(params, "tab_id")}}


def _build_update_tab_properties(params: dict) -> dict:
    tab_id = _required(params, "tab_id")
    props = _tab_properties(params, "title", "parent_tab_id", "index", "icon_emoji")
    if not props:
        raise ExecutionError(BAD_REQUEST, "nothing to update")
    return {
        "updateDocumentTabProperties": {
            "tabProperties": {"tabId": tab_id, **props},
            "fields": ",".join(props),
        }
    }


def _build_insert_person(params: dict) -> dict:
    person = {"email": _required(params, "email")}
    if params.get("name"):
        person["name"] = params["name"]
    return {"insertPerson": {"personProperties": person, **_insert_target(params)}}


def _build_insert_rich_link(params: dict) -> dict:
    return {
        "insertRichLink": {
            "richLinkProperties": {"uri": _required(params, "uri")},
            **_insert_target(params),
        }
    }


def _build_insert_date(params: dict) -> dict:
    props = {"timestamp": _required(params, "timestamp")}
    for param, key in (
        ("time_zone_id", "timeZoneId"),
        ("locale", "locale"),
        ("date_format", "dateFormat"),
        ("time_format", "timeFormat"),
    ):
        if params.get(param):
            props[key] = params[param]
    return {"insertDate": {"dateElementProperties": props, **_insert_target(params)}}


def _build_insert_comment(params: dict) -> dict:
    request = {"content": _required(params, "content"), "range": _range(params)}
    if params.get("assignee_email"):
        request["assigneeEmailAddress"] = params["assignee_email"]
    return {"insertComment": request}


def _build_reply_to_comment(params: dict) -> dict:
    post: dict = {}
    action = params.get("comment_action")
    if action:
        post["commentAction"] = action
    if params.get("content"):
        post["content"] = params["content"]
    elif not action:
        raise ExecutionError(
            BAD_REQUEST, "content is required unless resolving or reopening"
        )
    if params.get("assignee_email"):
        post["assigneeEmail"] = params["assignee_email"]
    return {"addCommentReply": {"post": post, **_thread_ref(params)}}


def _build_update_comment_post(params: dict) -> dict:
    return {
        "updateCommentPost": {
            "postId": _required(params, "post_id"),
            "content": _required(params, "content"),
            **_thread_ref(params),
        }
    }


def _build_delete_comment(params: dict) -> dict:
    return {"deleteComment": {"commentId": _required(params, "comment_id")}}


def _build_delete_comment_reply(params: dict) -> dict:
    return {
        "deleteCommentReply": {
            "postId": _required(params, "post_id"),
            **_thread_ref(params),
        }
    }


def _build_suggestion(request_key: str):
    def build(params: dict) -> dict:
        return {request_key: {"suggestionId": _required(params, "suggestion_id")}}

    return build


def _dropdown_options(params: dict) -> list[dict]:
    options = params.get("options")
    if not isinstance(options, list) or not 2 <= len(options) <= 50:
        raise ExecutionError(BAD_REQUEST, "options must be a list of 2 to 50 options")
    out = []
    for option in options:
        if not isinstance(option, dict) or not option.get("display_value"):
            raise ExecutionError(BAD_REQUEST, "each option needs a display_value")
        shaped = {"displayValue": option["display_value"]}
        if option.get("option_id"):
            shaped["optionId"] = option["option_id"]
        out.append(shaped)
    return out


def _build_create_dropdown_definition(params: dict) -> dict:
    props: dict = {"options": _dropdown_options(params)}
    if params.get("title"):
        props["title"] = params["title"]
    return {
        "createDropdownDefinition": {
            "dropdownDefinition": {"dropdownDefinitionProperties": props},
            **_tab_id_only(params),
        }
    }


def _build_update_dropdown_definition(params: dict) -> dict:
    props: dict = {}
    if params.get("title") is not None:
        props["title"] = params["title"]
    if params.get("options") is not None:
        props["options"] = _dropdown_options(params)
    if not props:
        raise ExecutionError(BAD_REQUEST, "provide title or options")
    request: dict = {
        "dropdownDefinitionId": _required(params, "dropdown_definition_id"),
        "dropdownDefinitionProperties": props,
        "fields": ",".join(props),
        **_tab_id_only(params),
    }
    if params.get("selected_option_id_replacements"):
        request["selectedOptionIdReplacements"] = params[
            "selected_option_id_replacements"
        ]
    return {"updateDropdownDefinitionProperties": request}


def _build_delete_dropdown_definition(params: dict) -> dict:
    return {
        "deleteDropdownDefinition": {
            "dropdownDefinitionId": _required(params, "dropdown_definition_id"),
            **_tab_id_only(params),
        }
    }


def _build_insert_dropdown(params: dict) -> dict:
    request: dict = {
        "dropdownDefinitionId": _required(params, "dropdown_definition_id"),
        **_insert_target(params),
    }
    if params.get("selected_option_id"):
        request["selectedOptionId"] = params["selected_option_id"]
    return {"insertDropdown": request}


def _build_update_dropdown(params: dict) -> dict:
    return {
        "updateDropdownProperties": {
            "dropdownId": _required(params, "dropdown_id"),
            "dropdownProperties": {
                "selectedOptionId": _required(params, "selected_option_id")
            },
            "fields": "selectedOptionId",
            **_tab_id_only(params),
        }
    }


_REQUEST_BUILDERS = {
    "google_docs.insert_text": _build_insert_text,
    "google_docs.delete_content_range": _build_delete_content_range,
    "google_docs.update_text_style": _build_update_text_style,
    "google_docs.update_paragraph_style": _build_update_paragraph_style,
    "google_docs.create_paragraph_bullets": _build_create_paragraph_bullets,
    "google_docs.delete_paragraph_bullets": _build_delete_paragraph_bullets,
    "google_docs.create_named_range": _build_create_named_range,
    "google_docs.delete_named_range": _build_delete_named_range,
    "google_docs.replace_named_range_content": _build_replace_named_range_content,
    "google_docs.insert_inline_image": _build_insert_inline_image,
    "google_docs.replace_image": _build_replace_image,
    "google_docs.delete_positioned_object": _build_delete_positioned_object,
    "google_docs.insert_table": _build_insert_table,
    "google_docs.insert_table_row": _build_insert_table_row,
    "google_docs.insert_table_column": _build_insert_table_column,
    "google_docs.delete_table_row": _build_delete_table_row,
    "google_docs.delete_table_column": _build_delete_table_column,
    "google_docs.update_table_column_properties": _build_update_table_column_properties,
    "google_docs.update_table_cell_style": _build_update_table_cell_style,
    "google_docs.update_table_row_style": _build_update_table_row_style,
    "google_docs.merge_table_cells": _build_merge_table_cells,
    "google_docs.unmerge_table_cells": _build_unmerge_table_cells,
    "google_docs.pin_table_header_rows": _build_pin_table_header_rows,
    "google_docs.insert_page_break": _build_insert_page_break,
    "google_docs.insert_section_break": _build_insert_section_break,
    "google_docs.update_section_style": _build_update_section_style,
    "google_docs.update_document_style": _build_update_document_style,
    "google_docs.update_named_style": _build_update_named_style,
    "google_docs.create_header": _build_create_header,
    "google_docs.create_footer": _build_create_footer,
    "google_docs.delete_header": _build_delete_header,
    "google_docs.delete_footer": _build_delete_footer,
    "google_docs.create_footnote": _build_create_footnote,
    "google_docs.add_tab": _build_add_tab,
    "google_docs.delete_tab": _build_delete_tab,
    "google_docs.update_tab_properties": _build_update_tab_properties,
    "google_docs.insert_person": _build_insert_person,
    "google_docs.insert_rich_link": _build_insert_rich_link,
    "google_docs.insert_date": _build_insert_date,
    "google_docs.insert_comment": _build_insert_comment,
    "google_docs.reply_to_comment": _build_reply_to_comment,
    "google_docs.update_comment_post": _build_update_comment_post,
    "google_docs.delete_comment": _build_delete_comment,
    "google_docs.delete_comment_reply": _build_delete_comment_reply,
    "google_docs.accept_suggestion": _build_suggestion("acceptSuggestion"),
    "google_docs.reject_suggestion": _build_suggestion("rejectSuggestion"),
    "google_docs.delete_suggestion": _build_suggestion("deleteSuggestion"),
    "google_docs.create_dropdown_definition": _build_create_dropdown_definition,
    "google_docs.update_dropdown_definition": _build_update_dropdown_definition,
    "google_docs.delete_dropdown_definition": _build_delete_dropdown_definition,
    "google_docs.insert_dropdown": _build_insert_dropdown,
    "google_docs.update_dropdown": _build_update_dropdown,
}
