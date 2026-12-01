"""Tests for the Dropbox adapter."""

import base64
import json

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, CONTENT_BASE, DropboxAdapter, _DropboxHTTPClient


CREDS = {"access_token": "test-token", "token_type": "Bearer"}


def _adapter_with(session) -> DropboxAdapter:
    adapter = DropboxAdapter()
    adapter._http_factory = lambda base, session=session: _DropboxHTTPClient(
        base_url=base, session=session, backoff_base=0, backoff_max=0
    )
    return adapter


class TestListFolder:
    def test_returns_entries(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "entries": [
                            {
                                ".tag": "folder",
                                "name": "docs",
                                "path_display": "/docs",
                                "id": "id:folder1",
                            },
                            {
                                ".tag": "file",
                                "name": "readme.txt",
                                "path_display": "/readme.txt",
                                "id": "id:file1",
                                "size": 1024,
                                "rev": "abc123",
                                "content_hash": "hash1",
                                "server_modified": "2026-01-01T00:00:00Z",
                                "client_modified": "2026-01-01T00:00:00Z",
                            },
                        ],
                        "has_more": False,
                        "cursor": "cursor123",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("dropbox.list_folder", {"path": ""}, CREDS)

        assert len(result["entries"]) == 2
        assert result["entries"][0]["type"] == "folder"
        assert result["entries"][0]["name"] == "docs"
        assert result["entries"][1]["type"] == "file"
        assert result["entries"][1]["size"] == 1024
        assert result["has_more"] is False
        assert result["cursor"] == "cursor123"

    def test_root_slash_normalized(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"entries": [], "has_more": False, "cursor": ""}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("dropbox.list_folder", {"path": "/"}, CREDS)

        call_body = session.request.call_args.kwargs["json"]
        assert call_body["path"] == ""

    def test_cursor_continues_listing(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"entries": [], "has_more": False, "cursor": "next"}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("dropbox.list_folder", {"cursor": "prev-cursor"}, CREDS)

        url = session.request.call_args.args[1]
        assert url.endswith("/files/list_folder/continue")
        body = session.request.call_args.kwargs["json"]
        assert body == {"cursor": "prev-cursor"}


class TestCreateFolder:
    def test_creates_folder(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "metadata": {
                            ".tag": "folder",
                            "name": "new-folder",
                            "path_display": "/new-folder",
                            "id": "id:f1",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "dropbox.create_folder", {"path": "/new-folder"}, CREDS
        )

        assert result["type"] == "folder"
        assert result["name"] == "new-folder"


class TestGetMetadata:
    def test_returns_file_metadata(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        ".tag": "file",
                        "name": "report.pdf",
                        "path_display": "/report.pdf",
                        "id": "id:f2",
                        "size": 2048,
                        "rev": "rev1",
                        "content_hash": "hash2",
                        "server_modified": "2026-02-01T00:00:00Z",
                        "client_modified": "2026-02-01T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("dropbox.get_metadata", {"path": "/report.pdf"}, CREDS)

        assert result["type"] == "file"
        assert result["size"] == 2048
        assert result["rev"] == "rev1"


class TestDelete:
    def test_deletes_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "metadata": {
                            ".tag": "file",
                            "name": "old.txt",
                            "path_display": "/old.txt",
                            "id": "id:f3",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("dropbox.delete", {"path": "/old.txt"}, CREDS)
        assert result["name"] == "old.txt"


class TestMove:
    def test_moves_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "metadata": {
                            ".tag": "file",
                            "name": "moved.txt",
                            "path_display": "/dest/moved.txt",
                            "id": "id:f4",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "dropbox.move",
            {"from_path": "/moved.txt", "to_path": "/dest/moved.txt"},
            CREDS,
        )
        assert result["path"] == "/dest/moved.txt"


class TestCopy:
    def test_copies_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "metadata": {
                            ".tag": "file",
                            "name": "copy.txt",
                            "path_display": "/backup/copy.txt",
                            "id": "id:f5",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "dropbox.copy",
            {"from_path": "/copy.txt", "to_path": "/backup/copy.txt"},
            CREDS,
        )
        assert result["path"] == "/backup/copy.txt"


class TestSearch:
    def test_returns_matches(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "matches": [
                            {
                                "metadata": {
                                    "metadata": {
                                        ".tag": "file",
                                        "name": "invoice.pdf",
                                        "path_display": "/invoices/invoice.pdf",
                                        "id": "id:s1",
                                        "size": 512,
                                    }
                                }
                            },
                        ],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("dropbox.search", {"query": "invoice"}, CREDS)

        assert len(result["matches"]) == 1
        assert result["matches"][0]["name"] == "invoice.pdf"


class TestUpload:
    def test_uploads_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        ".tag": "file",
                        "name": "hello.txt",
                        "path_display": "/hello.txt",
                        "id": "id:u1",
                        "size": 13,
                        "rev": "rev2",
                        "content_hash": "hash3",
                        "server_modified": "2026-03-01T00:00:00Z",
                        "client_modified": "2026-03-01T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "dropbox.upload", {"path": "/hello.txt", "content": "Hello, world!"}, CREDS
        )

        assert result["name"] == "hello.txt"
        assert result["size"] == 13

        call_headers = session.request.call_args.kwargs["headers"]
        api_arg = json.loads(call_headers["Dropbox-API-Arg"])
        assert api_arg["path"] == "/hello.txt"
        url = session.request.call_args.args[1]
        assert url.startswith(CONTENT_BASE)


class TestDownload:
    def test_downloads_file(self):
        file_content = b"file data here"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=file_content,
                    headers={
                        "Dropbox-API-Result": json.dumps(
                            {"name": "data.bin", "size": 14}
                        )
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("dropbox.download", {"path": "/data.bin"}, CREDS)

        assert result["size_bytes"] == 14
        assert result["metadata"]["name"] == "data.bin"
        assert base64.b64decode(result["content_base64"]) == file_content


class TestErrorHandling:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.list_folder", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_raises_rate_limited(self):
        # HTTPClient retries 429 up to max_retries (3 by default); supply enough.
        session = fake_session(
            [
                FakeResponse(429, headers={"Retry-After": "0"}),
                FakeResponse(429, headers={"Retry-After": "0"}),
                FakeResponse(429, headers={"Retry-After": "0"}),
                FakeResponse(429, headers={"Retry-After": "0"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.list_folder", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_409_not_found(self):
        session = fake_session(
            [FakeResponse(409, json_body={"error_summary": "path/not_found/.."})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.get_metadata", {"path": "/nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_409_other_error(self):
        session = fake_session(
            [FakeResponse(409, json_body={"error_summary": "path/conflict/.."})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.get_metadata", {"path": "/conflict"}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_500_raises_upstream(self):
        session = fake_session(
            [
                FakeResponse(500),
                FakeResponse(500),
                FakeResponse(500),
                FakeResponse(500),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.list_folder", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = DropboxAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.nonexistent", {}, CREDS)
        assert "unknown capability" in exc.value.message


class TestVerify:
    def test_verify_ok(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "account_id": "dbid:AAH4f99T0taONIb-OurWxbNQ6ywGRopQngc",
                        "name": {"display_name": "Test User"},
                        "email": "test@example.com",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["error_code"] == ""
        assert result["upstream_error"] == ""
        assert result["verified_capability_id"] == "dropbox.get_current_account"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "POST"
        assert url == f"{API_BASE}/users/get_current_account"

    def test_verify_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error_summary": "invalid_access_token/..."})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "dropbox.get_current_account"
        )
        assert not cap.get("destructive")


def test_capabilities_module_loads():
    """Smoke-check that only reads are annotated read and the legacy flag means destructive."""
    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("dropbox.") for i in ids)

    read_only = {
        "dropbox.list_folder",
        "dropbox.get_metadata",
        "dropbox.search",
        "dropbox.download",
        "dropbox.download_zip",
        "dropbox.list_folder_longpoll",
        "dropbox.get_current_account",
        "dropbox.get_space_usage",
        "dropbox.get_features",
        "dropbox.get_account",
        "dropbox.get_account_batch",
        "dropbox.get_latest_cursor",
        "dropbox.list_revisions",
        "dropbox.check_create_folder_batch",
        "dropbox.check_delete_batch",
        "dropbox.check_copy_batch",
        "dropbox.check_move_batch",
        "dropbox.get_copy_reference",
        "dropbox.get_temporary_link",
        "dropbox.check_save_url_job",
        "dropbox.get_thumbnail",
        "dropbox.get_thumbnail_batch",
        "dropbox.get_preview",
        "dropbox.export",
        "dropbox.get_file_locks",
        "dropbox.get_tags",
        "dropbox.get_paper_doc_metadata",
        "dropbox.list_file_requests",
        "dropbox.get_file_request",
        "dropbox.count_file_requests",
        "dropbox.list_property_templates",
        "dropbox.get_property_template",
        "dropbox.search_properties",
        "dropbox.list_shared_links",
        "dropbox.get_shared_link_metadata",
        "dropbox.download_shared_link_file",
        "dropbox.list_shared_folders",
        "dropbox.list_mountable_folders",
        "dropbox.get_shared_folder",
        "dropbox.list_shared_folder_members",
        "dropbox.get_shared_file",
        "dropbox.get_shared_file_batch",
        "dropbox.list_shared_file_members",
        "dropbox.list_shared_file_members_batch",
        "dropbox.list_received_files",
        "dropbox.check_share_job",
        "dropbox.check_sharing_job",
        "dropbox.check_remove_member_job",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        assert "parameter_schema" in cap
        if cid in read_only:
            assert cap["effect"] == "read", f"{cid} should be read"
        else:
            assert cap["effect"] in ("write", "destructive"), f"{cid} should change state"
        assert cap.get("destructive", False) == (cap["effect"] == "destructive"), cid

    json.dumps(CAPABILITIES)


def _call(session, index=-1):
    call = session.request.call_args_list[index]
    return call.args[0], call.args[1], call.kwargs


def _run(capability, params, response):
    session = fake_session([response])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, CREDS)
    return session, result


FILE_META = {
    "name": "a.txt",
    "path_display": "/a.txt",
    "id": "id:a",
    "size": 3,
    "rev": "r1",
}
FOLDER_META = {".tag": "folder", "name": "f", "path_display": "/f", "id": "id:f"}


# (capability, params, response json, endpoint, expected body, result check)
RPC_CASES = [
    (
        "dropbox.get_features",
        {"features": ["file_locking"]},
        {"values": [{".tag": "file_locking", "file_locking": {"enabled": True}}]},
        "/users/features/get_values",
        {"features": [{".tag": "file_locking"}]},
        lambda r: r["values"][0][".tag"] == "file_locking",
    ),
    (
        "dropbox.get_account",
        {"account_id": "dbid:1"},
        {"account_id": "dbid:1", "name": {"display_name": "A"}},
        "/users/get_account",
        {"account_id": "dbid:1"},
        lambda r: r["account_id"] == "dbid:1",
    ),
    (
        "dropbox.get_account_batch",
        {"account_ids": ["dbid:1", "dbid:2"]},
        [{"account_id": "dbid:1"}, {"account_id": "dbid:2"}],
        "/users/get_account_batch",
        {"account_ids": ["dbid:1", "dbid:2"]},
        lambda r: len(r["accounts"]) == 2,
    ),
    (
        "dropbox.delete_profile_photo",
        {},
        {},
        "/account/delete_profile_photo",
        {},
        lambda r: r == {"deleted": True},
    ),
    (
        "dropbox.delete_manual_contacts_batch",
        {"email_addresses": ["a@example.com"]},
        None,
        "/contacts/delete_manual_contacts_batch",
        {"email_addresses": ["a@example.com"]},
        lambda r: r["deleted"] == ["a@example.com"],
    ),
    (
        "dropbox.get_latest_cursor",
        {"path": "/", "recursive": True},
        {"cursor": "c1"},
        "/files/list_folder/get_latest_cursor",
        {"path": "", "recursive": True, "include_deleted": False},
        lambda r: r == {"cursor": "c1"},
    ),
    (
        "dropbox.list_revisions",
        {"path": "/a.txt", "mode": "id", "limit": 500, "before_rev": "r9"},
        {"is_deleted": False, "entries": [FILE_META], "has_more": True},
        "/files/list_revisions",
        {"path": "/a.txt", "mode": {".tag": "id"}, "limit": 100, "before_rev": "r9"},
        lambda r: r["entries"][0]["rev"] == "r1" and r["has_more"] is True,
    ),
    (
        "dropbox.restore",
        {"path": "/a.txt", "rev": "r1"},
        FILE_META,
        "/files/restore",
        {"path": "/a.txt", "rev": "r1"},
        lambda r: r["type"] == "file" and r["rev"] == "r1",
    ),
    (
        "dropbox.permanently_delete",
        {"path": "/a.txt", "parent_rev": "r1"},
        None,
        "/files/permanently_delete",
        {"path": "/a.txt", "parent_rev": "r1"},
        lambda r: r == {"deleted": True, "path": "/a.txt"},
    ),
    (
        "dropbox.create_folder_batch",
        {"paths": ["/x", "/y"], "force_async": True},
        {".tag": "async_job_id", "async_job_id": "job1"},
        "/files/create_folder_batch",
        {"paths": ["/x", "/y"], "autorename": False, "force_async": True},
        lambda r: r == {"status": "in_progress", "async_job_id": "job1"},
    ),
    (
        "dropbox.check_create_folder_batch",
        {"async_job_id": "job1"},
        {
            ".tag": "complete",
            "entries": [
                {
                    ".tag": "success",
                    "metadata": {"name": "x", "path_display": "/x", "id": "id:x"},
                },
                {".tag": "failure", "failure": {".tag": "path"}},
            ],
        },
        "/files/create_folder_batch/check",
        {"async_job_id": "job1"},
        lambda r: (
            r["status"] == "complete"
            and r["entries"][0]["metadata"]["type"] == "folder"
            and r["entries"][1] == {"status": "failure", "error": {".tag": "path"}}
        ),
    ),
    (
        "dropbox.delete_batch",
        {"paths": ["/a.txt"]},
        {
            ".tag": "complete",
            "entries": [{".tag": "success", "metadata": {".tag": "file", **FILE_META}}],
        },
        "/files/delete_batch",
        {"entries": [{"path": "/a.txt"}]},
        lambda r: r["entries"][0]["metadata"]["path"] == "/a.txt",
    ),
    (
        "dropbox.check_delete_batch",
        {"async_job_id": "job2"},
        {".tag": "in_progress"},
        "/files/delete_batch/check",
        {"async_job_id": "job2"},
        lambda r: r == {"status": "in_progress"},
    ),
    (
        "dropbox.copy_batch",
        {"entries": [{"from_path": "/a", "to_path": "/b"}], "autorename": True},
        {
            ".tag": "complete",
            "entries": [{".tag": "success", "success": FOLDER_META}],
        },
        "/files/copy_batch_v2",
        {"entries": [{"from_path": "/a", "to_path": "/b"}], "autorename": True},
        lambda r: r["entries"][0]["metadata"]["type"] == "folder",
    ),
    (
        "dropbox.check_copy_batch",
        {"async_job_id": "job3"},
        {".tag": "failed", "failed": {".tag": "too_many_files"}},
        "/files/copy_batch/check_v2",
        {"async_job_id": "job3"},
        lambda r: r == {"status": "failed", "error": {".tag": "too_many_files"}},
    ),
    (
        "dropbox.move_batch",
        {"entries": [{"from_path": "/a", "to_path": "/b"}]},
        {".tag": "async_job_id", "async_job_id": "job4"},
        "/files/move_batch_v2",
        {
            "entries": [{"from_path": "/a", "to_path": "/b"}],
            "autorename": False,
            "allow_ownership_transfer": False,
        },
        lambda r: r["async_job_id"] == "job4",
    ),
    (
        "dropbox.check_move_batch",
        {"async_job_id": "job4"},
        {".tag": "complete", "entries": []},
        "/files/move_batch/check_v2",
        {"async_job_id": "job4"},
        lambda r: r == {"status": "complete", "entries": []},
    ),
    (
        "dropbox.get_copy_reference",
        {"path": "/a.txt"},
        {
            "metadata": {".tag": "file", **FILE_META},
            "copy_reference": "ref1",
            "expires": "2045-01-01T00:00:00Z",
        },
        "/files/copy_reference/get",
        {"path": "/a.txt"},
        lambda r: r["copy_reference"] == "ref1" and r["metadata"]["id"] == "id:a",
    ),
    (
        "dropbox.save_copy_reference",
        {"copy_reference": "ref1", "path": "/b.txt"},
        {"metadata": {".tag": "file", **FILE_META}},
        "/files/copy_reference/save",
        {"copy_reference": "ref1", "path": "/b.txt"},
        lambda r: r["name"] == "a.txt",
    ),
    (
        "dropbox.get_temporary_link",
        {"path": "/a.txt"},
        {"metadata": FILE_META, "link": "https://dl.dropboxusercontent.com/x"},
        "/files/get_temporary_link",
        {"path": "/a.txt"},
        lambda r: r["link"].startswith("https://") and r["metadata"]["type"] == "file",
    ),
    (
        "dropbox.get_temporary_upload_link",
        {"path": "/up.txt", "mode": "overwrite", "duration": 600},
        {"link": "https://content.dropboxapi.com/apitul/1/abc"},
        "/files/get_temporary_upload_link",
        {
            "commit_info": {
                "path": "/up.txt",
                "mode": {".tag": "overwrite"},
                "autorename": False,
                "mute": False,
            },
            "duration": 600,
        },
        lambda r: r == {"link": "https://content.dropboxapi.com/apitul/1/abc"},
    ),
    (
        "dropbox.save_url",
        {"path": "/img.png", "url": "https://example.com/img.png"},
        {".tag": "async_job_id", "async_job_id": "job5"},
        "/files/save_url",
        {"path": "/img.png", "url": "https://example.com/img.png"},
        lambda r: r == {"status": "in_progress", "async_job_id": "job5"},
    ),
    (
        "dropbox.check_save_url_job",
        {"async_job_id": "job5"},
        {".tag": "complete", **FILE_META},
        "/files/save_url/check_job_status",
        {"async_job_id": "job5"},
        lambda r: r["status"] == "complete" and r["metadata"]["type"] == "file",
    ),
    (
        "dropbox.lock_files",
        {"paths": ["/a.txt"]},
        {
            "entries": [
                {
                    ".tag": "success",
                    "metadata": {".tag": "file", **FILE_META},
                    "lock": {"content": {".tag": "single_user"}},
                }
            ]
        },
        "/files/lock_file_batch",
        {"entries": [{"path": "/a.txt"}]},
        lambda r: (
            r["entries"][0]["status"] == "success"
            and r["entries"][0]["lock"]["content"][".tag"] == "single_user"
        ),
    ),
    (
        "dropbox.unlock_files",
        {"paths": ["/a.txt"]},
        {"entries": [{".tag": "failure", "failure": {".tag": "no_write_permission"}}]},
        "/files/unlock_file_batch",
        {"entries": [{"path": "/a.txt"}]},
        lambda r: r["entries"][0]["status"] == "failure",
    ),
    (
        "dropbox.get_file_locks",
        {"paths": ["/a.txt"]},
        {"entries": []},
        "/files/get_file_lock_batch",
        {"entries": [{"path": "/a.txt"}]},
        lambda r: r == {"entries": []},
    ),
    (
        "dropbox.get_tags",
        {"paths": ["/a.txt"]},
        {
            "paths_to_tags": [
                {
                    "path": "/a.txt",
                    "tags": [{".tag": "user_generated_tag", "tag_text": "work"}],
                }
            ]
        },
        "/files/tags/get",
        {"paths": ["/a.txt"]},
        lambda r: r == {"paths": [{"path": "/a.txt", "tags": ["work"]}]},
    ),
    (
        "dropbox.add_tag",
        {"path": "/a.txt", "tag_text": "work"},
        None,
        "/files/tags/add",
        {"path": "/a.txt", "tag_text": "work"},
        lambda r: r["added"] is True,
    ),
    (
        "dropbox.remove_tag",
        {"path": "/a.txt", "tag_text": "work"},
        None,
        "/files/tags/remove",
        {"path": "/a.txt", "tag_text": "work"},
        lambda r: r["removed"] is True,
    ),
    (
        "dropbox.upload_session_start_batch",
        {"num_sessions": 2, "session_type": "concurrent"},
        {"session_ids": ["s1", "s2"]},
        "/files/upload_session/start_batch",
        {"num_sessions": 2, "session_type": {".tag": "concurrent"}},
        lambda r: r == {"session_ids": ["s1", "s2"]},
    ),
    (
        "dropbox.upload_session_finish_batch",
        {"entries": [{"session_id": "s1", "offset": 10, "path": "/big.bin"}]},
        {"entries": [{".tag": "success", **FILE_META}]},
        "/files/upload_session/finish_batch_v2",
        {
            "entries": [
                {
                    "cursor": {"session_id": "s1", "offset": 10},
                    "commit": {
                        "path": "/big.bin",
                        "mode": {".tag": "add"},
                        "autorename": False,
                        "mute": False,
                    },
                }
            ]
        },
        lambda r: (
            r["status"] == "complete" and r["entries"][0]["metadata"]["name"] == "a.txt"
        ),
    ),
    (
        "dropbox.list_file_requests",
        {"limit": 5},
        {
            "file_requests": [{"id": "fr1", "title": "Taxes"}],
            "has_more": True,
            "cursor": "frc",
        },
        "/file_requests/list_v2",
        {"limit": 5},
        lambda r: r["file_requests"][0]["id"] == "fr1" and r["cursor"] == "frc",
    ),
    (
        "dropbox.list_file_requests",
        {"cursor": "frc"},
        {"file_requests": [], "has_more": False, "cursor": ""},
        "/file_requests/list/continue",
        {"cursor": "frc"},
        lambda r: r["has_more"] is False,
    ),
    (
        "dropbox.get_file_request",
        {"id": "fr1"},
        {"id": "fr1", "title": "Taxes"},
        "/file_requests/get",
        {"id": "fr1"},
        lambda r: r["title"] == "Taxes",
    ),
    (
        "dropbox.create_file_request",
        {
            "title": "Taxes",
            "destination": "/Requests",
            "deadline": "2026-12-31T23:59:59Z",
            "allow_late_uploads": "seven_days",
        },
        {"id": "fr2", "url": "https://www.dropbox.com/request/x"},
        "/file_requests/create",
        {
            "title": "Taxes",
            "destination": "/Requests",
            "open": True,
            "deadline": {
                "deadline": "2026-12-31T23:59:59Z",
                "allow_late_uploads": {".tag": "seven_days"},
            },
        },
        lambda r: r["id"] == "fr2",
    ),
    (
        "dropbox.update_file_request",
        {"id": "fr2", "open": False, "deadline": "2027-01-01T00:00:00Z"},
        {"id": "fr2", "is_open": False},
        "/file_requests/update",
        {
            "id": "fr2",
            "open": False,
            "deadline": {".tag": "update", "deadline": "2027-01-01T00:00:00Z"},
        },
        lambda r: r["is_open"] is False,
    ),
    (
        "dropbox.update_file_request",
        {"id": "fr2", "clear_deadline": True},
        {"id": "fr2"},
        "/file_requests/update",
        {"id": "fr2", "deadline": {".tag": "update"}},
        lambda r: r["id"] == "fr2",
    ),
    (
        "dropbox.delete_file_requests",
        {"ids": ["fr1"]},
        {"file_requests": [{"id": "fr1"}]},
        "/file_requests/delete",
        {"ids": ["fr1"]},
        lambda r: r["file_requests"][0]["id"] == "fr1",
    ),
    (
        "dropbox.get_property_template",
        {"template_id": "ptid:1"},
        {"name": "Status", "description": "d", "fields": []},
        "/file_properties/templates/get_for_user",
        {"template_id": "ptid:1"},
        lambda r: r["template_id"] == "ptid:1" and r["name"] == "Status",
    ),
    (
        "dropbox.add_property_template",
        {
            "name": "Status",
            "description": "Workflow status",
            "fields": [{"name": "stage"}],
        },
        {"template_id": "ptid:2"},
        "/file_properties/templates/add_for_user",
        {
            "name": "Status",
            "description": "Workflow status",
            "fields": [
                {"name": "stage", "description": "", "type": {".tag": "string"}}
            ],
        },
        lambda r: r == {"template_id": "ptid:2"},
    ),
    (
        "dropbox.update_property_template",
        {
            "template_id": "ptid:2",
            "name": "Stage",
            "add_fields": [{"name": "owner", "description": "Who"}],
        },
        {"template_id": "ptid:2"},
        "/file_properties/templates/update_for_user",
        {
            "template_id": "ptid:2",
            "name": "Stage",
            "add_fields": [
                {"name": "owner", "description": "Who", "type": {".tag": "string"}}
            ],
        },
        lambda r: r == {"template_id": "ptid:2"},
    ),
    (
        "dropbox.remove_property_template",
        {"template_id": "ptid:2"},
        None,
        "/file_properties/templates/remove_for_user",
        {"template_id": "ptid:2"},
        lambda r: r["removed"] is True,
    ),
    (
        "dropbox.add_properties",
        {
            "path": "/a.txt",
            "property_groups": [
                {"template_id": "ptid:1", "fields": [{"name": "stage", "value": "x"}]}
            ],
        },
        None,
        "/file_properties/properties/add",
        {
            "path": "/a.txt",
            "property_groups": [
                {"template_id": "ptid:1", "fields": [{"name": "stage", "value": "x"}]}
            ],
        },
        lambda r: r == {"updated": True, "path": "/a.txt"},
    ),
    (
        "dropbox.overwrite_properties",
        {
            "path": "/a.txt",
            "property_groups": [{"template_id": "ptid:1", "fields": []}],
        },
        None,
        "/file_properties/properties/overwrite",
        {
            "path": "/a.txt",
            "property_groups": [{"template_id": "ptid:1", "fields": []}],
        },
        lambda r: r["updated"] is True,
    ),
    (
        "dropbox.update_properties",
        {
            "path": "/a.txt",
            "update_property_groups": [
                {
                    "template_id": "ptid:1",
                    "add_or_update_fields": [{"name": "stage", "value": "y"}],
                    "remove_fields": ["old"],
                }
            ],
        },
        None,
        "/file_properties/properties/update",
        {
            "path": "/a.txt",
            "update_property_groups": [
                {
                    "template_id": "ptid:1",
                    "add_or_update_fields": [{"name": "stage", "value": "y"}],
                    "remove_fields": ["old"],
                }
            ],
        },
        lambda r: r["updated"] is True,
    ),
    (
        "dropbox.remove_properties",
        {"path": "/a.txt", "property_template_ids": ["ptid:1"]},
        None,
        "/file_properties/properties/remove",
        {"path": "/a.txt", "property_template_ids": ["ptid:1"]},
        lambda r: r["removed"] is True,
    ),
    (
        "dropbox.search_properties",
        {
            "queries": [{"field_name": "stage", "query": "draft"}],
            "template_ids": ["ptid:1"],
        },
        {"matches": [{"id": "id:a", "path": "/a.txt"}], "cursor": "pc"},
        "/file_properties/properties/search",
        {
            "queries": [
                {
                    "query": "draft",
                    "mode": {".tag": "field_name", "field_name": "stage"},
                    "logical_operator": {".tag": "or_operator"},
                }
            ],
            "template_filter": {".tag": "filter_some", "filter_some": ["ptid:1"]},
        },
        lambda r: r["matches"][0]["id"] == "id:a" and r["cursor"] == "pc",
    ),
    (
        "dropbox.search_properties",
        {"cursor": "pc"},
        {"matches": []},
        "/file_properties/properties/search/continue",
        {"cursor": "pc"},
        lambda r: r == {"matches": [], "cursor": ""},
    ),
    (
        "dropbox.create_shared_link",
        {
            "path": "/a.txt",
            "audience": "public",
            "access": "viewer",
            "allow_download": False,
            "link_password": "hunter2",
        },
        {".tag": "file", "url": "https://www.dropbox.com/s/x", "name": "a.txt"},
        "/sharing/create_shared_link_with_settings",
        {
            "path": "/a.txt",
            "settings": {
                "audience": {".tag": "public"},
                "access": {".tag": "viewer"},
                "allow_download": False,
                "require_password": True,
                "link_password": "hunter2",
            },
        },
        lambda r: r["type"] == "file" and ".tag" not in r,
    ),
    (
        "dropbox.list_shared_links",
        {"path": "/a.txt", "direct_only": True},
        {
            "links": [{".tag": "folder", "url": "https://www.dropbox.com/sh/y"}],
            "has_more": False,
        },
        "/sharing/list_shared_links",
        {"path": "/a.txt", "direct_only": True},
        lambda r: r["links"][0]["type"] == "folder" and r["cursor"] == "",
    ),
    (
        "dropbox.modify_shared_link",
        {"url": "https://www.dropbox.com/s/x", "remove_expiration": True},
        {".tag": "file", "url": "https://www.dropbox.com/s/x"},
        "/sharing/modify_shared_link_settings",
        {
            "url": "https://www.dropbox.com/s/x",
            "settings": {},
            "remove_expiration": True,
        },
        lambda r: r["url"] == "https://www.dropbox.com/s/x",
    ),
    (
        "dropbox.revoke_shared_link",
        {"url": "https://www.dropbox.com/s/x"},
        None,
        "/sharing/revoke_shared_link",
        {"url": "https://www.dropbox.com/s/x"},
        lambda r: r["revoked"] is True,
    ),
    (
        "dropbox.get_shared_link_metadata",
        {"url": "https://www.dropbox.com/sh/y", "path": "/a.txt"},
        {".tag": "file", "name": "a.txt"},
        "/sharing/get_shared_link_metadata",
        {"url": "https://www.dropbox.com/sh/y", "path": "/a.txt"},
        lambda r: r["type"] == "file",
    ),
    (
        "dropbox.share_folder",
        {"path": "/Team", "member_policy": "anyone", "acl_update_policy": "owner"},
        {".tag": "complete", "shared_folder_id": "84528192421", "name": "Team"},
        "/sharing/share_folder",
        {
            "path": "/Team",
            "force_async": False,
            "access_inheritance": {".tag": "inherit"},
            "member_policy": {".tag": "anyone"},
            "acl_update_policy": {".tag": "owner"},
        },
        lambda r: (
            r["status"] == "complete"
            and r["shared_folder"]["shared_folder_id"] == "84528192421"
        ),
    ),
    (
        "dropbox.check_share_job",
        {"async_job_id": "job7"},
        {".tag": "in_progress"},
        "/sharing/check_share_job_status",
        {"async_job_id": "job7"},
        lambda r: r == {"status": "in_progress"},
    ),
    (
        "dropbox.list_shared_folders",
        {"limit": 5000},
        {"entries": [{"shared_folder_id": "1", "name": "Team"}], "cursor": "sc"},
        "/sharing/list_folders",
        {"limit": 1000},
        lambda r: r["shared_folders"][0]["name"] == "Team" and r["cursor"] == "sc",
    ),
    (
        "dropbox.list_shared_folders",
        {"cursor": "sc"},
        {"entries": []},
        "/sharing/list_folders/continue",
        {"cursor": "sc"},
        lambda r: r == {"shared_folders": [], "cursor": ""},
    ),
    (
        "dropbox.list_mountable_folders",
        {},
        {"entries": [{"shared_folder_id": "2"}]},
        "/sharing/list_mountable_folders",
        {"limit": 100},
        lambda r: r["shared_folders"][0]["shared_folder_id"] == "2",
    ),
    (
        "dropbox.get_shared_folder",
        {"shared_folder_id": "1"},
        {"shared_folder_id": "1", "name": "Team"},
        "/sharing/get_folder_metadata",
        {"shared_folder_id": "1"},
        lambda r: r["name"] == "Team",
    ),
    (
        "dropbox.list_shared_folder_members",
        {"shared_folder_id": "1", "limit": 10},
        {"users": [{"user": {"account_id": "dbid:1"}}], "groups": [], "invitees": []},
        "/sharing/list_folder_members",
        {"shared_folder_id": "1", "limit": 10},
        lambda r: r["users"][0]["user"]["account_id"] == "dbid:1",
    ),
    (
        "dropbox.list_shared_folder_members",
        {"cursor": "mc"},
        {"users": []},
        "/sharing/list_folder_members/continue",
        {"cursor": "mc"},
        lambda r: r["users"] == [] and r["invitees"] == [],
    ),
    (
        "dropbox.add_folder_member",
        {
            "shared_folder_id": "1",
            "members": ["a@example.com", "dbid:2"],
            "access_level": "editor",
            "custom_message": "hi",
        },
        None,
        "/sharing/add_folder_member",
        {
            "shared_folder_id": "1",
            "members": [
                {
                    "member": {".tag": "email", "email": "a@example.com"},
                    "access_level": {".tag": "editor"},
                },
                {
                    "member": {".tag": "dropbox_id", "dropbox_id": "dbid:2"},
                    "access_level": {".tag": "editor"},
                },
            ],
            "quiet": False,
            "custom_message": "hi",
        },
        lambda r: r["added"] == ["a@example.com", "dbid:2"],
    ),
    (
        "dropbox.remove_folder_member",
        {"shared_folder_id": "1", "member": "a@example.com"},
        {".tag": "async_job_id", "async_job_id": "job8"},
        "/sharing/remove_folder_member",
        {
            "shared_folder_id": "1",
            "member": {".tag": "email", "email": "a@example.com"},
            "leave_a_copy": False,
        },
        lambda r: r == {"status": "in_progress", "async_job_id": "job8"},
    ),
    (
        "dropbox.update_folder_member",
        {"shared_folder_id": "1", "member": "dbid:2", "access_level": "viewer"},
        {},
        "/sharing/update_folder_member",
        {
            "shared_folder_id": "1",
            "member": {".tag": "dropbox_id", "dropbox_id": "dbid:2"},
            "access_level": {".tag": "viewer"},
        },
        lambda r: r["updated"] is True,
    ),
    (
        "dropbox.update_folder_policy",
        {"shared_folder_id": "1", "shared_link_policy": "members"},
        {"shared_folder_id": "1"},
        "/sharing/update_folder_policy",
        {"shared_folder_id": "1", "shared_link_policy": {".tag": "members"}},
        lambda r: r["shared_folder_id"] == "1",
    ),
    (
        "dropbox.set_access_inheritance",
        {"shared_folder_id": "1", "access_inheritance": "no_inherit"},
        {".tag": "async_job_id", "async_job_id": "job9"},
        "/sharing/set_access_inheritance",
        {"shared_folder_id": "1", "access_inheritance": {".tag": "no_inherit"}},
        lambda r: r["async_job_id"] == "job9",
    ),
    (
        "dropbox.mount_folder",
        {"shared_folder_id": "2"},
        {"shared_folder_id": "2", "path_lower": "/team"},
        "/sharing/mount_folder",
        {"shared_folder_id": "2"},
        lambda r: r["path_lower"] == "/team",
    ),
    (
        "dropbox.unmount_folder",
        {"shared_folder_id": "2"},
        None,
        "/sharing/unmount_folder",
        {"shared_folder_id": "2"},
        lambda r: r["unmounted"] is True,
    ),
    (
        "dropbox.relinquish_folder_membership",
        {"shared_folder_id": "2", "leave_a_copy": True},
        {".tag": "complete"},
        "/sharing/relinquish_folder_membership",
        {"shared_folder_id": "2", "leave_a_copy": True},
        lambda r: r == {"status": "complete"},
    ),
    (
        "dropbox.transfer_folder",
        {"shared_folder_id": "1", "to_dropbox_id": "dbid:2"},
        None,
        "/sharing/transfer_folder",
        {"shared_folder_id": "1", "to_dropbox_id": "dbid:2"},
        lambda r: r["transferred"] is True,
    ),
    (
        "dropbox.unshare_folder",
        {"shared_folder_id": "1"},
        {".tag": "async_job_id", "async_job_id": "job10"},
        "/sharing/unshare_folder",
        {"shared_folder_id": "1", "leave_a_copy": False},
        lambda r: r["status"] == "in_progress",
    ),
    (
        "dropbox.check_sharing_job",
        {"async_job_id": "job10"},
        {".tag": "failed", "failed": {".tag": "access_error"}},
        "/sharing/check_job_status",
        {"async_job_id": "job10"},
        lambda r: r == {"status": "failed", "error": {".tag": "access_error"}},
    ),
    (
        "dropbox.check_remove_member_job",
        {"async_job_id": "job8"},
        {".tag": "complete", "access_level": {".tag": "viewer"}},
        "/sharing/check_remove_member_job_status",
        {"async_job_id": "job8"},
        lambda r: (
            r["status"] == "complete"
            and r["result"]["access_level"][".tag"] == "viewer"
        ),
    ),
    (
        "dropbox.get_shared_file",
        {"file": "id:a"},
        {"id": "id:a", "name": "a.txt"},
        "/sharing/get_file_metadata",
        {"file": "id:a"},
        lambda r: r["id"] == "id:a",
    ),
    (
        "dropbox.get_shared_file_batch",
        {"files": ["id:a"]},
        [{"file": "id:a", "result": {".tag": "metadata"}}],
        "/sharing/get_file_metadata/batch",
        {"files": ["id:a"]},
        lambda r: r["files"][0]["file"] == "id:a",
    ),
    (
        "dropbox.list_shared_file_members",
        {"file": "id:a", "include_inherited": False},
        {"users": [], "groups": [], "invitees": [{"invitee": {"email": "b@x.io"}}]},
        "/sharing/list_file_members",
        {"file": "id:a", "include_inherited": False, "limit": 100},
        lambda r: r["invitees"][0]["invitee"]["email"] == "b@x.io",
    ),
    (
        "dropbox.list_shared_file_members",
        {"cursor": "fmc"},
        {"users": []},
        "/sharing/list_file_members/continue",
        {"cursor": "fmc"},
        lambda r: r["cursor"] == "",
    ),
    (
        "dropbox.list_shared_file_members_batch",
        {"files": ["id:a"], "limit": 50},
        [{"file": "id:a", "result": {".tag": "result"}}],
        "/sharing/list_file_members/batch",
        {"files": ["id:a"], "limit": 50},
        lambda r: len(r["files"]) == 1,
    ),
    (
        "dropbox.list_received_files",
        {"limit": 1000},
        {"entries": [{"id": "id:r", "name": "r.txt"}], "cursor": "rc"},
        "/sharing/list_received_files",
        {"limit": 300},
        lambda r: r["files"][0]["id"] == "id:r" and r["cursor"] == "rc",
    ),
    (
        "dropbox.list_received_files",
        {"cursor": "rc"},
        {"entries": []},
        "/sharing/list_received_files/continue",
        {"cursor": "rc"},
        lambda r: r["files"] == [],
    ),
    (
        "dropbox.add_file_member",
        {"file": "id:a", "members": ["b@x.io"], "access_level": "editor"},
        [
            {
                "member": {".tag": "email", "email": "b@x.io"},
                "result": {".tag": "success"},
            }
        ],
        "/sharing/add_file_member",
        {
            "file": "id:a",
            "members": [{".tag": "email", "email": "b@x.io"}],
            "quiet": False,
            "access_level": {".tag": "editor"},
            "add_message_as_comment": False,
        },
        lambda r: r["results"][0]["result"][".tag"] == "success",
    ),
    (
        "dropbox.remove_file_member",
        {"file": "id:a", "member": "b@x.io"},
        {".tag": "other"},
        "/sharing/remove_file_member_2",
        {"file": "id:a", "member": {".tag": "email", "email": "b@x.io"}},
        lambda r: r["removed"] is True,
    ),
    (
        "dropbox.update_file_member",
        {"file": "id:a", "member": "dbid:2", "access_level": "viewer"},
        {},
        "/sharing/update_file_member",
        {
            "file": "id:a",
            "member": {".tag": "dropbox_id", "dropbox_id": "dbid:2"},
            "access_level": {".tag": "viewer"},
        },
        lambda r: r["updated"] is True,
    ),
    (
        "dropbox.update_file_policy",
        {"file": "id:a", "viewer_info_policy": "disabled"},
        {"id": "id:a", "name": "a.docx", "policy": {}},
        "/sharing/update_file_policy",
        {"file": "id:a", "viewer_info_policy": {".tag": "disabled"}},
        lambda r: r["id"] == "id:a",
    ),
    (
        "dropbox.unshare_file",
        {"file": "id:a"},
        None,
        "/sharing/unshare_file",
        {"file": "id:a"},
        lambda r: r == {"unshared": True, "file": "id:a"},
    ),
    (
        "dropbox.relinquish_file_membership",
        {"file": "id:a"},
        None,
        "/sharing/relinquish_file_membership",
        {"file": "id:a"},
        lambda r: r == {"relinquished": True, "file": "id:a"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,response,endpoint,expected_body,check",
    RPC_CASES,
    ids=[f"{c[0]}:{c[3]}" for c in RPC_CASES],
)
def test_rpc_capability(capability, params, response, endpoint, expected_body, check):
    fake = (
        FakeResponse(200)
        if response is None
        else FakeResponse(
            200, json_body=response, content=json.dumps(response).encode()
        )
    )
    session, result = _run(capability, params, fake)
    method, url, kwargs = _call(session)
    assert method == "POST"
    assert url == f"{API_BASE}{endpoint}"
    assert kwargs["json"] == expected_body
    assert kwargs["headers"]["Authorization"] == "Bearer test-token"
    assert check(result), result


class TestVoidRoutes:
    @pytest.mark.parametrize(
        "capability,endpoint,response,expected",
        [
            (
                "dropbox.get_current_account",
                "/users/get_current_account",
                {"account_id": "dbid:1", "email": "me@example.com"},
                {"account_id": "dbid:1", "email": "me@example.com"},
            ),
            (
                "dropbox.get_space_usage",
                "/users/get_space_usage",
                {"used": 10, "allocation": {".tag": "individual", "allocated": 100}},
                {"used": 10, "allocation": {".tag": "individual", "allocated": 100}},
            ),
            (
                "dropbox.delete_manual_contacts",
                "/contacts/delete_manual_contacts",
                None,
                {"deleted": True},
            ),
            (
                "dropbox.count_file_requests",
                "/file_requests/count",
                {"file_request_count": 4},
                {"file_request_count": 4},
            ),
            (
                "dropbox.delete_all_closed_file_requests",
                "/file_requests/delete_all_closed",
                {"file_requests": [{"id": "fr1"}]},
                {"file_requests": [{"id": "fr1"}]},
            ),
            (
                "dropbox.list_property_templates",
                "/file_properties/templates/list_for_user",
                {"template_ids": ["ptid:1"]},
                {"templates": [{"template_id": "ptid:1"}]},
            ),
        ],
    )
    def test_sends_null_body(self, capability, endpoint, response, expected):
        fake = (
            FakeResponse(200)
            if response is None
            else FakeResponse(
                200, json_body=response, content=json.dumps(response).encode()
            )
        )
        session, result = _run(capability, {}, fake)
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}{endpoint}")
        assert kwargs["data"] == b"null"
        assert "json" not in kwargs
        assert result == expected


class TestSearchContinue:
    def test_cursor_uses_continue_endpoint(self):
        body = {
            "matches": [{"metadata": {"metadata": {".tag": "file", **FILE_META}}}],
            "has_more": True,
            "cursor": "next",
        }
        session, result = _run(
            "dropbox.search", {"cursor": "prev"}, FakeResponse(200, json_body=body)
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files/search/continue_v2"
        assert kwargs["json"] == {"cursor": "prev"}
        assert result["cursor"] == "next"
        assert result["matches"][0]["name"] == "a.txt"

    def test_missing_query_and_cursor_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.search", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestProfilePhoto:
    def test_set_profile_photo(self):
        photo = base64.b64encode(b"\x89PNG").decode()
        body = {"profile_photo_url": "https://dl-web.dropbox.com/account_photo/x"}
        session, result = _run(
            "dropbox.set_profile_photo",
            {"photo_base64": photo},
            FakeResponse(200, json_body=body),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/account/set_profile_photo"
        assert kwargs["json"] == {
            "photo": {".tag": "base64_data", "base64_data": photo}
        }
        assert result == body

    def test_invalid_base64_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "dropbox.set_profile_photo", {"photo_base64": "not base64!"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestUploadEncoding:
    def test_base64_content_is_decoded(self):
        session, _ = _run(
            "dropbox.upload",
            {
                "path": "/bin",
                "content": base64.b64encode(b"\x00\x01").decode(),
                "content_encoding": "base64",
            },
            FakeResponse(200, json_body={".tag": "file", **FILE_META}),
        )
        _, url, kwargs = _call(session)
        assert url == f"{CONTENT_BASE}/files/upload"
        assert kwargs["data"] == b"\x00\x01"

    def test_utf8_is_default(self):
        session, _ = _run(
            "dropbox.upload",
            {"path": "/t.txt", "content": "héllo"},
            FakeResponse(200, json_body={".tag": "file", **FILE_META}),
        )
        assert _call(session)[2]["data"] == "héllo".encode()


class TestUploadSession:
    def test_start(self):
        session, result = _run(
            "dropbox.upload_session_start",
            {
                "content": base64.b64encode(b"abcd").decode(),
                "session_type": "sequential",
            },
            FakeResponse(200, json_body={"session_id": "s1"}),
        )
        _, url, kwargs = _call(session)
        assert url == f"{CONTENT_BASE}/files/upload_session/start"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == {
            "close": False,
            "session_type": {".tag": "sequential"},
        }
        assert kwargs["headers"]["Content-Type"] == "application/octet-stream"
        assert kwargs["data"] == b"abcd"
        assert result == {"session_id": "s1", "offset": 4}

    def test_append_returns_next_offset(self):
        session, result = _run(
            "dropbox.upload_session_append",
            {
                "session_id": "s1",
                "offset": 4,
                "content": base64.b64encode(b"efg").decode(),
                "close": True,
            },
            FakeResponse(200),
        )
        _, url, kwargs = _call(session)
        assert url == f"{CONTENT_BASE}/files/upload_session/append_v2"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == {
            "cursor": {"session_id": "s1", "offset": 4},
            "close": True,
        }
        assert kwargs["data"] == b"efg"
        assert result == {"session_id": "s1", "offset": 7}

    def test_append_batch_concatenates_chunks(self):
        response = {
            "entries": [
                {".tag": "success"},
                {
                    ".tag": "failure",
                    "failure": {".tag": "incorrect_offset", "correct_offset": 9},
                },
            ]
        }
        session, result = _run(
            "dropbox.upload_session_append_batch",
            {
                "entries": [
                    {
                        "session_id": "s1",
                        "offset": 4,
                        "content": base64.b64encode(b"abc").decode(),
                        "close": True,
                    },
                    {
                        "session_id": "s2",
                        "offset": 0,
                        "content": base64.b64encode(b"xy").decode(),
                    },
                ]
            },
            FakeResponse(
                200, json_body=response, content=json.dumps(response).encode()
            ),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{CONTENT_BASE}/files/upload_session/append_batch"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == {
            "entries": [
                {
                    "cursor": {"session_id": "s1", "offset": 4},
                    "length": 3,
                    "close": True,
                },
                {
                    "cursor": {"session_id": "s2", "offset": 0},
                    "length": 2,
                    "close": False,
                },
            ]
        }
        assert kwargs["headers"]["Content-Type"] == "application/octet-stream"
        assert kwargs["data"] == b"abcxy"
        assert result == {
            "entries": [
                {"session_id": "s1", "status": "success", "offset": 7},
                {
                    "session_id": "s2",
                    "status": "failure",
                    "error": {".tag": "incorrect_offset", "correct_offset": 9},
                },
            ]
        }

    def test_append_batch_bad_chunk_rejected_before_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "dropbox.upload_session_append_batch",
                {"entries": [{"session_id": "s1", "offset": 0, "content": "%%%"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_finish_commits_file(self):
        session, result = _run(
            "dropbox.upload_session_finish",
            {"session_id": "s1", "offset": 7, "path": "/big.bin", "mode": "overwrite"},
            FakeResponse(200, json_body=FILE_META),
        )
        _, url, kwargs = _call(session)
        assert url == f"{CONTENT_BASE}/files/upload_session/finish"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == {
            "cursor": {"session_id": "s1", "offset": 7},
            "commit": {
                "path": "/big.bin",
                "mode": {".tag": "overwrite"},
                "autorename": False,
                "mute": False,
            },
        }
        assert kwargs["data"] == b""
        assert result["type"] == "file"
        assert result["rev"] == "r1"

    def test_bad_chunk_rejected_before_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "dropbox.upload_session_append",
                {"session_id": "s1", "offset": 0, "content": "%%%"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_offset_mismatch_maps_to_upstream_error(self):
        session = fake_session(
            [
                FakeResponse(
                    409,
                    json_body={"error_summary": "incorrect_offset/..", "error": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "dropbox.upload_session_append",
                {"session_id": "s1", "offset": 1, "content": ""},
                CREDS,
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert "incorrect_offset" in exc.value.message


class TestPaperDocs:
    def test_create_posts_to_api_host(self):
        body = {"url": "https://paper.dropbox.com/x", "result_path": "/D.paper"}
        session, result = _run(
            "dropbox.create_paper_doc",
            {"path": "/D.paper", "content": "# Hi", "import_format": "markdown"},
            FakeResponse(200, json_body=body),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files/paper/create"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == {
            "path": "/D.paper",
            "import_format": {".tag": "markdown"},
        }
        assert kwargs["data"] == b"# Hi"
        assert result == body

    def test_update_sends_policy_and_revision(self):
        session, result = _run(
            "dropbox.update_paper_doc",
            {
                "path": "/D.paper",
                "content": "more",
                "import_format": "plain_text",
                "doc_update_policy": "append",
                "paper_revision": 3,
            },
            FakeResponse(200, json_body={"paper_revision": 4}),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files/paper/update"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == {
            "path": "/D.paper",
            "import_format": {".tag": "plain_text"},
            "doc_update_policy": {".tag": "append"},
            "paper_revision": 3,
        }
        assert kwargs["data"] == b"more"
        assert result == {"paper_revision": 4}


class TestPaperDocMetadata:
    @pytest.mark.parametrize("key,value", [("doc_id", "uaSv"), ("file_id", "id:p1")])
    def test_posts_single_lookup_key(self, key, value):
        body = {"doc_id": "uaSv", "title": "Plan", "revision": 3}
        session, result = _run(
            "dropbox.get_paper_doc_metadata",
            {key: value},
            FakeResponse(200, json_body=body, content=json.dumps(body).encode()),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/paper/docs/get_metadata"
        assert kwargs["json"] == {key: value}
        assert result == body

    @pytest.mark.parametrize("params", [{}, {"doc_id": "a", "file_id": "id:b"}])
    def test_requires_exactly_one_key(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.get_paper_doc_metadata", params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestContentDownloads:
    @pytest.mark.parametrize(
        "capability,params,endpoint,api_arg",
        [
            (
                "dropbox.get_thumbnail",
                {"path": "/p.jpg", "format": "png", "size": "w256h256"},
                "/files/get_thumbnail_v2",
                {
                    "resource": {".tag": "path", "path": "/p.jpg"},
                    "format": {".tag": "png"},
                    "size": {".tag": "w256h256"},
                    "mode": {".tag": "strict"},
                },
            ),
            (
                "dropbox.get_preview",
                {"path": "/d.docx", "rev": "r2"},
                "/files/get_preview",
                {"path": "/d.docx", "rev": "r2"},
            ),
            (
                "dropbox.export",
                {"path": "/s.gsheet", "export_format": "xlsx"},
                "/files/export",
                {"path": "/s.gsheet", "export_format": "xlsx"},
            ),
            (
                "dropbox.download_zip",
                {"path": "/Photos"},
                "/files/download_zip",
                {"path": "/Photos"},
            ),
            (
                "dropbox.download_shared_link_file",
                {
                    "url": "https://www.dropbox.com/sh/y",
                    "path": "/a.txt",
                    "link_password": "pw",
                },
                "/sharing/get_shared_link_file",
                {
                    "url": "https://www.dropbox.com/sh/y",
                    "path": "/a.txt",
                    "link_password": "pw",
                },
            ),
        ],
    )
    def test_download_style(self, capability, params, endpoint, api_arg):
        session, result = _run(
            capability,
            params,
            FakeResponse(
                200,
                content=b"\xff\xd8bytes",
                headers={"Dropbox-API-Result": json.dumps({"name": "x"})},
            ),
        )
        _, url, kwargs = _call(session)
        assert url == f"{CONTENT_BASE}{endpoint}"
        assert json.loads(kwargs["headers"]["Dropbox-API-Arg"]) == api_arg
        assert base64.b64decode(result["content_base64"]) == b"\xff\xd8bytes"
        assert result["metadata"] == {"name": "x"}

    def test_thumbnail_batch_is_json_on_content_host(self):
        body = {
            "entries": [
                {"metadata": FILE_META, "thumbnail": "AAAA", ".tag": "success"},
                {".tag": "failure", "failure": {".tag": "unsupported_extension"}},
            ]
        }
        session, result = _run(
            "dropbox.get_thumbnail_batch",
            {"paths": ["/a.jpg", "/b.txt"], "size": "w128h128"},
            FakeResponse(200, json_body=body, content=json.dumps(body).encode()),
        )
        _, url, kwargs = _call(session)
        assert url == f"{CONTENT_BASE}/files/get_thumbnail_batch"
        assert kwargs["json"]["entries"][1] == {
            "path": "/b.txt",
            "format": {".tag": "jpeg"},
            "size": {".tag": "w128h128"},
            "mode": {".tag": "strict"},
        }
        assert result["entries"][0]["thumbnail_base64"] == "AAAA"
        assert result["entries"][0]["metadata"]["type"] == "file"
        assert result["entries"][1]["status"] == "failure"


class TestListFolderLongpoll:
    def test_posts_to_notify_host_without_auth(self):
        body = {"changes": True, "backoff": 60}
        session, result = _run(
            "dropbox.list_folder_longpoll",
            {"cursor": "c1", "timeout": 120},
            FakeResponse(200, json_body=body, content=json.dumps(body).encode()),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            "https://notify.dropboxapi.com/2/files/list_folder/longpoll",
        )
        assert kwargs["json"] == {"cursor": "c1", "timeout": 120}
        assert "Authorization" not in kwargs["headers"]
        assert kwargs["timeout"] > 120 + 90
        assert result == {"changes": True, "backoff": 60}

    def test_defaults_timeout_and_omits_missing_backoff(self):
        body = {"changes": False}
        session, result = _run(
            "dropbox.list_folder_longpoll",
            {"cursor": "c1"},
            FakeResponse(200, json_body=body, content=json.dumps(body).encode()),
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"]["timeout"] == 30
        assert result == {"changes": False}

    def test_reset_cursor_is_upstream_error(self):
        session = fake_session(
            [FakeResponse(409, json_body={"error_summary": "reset/.."})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.list_folder_longpoll", {"cursor": "old"}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR


class TestUpdateFolderMember:
    def test_email_member_is_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "dropbox.update_folder_member",
                {
                    "shared_folder_id": "1",
                    "member": "a@example.com",
                    "access_level": "viewer",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestFileRequestDeadline:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "dropbox.create_file_request",
                {"title": "T", "destination": "/R", "allow_late_uploads": "always"},
            ),
            (
                "dropbox.update_file_request",
                {"id": "fr1", "allow_late_uploads": "always"},
            ),
        ],
    )
    def test_late_uploads_without_deadline_is_rejected(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestSharingErrors:
    def test_shared_link_already_exists_is_upstream_error(self):
        session = fake_session(
            [
                FakeResponse(
                    409,
                    json_body={"error_summary": "shared_link_already_exists/.."},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("dropbox.create_shared_link", {"path": "/a.txt"}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_missing_shared_link_is_not_found(self):
        session = fake_session(
            [FakeResponse(409, json_body={"error_summary": "shared_link_not_found/"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "dropbox.revoke_shared_link", {"url": "https://x.example"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


def test_every_capability_has_a_handler_and_scope_option():
    from capabilities import CAPABILITIES
    from constellation_connector.servicer import _validate_enum_from_references

    _validate_enum_from_references(CAPABILITIES)
    adapter = DropboxAdapter()
    scoped = {}
    for cap in CAPABILITIES:
        for option in cap.get("scope_options", []):
            for cid in option["capabilities"]:
                scoped.setdefault(cid, set()).add(option["scope"])
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        assert set(cap["required_scopes"]) <= scoped.get(cid, set()), cid
        with pytest.raises(Exception) as exc:
            adapter.execute(cid, {}, {})
        assert "unknown capability" not in str(exc.value), cid
