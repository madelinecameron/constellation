"""Tests for the Google Drive adapter."""

import base64

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import (
    DRIVE_BASE,
    SMALL_UPLOAD_LIMIT,
    UPLOAD_BASE,
    GoogleDriveAdapter,
)


def _adapter_with(session, upload_session=None) -> GoogleDriveAdapter:
    adapter = GoogleDriveAdapter(client_id="cid", client_secret="csec")
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=DRIVE_BASE,
        session=session if session else _make_fake(session),
        backoff_base=0,
        backoff_max=0,
    )
    adapter._upload_http_factory = lambda session=None: HTTPClient(
        base_url=UPLOAD_BASE,
        session=session if session else _make_fake(session),
        backoff_base=0,
        backoff_max=0,
    )

    # Bind a per-call factory using closures so the test can drive each Drive call.
    drive_session = session
    upload_sess = upload_session

    def _drive(session=None):
        return HTTPClient(
            base_url=DRIVE_BASE, session=drive_session, backoff_base=0, backoff_max=0
        )

    def _upload(session=None):
        return HTTPClient(
            base_url=UPLOAD_BASE,
            session=upload_sess or drive_session,
            backoff_base=0,
            backoff_max=0,
        )

    adapter._http_factory = _drive
    adapter._upload_http_factory = _upload
    return adapter


def _make_fake(session):
    # Helper to keep the type-checker happy when the test passes None.
    return session if session else fake_session([])


def _credentials() -> dict:
    return {"access_token": "tkn", "expires_in": 3600}


# ---- list_files -------------------------------------------------------------


class TestListFiles:
    def test_returns_stripped_files(self):
        body = load_fixture(__file__, "list_files.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("google_drive.list_files", {}, _credentials())
        assert len(result["files"]) == 2
        assert result["files"][0]["name"] == "Quarterly Report.pdf"
        assert result["files"][0]["size"] == 248512
        assert result["files"][1]["is_folder"] is True
        assert result["next_page_token"].startswith("~!!~")

    def test_q_filter_passed(self):
        session = fake_session([FakeResponse(200, json_body={"files": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.list_files",
            {"q": "'parent' in parents", "page_size": 25},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["q"] == "'parent' in parents"
        assert params["pageSize"] == "25"

    def test_bearer_auth(self):
        session = fake_session([FakeResponse(200, json_body={"files": []})])
        adapter = _adapter_with(session)
        adapter.execute("google_drive.list_files", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer tkn"


# ---- get_file ---------------------------------------------------------------


class TestGetFile:
    def test_returns_stripped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "name": "x",
                        "mimeType": "text/plain",
                        "size": "5",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_file", {"file_id": "abc"}, _credentials()
        )
        assert result["file"]["id"] == "abc"
        assert result["file"]["size"] == 5

    def test_file_id_is_one_path_segment(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.get_file", {"file_id": "a/../about?x=1"}, _credentials()
        )
        assert session.request.call_args.args[1] == (
            f"{DRIVE_BASE}/files/a%2F..%2Fabout%3Fx%3D1"
        )

    @pytest.mark.parametrize("file_id", ["..", "."])
    def test_dot_file_id_is_rejected(self, file_id):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.delete_file", {"file_id": file_id}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_drive.get_file", {"file_id": "x"}, _credentials())
        assert exc.value.code == NOT_FOUND


# ---- create_folder ----------------------------------------------------------


class TestCreateFolder:
    def test_with_parent(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "newid",
                        "name": "Project X",
                        "mimeType": "application/vnd.google-apps.folder",
                        "parents": ["pid"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.create_folder",
            {"name": "Project X", "parent_id": "pid"},
            _credentials(),
        )
        assert result["file"]["is_folder"] is True
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "name": "Project X",
            "mimeType": "application/vnd.google-apps.folder",
            "parents": ["pid"],
        }


# ---- upload_small -----------------------------------------------------------


class TestUploadSmall:
    def test_multipart_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "uploaded",
                        "name": "hi.txt",
                        "mimeType": "text/plain",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.upload_small",
            {
                "name": "hi.txt",
                "content_b64": base64.b64encode(b"hello").decode(),
                "mime_type": "text/plain",
            },
            _credentials(),
        )
        assert result["file"]["id"] == "uploaded"
        # multipart payload should contain both the metadata and body.
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["uploadType"] == "multipart"
        assert b"hi.txt" in kwargs["data"]
        assert b"hello" in kwargs["data"]
        assert kwargs["headers"]["Content-Type"].startswith("multipart/related")

    def test_oversize_rejected(self):
        adapter = _adapter_with(fake_session([]))
        too_big = base64.b64encode(b"x" * (SMALL_UPLOAD_LIMIT + 1)).decode()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.upload_small",
                {"name": "n", "content_b64": too_big},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- download ---------------------------------------------------------------


class TestDownload:
    def test_regular_file(self):
        # First call: metadata. Second: file bytes.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "name": "report.pdf",
                        "mimeType": "application/pdf",
                        "size": "5",
                    },
                ),
                FakeResponse(
                    200,
                    text="",
                    headers={"Content-Type": "application/pdf", "Content-Length": "5"},
                    content=b"PDF.x",
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.download", {"file_id": "abc"}, _credentials()
        )
        assert result["content_type"] == "application/pdf"
        assert base64.b64decode(result["content_b64"]) == b"PDF.x"
        # Second call has alt=media query.
        second = session.request.call_args_list[1].kwargs["params"]
        assert second["alt"] == "media"

    def test_workspace_doc_exported_to_pdf(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "doc1",
                        "name": "Plan",
                        "mimeType": "application/vnd.google-apps.document",
                    },
                ),
                FakeResponse(
                    200,
                    text="",
                    headers={"Content-Length": "3"},
                    content=b"PDF",
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.download", {"file_id": "doc1"}, _credentials()
        )
        assert result["content_type"] == "application/pdf"
        # Second call is /export?mimeType=application/pdf
        second = session.request.call_args_list[1]
        assert second.args[1].endswith("/export")
        assert second.kwargs["params"]["mimeType"] == "application/pdf"


# ---- delete / move / share -------------------------------------------------


class TestDelete:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.delete_file", {"file_id": "abc"}, _credentials()
        )
        assert result == {"deleted": True, "file_id": "abc"}


