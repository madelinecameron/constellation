"""Tests for the Google Docs adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import DOCS_BASE, GoogleDocsAdapter


def _adapter_with(session) -> GoogleDocsAdapter:
    adapter = GoogleDocsAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=DOCS_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "tkn", "expires_in": 3600}


# ---- create / get -----------------------------------------------------------


class TestCreateDocument:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "documentId": "newid",
                        "title": "X",
                        "revisionId": "rev1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.create_document", {"title": "X"}, _credentials()
        )
        assert result == {"document_id": "newid", "title": "X", "revision_id": "rev1"}
        body = session.request.call_args.kwargs["json"]
        assert body == {"title": "X"}


class TestGetDocument:
    def test_returns_full_doc(self):
        body = load_fixture(__file__, "get_document.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.get_document",
            {"document_id": "1abcDOC"},
            _credentials(),
        )
        assert result["document"]["documentId"] == "1abcDOC"
        assert "body" in result["document"]

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_docs.get_document", {"document_id": "x"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND


# ---- get_text ---------------------------------------------------------------


class TestGetText:
    def test_extracts_plain_text(self):
        body = load_fixture(__file__, "get_document.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.get_text",
            {"document_id": "1abcDOC"},
            _credentials(),
        )
        assert result["title"] == "Roadmap"
        assert result["text"].startswith("Q4 Roadmap")
        assert "Hire two engineers" in result["text"]
        assert result["revision_id"] == "ALm37BX..."

    def test_extracts_table_text(self):
        # A doc with a single 1x1 table containing one paragraph.
        doc = {
            "documentId": "d",
            "title": "T",
            "revisionId": "r",
            "body": {
                "content": [
                    {
                        "table": {
                            "tableRows": [
                                {
                                    "tableCells": [
                                        {
                                            "content": [
                                                {
                                                    "paragraph": {
                                                        "elements": [
                                                            {
                                                                "textRun": {
                                                                    "content": "cell-text\n"
                                                                }
                                                            }
                                                        ]
                                                    }
                                                }
                                            ]
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
        }
        session = fake_session([FakeResponse(200, json_body=doc)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.get_text", {"document_id": "d"}, _credentials()
        )
        assert "cell-text" in result["text"]


# ---- append_text ------------------------------------------------------------


class TestAppendText:
    def test_inserts_at_end_index(self):
        # First call returns the document; second call is the batchUpdate response.
        body = load_fixture(__file__, "get_document.json")
        session = fake_session(
            [
                FakeResponse(200, json_body=body),
                FakeResponse(
                    200,
                    json_body={
                        "documentId": "1abcDOC",
                        "replies": [{}],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.append_text",
            {"document_id": "1abcDOC", "text": "Add line"},
            _credentials(),
        )
        assert result["document_id"] == "1abcDOC"
        # The fixture's last endIndex is 47; we insert at 47 - 1 = 46.
        update = session.request.call_args_list[1].kwargs["json"]
        assert update == {
            "requests": [
                {"insertText": {"location": {"index": 46}, "text": "Add line\n"}}
            ]
        }

    def test_no_trailing_newline_when_disabled(self):
        body = load_fixture(__file__, "get_document.json")
        session = fake_session(
            [
                FakeResponse(200, json_body=body),
                FakeResponse(200, json_body={"documentId": "x", "replies": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_docs.append_text",
            {
                "document_id": "1abcDOC",
                "text": "no newline",
                "ensure_trailing_newline": False,
            },
            _credentials(),
        )
        update = session.request.call_args_list[1].kwargs["json"]
        assert update["requests"][0]["insertText"]["text"] == "no newline"


# ---- replace_text -----------------------------------------------------------


class TestReplaceText:
    def test_replace_returns_count(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "documentId": "d",
                        "replies": [{"replaceAllText": {"occurrencesChanged": 3}}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.replace_text",
            {"document_id": "d", "find": "foo", "replace": "bar"},
            _credentials(),
        )
        assert result["occurrences_changed"] == 3
        body = session.request.call_args.kwargs["json"]
        req = body["requests"][0]["replaceAllText"]
        assert req["containsText"]["text"] == "foo"
        assert req["containsText"]["matchCase"] is False
        assert req["replaceText"] == "bar"

    def test_no_matches(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"documentId": "d", "replies": [{"replaceAllText": {}}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.replace_text",
            {"document_id": "d", "find": "nope"},
            _credentials(),
        )
        assert result["occurrences_changed"] == 0


# ---- batch_update -----------------------------------------------------------


class TestBatchUpdate:
    def test_passes_through_requests(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"documentId": "d", "replies": [{}, {}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        requests = [
            {"insertText": {"location": {"index": 1}, "text": "Hi"}},
            {
                "updateTextStyle": {
                    "range": {"startIndex": 1, "endIndex": 3},
                    "textStyle": {"bold": True},
                    "fields": "bold",
                }
            },
        ]
        result = adapter.execute(
            "google_docs.batch_update",
            {"document_id": "d", "requests": requests},
            _credentials(),
        )
        assert len(result["replies"]) == 2
        body = session.request.call_args.kwargs["json"]
        assert body["requests"] == requests

    def test_empty_requests(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_docs.batch_update",
                {"document_id": "d", "requests": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_probes_tokeninfo_once(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "aud": "cid",
                        "scope": "https://www.googleapis.com/auth/documents.readonly",
                        "expires_in": "3599",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "google_docs.get_token_info"
        assert session.request.call_count == 1
        args, kwargs = session.request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://oauth2.googleapis.com/tokeninfo"
        assert kwargs["params"] == {"access_token": "tkn"}

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_revoked_token_400_is_invalid_token(self):
        session = fake_session([FakeResponse(400, text="invalid_token")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_token_info_shape(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"aud": "cid", "scope": "a b", "expires_in": "10"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_docs.get_token_info", {}, _credentials())
        assert result == {"audience": "cid", "scopes": ["a", "b"], "expires_in": "10"}

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "google_docs.get_token_info"
        )
        assert not cap.get("destructive")
        assert cap["parameter_schema"].get("required") is None


def test_capabilities_module_loads():
    """Smoke-check capability declarations are well-formed + destructive gate."""
    import json
    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("google_docs.") for i in ids)

    # Raw batch_update keeps its confirm gate. The bounded helpers
    # (append/replace) are not gated; every typed write changes the doc.
    not_destructive = {
        "google_docs.get_token_info",
        "google_docs.create_document",
        "google_docs.get_document",
        "google_docs.get_text",
        "google_docs.append_text",
        "google_docs.replace_text",
    }
    for c in CAPABILITIES:
        cid = c["capability_id"]
        if cid == "google_docs.batch_update":
            assert c.get("destructive") is True
            assert "confirm" in c["parameter_schema"]["required"]
            confirm = c["parameter_schema"]["properties"]["confirm"]
            assert confirm["enum"] == [True, False]
        elif cid in not_destructive or cid.startswith("google_docs.list_"):
            assert c.get("destructive") is not True
        else:
            assert c["effect"] in ("write", "destructive"), cid
            assert c["required_scopes"] == ["https://www.googleapis.com/auth/documents"]

    scoped = {
        cid for opt in CAPABILITIES[0]["scope_options"] for cid in opt["capabilities"]
    }
    assert scoped == set(ids)

    json.dumps(CAPABILITIES)


def test_every_capability_is_routed():
    from adapter import _REQUEST_BUILDERS
    from capabilities import CAPABILITIES

    adapter = _adapter_with(fake_session([]))
    for c in CAPABILITIES:
        cid = c["capability_id"]
        if cid == "google_docs.get_token_info":
            continue
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cid, {}, _credentials())
        assert "unknown capability" not in exc.value.message, cid
    assert all(k.startswith("google_docs.") for k in _REQUEST_BUILDERS)


# ---- get_document options ---------------------------------------------------


class TestGetDocumentOptions:
    def test_passes_view_modes(self):
        session = fake_session([FakeResponse(200, json_body={"documentId": "d"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_docs.get_document",
            {
                "document_id": "d",
                "include_tabs_content": True,
                "suggestions_view_mode": "SUGGESTIONS_INLINE",
                "comments_view_mode": "COMMENTS_VIEW_MODE_INCLUDED",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{DOCS_BASE}/documents/d"
        assert call.kwargs["params"] == {
            "includeTabsContent": "true",
            "suggestionsViewMode": "SUGGESTIONS_INLINE",
            "commentsViewMode": "COMMENTS_VIEW_MODE_INCLUDED",
        }

    @pytest.mark.parametrize(
        "params,expected",
        [
            (
                {"comments_view_mode": "COMMENTS_VIEW_MODE_INCLUDED"},
                {
                    "includeTabsContent": "true",
                    "suggestionsViewMode": "SUGGESTIONS_INLINE",
                    "commentsViewMode": "COMMENTS_VIEW_MODE_INCLUDED",
                },
            ),
            (
                {
                    "comments_view_mode": "COMMENTS_VIEW_MODE_OMITTED",
                    "suggestions_view_mode": "PREVIEW_SUGGESTIONS_ACCEPTED",
                },
                {
                    "includeTabsContent": "true",
                    "suggestionsViewMode": "PREVIEW_SUGGESTIONS_ACCEPTED",
                    "commentsViewMode": "COMMENTS_VIEW_MODE_OMITTED",
                },
            ),
            (
                {"comments_view_mode": "COMMENTS_VIEW_MODE_DEFAULT_FOR_CURRENT_ACCESS"},
                {
                    "includeTabsContent": "true",
                    "commentsViewMode": "COMMENTS_VIEW_MODE_DEFAULT_FOR_CURRENT_ACCESS",
                },
            ),
        ],
    )
    def test_comments_view_mode_sets_dependencies(self, params, expected):
        session = fake_session([FakeResponse(200, json_body={"documentId": "d"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_docs.get_document", {"document_id": "d", **params}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == expected

    @pytest.mark.parametrize(
        "params",
        [
            {
                "comments_view_mode": "COMMENTS_VIEW_MODE_INCLUDED",
                "suggestions_view_mode": "DEFAULT_FOR_CURRENT_ACCESS",
            },
            {
                "comments_view_mode": "COMMENTS_VIEW_MODE_DEFAULT_FOR_CURRENT_ACCESS",
                "suggestions_view_mode": "PREVIEW_WITHOUT_SUGGESTIONS",
            },
            {
                "comments_view_mode": "COMMENTS_VIEW_MODE_OMITTED",
                "include_tabs_content": False,
            },
        ],
    )
    def test_rejects_invalid_view_mode_combinations(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_docs.get_document",
                {"document_id": "d", **params},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_rejects_path_injection(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_docs.get_document",
                {"document_id": "../../evil?x=1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- tab-aware reads --------------------------------------------------------


def _tabbed_doc() -> dict:
    return {
        "documentId": "d",
        "title": "T",
        "revisionId": "r9",
        "comments": [{"commentId": "c1", "headPost": {"postId": "p1"}}],
        "suggestions": [{"suggestionId": "s1"}],
        "tabs": [
            {
                "tabProperties": {"tabId": "t.0", "title": "Main", "index": 0},
                "documentTab": {
                    "body": {
                        "content": [
                            {
                                "paragraph": {
                                    "elements": [{"textRun": {"content": "main\n"}}]
                                }
                            }
                        ]
                    }
                },
                "childTabs": [
                    {
                        "tabProperties": {
                            "tabId": "t.1",
                            "title": "Notes",
                            "parentTabId": "t.0",
                            "index": 0,
                            "nestingLevel": 1,
                            "iconEmoji": "x",
                        },
                        "documentTab": {
                            "body": {
                                "content": [
                                    {
                                        "paragraph": {
                                            "elements": [
                                                {"textRun": {"content": "notes\n"}}
                                            ]
                                        }
                                    }
                                ]
                            },
                            "headers": {"kix.h1": {}},
                            "footers": {"kix.f1": {}},
                            "footnotes": {"kix.n1": {}},
                            "documentStyle": {
                                "defaultHeaderId": "kix.h1",
                                "defaultFooterId": "kix.f1",
                            },
                            "namedRanges": {
                                "total": {
                                    "name": "total",
                                    "namedRanges": [
                                        {
                                            "namedRangeId": "nr1",
                                            "name": "total",
                                            "ranges": [
                                                {"startIndex": 1, "endIndex": 4}
                                            ],
                                        }
                                    ],
                                }
                            },
                            "inlineObjects": {
                                "kix.i1": {
                                    "inlineObjectProperties": {
                                        "embeddedObject": {
                                            "title": "Logo",
                                            "imageProperties": {
                                                "contentUri": "https://lh3/signed",
                                                "sourceUri": "https://src/logo.png",
                                            },
                                        }
                                    }
                                }
                            },
                            "positionedObjects": {
                                "kix.p1": {
                                    "positionedObjectProperties": {
                                        "embeddedObject": {"title": "Chart"}
                                    }
                                }
                            },
                            "dropdownDefinitions": {
                                "dd1": {
                                    "dropdownDefinitionId": "dd1",
                                    "dropdownDefinitionProperties": {
                                        "title": "Status",
                                        "options": [
                                            {"optionId": "o1", "displayValue": "Open"}
                                        ],
                                    },
                                }
                            },
                        },
                    }
                ],
            }
        ],
    }


def _read(capability: str, params: dict) -> tuple[dict, object]:
    session = fake_session([FakeResponse(200, json_body=_tabbed_doc())])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    return result, session.request.call_args


class TestTabReads:
    def test_list_tabs_flattens_children(self):
        result, call = _read("google_docs.list_tabs", {"document_id": "d"})
        assert call.args[:2] == ("GET", f"{DOCS_BASE}/documents/d")
        assert call.kwargs["params"] == {"includeTabsContent": "true"}
        assert result["tabs"] == [
            {
                "tab_id": "t.0",
                "title": "Main",
                "parent_tab_id": None,
                "index": 0,
                "nesting_level": 0,
                "icon_emoji": None,
            },
            {
                "tab_id": "t.1",
                "title": "Notes",
                "parent_tab_id": "t.0",
                "index": 0,
                "nesting_level": 1,
                "icon_emoji": "x",
            },
        ]

    def test_get_text_for_tab(self):
        result, call = _read(
            "google_docs.get_text", {"document_id": "d", "tab_id": "t.1"}
        )
        assert call.kwargs["params"] == {"includeTabsContent": "true"}
        assert result["text"] == "notes\n"
        assert result["revision_id"] == "r9"

    def test_unknown_tab_is_not_found(self):
        session = fake_session([FakeResponse(200, json_body=_tabbed_doc())])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_docs.list_named_ranges",
                {"document_id": "d", "tab_id": "t.9"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_list_comments_requests_threads(self):
        result, call = _read("google_docs.list_comments", {"document_id": "d"})
        assert call.kwargs["params"] == {
            "includeTabsContent": "true",
            "commentsViewMode": "COMMENTS_VIEW_MODE_INCLUDED",
            "suggestionsViewMode": "SUGGESTIONS_INLINE",
        }
        assert result["comments"][0]["commentId"] == "c1"

    def test_list_suggestions(self):
        result, call = _read("google_docs.list_suggestions", {"document_id": "d"})
        assert (
            call.kwargs["params"]["commentsViewMode"] == "COMMENTS_VIEW_MODE_INCLUDED"
        )
        assert result["suggestions"] == [{"suggestionId": "s1"}]

    def test_list_named_ranges(self):
        result, _ = _read(
            "google_docs.list_named_ranges", {"document_id": "d", "tab_id": "t.1"}
        )
        assert result["named_ranges"] == [
            {
                "named_range_id": "nr1",
                "name": "total",
                "ranges": [{"startIndex": 1, "endIndex": 4}],
            }
        ]

    def test_list_segments(self):
        result, _ = _read(
            "google_docs.list_segments", {"document_id": "d", "tab_id": "t.1"}
        )
        assert result["headers"] == [{"header_id": "kix.h1"}]
        assert result["footers"] == [{"footer_id": "kix.f1"}]
        assert result["footnotes"] == [{"footnote_id": "kix.n1"}]
        assert result["default_header_id"] == "kix.h1"

    def test_list_objects_omits_signed_content_uri(self):
        result, _ = _read(
            "google_docs.list_objects", {"document_id": "d", "tab_id": "t.1"}
        )
        by_id = {o["object_id"]: o for o in result["objects"]}
        assert by_id["kix.i1"]["kind"] == "inline"
        assert by_id["kix.i1"]["is_image"] is True
        assert by_id["kix.i1"]["source_uri"] == "https://src/logo.png"
        assert "signed" not in str(result)
        assert by_id["kix.p1"]["kind"] == "positioned"
        assert [o["object_id"] for o in result["positioned_objects"]] == ["kix.p1"]
        assert [o["object_id"] for o in result["images"]] == ["kix.i1"]

    def test_list_dropdown_definitions(self):
        result, _ = _read(
            "google_docs.list_dropdown_definitions",
            {"document_id": "d", "tab_id": "t.1"},
        )
        assert result["dropdown_definitions"] == [
            {
                "dropdown_definition_id": "dd1",
                "title": "Status",
                "options": [{"option_id": "o1", "display_value": "Open"}],
            }
        ]

    def test_first_tab_is_default(self):
        result, _ = _read("google_docs.list_segments", {"document_id": "d"})
        assert result["headers"] == []


class TestReplaceTextTabs:
    def test_tab_ids_become_tabs_criteria(self):
        session = fake_session(
            [FakeResponse(200, json_body={"documentId": "d", "replies": [{}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_docs.replace_text",
            {"document_id": "d", "find": "a", "tab_ids": ["t.1"]},
            _credentials(),
        )
        req = session.request.call_args.kwargs["json"]["requests"][0]["replaceAllText"]
        assert req["tabsCriteria"] == {"tabIds": ["t.1"]}


# ---- typed batchUpdate writes -----------------------------------------------

_RANGE = {"start_index": 1, "end_index": 5}
_RANGE_API = {"startIndex": 1, "endIndex": 5}
_CELL = {"table_start_index": 10, "row_index": 1, "column_index": 2}
_CELL_API = {"tableStartLocation": {"index": 10}, "rowIndex": 1, "columnIndex": 2}
_TABLE_RANGE = {**_CELL, "row_span": 2, "column_span": 3}
_TABLE_RANGE_API = {"tableCellLocation": _CELL_API, "rowSpan": 2, "columnSpan": 3}

WRITE_CASES = [
    (
        "google_docs.insert_text",
        {"text": "hi", "index": 4, "tab_id": "t.1"},
        {"insertText": {"text": "hi", "location": {"index": 4, "tabId": "t.1"}}},
    ),
    (
        "google_docs.insert_text",
        {"text": "hi", "segment_id": "kix.h1"},
        {"insertText": {"text": "hi", "endOfSegmentLocation": {"segmentId": "kix.h1"}}},
    ),
    (
        "google_docs.delete_content_range",
        _RANGE,
        {"deleteContentRange": {"range": _RANGE_API}},
    ),
    (
        "google_docs.update_text_style",
        {**_RANGE, "text_style": {"bold": True, "italic": False}},
        {
            "updateTextStyle": {
                "range": _RANGE_API,
                "textStyle": {"bold": True, "italic": False},
                "fields": "bold,italic",
            }
        },
    ),
    (
        "google_docs.update_paragraph_style",
        {
            **_RANGE,
            "paragraph_style": {"namedStyleType": "HEADING_1"},
            "fields": "namedStyleType",
        },
        {
            "updateParagraphStyle": {
                "range": _RANGE_API,
                "paragraphStyle": {"namedStyleType": "HEADING_1"},
                "fields": "namedStyleType",
            }
        },
    ),
    (
        "google_docs.create_paragraph_bullets",
        {**_RANGE, "bullet_preset": "NUMBERED_DECIMAL_NESTED"},
        {
            "createParagraphBullets": {
                "range": _RANGE_API,
                "bulletPreset": "NUMBERED_DECIMAL_NESTED",
            }
        },
    ),
    (
        "google_docs.delete_paragraph_bullets",
        _RANGE,
        {"deleteParagraphBullets": {"range": _RANGE_API}},
    ),
    (
        "google_docs.create_named_range",
        {**_RANGE, "name": "total"},
        {"createNamedRange": {"name": "total", "range": _RANGE_API}},
    ),
    (
        "google_docs.delete_named_range",
        {"name": "total", "tab_id": "t.1"},
        {"deleteNamedRange": {"name": "total", "tabsCriteria": {"tabIds": ["t.1"]}}},
    ),
    (
        "google_docs.replace_named_range_content",
        {"named_range_id": "nr1", "text": "42"},
        {"replaceNamedRangeContent": {"namedRangeId": "nr1", "text": "42"}},
    ),
    (
        "google_docs.insert_inline_image",
        {"uri": "https://x/i.png", "width_pt": 100},
        {
            "insertInlineImage": {
                "uri": "https://x/i.png",
                "endOfSegmentLocation": {},
                "objectSize": {"width": {"magnitude": 100, "unit": "PT"}},
            }
        },
    ),
    (
        "google_docs.replace_image",
        {"image_object_id": "kix.i1", "uri": "https://x/j.png"},
        {
            "replaceImage": {
                "imageObjectId": "kix.i1",
                "uri": "https://x/j.png",
                "imageReplaceMethod": "CENTER_CROP",
            }
        },
    ),
    (
        "google_docs.delete_positioned_object",
        {"object_id": "kix.p1", "tab_id": "t.1"},
        {"deletePositionedObject": {"objectId": "kix.p1", "tabId": "t.1"}},
    ),
    (
        "google_docs.insert_table",
        {"rows": 2, "columns": 3, "index": 7},
        {"insertTable": {"rows": 2, "columns": 3, "location": {"index": 7}}},
    ),
    (
        "google_docs.insert_table_row",
        {**_CELL, "insert_below": False},
        {"insertTableRow": {"tableCellLocation": _CELL_API, "insertBelow": False}},
    ),
    (
        "google_docs.insert_table_column",
        _CELL,
        {"insertTableColumn": {"tableCellLocation": _CELL_API, "insertRight": True}},
    ),
    (
        "google_docs.delete_table_row",
        _CELL,
        {"deleteTableRow": {"tableCellLocation": _CELL_API}},
    ),
    (
        "google_docs.delete_table_column",
        _CELL,
        {"deleteTableColumn": {"tableCellLocation": _CELL_API}},
    ),
    (
        "google_docs.update_table_column_properties",
        {
            "table_start_index": 10,
            "column_indices": [0],
            "table_column_properties": {"widthType": "EVENLY_DISTRIBUTED"},
        },
        {
            "updateTableColumnProperties": {
                "tableStartLocation": {"index": 10},
                "columnIndices": [0],
                "tableColumnProperties": {"widthType": "EVENLY_DISTRIBUTED"},
                "fields": "widthType",
            }
        },
    ),
    (
        "google_docs.update_table_cell_style",
        {**_TABLE_RANGE, "table_cell_style": {"paddingTop": {"magnitude": 2}}},
        {
            "updateTableCellStyle": {
                "tableCellStyle": {"paddingTop": {"magnitude": 2}},
                "fields": "paddingTop",
                "tableRange": _TABLE_RANGE_API,
            }
        },
    ),
    (
        "google_docs.update_table_cell_style",
        {"table_start_index": 10, "table_cell_style": {"contentAlignment": "TOP"}},
        {
            "updateTableCellStyle": {
                "tableCellStyle": {"contentAlignment": "TOP"},
                "fields": "contentAlignment",
                "tableStartLocation": {"index": 10},
            }
        },
    ),
    (
        "google_docs.update_table_row_style",
        {"table_start_index": 10, "table_row_style": {"tableHeader": True}},
        {
            "updateTableRowStyle": {
                "tableStartLocation": {"index": 10},
                "rowIndices": [],
                "tableRowStyle": {"tableHeader": True},
                "fields": "tableHeader",
            }
        },
    ),
    (
        "google_docs.merge_table_cells",
        _TABLE_RANGE,
        {"mergeTableCells": {"tableRange": _TABLE_RANGE_API}},
    ),
    (
        "google_docs.unmerge_table_cells",
        _TABLE_RANGE,
        {"unmergeTableCells": {"tableRange": _TABLE_RANGE_API}},
    ),
    (
        "google_docs.pin_table_header_rows",
        {"table_start_index": 10, "pinned_header_rows_count": 1},
        {
            "pinTableHeaderRows": {
                "tableStartLocation": {"index": 10},
                "pinnedHeaderRowsCount": 1,
            }
        },
    ),
    (
        "google_docs.insert_page_break",
        {"segment_id": "ignored"},
        {"insertPageBreak": {"endOfSegmentLocation": {}}},
    ),
    (
        "google_docs.insert_section_break",
        {"section_type": "CONTINUOUS", "index": 3},
        {"insertSectionBreak": {"sectionType": "CONTINUOUS", "location": {"index": 3}}},
    ),
    (
        "google_docs.update_section_style",
        {**_RANGE, "section_style": {"flipPageOrientation": True}},
        {
            "updateSectionStyle": {
                "range": _RANGE_API,
                "sectionStyle": {"flipPageOrientation": True},
                "fields": "flipPageOrientation",
            }
        },
    ),
    (
        "google_docs.update_document_style",
        {
            "document_style": {"marginTop": {"magnitude": 36, "unit": "PT"}},
            "tab_id": "t.1",
        },
        {
            "updateDocumentStyle": {
                "documentStyle": {"marginTop": {"magnitude": 36, "unit": "PT"}},
                "fields": "marginTop",
                "tabId": "t.1",
            }
        },
    ),
    (
        "google_docs.update_named_style",
        {"named_style_type": "HEADING_1", "text_style": {"bold": True}},
        {
            "updateNamedStyle": {
                "namedStyle": {
                    "namedStyleType": "HEADING_1",
                    "textStyle": {"bold": True},
                },
                "fields": "namedStyleType,textStyle,textStyle.bold",
            }
        },
    ),
    (
        "google_docs.update_named_style",
        {
            "named_style_type": "TITLE",
            "text_style": {"bold": True, "italic": True},
            "paragraph_style": {"alignment": "CENTER"},
            "tab_id": "t.1",
        },
        {
            "updateNamedStyle": {
                "namedStyle": {
                    "namedStyleType": "TITLE",
                    "textStyle": {"bold": True, "italic": True},
                    "paragraphStyle": {"alignment": "CENTER"},
                },
                "fields": (
                    "namedStyleType,textStyle,textStyle.bold,textStyle.italic,"
                    "paragraphStyle,paragraphStyle.alignment"
                ),
                "tabId": "t.1",
            }
        },
    ),
    (
        "google_docs.create_header",
        {},
        {"createHeader": {"type": "DEFAULT"}},
    ),
    (
        "google_docs.create_header",
        {"tab_id": "t.1"},
        {
            "createHeader": {
                "type": "DEFAULT",
                "sectionBreakLocation": {"index": 0, "tabId": "t.1"},
            }
        },
    ),
    (
        "google_docs.create_footer",
        {"section_break_index": 20, "tab_id": "t.1"},
        {
            "createFooter": {
                "type": "DEFAULT",
                "sectionBreakLocation": {"index": 20, "tabId": "t.1"},
            }
        },
    ),
    (
        "google_docs.delete_header",
        {"header_id": "kix.h1"},
        {"deleteHeader": {"headerId": "kix.h1"}},
    ),
    (
        "google_docs.delete_footer",
        {"footer_id": "kix.f1", "tab_id": "t.1"},
        {"deleteFooter": {"footerId": "kix.f1", "tabId": "t.1"}},
    ),
    (
        "google_docs.create_footnote",
        {"index": 9},
        {"createFootnote": {"location": {"index": 9}}},
    ),
    (
        "google_docs.add_tab",
        {"title": "Appendix", "parent_tab_id": "t.0", "icon_emoji": "x"},
        {
            "addDocumentTab": {
                "tabProperties": {
                    "title": "Appendix",
                    "parentTabId": "t.0",
                    "iconEmoji": "x",
                }
            }
        },
    ),
    (
        "google_docs.delete_tab",
        {"tab_id": "t.1"},
        {"deleteTab": {"tabId": "t.1"}},
    ),
    (
        "google_docs.update_tab_properties",
        {"tab_id": "t.1", "title": "Renamed", "index": 0},
        {
            "updateDocumentTabProperties": {
                "tabProperties": {"tabId": "t.1", "title": "Renamed", "index": 0},
                "fields": "title,index",
            }
        },
    ),
    (
        "google_docs.insert_person",
        {"email": "a@example.com", "name": "A", "index": 2},
        {
            "insertPerson": {
                "personProperties": {"email": "a@example.com", "name": "A"},
                "location": {"index": 2},
            }
        },
    ),
    (
        "google_docs.insert_rich_link",
        {"uri": "https://docs.google.com/x"},
        {
            "insertRichLink": {
                "richLinkProperties": {"uri": "https://docs.google.com/x"},
                "endOfSegmentLocation": {},
            }
        },
    ),
    (
        "google_docs.insert_date",
        {
            "timestamp": "2026-01-31T09:00:00Z",
            "date_format": "DATE_FORMAT_ISO8601",
            "index": 2,
        },
        {
            "insertDate": {
                "dateElementProperties": {
                    "timestamp": "2026-01-31T09:00:00Z",
                    "dateFormat": "DATE_FORMAT_ISO8601",
                },
                "location": {"index": 2},
            }
        },
    ),
    (
        "google_docs.insert_comment",
        {**_RANGE, "content": "check", "assignee_email": "b@example.com"},
        {
            "insertComment": {
                "content": "check",
                "range": _RANGE_API,
                "assigneeEmailAddress": "b@example.com",
            }
        },
    ),
    (
        "google_docs.reply_to_comment",
        {"comment_id": "c1", "content": "done", "comment_action": "RESOLVE"},
        {
            "addCommentReply": {
                "post": {"commentAction": "RESOLVE", "content": "done"},
                "commentId": "c1",
            }
        },
    ),
    (
        "google_docs.reply_to_comment",
        {"suggestion_id": "s1", "comment_action": "REOPEN"},
        {
            "addCommentReply": {
                "post": {"commentAction": "REOPEN"},
                "suggestionId": "s1",
            }
        },
    ),
    (
        "google_docs.update_comment_post",
        {"comment_id": "c1", "post_id": "p1", "content": "edited"},
        {"updateCommentPost": {"postId": "p1", "content": "edited", "commentId": "c1"}},
    ),
    (
        "google_docs.delete_comment",
        {"comment_id": "c1"},
        {"deleteComment": {"commentId": "c1"}},
    ),
    (
        "google_docs.delete_comment_reply",
        {"comment_id": "c1", "post_id": "p2"},
        {"deleteCommentReply": {"postId": "p2", "commentId": "c1"}},
    ),
    (
        "google_docs.accept_suggestion",
        {"suggestion_id": "s1"},
        {"acceptSuggestion": {"suggestionId": "s1"}},
    ),
    (
        "google_docs.reject_suggestion",
        {"suggestion_id": "s1"},
        {"rejectSuggestion": {"suggestionId": "s1"}},
    ),
    (
        "google_docs.delete_suggestion",
        {"suggestion_id": "s1"},
        {"deleteSuggestion": {"suggestionId": "s1"}},
    ),
    (
        "google_docs.create_dropdown_definition",
        {
            "title": "Status",
            "options": [{"display_value": "Open"}, {"display_value": "Done"}],
        },
        {
            "createDropdownDefinition": {
                "dropdownDefinition": {
                    "dropdownDefinitionProperties": {
                        "options": [
                            {"displayValue": "Open"},
                            {"displayValue": "Done"},
                        ],
                        "title": "Status",
                    }
                }
            }
        },
    ),
    (
        "google_docs.update_dropdown_definition",
        {
            "dropdown_definition_id": "dd1",
            "options": [
                {"display_value": "Closed", "option_id": "o2"},
                {"display_value": "Blocked"},
            ],
            "selected_option_id_replacements": {"o1": "o2"},
        },
        {
            "updateDropdownDefinitionProperties": {
                "dropdownDefinitionId": "dd1",
                "dropdownDefinitionProperties": {
                    "options": [
                        {"displayValue": "Closed", "optionId": "o2"},
                        {"displayValue": "Blocked"},
                    ]
                },
                "fields": "options",
                "selectedOptionIdReplacements": {"o1": "o2"},
            }
        },
    ),
    (
        "google_docs.delete_dropdown_definition",
        {"dropdown_definition_id": "dd1"},
        {"deleteDropdownDefinition": {"dropdownDefinitionId": "dd1"}},
    ),
    (
        "google_docs.insert_dropdown",
        {"dropdown_definition_id": "dd1", "selected_option_id": "o1", "index": 3},
        {
            "insertDropdown": {
                "dropdownDefinitionId": "dd1",
                "location": {"index": 3},
                "selectedOptionId": "o1",
            }
        },
    ),
    (
        "google_docs.update_dropdown",
        {"dropdown_id": "kix.dd", "selected_option_id": "o1"},
        {
            "updateDropdownProperties": {
                "dropdownId": "kix.dd",
                "dropdownProperties": {"selectedOptionId": "o1"},
                "fields": "selectedOptionId",
            }
        },
    ),
]


@pytest.mark.parametrize(
    "capability,params,expected",
    WRITE_CASES,
    ids=[f"{c[0]}-{i}" for i, c in enumerate(WRITE_CASES)],
)
def test_typed_write_builds_single_request(capability, params, expected):
    session = fake_session(
        [
            FakeResponse(
                200,
                json_body={
                    "documentId": "d",
                    "replies": [{"created": "id1"}],
                    "writeControl": {"requiredRevisionId": "r2"},
                },
            )
        ]
    )
    adapter = _adapter_with(session)
    result = adapter.execute(capability, {"document_id": "d", **params}, _credentials())
    call = session.request.call_args
    assert call.args[0] == "POST"
    assert call.args[1] == f"{DOCS_BASE}/documents/d:batchUpdate"
    assert call.kwargs["json"] == {"requests": [expected]}
    assert result == {
        "document_id": "d",
        "reply": {"created": "id1"},
        "write_revision_id": "r2",
    }


def test_typed_writes_cover_every_builder():
    from adapter import _REQUEST_BUILDERS

    assert {c[0] for c in WRITE_CASES} == set(_REQUEST_BUILDERS)


class TestTypedWriteValidation:
    def _call(self, capability: str, params: dict):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {"document_id": "d", **params}, _credentials())
        assert exc.value.code == BAD_REQUEST
        return exc.value

    def test_required_revision_id_sets_write_control(self):
        session = fake_session(
            [FakeResponse(200, json_body={"documentId": "d", "replies": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_docs.delete_tab",
            {"document_id": "d", "tab_id": "t.1", "required_revision_id": "r1"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["writeControl"] == {"requiredRevisionId": "r1"}
        assert result["reply"] == {}

    def test_inverted_range(self):
        err = self._call(
            "google_docs.delete_content_range", {"start_index": 5, "end_index": 5}
        )
        assert "end_index" in err.message

    def test_negative_index(self):
        self._call("google_docs.insert_text", {"text": "x", "index": -1})

    def test_comment_and_suggestion_are_exclusive(self):
        self._call(
            "google_docs.reply_to_comment",
            {"comment_id": "c1", "suggestion_id": "s1", "content": "x"},
        )

    def test_reply_needs_content_without_action(self):
        self._call("google_docs.reply_to_comment", {"comment_id": "c1"})

    def test_named_range_needs_one_selector(self):
        self._call("google_docs.delete_named_range", {})

    def test_empty_style(self):
        self._call("google_docs.update_text_style", {**_RANGE, "text_style": {}})

    def test_dropdown_option_needs_display_value(self):
        self._call("google_docs.create_dropdown_definition", {"options": [{}, {}]})

    @pytest.mark.parametrize("count", [1, 51])
    def test_dropdown_option_count_bounds(self, count):
        options = [{"display_value": f"v{i}"} for i in range(count)]
        err = self._call("google_docs.create_dropdown_definition", {"options": options})
        assert "2 to 50" in err.message

    def test_named_style_needs_a_style(self):
        self._call("google_docs.update_named_style", {"named_style_type": "TITLE"})

    def test_tab_update_needs_a_field(self):
        self._call("google_docs.update_tab_properties", {"tab_id": "t.1"})

    def test_upstream_error_maps(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_docs.accept_suggestion",
                {"document_id": "d", "suggestion_id": "s1"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
