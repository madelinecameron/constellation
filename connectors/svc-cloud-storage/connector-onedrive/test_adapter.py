"""Tests for the OneDrive (Microsoft Graph) adapter."""

import base64
import time

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    UPSTREAM_ERROR,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    OAuth2Client,
    OAuth2Token,
)
from constellation_connector.microsoft_graph import GRAPH_BASE, GraphClient
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import OneDriveAdapter, SMALL_UPLOAD_LIMIT


def _build_graph(session) -> GraphClient:
    token = OAuth2Token(access_token="tkn", expires_at=time.time() + 3600)
    oauth = OAuth2Client(token=token)
    http = HTTPClient(
        base_url=GRAPH_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return GraphClient(oauth=oauth, http=http)


def _adapter_with(session) -> OneDriveAdapter:
    adapter = OneDriveAdapter(client_id="cid", client_secret="csec")
    adapter._graph_client_factory = lambda **_kw: _build_graph(session)
    return adapter


def _credentials() -> dict:
    return {"access_token": "tkn", "token_type": "Bearer", "expires_in": 3600}


# ---- list_children ----------------------------------------------------------


class TestListChildren:
    def test_default_root(self):
        body = load_fixture(__file__, "list_children.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.list_children", {}, _credentials())

        assert len(result["items"]) == 2
        assert result["items"][0]["is_folder"] is True
        assert result["items"][1]["is_file"] is True
        assert result["items"][1]["mime_type"] == "application/pdf"
        assert result["items"][1]["download_url"].startswith("https://")
        url = session.request.call_args.args[1]
        assert "/me/drive/root/children" in url

    def test_by_item_id(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("onedrive.list_children", {"item_id": "01XYZ"}, _credentials())
        url = session.request.call_args.args[1]
        assert "/me/drive/items/01XYZ/children" in url

    def test_by_path(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.list_children",
            {"path": "/Documents/Reports"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/drive/root:/Documents/Reports:/children" in url


# ---- get_item ---------------------------------------------------------------


class TestGetItem:
    def test_by_id(self):
        item = {
            "id": "01ID",
            "name": "x.txt",
            "size": 5,
            "file": {"mimeType": "text/plain"},
            "parentReference": {"driveId": "b!d", "id": "p", "path": "/drive/root:"},
        }
        session = fake_session([FakeResponse(200, json_body=item)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_item", {"item_id": "01ID"}, _credentials()
        )
        assert result["item"]["id"] == "01ID"
        assert result["item"]["is_file"] is True

    def test_missing_addressing(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.get_item", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.get_item", {"item_id": "x"}, _credentials())
        assert exc.value.code == NOT_FOUND


# ---- search -----------------------------------------------------------------


class TestSearch:
    def test_query_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("onedrive.search", {"query": "Q1's report"}, _credentials())
        url = session.request.call_args.args[1]
        # OData escapes single quotes by doubling them.
        assert "search(q='Q1''s%20report')" in url

    @pytest.mark.parametrize(
        "query, literal",
        [
            ("C# notes", "C%23%20notes"),
            ("what?", "what%3F"),
            ("a/b", "a%2Fb"),
        ],
    )
    def test_query_percent_encoded(self, query, literal):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("onedrive.search", {"query": query, "top": 5}, _credentials())
        call = session.request.call_args
        assert call.args[1].endswith(f"/me/drive/root/search(q='{literal}')")
        assert call.kwargs["params"] == {"$top": "5"}

    def test_missing_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.search", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_within_folder_on_other_drive(self):
        session = fake_session(
            [FakeResponse(200, json_body={"value": [_item_body("01H", "hit.txt")]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.search",
            {"query": "plan", "item_id": "01F", "drive_id": "b!d", "top": 5},
            _credentials(),
        )
        assert result["items"][0]["id"] == "01H"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/drives/b!d/items/01F/search(q='plan')")
        assert call.kwargs["params"] == {"$top": "5"}

    def test_within_folder_path(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.search",
            {"query": "q", "path": "/Work Docs"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/me/drive/root:/Work%20Docs:/search(q='q')")


class TestSearchAll:
    def test_posts_drive_item_query(self):
        body = {
            "value": [
                {
                    "hitsContainers": [
                        {
                            "hits": [
                                {
                                    "hitId": "h1",
                                    "rank": 1,
                                    "summary": "<c0>budget</c0> for Q3",
                                    "resource": {
                                        "@odata.type": "#microsoft.graph.driveItem",
                                        "id": "01S",
                                        "name": "budget.xlsx",
                                        "file": {},
                                        "parentReference": {"driveId": "b!x"},
                                    },
                                }
                            ],
                            "total": 3,
                            "moreResultsAvailable": True,
                        }
                    ]
                }
            ]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.search_all",
            {"query": "budget", "top": 1, "offset": 2},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GRAPH_BASE}/search/query"
        assert call.kwargs["json"] == {
            "requests": [
                {
                    "entityTypes": ["driveItem"],
                    "query": {"queryString": "budget"},
                    "from": 2,
                    "size": 1,
                }
            ]
        }
        hit = result["hits"][0]
        assert hit["item"]["id"] == "01S"
        assert hit["item"]["drive_id"] == "b!x"
        assert hit["summary"] == "<c0>budget</c0> for Q3"
        assert result["total"] == 3
        assert result["next_offset"] == 3

    def test_last_page_has_no_next_offset(self):
        body = {"value": [{"hitsContainers": [{"total": 0, "hits": []}]}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.search_all", {"query": "none"}, _credentials()
        )
        assert result == {"hits": [], "total": 0, "next_offset": None}
        assert session.request.call_args.kwargs["json"]["requests"][0]["size"] == 25

    def test_missing_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.search_all", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- create_folder ----------------------------------------------------------


class TestCreateFolder:
    def test_root_default(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "01NEW",
                        "name": "Project X",
                        "folder": {"childCount": 0},
                        "parentReference": {"id": "01ROOT"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.create_folder", {"name": "Project X"}, _credentials()
        )
        assert result["item"]["id"] == "01NEW"
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "Project X"
        assert body["folder"] == {}
        assert body["@microsoft.graph.conflictBehavior"] == "fail"

    def test_with_parent_path(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "x",
                        "name": "n",
                        "folder": {},
                        "parentReference": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_folder",
            {"name": "n", "parent_path": "/Documents"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/drive/root:/Documents:/children" in url

    def test_on_other_drive(self):
        session = fake_session([FakeResponse(201, json_body=_item_body("01N", "n"))])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_folder",
            {"name": "n", "parent_id": "01P", "drive_id": "b!d"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/drives/b!d/items/01P/children")


# ---- upload_small -----------------------------------------------------------


class TestUploadSmall:
    def test_uploads_to_root(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "01NEWFILE",
                        "name": "hi.txt",
                        "size": 5,
                        "file": {"mimeType": "text/plain"},
                        "parentReference": {"id": "01ROOT"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        content = base64.b64encode(b"hello").decode()
        result = adapter.execute(
            "onedrive.upload_small",
            {"name": "hi.txt", "content_b64": content},
            _credentials(),
        )
        assert result["item"]["id"] == "01NEWFILE"
        url = session.request.call_args.args[1]
        assert "/me/drive/root:/hi.txt:/content" in url
        # Body sent as raw bytes.
        assert session.request.call_args.kwargs["data"] == b"hello"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Content-Type"] == "application/octet-stream"

    def test_parent_id_wins_over_parent_path(self):
        session = fake_session([FakeResponse(201, json_body=_item_body())])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.upload_small",
            {
                "name": "f.txt",
                "content_b64": base64.b64encode(b"x").decode(),
                "parent_id": "01P",
                "parent_path": "",
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/me/drive/items/01P:/f.txt:/content")

    def test_with_parent_id(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "x",
                        "name": "y",
                        "size": 1,
                        "file": {"mimeType": "text/plain"},
                        "parentReference": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.upload_small",
            {
                "name": "y",
                "content_b64": base64.b64encode(b"a").decode(),
                "parent_id": "01PARENT",
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/drive/items/01PARENT:/y:/content" in url

    def test_oversize_rejected(self):
        adapter = _adapter_with(fake_session([]))
        too_big = base64.b64encode(b"x" * (SMALL_UPLOAD_LIMIT + 1)).decode()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_small",
                {"name": "big.bin", "content_b64": too_big},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "exceeds" in exc.value.message

    def test_invalid_base64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_small",
                {"name": "x", "content_b64": "!!!not-base64!!!"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_drive_id_conflict_behavior_and_escaping(self):
        session = fake_session([FakeResponse(201, json_body=_item_body())])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.upload_small",
            {
                "name": "Q1 #2.txt",
                "content_b64": base64.b64encode(b"a").decode(),
                "parent_path": "/My Docs",
                "drive_id": "b!d",
                "conflict_behavior": "rename",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith(
            "/drives/b!d/root:/My%20Docs/Q1%20%232.txt:/content"
        )
        assert call.kwargs["params"] == {"@microsoft.graph.conflictBehavior": "rename"}

    @pytest.mark.parametrize(
        "params",
        [
            {"name": ".."},
            {"name": "a.txt", "parent_path": "/Docs/../.."},
            {"name": "a.txt", "parent_id": ".."},
        ],
    )
    def test_traversal_rejected(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_small",
                {**params, "content_b64": base64.b64encode(b"a").decode()},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- download ---------------------------------------------------------------


class TestDownload:
    def test_returns_base64_bytes(self):
        # Download responses don't have a JSON body — pass raw bytes via content.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="",
                    headers={"Content-Type": "text/plain", "Content-Length": "5"},
                    content=b"hello",
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.download",
            {"item_id": "01ID", "name": "hi.txt"},
            _credentials(),
        )
        assert result["filename"] == "hi.txt"
        assert result["size"] == 5
        assert base64.b64decode(result["content_b64"]) == b"hello"
        url = session.request.call_args.args[1]
        assert "/me/drive/items/01ID/content" in url


# ---- delete_item ------------------------------------------------------------


class TestDelete:
    def test_deletes(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.delete_item", {"item_id": "01"}, _credentials()
        )
        assert result == {"deleted": True}
        url = session.request.call_args.args[1]
        assert "/me/drive/items/01" in url


# ---- move_item --------------------------------------------------------------


class TestMove:
    def test_rename_only(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "01", "name": "new", "parentReference": {}}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.move_item",
            {"item_id": "01", "new_name": "new"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"name": "new"}

    def test_move_by_parent_id(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "01", "name": "x", "parentReference": {}}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.move_item",
            {"item_id": "01", "parent_id": "02"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"parentReference": {"id": "02"}}

    def test_move_by_parent_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "01", "name": "x", "parentReference": {}}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.move_item",
            {"item_id": "01", "parent_path": "/Archive"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"parentReference": {"path": "/drive/root:/Archive"}}

    def test_no_changes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.move_item", {"item_id": "01"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- create_share_link ------------------------------------------------------


class TestCreateShareLink:
    def test_default_view_anonymous(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "share1",
                        "link": {
                            "webUrl": "https://1drv.ms/abc",
                            "type": "view",
                            "scope": "anonymous",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.create_share_link", {"item_id": "01"}, _credentials()
        )
        assert result["url"] == "https://1drv.ms/abc"
        assert result["type"] == "view"
        assert result["scope"] == "anonymous"
        body = session.request.call_args.kwargs["json"]
        assert body == {"type": "view", "scope": "anonymous"}


# ---- delta ------------------------------------------------------------------


class TestDelta:
    def test_first_call(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "01F",
                                "name": "a.txt",
                                "size": 1,
                                "file": {"mimeType": "text/plain"},
                                "parentReference": {},
                            }
                        ],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/drive/root/delta?token=T1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.delta", {}, _credentials())
        assert len(result["items"]) == 1
        assert result["next_delta_link"].endswith("token=T1")
        url = session.request.call_args.args[1]
        assert "/me/drive/root/delta" in url

    def test_subsequent_uses_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/drive/root/delta?token=T2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        old = "https://graph.microsoft.com/v1.0/me/drive/root/delta?token=T1"
        adapter.execute("onedrive.delta", {"delta_link": old}, _credentials())
        url = session.request.call_args.args[1]
        assert url == old

    def test_folder_delta(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/x?token=T3",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.delta", {"item_id": "01F", "token": "latest"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/me/drive/items/01F/delta?token=latest")


# ---- Resumable upload ------------------------------------------------------


_UPLOAD_URL = "https://api.onedrive.com/rup/12345/bdc:/upload.aspx?guid=abc"


class TestCreateUploadSession:
    def test_default_root(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uploadUrl": _UPLOAD_URL,
                        "expirationDateTime": "2026-04-24T00:00:00Z",
                        "nextExpectedRanges": ["0-"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.create_upload_session",
            {"name": "big.bin"},
            _credentials(),
        )
        assert result["upload_url"] == _UPLOAD_URL
        assert result["next_expected_ranges"] == ["0-"]
        url = session.request.call_args.args[1]
        assert "/me/drive/root:/big.bin:/createUploadSession" in url
        body = session.request.call_args.kwargs["json"]
        assert body["item"]["@microsoft.graph.conflictBehavior"] == "fail"

    def test_conflict_behavior(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uploadUrl": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_upload_session",
            {"name": "x.bin", "conflict_behavior": "replace", "description": "note"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["item"]["@microsoft.graph.conflictBehavior"] == "replace"
        assert body["item"]["description"] == "note"

    def test_parent_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uploadUrl": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_upload_session",
            {"name": "f.bin", "parent_path": "/Archive"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/drive/root:/Archive/f.bin:/createUploadSession" in url

    def test_parent_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uploadUrl": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_upload_session",
            {"name": "f.bin", "parent_id": "01ABC"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/drive/items/01ABC:/f.bin:/createUploadSession" in url

    def test_defer_commit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uploadUrl": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_upload_session",
            {"name": "f.bin", "defer_commit": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["deferCommit"] is True

    def test_missing_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.create_upload_session", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_drive_id_and_escaped_name(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uploadUrl": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_upload_session",
            {"name": "a?b.bin", "parent_id": "01P", "drive_id": "b!d"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(
            "/drives/b!d/items/01P:/a%3Fb.bin:/createUploadSession"
        )


class TestUploadChunk:
    def test_non_final_chunk_accepted(self):
        chunk = b"A" * 327680  # exactly 320 KiB
        session = fake_session(
            [
                FakeResponse(
                    202,
                    json_body={
                        "nextExpectedRanges": ["327680-"],
                        "expirationDateTime": "2026-04-24T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.upload_chunk",
            {
                "upload_url": _UPLOAD_URL,
                "content_b64": base64.b64encode(chunk).decode(),
                "start_offset": 0,
                "total_size": 327680 * 3,
            },
            _credentials(),
        )
        assert result["uploading"] is True
        assert result["next_expected_ranges"] == ["327680-"]
        url = session.request.call_args.args[1]
        assert url == _UPLOAD_URL
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Content-Range"] == "bytes 0-327679/983040"
        assert headers["Content-Type"] == "application/octet-stream"
        # Chunk uploads go to the pre-authorized URL; no bearer on this call.
        assert "Authorization" not in headers

    def test_non_final_chunk_wrong_size_rejected(self):
        adapter = _adapter_with(fake_session([]))
        # 100 bytes isn't a multiple of 320 KiB and we claim it's not the last.
        chunk = b"A" * 100
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_chunk",
                {
                    "upload_url": _UPLOAD_URL,
                    "content_b64": base64.b64encode(chunk).decode(),
                    "start_offset": 0,
                    "total_size": 10_000_000,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "320 KiB" in exc.value.message

    def test_final_chunk_any_size(self):
        # Final chunks don't need to be 320-KiB aligned.
        chunk = b"trailing"
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "01NEW",
                        "name": "big.bin",
                        "size": 8,
                        "file": {"mimeType": "application/octet-stream"},
                        "parentReference": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.upload_chunk",
            {
                "upload_url": _UPLOAD_URL,
                "content_b64": base64.b64encode(chunk).decode(),
                "start_offset": 0,
                "total_size": 8,
            },
            _credentials(),
        )
        assert result["uploading"] is False
        assert result["item"]["id"] == "01NEW"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Content-Range"] == "bytes 0-7/8"

    def test_empty_chunk_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_chunk",
                {
                    "upload_url": _UPLOAD_URL,
                    "content_b64": "",
                    "start_offset": 0,
                    "total_size": 10,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalid_base64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_chunk",
                {
                    "upload_url": _UPLOAD_URL,
                    "content_b64": "!!!",
                    "start_offset": 0,
                    "total_size": 10,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCancelUploadSession:
    def test_cancel(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.cancel_upload_session",
            {"upload_url": _UPLOAD_URL},
            _credentials(),
        )
        assert result == {"cancelled": True}
        url = session.request.call_args.args[1]
        assert url == _UPLOAD_URL


class TestUploadUrlHosts:
    @pytest.mark.parametrize(
        "url",
        [
            "https://sn3302.up.1drv.com/up/fe6987415ace7X4e1eF866337",
            "https://contoso-my.sharepoint.com/personal/a_contoso_com/_api/v2.0"
            "/drive/items/01X/uploadSession?guid='1'&tempauth=t",
            "https://contoso.sharepoint.com/sites/s/_api/v2.0/drives/b!d"
            "/items/01X/uploadSession?guid='1'",
            "https://api.onedrive.com/rup/12345/bdc:/upload.aspx?guid=abc",
            "https://graph.microsoft.com/v1.0/uploads/abc",
        ],
    )
    def test_accepts_onedrive_upload_hosts(self, url):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.cancel_upload_session", {"upload_url": url}, _credentials()
        )
        assert session.request.call_args.args[1] == url

    @pytest.mark.parametrize(
        "url",
        [
            "http://169.254.169.254/latest/meta-data/",
            "https://169.254.169.254/latest/meta-data/",
            "https://10.0.0.5/admin",
            "https://[::1]/up/x",
            "http://contoso.sharepoint.com/up/x",
            "https://contoso.sharepoint.com:8443/up/x",
            "https://attacker.example.com@contoso.sharepoint.com/up/x",
            "https://contoso.sharepoint.com@attacker.example.com/up/x",
            "https://evilsharepoint.com/up/x",
            "https://contoso.sharepoint.com.attacker.example.com/up/x",
            "https://contoso.sharepoint-df.com/up/x",
            "/v1.0/me/drive/root",
            "file:///etc/passwd",
        ],
    )
    @pytest.mark.parametrize(
        "capability,extra",
        [
            ("onedrive.cancel_upload_session", {}),
            (
                "onedrive.upload_chunk",
                {"content_b64": "eA==", "start_offset": 0, "total_size": 1},
            ),
        ],
    )
    def test_rejects_other_destinations(self, url, capability, extra):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {"upload_url": url, **extra}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verify_probes_get_drive_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "drive1", "driveType": "personal"})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "onedrive.get_drive"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{GRAPH_BASE}/me/drive")

    def test_verify_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "invalid"}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "onedrive.get_drive"
        )
        assert not cap.get("destructive")


def test_capabilities_module_loads():
    """Mutating capabilities declare a write or destructive effect."""
    import json

    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("onedrive.") for i in ids)

    expected_mutating = {
        "onedrive.create_folder",
        "onedrive.upload_small",
        "onedrive.create_upload_session",
        "onedrive.upload_chunk",
        "onedrive.cancel_upload_session",
        "onedrive.delete_item",
        "onedrive.move_item",
        "onedrive.create_share_link",
        "onedrive.copy_item",
        "onedrive.upload_from_url",
        "onedrive.update_item",
        "onedrive.update_content",
        "onedrive.restore_item",
        "onedrive.follow_item",
        "onedrive.unfollow_item",
        "onedrive.checkout_item",
        "onedrive.checkin_item",
        "onedrive.discard_checkout",
        "onedrive.restore_version",
        "onedrive.update_permission",
        "onedrive.delete_permission",
        "onedrive.revoke_grants",
        "onedrive.invite",
        "onedrive.grant_share_access",
        "onedrive.create_bundle",
        "onedrive.add_to_bundle",
        "onedrive.remove_from_bundle",
        "onedrive.update_bundle",
        "onedrive.delete_bundle",
        "onedrive.create_subscription",
        "onedrive.renew_subscription",
        "onedrive.delete_subscription",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid in expected_mutating:
            assert cap["effect"] in ("write", "destructive"), cid
            assert "parameter_schema" in cap
        else:
            assert cap["effect"] == "read", cid
    json.dumps(CAPABILITIES)


def test_every_capability_has_a_scope_option():
    from capabilities import CAPABILITIES, SCOPE_FILES_READ_ALL

    options = CAPABILITIES[0]["scope_options"]
    listed = {c for so in options for c in so["capabilities"]}
    assert {c["capability_id"] for c in CAPABILITIES} <= listed
    read_all = next(so for so in options if so["scope"] == SCOPE_FILES_READ_ALL)
    assert read_all["default"] is False
    assert "onedrive.create_subscription" in read_all["capabilities"]


# ---- Link and path hardening -----------------------------------------------


class TestLinkAndPathHardening:
    @pytest.mark.parametrize(
        "capability,key",
        [
            ("onedrive.list_children", "next_link"),
            ("onedrive.search", "next_link"),
            ("onedrive.delta", "delta_link"),
        ],
    )
    def test_foreign_host_link_rejected(self, capability, key):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability, {key: "https://attacker.example.com/x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_http_graph_link_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.list_children",
                {"next_link": "http://graph.microsoft.com/v1.0/me/drive/root/children"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_graph_next_link_followed(self):
        link = "https://graph.microsoft.com/v1.0/me/drive/root/children?$skiptoken=X"
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("onedrive.list_children", {"next_link": link}, _credentials())
        assert session.request.call_args.args[1] == link

    @pytest.mark.parametrize(
        "cap,params,link",
        [
            (
                "onedrive.list_children",
                {"drive_id": "d1"},
                "https://graph.microsoft.com/v1.0/drives/d2/root/children?$skiptoken=X",
            ),
            (
                "onedrive.list_children",
                {},
                "https://graph.microsoft.com/v1.0/users/u2/drive/root/children",
            ),
            (
                "onedrive.delta",
                {},
                "https://graph.microsoft.com/v1.0/me/drive/../../users/u2/drive/root/delta",
            ),
            (
                "onedrive.list_versions",
                {"drive_id": "d1"},
                "https://graph.microsoft.com/v1.0/drives/d1%2F..%2Fd2/items/x/versions",
            ),
        ],
    )
    def test_link_outside_requested_drive_rejected(self, cap, params, link):
        key = "delta_link" if cap == "onedrive.delta" else "next_link"
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, {**params, key: link}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_link_in_requested_drive_followed(self):
        link = (
            "https://graph.microsoft.com/v1.0/drives/b!abc/root/children?$skiptoken=X"
        )
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.list_children",
            {"drive_id": "b!abc", "next_link": link},
            _credentials(),
        )
        assert session.request.call_args.args[1] == link

    @pytest.mark.parametrize(
        "cap,key",
        [
            ("onedrive.list_children", "next_link"),
            ("onedrive.delta", "delta_link"),
            ("onedrive.list_versions", "next_link"),
        ],
    )
    def test_me_drive_link_rewritten_to_own_drive_id_followed(self, cap, key):
        link = "https://graph.microsoft.com/v1.0/drives/b!OWN/root/delta?token=X"
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "b!own"}),
                FakeResponse(200, json_body={"value": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(cap, {key: link}, _credentials())
        assert session.request.call_args_list[0].args[1].endswith("/me/drive")
        assert session.request.call_args.args[1] == link

    def test_me_drive_link_to_another_drive_rejected(self):
        link = "https://graph.microsoft.com/v1.0/drives/b!other/root/children"
        session = fake_session([FakeResponse(200, json_body={"id": "b!own"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.list_children", {"next_link": link}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 1

    def test_item_id_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.get_item", {"item_id": "../../users/x"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/me/drive/items/..%2F..%2Fusers%2Fx")

    def test_dot_segment_path_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_item", {"path": "/Documents/../../x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_path_segments_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.get_item", {"path": "/Docs/a#b?c:d.txt"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/me/drive/root:/Docs/a%23b%3Fc%3Ad.txt")


# ---- Drives -----------------------------------------------------------------


_DRIVE = {
    "id": "b!drive1",
    "name": "OneDrive",
    "driveType": "personal",
    "webUrl": "https://onedrive.live.com",
    "owner": {"user": {"id": "u1", "displayName": "Ada"}},
    "quota": {
        "total": 100,
        "used": 40,
        "remaining": 60,
        "deleted": 0,
        "state": "normal",
    },
}


class TestDrives:
    def test_get_default_drive(self):
        session = fake_session([FakeResponse(200, json_body=_DRIVE)])
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.get_drive", {}, _credentials())
        assert session.request.call_args.args[0] == "GET"
        assert session.request.call_args.args[1].endswith("/v1.0/me/drive")
        assert result["drive"]["drive_type"] == "personal"
        assert result["drive"]["quota"]["remaining"] == 60
        assert result["drive"]["owner"]["display_name"] == "Ada"

    def test_get_drive_by_id(self):
        session = fake_session([FakeResponse(200, json_body=_DRIVE)])
        adapter = _adapter_with(session)
        adapter.execute("onedrive.get_drive", {"drive_id": "b!drive1"}, _credentials())
        assert session.request.call_args.args[1].endswith("/drives/b!drive1")

    def test_list_drives(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [_DRIVE],
                        "@odata.nextLink": "https://graph.microsoft.com/v1.0/me/drives?p=2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.list_drives", {}, _credentials())
        assert session.request.call_args.args[1].endswith("/me/drives")
        assert result["drives"][0]["id"] == "b!drive1"
        assert result["next_link"].endswith("p=2")

    def test_drive_id_routes_item_calls(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.list_children",
            {"drive_id": "b!other", "item_id": "01F"},
            _credentials(),
        )
        assert "/drives/b!other/items/01F/children" in session.request.call_args.args[1]

    def test_get_special_folder(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "01DOCS", "name": "Documents", "folder": {}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_special_folder", {"name": "documents"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith("/me/drive/special/documents")
        assert result["item"]["is_folder"] is True

    def test_special_folder_name_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_special_folder", {"name": "../root"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_followed(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"value": [{"id": "01A", "name": "a.docx", "file": {}}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.list_followed", {"top": 5}, _credentials())
        assert "/me/drive/following" in session.request.call_args.args[1]
        assert session.request.call_args.kwargs["params"] == {"$top": "5"}
        assert result["items"][0]["id"] == "01A"

    def test_list_activities_for_item(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "act1",
                                "access": {},
                                "activityDateTime": "2026-01-01T00:00:00Z",
                                "actor": {"user": {"displayName": "Xavier"}},
                                "driveItem": {"id": "01A", "name": "a.docx"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.list_activities", {"item_id": "01A"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/activities"
        )
        assert session.request.call_args.args[1].startswith(GRAPH_BASE)
        act = result["activities"][0]
        assert act["actions"] == ["access"]
        assert act["actor"]["display_name"] == "Xavier"
        assert act["recorded_at"] == "2026-01-01T00:00:00Z"
        assert act["item_id"] == "01A"

    def test_list_activities_reads_action_set_shape(self):
        activity = {
            "id": "act2",
            "action": {"edit": {}, "version": {"newVersion": "2.0"}},
            "times": {"recordedTime": "2026-02-01T00:00:00Z"},
        }
        session = fake_session([FakeResponse(200, json_body={"value": [activity]})])
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.list_activities", {}, _credentials())
        act = result["activities"][0]
        assert act["actions"] == ["edit", "version"]
        assert act["recorded_at"] == "2026-02-01T00:00:00Z"

    def test_list_activities_for_drive(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("onedrive.list_activities", {}, _credentials())
        assert session.request.call_args.args[1].endswith("/me/drive/activities")


# ---- Item operations --------------------------------------------------------


_MONITOR = "https://contoso.sharepoint.com/_api/v2.0/monitor/4A34"


def _item_body(item_id="01A", name="a.txt"):
    return {"id": item_id, "name": name, "file": {"mimeType": "text/plain"}}


class TestCopyItem:
    def test_copy_returns_monitor_url(self):
        session = fake_session(
            [FakeResponse(202, text="", headers={"Location": _MONITOR})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.copy_item",
            {
                "item_id": "01A",
                "parent_id": "01P",
                "parent_drive_id": "b!d",
                "name": "copy.txt",
                "conflict_behavior": "rename",
                "include_all_version_history": True,
            },
            _credentials(),
        )
        assert result == {"accepted": True, "monitor_url": _MONITOR}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/me/drive/items/01A/copy")
        assert call.kwargs["json"] == {
            "name": "copy.txt",
            "parentReference": {"id": "01P", "driveId": "b!d"},
            "includeAllVersionHistory": True,
        }
        assert call.kwargs["params"] == {"@microsoft.graph.conflictBehavior": "rename"}

    def test_copy_fills_target_drive_from_source_drive(self):
        session = fake_session(
            [FakeResponse(202, text="", headers={"Location": _MONITOR})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.copy_item",
            {"item_id": "01A", "drive_id": "b!src", "parent_id": "01P"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/drives/b!src/items/01A/copy")
        assert call.kwargs["json"] == {
            "parentReference": {"id": "01P", "driveId": "b!src"}
        }

    def test_copy_status_non_json_is_upstream_error(self):
        session = fake_session([FakeResponse(202, text="<html>busy</html>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_copy_status", {"monitor_url": _MONITOR}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_copy_status_in_progress(self):
        session = fake_session(
            [
                FakeResponse(
                    202,
                    json_body={
                        "status": "inProgress",
                        "percentageComplete": 40,
                        "resourceId": "01NEW",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_copy_status", {"monitor_url": _MONITOR}, _credentials()
        )
        assert result["status"] == "inProgress"
        assert result["percent_complete"] == 40
        assert result["resource_id"] == "01NEW"
        call = session.request.call_args
        assert call.args[1] == _MONITOR
        assert "Authorization" not in (call.kwargs.get("headers") or {})
        assert call.kwargs["allow_redirects"] is False

    def test_copy_status_redirect_means_done(self):
        session = fake_session(
            [
                FakeResponse(
                    303, text="", headers={"Location": "https://api.onedrive.com/x"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_copy_status",
            {"monitor_url": "https://api.onedrive.com/v1.0/monitor/1"},
            _credentials(),
        )
        assert result["status"] == "completed"
        assert result["resource_location"] == "https://api.onedrive.com/x"

    @pytest.mark.parametrize(
        "url",
        [
            "https://attacker.example.com/monitor",
            "https://evilsharepoint.com/monitor",
            "http://contoso.sharepoint.com/monitor",
            "https://contoso.sharepoint.com:8443/monitor",
            "file:///etc/passwd",
        ],
    )
    def test_copy_status_rejects_foreign_url(self, url):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_copy_status", {"monitor_url": url}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestUploadFromUrl:
    _MONITOR_PERSONAL = "https://api.onedrive.com/v1.0/monitor/abc"

    def test_posts_source_url_async(self):
        session = fake_session(
            [FakeResponse(202, text="", headers={"Location": self._MONITOR_PERSONAL})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.upload_from_url",
            {
                "source_url": "https://example.com/cat.jpg",
                "name": "cat.jpg",
                "parent_path": "/Pictures",
            },
            _credentials(),
        )
        assert result == {"accepted": True, "monitor_url": self._MONITOR_PERSONAL}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/me/drive/root:/Pictures:/children")
        assert call.kwargs["json"] == {
            "@microsoft.graph.sourceUrl": "https://example.com/cat.jpg",
            "name": "cat.jpg",
            "file": {},
        }
        assert "respond-async" in call.kwargs["headers"]["Prefer"]
        assert call.kwargs["headers"]["Authorization"] == "Bearer tkn"

    def test_defaults_to_root_by_parent_id(self):
        session = fake_session([FakeResponse(202, text="", headers={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.upload_from_url",
            {"source_url": "http://example.com/a", "name": "a"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith("/me/drive/root/children")

    @pytest.mark.parametrize(
        "source_url", ["file:///etc/passwd", "ftp://example.com/a", "not a url"]
    )
    def test_rejects_non_http_source(self, source_url):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.upload_from_url",
                {"source_url": source_url, "name": "a"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestUpdateItem:
    def test_patch_fields_and_if_match(self):
        session = fake_session([FakeResponse(200, json_body=_item_body())])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.update_item",
            {
                "item_id": "01A",
                "description": "notes",
                "modified_at": "2026-01-31T09:00:00Z",
                "if_match": "etag1",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "description": "notes",
            "fileSystemInfo": {"lastModifiedDateTime": "2026-01-31T09:00:00Z"},
        }
        assert call.kwargs["headers"]["If-Match"] == "etag1"

    def test_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.update_item", {"item_id": "01A"}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestUpdateContent:
    def test_put_bytes_to_item(self):
        session = fake_session([FakeResponse(200, json_body=_item_body())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.update_content",
            {"item_id": "01A", "content_b64": base64.b64encode(b"new").decode()},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/me/drive/items/01A/content")
        assert call.kwargs["data"] == b"new"
        assert call.kwargs["headers"]["Authorization"] == "Bearer tkn"
        assert result["item"]["id"] == "01A"

    def test_non_json_is_upstream_error(self):
        session = fake_session([FakeResponse(200, text="not json")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.update_content",
                {"item_id": "01A", "content_b64": base64.b64encode(b"x").decode()},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_oversize_rejected(self):
        adapter = _adapter_with(fake_session([]))
        big = base64.b64encode(b"x" * (SMALL_UPLOAD_LIMIT + 1)).decode()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.update_content",
                {"item_id": "01A", "content_b64": big},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestItemActions:
    def test_restore(self):
        session = fake_session([FakeResponse(200, json_body=_item_body())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.restore_item",
            {"item_id": "01A", "parent_id": "01P", "name": "back.txt"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/drive/items/01A/restore")
        assert call.kwargs["json"] == {
            "parentReference": {"id": "01P"},
            "name": "back.txt",
        }
        assert result["item"]["id"] == "01A"

    def test_preview(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "getUrl": "https://contoso.sharepoint.com/embed?x=1",
                        "postUrl": "https://contoso.sharepoint.com/embed_post",
                        "postParameters": "a=1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.preview_item", {"item_id": "01A", "page": 2}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/drive/items/01A/preview")
        assert call.kwargs["json"] == {"page": "2"}
        assert result["get_url"].endswith("x=1")
        assert result["post_parameters"] == "a=1"

    def test_thumbnails(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "0",
                                "small": {
                                    "url": "https://t/s",
                                    "width": 96,
                                    "height": 96,
                                },
                                "large": {
                                    "url": "https://t/l",
                                    "width": 800,
                                    "height": 600,
                                },
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.list_thumbnails", {"path": "/Pictures/a.jpg"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/root:/Pictures/a.jpg:/thumbnails"
        )
        thumb = result["thumbnails"][0]
        assert thumb["small"]["width"] == 96
        assert "medium" not in thumb

    @pytest.mark.parametrize(
        "capability,suffix,expected",
        [
            ("onedrive.unfollow_item", "/unfollow", {"unfollowed": True}),
            ("onedrive.checkout_item", "/checkout", {"checked_out": True}),
            ("onedrive.discard_checkout", "/discardCheckout", {"discarded": True}),
        ],
    )
    def test_no_content_actions(self, capability, suffix, expected):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"item_id": "01A"}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(f"/me/drive/items/01A{suffix}")
        assert result == expected

    def test_follow(self):
        session = fake_session([FakeResponse(200, json_body=_item_body())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.follow_item", {"item_id": "01A"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith("/me/drive/items/01A/follow")
        assert result["item"]["name"] == "a.txt"

    def test_checkin(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.checkin_item",
            {"item_id": "01A", "comment": "done", "check_in_as": "published"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/drive/items/01A/checkin")
        assert call.kwargs["json"] == {"comment": "done", "checkInAs": "published"}


_STAT = {
    "startDateTime": "2026-01-01T00:00:00Z",
    "endDateTime": "2026-01-02T00:00:00Z",
    "access": {"actionCount": 5, "actorCount": 2},
    "edit": {"actionCount": 1, "actorCount": 1},
}


class TestAnalytics:
    def test_last_seven_days(self):
        session = fake_session([FakeResponse(200, json_body=_STAT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_item_analytics",
            {"item_id": "01A", "period": "last_seven_days"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/analytics/lastSevenDays"
        )
        assert result["stats"]["access"] == {"action_count": 5, "actor_count": 2}
        assert result["stats"]["delete"] == {"action_count": None, "actor_count": None}

    def test_bad_period(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_item_analytics",
                {"item_id": "01A", "period": "forever"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_by_interval(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_STAT]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_activities_by_interval",
            {
                "item_id": "01A",
                "start": "2026-01-01",
                "end": "2026-01-31",
                "interval": "week",
            },
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/getActivitiesByInterval(startDateTime='2026-01-01',"
            "endDateTime='2026-01-31',interval='week')"
        )
        assert result["stats"][0]["edit"]["action_count"] == 1

    def test_interval_dates_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_activities_by_interval",
                {"item_id": "01A", "start": "2026-01-01')/x", "end": "2026-01-31"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestAdditiveItemParams:
    def test_permanent_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.delete_item",
            {"item_id": "01A", "permanent": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/me/drive/items/01A/permanentDelete")
        assert result == {"deleted": True}

    def test_download_format(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="",
                    headers={"Content-Type": "application/pdf"},
                    content=b"%PDF",
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.download", {"item_id": "01A", "format": "pdf"}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == {"format": "pdf"}
        assert base64.b64decode(result["content_b64"]) == b"%PDF"

    def test_download_bad_format(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.download", {"item_id": "01A", "format": "exe"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delta_latest_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/drive/root/delta?token=T9",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.delta", {"token": "latest"}, _credentials())
        assert session.request.call_args.args[1].endswith(
            "/me/drive/root/delta?token=latest"
        )
        assert result["next_delta_link"].endswith("token=T9")


# ---- Versions ---------------------------------------------------------------


_VERSION = {
    "id": "3.0",
    "size": 12,
    "lastModifiedDateTime": "2026-02-01T00:00:00Z",
    "lastModifiedBy": {"user": {"displayName": "Ada"}},
}


class TestVersions:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_VERSION]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.list_versions", {"item_id": "01A"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/versions"
        )
        assert result["versions"][0] == {
            "id": "3.0",
            "size": 12,
            "modified_at": "2026-02-01T00:00:00Z",
            "modified_by": {"id": None, "display_name": "Ada", "email": None},
            "publication_level": None,
        }

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_VERSION)])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.get_version",
            {"item_id": "01A", "version_id": "3.0"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/versions/3.0"
        )

    def test_download(self):
        session = fake_session(
            [
                FakeResponse(
                    200, text="", headers={"Content-Type": "text/plain"}, content=b"old"
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.download_version",
            {"item_id": "01A", "version_id": "2.0"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/versions/2.0/content"
        )
        assert base64.b64decode(result["content_b64"]) == b"old"
        assert result["size"] == 3

    def test_restore(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.restore_version",
            {"item_id": "01A", "version_id": "2.0"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/me/drive/items/01A/versions/2.0/restoreVersion")
        assert result == {"restored": True}

    def test_version_id_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.get_version", {"item_id": "01A"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- Permissions and sharing ------------------------------------------------


_PERMISSION = {
    "id": "perm1",
    "roles": ["write"],
    "shareId": "s!abc",
    "link": {"type": "edit", "scope": "users", "webUrl": "https://1drv.ms/x"},
    "grantedToIdentitiesV2": [{"user": {"email": "bob@example.com"}}],
}


class TestPermissions:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_PERMISSION]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.list_permissions", {"item_id": "01A"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/permissions"
        )
        perm = result["permissions"][0]
        assert perm["roles"] == ["write"]
        assert perm["link"]["web_url"] == "https://1drv.ms/x"
        assert perm["granted_to_identities"][0]["email"] == "bob@example.com"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_PERMISSION)])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.get_permission",
            {"item_id": "01A", "permission_id": "perm1"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/me/drive/items/01A/permissions/perm1"
        )

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body=_PERMISSION)])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.update_permission",
            {"item_id": "01A", "permission_id": "perm1", "roles": ["read"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"roles": ["read"]}

    def test_update_requires_roles(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.update_permission",
                {
                    "item_id": "01A",
                    "permission_id": "perm1",
                    "expiration_datetime": "2026-12-31T00:00:00Z",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.delete_permission",
            {"item_id": "01A", "permission_id": "perm1"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result == {"deleted": True}

    def test_revoke_grants(self):
        session = fake_session([FakeResponse(200, json_body=_PERMISSION)])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.revoke_grants",
            {"item_id": "01A", "permission_id": "perm1", "emails": ["bob@example.com"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/permissions/perm1/revokeGrants")
        assert call.kwargs["json"] == {"grantees": [{"email": "bob@example.com"}]}

    def test_invite(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_PERMISSION]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.invite",
            {
                "item_id": "01A",
                "emails": ["bob@example.com"],
                "roles": ["write"],
                "message": "hi",
                "send_invitation": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/drive/items/01A/invite")
        assert call.kwargs["json"] == {
            "recipients": [{"email": "bob@example.com"}],
            "roles": ["write"],
            "requireSignIn": True,
            "sendInvitation": False,
            "message": "hi",
        }
        assert result["permissions"][0]["id"] == "perm1"

    def test_invite_rejects_bad_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.invite",
                {"item_id": "01A", "emails": ["nobody"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_share_link_for_specific_people(self):
        session = fake_session([FakeResponse(200, json_body={"id": "p", "link": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_share_link",
            {"item_id": "01A", "scope": "users", "recipients": ["bob@example.com"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["scope"] == "users"
        assert body["recipients"] == [{"email": "bob@example.com"}]


class TestShares:
    def test_get_shared_item_from_url(self):
        url = "https://onedrive.live.com/redir?resid=1231244193912!12"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "987def!654",
                        "name": "Review.pptx",
                        "file": {},
                        "parentReference": {"driveId": "987def"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_shared_item",
            {"share_url": url, "redeem": True},
            _credentials(),
        )
        token = "u!" + base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
        call = session.request.call_args
        assert call.args[1].endswith(f"/shares/{token}/driveItem")
        assert "redeemSharingLinkIfNecessary" in call.kwargs["headers"]["Prefer"]
        assert result["item"]["drive_id"] == "987def"

    def test_share_target_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("onedrive.get_shared_item", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_share_url_must_be_web_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.get_shared_item",
                {"share_url": "javascript:x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_grant(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_PERMISSION]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.grant_share_access",
            {"share_id": "s!abc", "emails": ["bob@example.com"], "roles": ["write"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/shares/s!abc/permission/grant")
        assert call.kwargs["json"] == {
            "recipients": [{"email": "bob@example.com"}],
            "roles": ["write"],
        }


# ---- Bundles ----------------------------------------------------------------


_BUNDLE = {
    "id": "B1",
    "name": "Trip",
    "bundle": {"childCount": 2, "album": {}},
    "parentReference": {"driveId": "d1"},
}


class TestBundles:
    def test_list_albums(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_BUNDLE]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.list_bundles", {"albums_only": True}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/drive/bundles")
        assert call.kwargs["params"]["$filter"] == "bundle/album ne null"
        assert result["bundles"][0]["is_album"] is True
        assert result["bundles"][0]["child_count"] == 2

    def test_get_with_children(self):
        body = {**_BUNDLE, "children": [{"id": "01A", "name": "a.jpg", "file": {}}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.get_bundle",
            {"bundle_id": "B1", "include_children": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/drive/bundles/B1")
        assert call.kwargs["params"] == {"$expand": "children"}
        assert result["bundle"]["children"][0]["id"] == "01A"

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body=_BUNDLE)])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_bundle",
            {"name": "Trip", "item_ids": ["01A", "01B"], "album": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Trip",
            "@microsoft.graph.conflictBehavior": "fail",
            "bundle": {"album": {}},
            "children": [{"id": "01A"}, {"id": "01B"}],
        }

    def test_create_requires_item_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.create_bundle",
                {"name": "Trip", "item_ids": "01A"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_and_remove(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "01C", "name": "c.jpg"}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.add_to_bundle",
            {"bundle_id": "B1", "item_id": "01C"},
            _credentials(),
        )
        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/me/drive/bundles/B1/children")
        assert first.kwargs["json"] == {"id": "01C"}
        result = adapter.execute(
            "onedrive.remove_from_bundle",
            {"bundle_id": "B1", "item_id": "01C"},
            _credentials(),
        )
        second = session.request.call_args_list[1]
        assert second.args[0] == "DELETE"
        assert second.args[1].endswith("/me/drive/bundles/B1/children/01C")
        assert result == {"removed": True}

    def test_rename_and_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body=_BUNDLE), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.update_bundle", {"bundle_id": "B1", "name": "New"}, _credentials()
        )
        first = session.request.call_args_list[0]
        assert first.args[0] == "PATCH"
        assert first.args[1].endswith("/me/drive/items/B1")
        assert first.kwargs["json"] == {"name": "New"}
        adapter.execute("onedrive.delete_bundle", {"bundle_id": "B1"}, _credentials())
        second = session.request.call_args_list[1]
        assert second.args[0] == "DELETE"
        assert second.args[1].endswith("/me/drive/items/B1")


# ---- Subscriptions ----------------------------------------------------------


_SUB = {
    "id": "sub1",
    "resource": "me/drive/root",
    "changeType": "updated",
    "notificationUrl": "https://hooks.example.com/od",
    "expirationDateTime": "2026-11-20T00:00:00Z",
    "clientState": "s3cret",
}


class TestSubscriptions:
    def test_create_on_root_scrubs_client_state(self):
        session = fake_session([FakeResponse(201, json_body=_SUB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "onedrive.create_subscription",
            {
                "notification_url": "https://hooks.example.com/od",
                "expiration_datetime": "2026-11-20T00:00:00Z",
                "client_state": "s3cret",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v1.0/subscriptions")
        assert call.kwargs["json"] == {
            "changeType": "updated",
            "notificationUrl": "https://hooks.example.com/od",
            "resource": "me/drive/root",
            "expirationDateTime": "2026-11-20T00:00:00Z",
            "clientState": "s3cret",
        }
        sub = result["subscription"]
        assert sub["has_client_state"] is True
        assert "s3cret" not in str(result)

    def test_create_on_folder(self):
        session = fake_session([FakeResponse(201, json_body=_SUB)])
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.create_subscription",
            {
                "notification_url": "https://hooks.example.com/od",
                "expiration_datetime": "2026-11-20T00:00:00Z",
                "item_id": "01F",
                "include_security_webhooks": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.kwargs["json"]["resource"] == "me/drive/items/01F"
        assert "includesecuritywebhooks" in call.kwargs["headers"]["Prefer"]

    def test_create_requires_https(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "onedrive.create_subscription",
                {
                    "notification_url": "http://hooks.example.com/od",
                    "expiration_datetime": "2026-11-20T00:00:00Z",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_keeps_drive_resources(self):
        other = {**_SUB, "id": "sub2", "resource": "me/messages"}
        session = fake_session([FakeResponse(200, json_body={"value": [_SUB, other]})])
        adapter = _adapter_with(session)
        result = adapter.execute("onedrive.list_subscriptions", {}, _credentials())
        assert [s["id"] for s in result["subscriptions"]] == ["sub1"]
        assert "s3cret" not in str(result)

    def test_get_renew_delete(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_SUB),
                FakeResponse(200, json_body=_SUB),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "onedrive.get_subscription", {"subscription_id": "sub1"}, _credentials()
        )
        adapter.execute(
            "onedrive.renew_subscription",
            {"subscription_id": "sub1", "expiration_datetime": "2026-12-01T00:00:00Z"},
            _credentials(),
        )
        result = adapter.execute(
            "onedrive.delete_subscription", {"subscription_id": "sub1"}, _credentials()
        )
        calls = session.request.call_args_list
        assert [c.args[0] for c in calls] == ["GET", "PATCH", "DELETE"]
        assert all(c.args[1].endswith("/subscriptions/sub1") for c in calls)
        assert calls[1].kwargs["json"] == {"expirationDateTime": "2026-12-01T00:00:00Z"}
        assert result == {"deleted": True}