class TestMove:
    def test_rename_only(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "name": "renamed",
                        "mimeType": "text/plain",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.move_file",
            {"file_id": "abc", "new_name": "renamed"},
            _credentials(),
        )
        assert result["file"]["name"] == "renamed"
        body = session.request.call_args.kwargs["json"]
        assert body == {"name": "renamed"}

    def test_change_parent(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "abc", "name": "x", "mimeType": "text/plain"}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.move_file",
            {
                "file_id": "abc",
                "parent_id": "newparent",
                "current_parent_id": "oldparent",
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["addParents"] == "newparent"
        assert params["removeParents"] == "oldparent"

    def test_no_changes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.move_file", {"file_id": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestShare:
    def test_user_share(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "perm1",
                        "type": "user",
                        "role": "reader",
                        "emailAddress": "alice@example.com",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.share",
            {
                "file_id": "abc",
                "type": "user",
                "role": "reader",
                "email_address": "alice@example.com",
            },
            _credentials(),
        )
        assert result["permission_id"] == "perm1"
        body = session.request.call_args.kwargs["json"]
        assert body["emailAddress"] == "alice@example.com"
        params = session.request.call_args.kwargs["params"]
        assert params["sendNotificationEmail"] == "false"

    def test_user_requires_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.share",
                {"file_id": "abc", "type": "user", "role": "reader"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- changes ----------------------------------------------------------------


class TestChanges:
    def test_start_changes(self):
        session = fake_session(
            [FakeResponse(200, json_body={"startPageToken": "12345"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_drive.start_changes", {}, _credentials())
        assert result["start_page_token"] == "12345"

    def test_list_changes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "newStartPageToken": "12346",
                        "changes": [
                            {
                                "fileId": "abc",
                                "changeType": "file",
                                "time": "2026-04-23T15:00:00Z",
                                "removed": False,
                                "file": {
                                    "id": "abc",
                                    "name": "edited.txt",
                                    "mimeType": "text/plain",
                                },
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_changes",
            {"page_token": "12345"},
            _credentials(),
        )
        assert result["new_start_page_token"] == "12346"
        assert len(result["changes"]) == 1
        assert result["changes"][0]["file_id"] == "abc"


# ---- resumable upload ------------------------------------------------------


_UPLOAD_URL = (
    "https://www.googleapis.com/upload/drive/v3/files"
    "?uploadType=resumable&upload_id=ABC123"
)


class TestCreateUploadSession:
    def test_returns_upload_url_from_location(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={},
                    headers={"Location": _UPLOAD_URL},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.create_upload_session",
            {
                "name": "big.bin",
                "total_size": 10_000_000,
                "mime_type": "application/octet-stream",
                "parent_id": "parent1",
                "description": "big blob",
            },
            _credentials(),
        )
        assert result["upload_url"] == _UPLOAD_URL
        assert result["total_size"] == 10_000_000
        assert result["mime_type"] == "application/octet-stream"

        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["uploadType"] == "resumable"
        assert kwargs["headers"]["X-Upload-Content-Type"] == "application/octet-stream"
        assert kwargs["headers"]["X-Upload-Content-Length"] == "10000000"
        body = kwargs["json"]
        assert body["name"] == "big.bin"
        assert body["parents"] == ["parent1"]
        assert body["description"] == "big blob"
        assert body["mimeType"] == "application/octet-stream"

    def test_missing_location_raises(self):
        session = fake_session([FakeResponse(200, json_body={}, headers={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.create_upload_session",
                {"name": "x", "total_size": 1000},
                _credentials(),
            )
        assert "Location" in exc.value.message

    def test_default_mime_type(self):
        session = fake_session(
            [FakeResponse(200, headers={"Location": _UPLOAD_URL}, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_upload_session",
            {"name": "x", "total_size": 10},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Upload-Content-Type"] == "application/octet-stream"


class TestUploadChunk:
    @pytest.mark.parametrize(
        "upload_url",
        [
            "https://evil.example/upload/drive/v3/files?upload_id=ABC123",
            "http://www.googleapis.com/upload/drive/v3/files?upload_id=ABC123",
            "https://www.googleapis.com.evil.example/upload/drive/v3/files",
            "https://www.googleapis.com/upload/drive/v3/files/../../../drive/v3/files/x",
            "https://www.googleapis.com/upload/drive/v3/files/%2e%2e/%2e%2e/x",
            "/upload/drive/v3/files?upload_id=ABC123",
        ],
    )
    def test_rejects_foreign_upload_url(self, upload_url):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "google_drive.upload_chunk",
                {
                    "upload_url": upload_url,
                    "content_b64": base64.b64encode(b"x").decode(),
                    "start_offset": 0,
                    "total_size": 1,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_accepts_update_session_url(self):
        url = (
            "https://www.googleapis.com/upload/drive/v3/files/FILE1"
            "?uploadType=resumable&upload_id=ABC123"
        )
        session = fake_session([FakeResponse(200, json_body={"id": "FILE1"})])
        _adapter_with(session).execute(
            "google_drive.upload_chunk",
            {
                "upload_url": url,
                "content_b64": base64.b64encode(b"x").decode(),
                "start_offset": 0,
                "total_size": 1,
            },
            _credentials(),
        )
        assert session.request.call_args.args == ("PUT", url)

    def test_non_final_chunk_returns_308(self):
        chunk = b"A" * 262144  # exactly 256 KiB
        session = fake_session(
            [FakeResponse(308, headers={"Range": "bytes=0-262143"}, text="")]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.upload_chunk",
            {
                "upload_url": _UPLOAD_URL,
                "content_b64": base64.b64encode(chunk).decode(),
                "start_offset": 0,
                "total_size": 262144 * 3,
            },
            _credentials(),
        )
        assert result["uploading"] is True
        assert result["bytes_received"] == 262144
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Content-Range"] == "bytes 0-262143/786432"

    def test_final_chunk_any_size(self):
        chunk = b"tail"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "name": "big.bin",
                        "mimeType": "application/octet-stream",
                        "size": "4",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.upload_chunk",
            {
                "upload_url": _UPLOAD_URL,
                "content_b64": base64.b64encode(chunk).decode(),
                "start_offset": 0,
                "total_size": 4,
            },
            _credentials(),
        )
        assert result["uploading"] is False
        assert result["file"]["id"] == "abc"

    def test_non_final_chunk_wrong_size_rejected(self):
        adapter = _adapter_with(fake_session([]))
        chunk = b"B" * 100
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.upload_chunk",
                {
                    "upload_url": _UPLOAD_URL,
                    "content_b64": base64.b64encode(chunk).decode(),
                    "start_offset": 0,
                    "total_size": 10_000_000,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "256 KiB" in exc.value.message

    def test_missing_range_header_defaults_to_zero_received(self):
        chunk = b"A" * 262144
        session = fake_session([FakeResponse(308, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.upload_chunk",
            {
                "upload_url": _UPLOAD_URL,
                "content_b64": base64.b64encode(chunk).decode(),
                "start_offset": 0,
                "total_size": 262144 * 3,
            },
            _credentials(),
        )
        assert result == {"uploading": True, "bytes_received": 0}

    def test_empty_chunk_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.upload_chunk",
                {
                    "upload_url": _UPLOAD_URL,
                    "content_b64": "",
                    "start_offset": 0,
                    "total_size": 10,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_gets_about(self):
        session = fake_session([FakeResponse(200, json_body={"user": {}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "google_drive.get_about"
        assert session.request.call_count == 1
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/about")

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": {}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "google_drive.get_about"
        )
        assert not cap.get("destructive")


def test_capabilities_module_loads():
    """Destructive capabilities declare the SDK flag."""
    import json

    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("google_drive.") for i in ids)

    expected_destructive = {
        "google_drive.create_folder",
        "google_drive.upload_small",
        "google_drive.create_upload_session",
        "google_drive.upload_chunk",
        "google_drive.delete_file",
        "google_drive.move_file",
        "google_drive.share",
        "google_drive.create_file",
        "google_drive.create_shortcut",
        "google_drive.copy_file",
        "google_drive.update_file",
        "google_drive.update_file_content",
        "google_drive.trash_file",
        "google_drive.untrash_file",
        "google_drive.empty_trash",
        "google_drive.modify_labels",
        "google_drive.create_drive",
        "google_drive.update_drive",
        "google_drive.delete_drive",
        "google_drive.hide_drive",
        "google_drive.unhide_drive",
        "google_drive.update_permission",
        "google_drive.delete_permission",
        "google_drive.resolve_access_proposal",
        "google_drive.start_approval",
        "google_drive.approve_approval",
        "google_drive.decline_approval",
        "google_drive.cancel_approval",
        "google_drive.comment_on_approval",
        "google_drive.reassign_approval",
        "google_drive.create_comment",
        "google_drive.update_comment",
        "google_drive.delete_comment",
        "google_drive.create_reply",
        "google_drive.update_reply",
        "google_drive.delete_reply",
        "google_drive.update_revision",
        "google_drive.delete_revision",
        "google_drive.watch_changes",
        "google_drive.watch_file",
        "google_drive.stop_channel",
        "google_drive.create_update_session",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid in expected_destructive:
            assert cap.get("destructive") is True, f"{cid} missing destructive"
            assert "parameter_schema" in cap
        else:
            assert cap.get("destructive") is not True
    json.dumps(CAPABILITIES)


# ---- file management --------------------------------------------------------


def _call(session, index=-1):
    """Return (method, url, kwargs) for one recorded request."""
    call = session.request.call_args_list[index]
    return call.args[0], call.args[1], call.kwargs


_FILE_BODY = {"id": "f1", "name": "Doc", "mimeType": "text/plain"}


class TestCreateFile:
    def test_metadata_only_create(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.create_file",
            {
                "name": "Plan",
                "mime_type": "application/vnd.google-apps.document",
                "parent_id": "p1",
                "starred": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{DRIVE_BASE}/files"
        assert kwargs["json"] == {
            "name": "Plan",
            "mimeType": "application/vnd.google-apps.document",
            "parents": ["p1"],
            "starred": True,
        }
        assert kwargs["params"]["supportsAllDrives"] == "true"
        assert result["file"]["id"] == "f1"


class TestCreateShortcut:
    def test_shortcut_body(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_shortcut",
            {"name": "Link", "target_id": "t1", "parent_id": "p1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files")
        assert kwargs["json"] == {
            "name": "Link",
            "mimeType": "application/vnd.google-apps.shortcut",
            "shortcutDetails": {"targetId": "t1"},
            "parents": ["p1"],
        }

    def test_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.create_shortcut", {"name": "Link"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestCopyFile:
    def test_copy(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.copy_file",
            {"file_id": "src", "name": "Copy", "parent_id": "p2"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/src/copy")
        assert kwargs["json"] == {"name": "Copy", "parents": ["p2"]}
        assert result["file"]["name"] == "Doc"


class TestUpdateFile:
    def test_maps_fields(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_file",
            {
                "file_id": "f1",
                "description": "notes",
                "starred": False,
                "copy_requires_writer_permission": True,
                "app_properties": {"k": "v"},
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1")
        assert kwargs["json"] == {
            "description": "notes",
            "appProperties": {"k": "v"},
            "starred": False,
            "copyRequiresWriterPermission": True,
        }

    def test_nothing_to_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_file", {"file_id": "f1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateFileContent:
    def test_multipart_patch_to_upload_host(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_file_content",
            {
                "file_id": "f1",
                "content_b64": base64.b64encode(b"new bytes").decode(),
                "mime_type": "text/plain",
                "keep_revision_forever": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{UPLOAD_BASE}/files/f1")
        assert kwargs["params"]["uploadType"] == "multipart"
        assert kwargs["params"]["keepRevisionForever"] == "true"
        assert b"new bytes" in kwargs["data"]
        assert kwargs["headers"]["Content-Type"].startswith("multipart/related")

    def test_non_json_response_is_upstream_error(self):
        session = fake_session([FakeResponse(200, text="<html>oops</html>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_file_content",
                {"file_id": "f1", "content_b64": base64.b64encode(b"x").decode()},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_oversize_rejected(self):
        adapter = _adapter_with(fake_session([]))
        too_big = base64.b64encode(b"x" * (SMALL_UPLOAD_LIMIT + 1)).decode()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_file_content",
                {"file_id": "f1", "content_b64": too_big},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTrash:
    @pytest.mark.parametrize(
        "capability,flag",
        [("google_drive.trash_file", True), ("google_drive.untrash_file", False)],
    )
    def test_sets_trashed_flag(self, capability, flag):
        session = fake_session(
            [FakeResponse(200, json_body={**_FILE_BODY, "trashed": flag})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"file_id": "f1"}, _credentials())
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1")
        assert kwargs["json"] == {"trashed": flag}
        assert result["file"]["trashed"] is flag

    def test_empty_trash_for_shared_drive(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.empty_trash", {"drive_id": "d1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{DRIVE_BASE}/files/trash")
        assert kwargs["params"] == {"driveId": "d1"}
        assert result == {"emptied": True, "drive_id": "d1"}


class TestGenerateIds:
    def test_generate(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ids": ["a", "b"], "space": "drive"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.generate_ids",
            {"count": 2, "type": "shortcuts"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/generateIds")
        assert kwargs["params"] == {"count": "2", "type": "shortcuts"}
        assert result == {"ids": ["a", "b"], "space": "drive"}


class TestLabels:
    def test_list_labels(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "labels": [{"id": "L1", "revisionId": "3", "fields": {}}],
                        "nextPageToken": "n",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_labels",
            {"file_id": "f1", "page_size": 5},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/listLabels")
        assert kwargs["params"]["maxResults"] == "5"
        assert result == {
            "labels": [{"id": "L1", "revision_id": "3", "fields": {}}],
            "next_page_token": "n",
        }

    def test_modify_labels_maps_to_camel_case(self):
        session = fake_session(
            [FakeResponse(200, json_body={"modifiedLabels": [{"id": "L1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.modify_labels",
            {
                "file_id": "f1",
                "label_modifications": [
                    {
                        "label_id": "L1",
                        "field_modifications": [
                            {"field_id": "F1", "set_integer_values": [7]},
                            {"field_id": "F2", "unset_values": True},
                        ],
                    },
                    {"label_id": "L2", "remove_label": True},
                ],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/f1/modifyLabels")
        assert kwargs["json"] == {
            "labelModifications": [
                {
                    "labelId": "L1",
                    "fieldModifications": [
                        {"fieldId": "F1", "setIntegerValues": ["7"]},
                        {"fieldId": "F2", "unsetValues": True},
                    ],
                },
                {"labelId": "L2", "removeLabel": True},
            ]
        }
        assert result["modified_labels"][0]["id"] == "L1"

    def test_modify_labels_requires_label_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.modify_labels",
                {"file_id": "f1", "label_modifications": [{"remove_label": True}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDownloadOperation:
    def test_start_download(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "op1", "done": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.start_download",
            {"file_id": "vid", "mime_type": "video/mp4"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/vid/download")
        assert kwargs["params"] == {"mimeType": "video/mp4"}
        assert result["operation"]["name"] == "op1"
        assert result["operation"]["done"] is False

    def test_get_operation_done(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "op1",
                        "done": True,
                        "response": {
                            "downloadUri": "https://example.googleusercontent.com/d",
                            "partialDownloadAllowed": True,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_operation", {"name": "op/1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/operations/op%2F1")
        assert result["operation"] == {
            "name": "op1",
            "done": True,
            "download_uri": "https://example.googleusercontent.com/d",
            "partial_download_allowed": True,
            "error": None,
        }


class TestSharedDriveListing:
    def test_list_files_in_shared_drive(self):
        session = fake_session([FakeResponse(200, json_body={"files": []})])
        adapter = _adapter_with(session)
        adapter.execute("google_drive.list_files", {"drive_id": "d1"}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert params["driveId"] == "d1"
        assert params["corpora"] == "drive"
        assert params["includeItemsFromAllDrives"] == "true"
        assert params["supportsAllDrives"] == "true"

    def test_list_files_default_has_no_drive_params(self):
        session = fake_session([FakeResponse(200, json_body={"files": []})])
        adapter = _adapter_with(session)
        adapter.execute("google_drive.list_files", {}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert "driveId" not in params
        assert "includeItemsFromAllDrives" not in params

    def test_list_changes_for_shared_drive(self):
        session = fake_session([FakeResponse(200, json_body={"changes": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.list_changes",
            {"page_token": "1", "drive_id": "d1"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["driveId"] == "d1"
        assert params["supportsAllDrives"] == "true"


# ---- shared drives, about, apps ---------------------------------------------


_DRIVE_BODY = {
    "id": "d1",
    "name": "Finance",
    "createdTime": "2026-01-01T00:00:00Z",
    "hidden": False,
    "restrictions": {"domainUsersOnly": True},
}


class TestSharedDrives:
    def test_list_drives(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"drives": [_DRIVE_BODY], "nextPageToken": "n2"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_drives",
            {"q": "name contains 'Fin'", "page_size": 10, "page_token": "n1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/drives")
        assert kwargs["params"]["q"] == "name contains 'Fin'"
        assert kwargs["params"]["pageSize"] == "10"
        assert kwargs["params"]["pageToken"] == "n1"
        assert "useDomainAdminAccess" not in kwargs["params"]
        assert result["next_page_token"] == "n2"
        drive = result["drives"][0]
        assert drive["id"] == "d1"
        assert drive["created_at"] == "2026-01-01T00:00:00Z"
        assert drive["restrictions"]["domain_users_only"] is True
        assert drive["restrictions"]["drive_members_only"] is None

    def test_get_drive_as_admin(self):
        session = fake_session([FakeResponse(200, json_body=_DRIVE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.get_drive",
            {"drive_id": "d1", "use_domain_admin_access": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/drives/d1")
        assert kwargs["params"]["useDomainAdminAccess"] == "true"

    def test_create_drive_sends_request_id(self):
        session = fake_session([FakeResponse(200, json_body=_DRIVE_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.create_drive",
            {"name": "Finance", "request_id": "uuid-1", "theme_id": "abacus"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/drives")
        assert kwargs["params"]["requestId"] == "uuid-1"
        assert kwargs["json"] == {"name": "Finance", "themeId": "abacus"}
        assert result["drive"]["name"] == "Finance"

    def test_create_drive_requires_request_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.create_drive", {"name": "Finance"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_drive_restrictions(self):
        session = fake_session([FakeResponse(200, json_body=_DRIVE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_drive",
            {"drive_id": "d1", "name": "Fin", "drive_members_only": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/drives/d1")
        assert kwargs["json"] == {
            "restrictions": {"driveMembersOnly": True},
            "name": "Fin",
        }

    def test_update_drive_color(self):
        session = fake_session([FakeResponse(200, json_body=_DRIVE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_drive",
            {"drive_id": "d1", "color_rgb": "#ff0000"},
            _credentials(),
        )
        assert _call(session)[2]["json"] == {"colorRgb": "#ff0000"}

    def test_update_drive_color_and_theme_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_drive",
                {"drive_id": "d1", "color_rgb": "#ff0000", "theme_id": "abacus"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_update_drive_nothing_to_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_drive", {"drive_id": "d1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_drive(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.delete_drive",
            {
                "drive_id": "d1",
                "allow_item_deletion": True,
                "use_domain_admin_access": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{DRIVE_BASE}/drives/d1")
        assert kwargs["params"] == {
            "useDomainAdminAccess": "true",
            "allowItemDeletion": "true",
        }
        assert result == {"deleted": True, "drive_id": "d1"}

    def test_delete_drive_items_requires_admin_access(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.delete_drive",
                {"drive_id": "d1", "allow_item_deletion": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize("action", ["hide", "unhide"])
    def test_hide_unhide(self, action):
        session = fake_session(
            [FakeResponse(200, json_body={**_DRIVE_BODY, "hidden": action == "hide"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"google_drive.{action}_drive", {"drive_id": "d1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/drives/d1/{action}")
        assert result["drive"]["hidden"] is (action == "hide")


class TestAbout:
    def test_get_about(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {
                            "displayName": "Ann",
                            "emailAddress": "ann@example.com",
                            "permissionId": "p1",
                        },
                        "storageQuota": {"limit": "100", "usage": "40"},
                        "maxUploadSize": "5000",
                        "canCreateDrives": True,
                        "driveThemes": [{"id": "t1", "colorRgb": "#111111"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_drive.get_about", {}, _credentials())
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/about")
        assert "storageQuota" in kwargs["params"]["fields"]
        assert result["user"] == {
            "email": "ann@example.com",
            "name": "Ann",
            "permission_id": "p1",
        }
        assert result["storage_quota"]["limit"] == 100
        assert result["storage_quota"]["usage_in_drive"] is None
        assert result["max_upload_size"] == 5000
        assert result["drive_themes"] == [{"id": "t1", "color_rgb": "#111111"}]


class TestApps:
    def test_list_apps_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "a1", "name": "Editor"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_apps",
            {"mime_types": "text/plain", "language_code": "en-US"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/apps")
        assert kwargs["params"] == {
            "appFilterMimeTypes": "text/plain",
            "languageCode": "en-US",
        }
        assert result["apps"][0]["id"] == "a1"
        assert result["apps"][0]["primary_mime_types"] == []

    def test_get_app(self):
        session = fake_session([FakeResponse(200, json_body={"id": "a1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_app", {"app_id": "a1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/apps/a1")
        assert result["app"]["id"] == "a1"

    def test_apps_use_apps_scope(self):
        from capabilities import CAPABILITIES, SCOPE_DRIVE_APPS_READONLY

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        assert caps["google_drive.list_apps"]["required_scopes"] == [
            SCOPE_DRIVE_APPS_READONLY
        ]


# ---- permissions, access proposals, approvals ------------------------------


_PERM_BODY = {
    "id": "p1",
    "type": "user",
    "role": "writer",
    "emailAddress": "bob@example.com",
    "permissionDetails": [
        {"permissionType": "file", "role": "writer", "inherited": False}
    ],
}


class TestPermissions:
    def test_list_permissions(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"permissions": [_PERM_BODY], "nextPageToken": "n"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_permissions",
            {"file_id": "f1", "page_size": 20},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/permissions")
        assert kwargs["params"]["pageSize"] == "20"
        assert kwargs["params"]["supportsAllDrives"] == "true"
        perm = result["permissions"][0]
        assert perm["email_address"] == "bob@example.com"
        assert perm["details"][0]["permission_type"] == "file"
        assert result["next_page_token"] == "n"

    def test_get_permission_escapes_ids(self):
        session = fake_session([FakeResponse(200, json_body=_PERM_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.get_permission",
            {"file_id": "f1", "permission_id": "p/1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/permissions/p%2F1")

    def test_update_permission_transfer_ownership(self):
        session = fake_session([FakeResponse(200, json_body=_PERM_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_permission",
            {
                "file_id": "f1",
                "permission_id": "p1",
                "role": "owner",
                "transfer_ownership": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1/permissions/p1")
        assert kwargs["json"] == {"role": "owner"}
        assert kwargs["params"]["transferOwnership"] == "true"

    def test_update_permission_remove_expiration_only(self):
        session = fake_session([FakeResponse(200, json_body=_PERM_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_permission",
            {"file_id": "f1", "permission_id": "p1", "remove_expiration": True},
            _credentials(),
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"] == {}
        assert kwargs["params"]["removeExpiration"] == "true"
        assert "transferOwnership" not in kwargs["params"]

    def test_update_permission_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_permission",
                {"file_id": "f1", "permission_id": "p1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_permission(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.delete_permission",
            {"file_id": "f1", "permission_id": "p1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{DRIVE_BASE}/files/f1/permissions/p1")
        assert result == {"deleted": True, "file_id": "f1", "permission_id": "p1"}


class TestAccessProposals:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "accessProposals": [
                            {
                                "proposalId": "ap1",
                                "fileId": "f1",
                                "requesterEmailAddress": "c@example.com",
                                "rolesAndViews": [{"role": "reader"}],
                                "createTime": "2026-02-02T00:00:00Z",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_access_proposals", {"file_id": "f1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/accessproposals")
        proposal = result["access_proposals"][0]
        assert proposal["proposal_id"] == "ap1"
        assert proposal["requester_email"] == "c@example.com"
        assert proposal["roles_and_views"] == [{"role": "reader", "view": None}]

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"proposalId": "ap1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_access_proposal",
            {"file_id": "f1", "proposal_id": "ap1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/accessproposals/ap1")
        assert result["access_proposal"]["proposal_id"] == "ap1"

    def test_resolve_accept(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.resolve_access_proposal",
            {
                "file_id": "f1",
                "proposal_id": "ap1",
                "action": "ACCEPT",
                "roles": ["reader"],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{DRIVE_BASE}/files/f1/accessproposals/ap1:resolve",
        )
        assert kwargs["json"] == {
            "action": "ACCEPT",
            "role": ["reader"],
            "sendNotification": False,
        }
        assert result == {"resolved": True, "proposal_id": "ap1", "action": "ACCEPT"}

    def test_roles_must_be_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.resolve_access_proposal",
                {
                    "file_id": "f1",
                    "proposal_id": "ap1",
                    "action": "ACCEPT",
                    "roles": "writer",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_accept_without_roles_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.resolve_access_proposal",
                {"file_id": "f1", "proposal_id": "ap1", "action": "ACCEPT"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


_APPROVAL_BODY = {
    "approvalId": "a1",
    "targetFileId": "f1",
    "status": "IN_PROGRESS",
    "initiator": {"displayName": "Ann", "emailAddress": "ann@example.com"},
    "reviewerResponses": [
        {
            "reviewer": {"emailAddress": "rev@example.com"},
            "response": "NO_RESPONSE",
        }
    ],
}


class TestApprovals:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [_APPROVAL_BODY]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_approvals", {"file_id": "f1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/approvals")
        assert kwargs["params"]["fields"] == "nextPageToken,items"
        approval = result["approvals"][0]
        assert approval["approval_id"] == "a1"
        assert approval["initiator"]["email"] == "ann@example.com"
        assert approval["reviewer_responses"][0]["response"] == "NO_RESPONSE"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_APPROVAL_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_approval",
            {"file_id": "f1", "approval_id": "a1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/approvals/a1")
        assert result["approval"]["status"] == "IN_PROGRESS"

    def test_start(self):
        session = fake_session([FakeResponse(200, json_body=_APPROVAL_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.start_approval",
            {
                "file_id": "f1",
                "reviewer_emails": ["rev@example.com"],
                "lock_file": True,
                "message": "please review",
                "due_time": "2026-12-01T00:00:00Z",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/f1/approvals:start")
        assert kwargs["json"] == {
            "reviewerEmails": ["rev@example.com"],
            "dueTime": "2026-12-01T00:00:00Z",
            "lockFile": True,
            "message": "please review",
        }

    @pytest.mark.parametrize(
        "capability,verb",
        [
            ("google_drive.approve_approval", "approve"),
            ("google_drive.decline_approval", "decline"),
            ("google_drive.cancel_approval", "cancel"),
            ("google_drive.comment_on_approval", "comment"),
        ],
    )
    def test_actions(self, capability, verb):
        session = fake_session([FakeResponse(200, json_body=_APPROVAL_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            capability,
            {"file_id": "f1", "approval_id": "a1", "message": "ok"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/f1/approvals/a1:{verb}")
        assert kwargs["json"] == {"message": "ok"}

    def test_comment_requires_message(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.comment_on_approval",
                {"file_id": "f1", "approval_id": "a1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_reassign(self):
        session = fake_session([FakeResponse(200, json_body=_APPROVAL_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.reassign_approval",
            {
                "file_id": "f1",
                "approval_id": "a1",
                "add_reviewer_emails": ["new@example.com"],
                "replace_reviewers": [
                    {
                        "added_reviewer_email": "x@example.com",
                        "removed_reviewer_email": "rev@example.com",
                    }
                ],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{DRIVE_BASE}/files/f1/approvals/a1:reassign",
        )
        assert kwargs["json"] == {
            "addReviewers": [{"addedReviewerEmail": "new@example.com"}],
            "replaceReviewers": [
                {
                    "addedReviewerEmail": "x@example.com",
                    "removedReviewerEmail": "rev@example.com",
                }
            ],
        }

    @pytest.mark.parametrize(
        "field, value",
        [
            ("add_reviewer_emails", "bob@example.com"),
            ("replace_reviewers", {"added_reviewer_email": "x@example.com"}),
        ],
    )
    def test_reassign_reviewers_must_be_list(self, field, value):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.reassign_approval",
                {"file_id": "f1", "approval_id": "a1", field: value},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_reassign_requires_reviewers(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.reassign_approval",
                {"file_id": "f1", "approval_id": "a1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- comments and replies ---------------------------------------------------


_REPLY_BODY = {
    "id": "r1",
    "content": "agreed",
    "author": {"displayName": "Bob", "emailAddress": "bob@example.com"},
    "action": "resolve",
}
_COMMENT_BODY = {
    "id": "c1",
    "content": "fix this",
    "author": {"displayName": "Ann", "emailAddress": "ann@example.com"},
    "resolved": False,
    "quotedFileContent": {"mimeType": "text/plain", "value": "typo"},
    "replies": [_REPLY_BODY],
}


class TestComments:
    def test_list_requests_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"comments": [_COMMENT_BODY]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_comments",
            {"file_id": "f1", "include_deleted": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/comments")
        assert kwargs["params"]["fields"].startswith("nextPageToken,comments(")
        assert kwargs["params"]["includeDeleted"] == "true"
        comment = result["comments"][0]
        assert comment["author"] == {"email": "ann@example.com", "name": "Ann"}
        assert comment["quoted_text"] == "typo"
        assert comment["replies"][0]["action"] == "resolve"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_COMMENT_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_comment",
            {"file_id": "f1", "comment_id": "c1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/comments/c1")
        assert "fields" in kwargs["params"]
        assert result["comment"]["id"] == "c1"

    def test_create_with_quote(self):
        session = fake_session([FakeResponse(200, json_body=_COMMENT_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_comment",
            {"file_id": "f1", "content": "fix this", "quoted_text": "typo"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/f1/comments")
        assert kwargs["json"] == {
            "content": "fix this",
            "quotedFileContent": {"mimeType": "text/plain", "value": "typo"},
        }

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body=_COMMENT_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_comment",
            {"file_id": "f1", "comment_id": "c1", "content": "new"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1/comments/c1")
        assert kwargs["json"] == {"content": "new"}

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.delete_comment",
            {"file_id": "f1", "comment_id": "c1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{DRIVE_BASE}/files/f1/comments/c1")
        assert result == {"deleted": True, "comment_id": "c1"}


class TestReplies:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"replies": [_REPLY_BODY]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_replies",
            {"file_id": "f1", "comment_id": "c1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/comments/c1/replies")
        assert kwargs["params"]["fields"].startswith("nextPageToken,replies(")
        assert result["replies"][0]["id"] == "r1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_REPLY_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.get_reply",
            {"file_id": "f1", "comment_id": "c1", "reply_id": "r1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "GET",
            f"{DRIVE_BASE}/files/f1/comments/c1/replies/r1",
        )

    def test_create_resolve_without_content(self):
        session = fake_session([FakeResponse(200, json_body=_REPLY_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.create_reply",
            {"file_id": "f1", "comment_id": "c1", "action": "resolve"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{DRIVE_BASE}/files/f1/comments/c1/replies",
        )
        assert kwargs["json"] == {"action": "resolve"}
        assert result["reply"]["author"]["email"] == "bob@example.com"

    def test_create_requires_content_or_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.create_reply",
                {"file_id": "f1", "comment_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body=_REPLY_BODY), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        ids = {"file_id": "f1", "comment_id": "c1", "reply_id": "r1"}
        adapter.execute(
            "google_drive.update_reply", {**ids, "content": "edit"}, _credentials()
        )
        result = adapter.execute("google_drive.delete_reply", ids, _credentials())
        reply_url = f"{DRIVE_BASE}/files/f1/comments/c1/replies/r1"
        method, url, kwargs = _call(session, 0)
        assert (method, url) == ("PATCH", reply_url)
        assert kwargs["json"] == {"content": "edit"}
        method, url, _ = _call(session, 1)
        assert (method, url) == ("DELETE", reply_url)
        assert result == {"deleted": True, "reply_id": "r1"}


# ---- revisions --------------------------------------------------------------


_REVISION_BODY = {
    "id": "rev1",
    "mimeType": "application/pdf",
    "modifiedTime": "2026-03-03T00:00:00Z",
    "size": "12",
    "keepForever": False,
    "lastModifyingUser": {"displayName": "Ann", "emailAddress": "ann@example.com"},
}


class TestRevisions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"revisions": [_REVISION_BODY], "nextPageToken": "n"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_revisions",
            {"file_id": "f1", "page_size": 5000},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/revisions")
        assert kwargs["params"]["pageSize"] == "1000"
        rev = result["revisions"][0]
        assert rev["size"] == 12
        assert rev["last_modifying_user"]["email"] == "ann@example.com"
        assert result["next_page_token"] == "n"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_REVISION_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_revision",
            {"file_id": "f1", "revision_id": "rev1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/revisions/rev1")
        assert result["revision"]["id"] == "rev1"

    def test_update_keep_forever(self):
        session = fake_session(
            [FakeResponse(200, json_body={**_REVISION_BODY, "keepForever": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.update_revision",
            {"file_id": "f1", "revision_id": "rev1", "keep_forever": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1/revisions/rev1")
        assert kwargs["json"] == {"keepForever": True}
        assert result["revision"]["keep_forever"] is True

    def test_update_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_revision",
                {"file_id": "f1", "revision_id": "rev1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.delete_revision",
            {"file_id": "f1", "revision_id": "rev1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{DRIVE_BASE}/files/f1/revisions/rev1")
        assert result == {"deleted": True, "revision_id": "rev1"}

    def test_download(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    headers={"Content-Type": "application/pdf"},
                    content=b"%PDF-old",
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.download_revision",
            {"file_id": "f1", "revision_id": "rev1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/revisions/rev1")
        assert kwargs["params"] == {"alt": "media"}
        assert base64.b64decode(result["content_b64"]) == b"%PDF-old"
        assert result["size"] == 8
        assert result["content_type"] == "application/pdf"


# ---- push notification channels ---------------------------------------------


_CHANNEL_BODY = {
    "kind": "api#channel",
    "id": "ch1",
    "resourceId": "res1",
    "resourceUri": "https://www.googleapis.com/drive/v3/changes",
    "token": "secret",
    "expiration": "1767225600000",
}


class TestChannels:
    def test_watch_changes(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.watch_changes",
            {
                "page_token": "42",
                "address": "https://hooks.example.com/drive",
                "channel_id": "ch1",
                "token": "secret",
                "expiration_ms": 1767225600000,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/changes/watch")
        assert kwargs["params"] == {"pageToken": "42"}
        assert kwargs["json"] == {
            "id": "ch1",
            "type": "web_hook",
            "address": "https://hooks.example.com/drive",
            "token": "secret",
            "expiration": "1767225600000",
        }
        assert result["channel"] == {
            "id": "ch1",
            "resource_id": "res1",
            "resource_uri": "https://www.googleapis.com/drive/v3/changes",
            "expiration_ms": 1767225600000,
        }

    def test_watch_file_generates_channel_id(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.watch_file",
            {"file_id": "f1", "address": "https://hooks.example.com/drive"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/f1/watch")
        assert len(kwargs["json"]["id"]) == 36
        assert "token" not in kwargs["json"]

    def test_watch_rejects_non_https_address(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.watch_file",
                {"file_id": "f1", "address": "http://hooks.example.com/drive"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_stop_channel(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.stop_channel",
            {"channel_id": "ch1", "resource_id": "res1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/channels/stop")
        assert kwargs["json"] == {"id": "ch1", "resourceId": "res1"}
        assert result == {"stopped": True, "channel_id": "ch1"}


class TestCreateUpdateSession:
    def test_patches_existing_file(self):
        session = fake_session(
            [FakeResponse(200, json_body={}, headers={"Location": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.create_update_session",
            {"file_id": "f1", "total_size": 9_000_000, "mime_type": "video/mp4"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{UPLOAD_BASE}/files/f1")
        assert kwargs["params"]["uploadType"] == "resumable"
        assert kwargs["headers"]["X-Upload-Content-Length"] == "9000000"
        assert kwargs["json"] == {"mimeType": "video/mp4"}
        assert result == {
            "upload_url": _UPLOAD_URL,
            "file_id": "f1",
            "total_size": 9_000_000,
            "mime_type": "video/mp4",
        }

    def test_missing_location_raises(self):
        session = fake_session([FakeResponse(200, json_body={}, headers={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.create_update_session",
                {"file_id": "f1", "total_size": 10},
                _credentials(),
            )
        assert "Location" in exc.value.message


# ---- optional request params ------------------------------------------------


_LABEL_INFO = {"labels": [{"id": "lbl1", "revisionId": "3", "fields": {}}]}


class TestLabelsInFileResponses:
    def test_list_files_include_labels(self):
        body = {"files": [{**_FILE_BODY, "labelInfo": _LABEL_INFO}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.list_files", {"include_labels": "lbl1"}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{DRIVE_BASE}/files"
        assert kwargs["params"]["includeLabels"] == "lbl1"
        assert kwargs["params"]["fields"].endswith(",labelInfo)")
        assert result["files"][0]["labels"] == [
            {"id": "lbl1", "revision_id": "3", "fields": {}}
        ]

    def test_get_file_supports_shared_drives_and_labels(self):
        session = fake_session(
            [FakeResponse(200, json_body={**_FILE_BODY, "labelInfo": _LABEL_INFO})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_file",
            {"file_id": "f1", "include_labels": "lbl1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1")
        assert kwargs["params"]["supportsAllDrives"] == "true"
        assert kwargs["params"]["includeLabels"] == "lbl1"
        assert kwargs["params"]["fields"].endswith(",labelInfo")
        assert result["file"]["labels"][0]["id"] == "lbl1"

    def test_plain_file_has_no_optional_keys(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.get_file", {"file_id": "f1"}, _credentials()
        )
        assert "includeLabels" not in _call(session)[2]["params"]
        assert "labels" not in result["file"]
        assert "content_restrictions" not in result["file"]


class TestSharedDriveFileOps:
    def test_delete_file(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute("google_drive.delete_file", {"file_id": "f1"}, _credentials())
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{DRIVE_BASE}/files/f1")
        assert kwargs["params"] == {"supportsAllDrives": "true"}

    def test_move_file(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.move_file",
            {"file_id": "f1", "parent_id": "p2"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1")
        assert kwargs["params"]["supportsAllDrives"] == "true"
        assert kwargs["params"]["addParents"] == "p2"

    def test_download_acknowledge_abuse(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "f1", "mimeType": "application/zip"}
                ),
                FakeResponse(200, content=b"PK", headers={"Content-Length": "2"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.download",
            {"file_id": "f1", "acknowledge_abuse": True},
            _credentials(),
        )
        meta = _call(session, 0)[2]["params"]
        media = _call(session, 1)[2]["params"]
        assert meta["supportsAllDrives"] == "true"
        assert media == {
            "alt": "media",
            "supportsAllDrives": "true",
            "acknowledgeAbuse": "true",
        }
        assert base64.b64decode(result["content_b64"]) == b"PK"

    def test_download_revision_acknowledge_abuse(self):
        session = fake_session([FakeResponse(200, content=b"x")])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.download_revision",
            {"file_id": "f1", "revision_id": "r1", "acknowledge_abuse": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/files/f1/revisions/r1")
        assert kwargs["params"] == {"alt": "media", "acknowledgeAbuse": "true"}


class TestNewFileOptions:
    def test_create_folder_with_reserved_id(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_folder",
            {
                "name": "Team",
                "reserved_id": "gen1",
                "description": "shared work",
                "folder_color_rgb": "#4986e7",
                "app_properties": {"k": "v"},
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files")
        assert kwargs["json"] == {
            "name": "Team",
            "mimeType": "application/vnd.google-apps.folder",
            "id": "gen1",
            "description": "shared work",
            "folderColorRgb": "#4986e7",
            "appProperties": {"k": "v"},
        }
        assert kwargs["params"]["supportsAllDrives"] == "true"

    def test_create_file_query_flags(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_file",
            {
                "name": "Plan",
                "reserved_id": "gen2",
                "properties": {"team": "ops"},
                "ignore_default_visibility": True,
            },
            _credentials(),
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"] == {
            "name": "Plan",
            "id": "gen2",
            "properties": {"team": "ops"},
        }
        assert kwargs["params"]["ignoreDefaultVisibility"] == "true"

    def test_create_shortcut_with_reserved_id(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_shortcut",
            {"name": "Link", "target_id": "t1", "reserved_id": "gen3"},
            _credentials(),
        )
        assert _call(session)[2]["json"]["id"] == "gen3"

    def test_copy_converts_and_copies_comments(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.copy_file",
            {
                "file_id": "src",
                "convert_to_mime_type": "application/vnd.google-apps.document",
                "starred": True,
                "copy_comments": True,
                "ocr_language": "en",
                "keep_revision_forever": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/src/copy")
        assert kwargs["json"] == {
            "mimeType": "application/vnd.google-apps.document",
            "starred": True,
        }
        params = kwargs["params"]
        assert params["copyComments"] == "true"
        assert params["ocrLanguage"] == "en"
        assert params["keepRevisionForever"] == "true"
        assert "ignoreDefaultVisibility" not in params

    def test_upload_small_converts_to_workspace(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.upload_small",
            {
                "name": "data",
                "content_b64": base64.b64encode(b"a,b\n1,2").decode(),
                "mime_type": "text/csv",
                "convert_to_mime_type": "application/vnd.google-apps.spreadsheet",
                "use_content_as_indexable_text": True,
                "ignore_default_visibility": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{UPLOAD_BASE}/files")
        assert (
            b'"mimeType": "application/vnd.google-apps.spreadsheet"' in (kwargs["data"])
        )
        assert b"Content-Type: text/csv" in kwargs["data"]
        params = kwargs["params"]
        assert params["uploadType"] == "multipart"
        assert params["supportsAllDrives"] == "true"
        assert params["useContentAsIndexableText"] == "true"
        assert params["ignoreDefaultVisibility"] == "true"

    def test_upload_session_converts_and_keeps_upload_type(self):
        session = fake_session(
            [FakeResponse(200, json_body={}, headers={"Location": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_upload_session",
            {
                "name": "slides",
                "total_size": 2_000_000,
                "mime_type": "application/vnd.ms-powerpoint",
                "convert_to_mime_type": "application/vnd.google-apps.presentation",
                "reserved_id": "gen4",
                "keep_revision_forever": True,
            },
            _credentials(),
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"]["mimeType"] == "application/vnd.google-apps.presentation"
        assert kwargs["json"]["id"] == "gen4"
        assert kwargs["headers"]["X-Upload-Content-Type"] == (
            "application/vnd.ms-powerpoint"
        )
        assert kwargs["params"] == {
            "uploadType": "resumable",
            "supportsAllDrives": "true",
            "keepRevisionForever": "true",
        }

    def test_update_content_flags(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_file_content",
            {
                "file_id": "f1",
                "content_b64": base64.b64encode(b"img").decode(),
                "ocr_language": "de",
                "use_content_as_indexable_text": True,
            },
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["ocrLanguage"] == "de"
        assert params["useContentAsIndexableText"] == "true"
        assert "keepRevisionForever" not in params

    def test_update_session_flags(self):
        session = fake_session(
            [FakeResponse(200, json_body={}, headers={"Location": _UPLOAD_URL})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.create_update_session",
            {"file_id": "f1", "total_size": 10, "keep_revision_forever": True},
            _credentials(),
        )
        assert _call(session)[2]["params"]["keepRevisionForever"] == "true"


class TestFileRestrictions:
    def test_lock_and_restrict_downloads(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        **_FILE_BODY,
                        "starred": False,
                        "inheritedPermissionsDisabled": True,
                        "contentRestrictions": [
                            {
                                "readOnly": True,
                                "reason": "Final",
                                "type": "globalContentRestriction",
                                "restrictingUser": {
                                    "displayName": "Ann",
                                    "emailAddress": "ann@example.com",
                                },
                                "restrictionTime": "2026-10-01T00:00:00Z",
                            }
                        ],
                        "downloadRestrictions": {
                            "itemDownloadRestriction": {"restrictedForReaders": True},
                            "effectiveDownloadRestrictionWithContext": {
                                "restrictedForReaders": True,
                                "restrictedForWriters": False,
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.update_file",
            {
                "file_id": "f1",
                "content_read_only": True,
                "content_restriction_reason": "Final",
                "download_restricted_for_readers": True,
                "inherited_permissions_disabled": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/files/f1")
        assert kwargs["json"] == {
            "inheritedPermissionsDisabled": True,
            "contentRestrictions": [{"readOnly": True, "reason": "Final"}],
            "downloadRestrictions": {
                "itemDownloadRestriction": {"restrictedForReaders": True}
            },
        }
        assert "contentRestrictions" in kwargs["params"]["fields"]
        file = result["file"]
        assert file["starred"] is False
        assert file["inherited_permissions_disabled"] is True
        assert file["content_restrictions"] == [
            {
                "read_only": True,
                "reason": "Final",
                "type": "globalContentRestriction",
                "restricting_user": {"email": "ann@example.com", "name": "Ann"},
                "restricted_at": "2026-10-01T00:00:00Z",
            }
        ]
        assert file["download_restrictions"] == {
            "item": {
                "download_restricted_for_readers": True,
                "download_restricted_for_writers": None,
            },
            "effective": {
                "download_restricted_for_readers": True,
                "download_restricted_for_writers": False,
            },
        }

    def test_unlock_drops_reason(self):
        session = fake_session([FakeResponse(200, json_body=_FILE_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.update_file",
            {"file_id": "f1", "content_read_only": False},
            _credentials(),
        )
        assert _call(session)[2]["json"] == {
            "contentRestrictions": [{"readOnly": False}]
        }

    def test_reason_without_lock_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.update_file",
                {"file_id": "f1", "content_restriction_reason": "Final"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_drive_download_restriction(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        **_DRIVE_BODY,
                        "restrictions": {
                            "downloadRestriction": {"restrictedForWriters": True}
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.update_drive",
            {"drive_id": "d1", "download_restricted_for_writers": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DRIVE_BASE}/drives/d1")
        assert kwargs["json"] == {
            "restrictions": {"downloadRestriction": {"restrictedForWriters": True}}
        }
        restrictions = result["drive"]["restrictions"]
        assert restrictions["download_restricted_for_writers"] is True
        assert restrictions["download_restricted_for_readers"] is None


class TestShareOptions:
    def _perm_session(self):
        return fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "p1",
                        "type": "user",
                        "role": "reader",
                        "expirationTime": "2026-12-01T00:00:00Z",
                    },
                )
            ]
        )

    def test_notify_with_message_and_expiry(self):
        session = self._perm_session()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.share",
            {
                "file_id": "f1",
                "type": "user",
                "role": "reader",
                "email_address": "bob@example.com",
                "expiration_time": "2026-12-01T00:00:00Z",
                "send_notification_email": True,
                "email_message": "Take a look",
                "use_domain_admin_access": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/files/f1/permissions")
        assert kwargs["json"]["expirationTime"] == "2026-12-01T00:00:00Z"
        params = kwargs["params"]
        assert params["sendNotificationEmail"] == "true"
        assert params["emailMessage"] == "Take a look"
        assert params["useDomainAdminAccess"] == "true"
        assert params["supportsAllDrives"] == "true"
        assert result["expiration_time"] == "2026-12-01T00:00:00Z"

    def test_message_without_notification_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_drive.share",
                {
                    "file_id": "f1",
                    "type": "user",
                    "role": "reader",
                    "email_address": "bob@example.com",
                    "email_message": "hi",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_anyone_grant_omits_notification_flag(self):
        session = self._perm_session()
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.share",
            {"file_id": "f1", "type": "anyone", "role": "reader"},
            _credentials(),
        )
        assert "sendNotificationEmail" not in _call(session)[2]["params"]

    def test_transfer_moves_to_new_owners_root(self):
        session = self._perm_session()
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.share",
            {
                "file_id": "f1",
                "type": "user",
                "role": "owner",
                "email_address": "bob@example.com",
                "send_notification_email": True,
                "transfer_ownership": True,
                "move_to_new_owners_root": True,
            },
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["transferOwnership"] == "true"
        assert params["moveToNewOwnersRoot"] == "true"

    @pytest.mark.parametrize("notify", [None, False])
    def test_transfer_always_sends_notification(self, notify):
        session = self._perm_session()
        adapter = _adapter_with(session)
        params = {
            "file_id": "f1",
            "type": "user",
            "role": "owner",
            "email_address": "bob@example.com",
            "transfer_ownership": True,
        }
        if notify is not None:
            params["send_notification_email"] = notify
        adapter.execute("google_drive.share", params, _credentials())
        query = _call(session)[2]["params"]
        assert query["transferOwnership"] == "true"
        assert query["sendNotificationEmail"] == "true"


class TestChangeOptions:
    def test_start_changes_for_shared_drive(self):
        session = fake_session([FakeResponse(200, json_body={"startPageToken": "7"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_drive.start_changes", {"drive_id": "d1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DRIVE_BASE}/changes/startPageToken")
        assert kwargs["params"] == {"driveId": "d1", "supportsAllDrives": "true"}
        assert result == {"start_page_token": "7"}

    def test_list_changes_flags(self):
        session = fake_session([FakeResponse(200, json_body={"changes": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.list_changes",
            {
                "page_token": "5",
                "include_removed": False,
                "include_corpus_removals": True,
                "restrict_to_my_drive": True,
                "include_labels": "lbl1",
            },
            _credentials(),
        )
        params = _call(session)[2]["params"]
        assert params["pageToken"] == "5"
        assert params["includeRemoved"] == "false"
        assert params["includeCorpusRemovals"] == "true"
        assert params["restrictToMyDrive"] == "true"
        assert params["includeLabels"] == "lbl1"
        assert ",labelInfo))" in params["fields"]

    def test_list_changes_includes_removed_by_default(self):
        session = fake_session([FakeResponse(200, json_body={"changes": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.list_changes", {"page_token": "5"}, _credentials()
        )
        params = _call(session)[2]["params"]
        assert params["includeRemoved"] == "true"
        assert "restrictToMyDrive" not in params

    def test_watch_changes_flags(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_BODY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_drive.watch_changes",
            {
                "page_token": "42",
                "address": "https://hooks.example.com/drive",
                "spaces": "appDataFolder",
                "restrict_to_my_drive": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DRIVE_BASE}/changes/watch")
        assert kwargs["params"] == {
            "pageToken": "42",
            "spaces": "appDataFolder",
            "restrictToMyDrive": "true",
        }
