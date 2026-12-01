"""Tests for the Backblaze B2 adapter.

The adapter caches an authorize-account response per credentials pair. Each
test wires a single shared ``fake_session`` and seeds the cache directly by
asserting that the first call performs the two-step authorize → API dance
where relevant; helpers below pre-seed the cache for tests that only care
about a single capability call.
"""

import base64
import hashlib
import json

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import AUTHORIZE_URL, BackblazeB2Adapter


CREDS = {"key_id": "K001abc", "application_key": "K001secret_value"}

# Canned authorize-account response used by tests that want to exercise the
# authorize → capability flow without pre-seeding the cache.
AUTHORIZE_BODY = {
    "accountId": "acct123",
    "authorizationToken": "sess-token",
    "apiInfo": {
        "storageApi": {
            "apiUrl": "https://api001.backblazeb2.com",
            "downloadUrl": "https://f001.backblazeb2.com",
            "s3ApiUrl": "https://s3.us-west-001.backblazeb2.com",
            "recommendedPartSize": 100_000_000,
            "absoluteMinimumPartSize": 5_000_000,
        }
    },
}

SEEDED_SESSION = {
    "credentials_key": (CREDS["key_id"], CREDS["application_key"]),
    "authorizationToken": "sess-token",
    "accountId": "acct123",
    "apiUrl": "https://api001.backblazeb2.com",
    "downloadUrl": "https://f001.backblazeb2.com",
    "s3ApiUrl": "https://s3.us-west-001.backblazeb2.com",
    "recommendedPartSize": 100_000_000,
    "absoluteMinimumPartSize": 5_000_000,
}


def _adapter(session, *, seeded: bool = True) -> BackblazeB2Adapter:
    adapter = BackblazeB2Adapter()
    adapter._session_factory = lambda: session
    # Patch HTTPClient defaults so retries don't drag tests.
    original = adapter._http_for

    def _patched(base_url: str):
        client = original(base_url)
        client.backoff_base = 0
        client.backoff_max = 0
        return client

    adapter._http_for = _patched
    if seeded:
        adapter._session_cache[CREDS["key_id"]] = dict(SEEDED_SESSION)
    return adapter


class TestCredentials:
    def test_missing_credentials(self):
        adapter = _adapter(fake_session([]), seeded=False)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("backblaze_b2.list_buckets", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("backblaze_b2.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAuthorize:
    def test_authorize_then_list(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=AUTHORIZE_BODY),
                FakeResponse(
                    200,
                    json_body={"buckets": [{"bucketId": "b1", "bucketName": "one"}]},
                ),
            ]
        )
        adapter = _adapter(session, seeded=False)
        result = adapter.execute("backblaze_b2.list_buckets", {}, CREDS)
        assert result["buckets"][0]["bucketId"] == "b1"

        # First call: authorize. Second: list_buckets to apiUrl.
        first = session.request.call_args_list[0]
        assert first.args[1] == AUTHORIZE_URL
        assert first.kwargs["auth"] == (CREDS["key_id"], CREDS["application_key"])

        second = session.request.call_args_list[1]
        assert second.args[1].endswith("/b2api/v3/b2_list_buckets")
        assert second.kwargs["headers"]["Authorization"] == "sess-token"

    def test_authorize_caches_across_calls(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=AUTHORIZE_BODY),
                FakeResponse(200, json_body={"buckets": []}),
                FakeResponse(200, json_body={"buckets": []}),
            ]
        )
        adapter = _adapter(session, seeded=False)
        adapter.execute("backblaze_b2.list_buckets", {}, CREDS)
        adapter.execute("backblaze_b2.list_buckets", {}, CREDS)
        # 1 authorize + 2 list calls = 3 total.
        assert session.request.call_count == 3

    def test_authorize_failure_invalid_token(self):
        session = fake_session(
            [
                FakeResponse(401, json_body={"message": "bad key"}),
            ]
        )
        adapter = _adapter(session, seeded=False)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("backblaze_b2.list_buckets", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_401_on_capability_refreshes_and_retries(self):
        # First authorize OK, list_buckets returns 401 (session expired),
        # adapter re-authorizes and retries successfully.
        session = fake_session(
            [
                FakeResponse(200, json_body=AUTHORIZE_BODY),  # initial authorize
                FakeResponse(401),  # capability call expires
                FakeResponse(
                    401
                ),  # HTTPClient retries 401? No: 401 raises immediately.
            ]
        )
        # 401/403 from HTTPClient raise INVALID_TOKEN without retry. After
        # the first 401, the adapter re-authorizes; supply a second authorize
        # + a successful list response.
        session = fake_session(
            [
                FakeResponse(200, json_body=AUTHORIZE_BODY),
                FakeResponse(401),
                FakeResponse(200, json_body=AUTHORIZE_BODY),
                FakeResponse(
                    200,
                    json_body={"buckets": [{"bucketId": "b1", "bucketName": "x"}]},
                ),
            ]
        )
        adapter = _adapter(session, seeded=False)
        result = adapter.execute("backblaze_b2.list_buckets", {}, CREDS)
        assert result["buckets"][0]["bucketId"] == "b1"


class TestListBuckets:
    def test_list_buckets_filters(self):
        session = fake_session([FakeResponse(200, json_body={"buckets": []})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.list_buckets",
            {"bucket_id": "b1", "bucket_types": ["allPublic"]},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["accountId"] == "acct123"
        assert body["bucketId"] == "b1"
        assert body["bucketTypes"] == ["allPublic"]

    def test_list_buckets_accepts_restricted_and_shared(self):
        session = fake_session([FakeResponse(200, json_body={"buckets": []})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.list_buckets",
            {"bucket_types": ["restricted", "shared"]},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["bucketTypes"] == ["restricted", "shared"]

    def test_list_buckets_rejects_all_with_other_types(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.list_buckets",
                {"bucket_types": ["all", "allPublic"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestBuckets:
    def test_create_bucket(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"bucketId": "newb", "bucketName": "my-bucket"},
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.create_bucket",
            {
                "bucket_name": "my-bucket",
                "bucket_type": "allPrivate",
                "file_lock_enabled": True,
                "bucket_info": {"team": "alpha"},
            },
            CREDS,
        )
        assert result["bucketId"] == "newb"
        body = session.request.call_args.kwargs["json"]
        assert body["bucketName"] == "my-bucket"
        assert body["bucketType"] == "allPrivate"
        assert body["fileLockEnabled"] is True
        assert body["bucketInfo"] == {"team": "alpha"}

    def test_create_bucket_missing_required(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("backblaze_b2.create_bucket", {"bucket_name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_bucket_revision(self):
        session = fake_session(
            [FakeResponse(200, json_body={"bucketId": "b1", "revision": 5})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.update_bucket",
            {
                "bucket_id": "b1",
                "bucket_type": "allPublic",
                "if_revision_is": 4,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["bucketId"] == "b1"
        assert body["bucketType"] == "allPublic"
        assert body["ifRevisionIs"] == 4

    def test_delete_bucket(self):
        session = fake_session([FakeResponse(200, json_body={"bucketId": "b1"})])
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.delete_bucket",
            {"bucket_id": "b1"},
            CREDS,
        )
        assert result["bucketId"] == "b1"


class TestFileListing:
    def test_list_file_names_clamps_max(self):
        session = fake_session(
            [FakeResponse(200, json_body={"files": [], "nextFileName": ""})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.list_file_names",
            {"bucket_id": "b1", "max_file_count": 99999, "prefix": "logs/"},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["bucketId"] == "b1"
        assert body["maxFileCount"] == 10000
        assert body["prefix"] == "logs/"

    def test_list_file_versions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "files": [{"fileId": "f1"}],
                        "nextFileName": "next",
                        "nextFileId": "fnext",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.list_file_versions",
            {"bucket_id": "b1", "start_file_id": "f0"},
            CREDS,
        )
        assert result["files"][0]["fileId"] == "f1"
        assert result["nextFileId"] == "fnext"
        body = session.request.call_args.kwargs["json"]
        assert body["startFileId"] == "f0"

    def test_get_file_info(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileId": "f1", "size": 42})]
        )
        adapter = _adapter(session)
        result = adapter.execute("backblaze_b2.get_file_info", {"file_id": "f1"}, CREDS)
        assert result["fileId"] == "f1"


class TestUpload:
    def test_upload_two_step(self):
        # Step 1: b2_get_upload_url returns a per-bucket upload URL + token.
        # Step 2: POST file bytes to that URL.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uploadUrl": "https://pod-000.backblazeb2.com/b2api/v3/b2_upload_file/b1/abc",
                        "authorizationToken": "upload-tok",
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "fileId": "uploaded",
                        "fileName": "hello.txt",
                        "contentSha1": "abc",
                        "contentLength": 13,
                    },
                ),
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.upload_file",
            {
                "bucket_id": "b1",
                "file_name": "hello.txt",
                "content": "Hello, world!",
                "file_info": {"author": "ada"},
            },
            CREDS,
        )
        assert result["fileId"] == "uploaded"

        upload_call = session.request.call_args_list[1]
        assert upload_call.args[1].startswith("https://pod-000.backblazeb2.com")
        headers = upload_call.kwargs["headers"]
        assert headers["Authorization"] == "upload-tok"
        assert headers["X-Bz-File-Name"] == "hello.txt"
        assert headers["X-Bz-Info-author"] == "ada"
        assert upload_call.kwargs["data"] == b"Hello, world!"

    def test_upload_base64_decoded(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uploadUrl": "https://pod.backblazeb2.com/up",
                        "authorizationToken": "upload-tok",
                    },
                ),
                FakeResponse(200, json_body={"fileId": "f1"}),
            ]
        )
        adapter = _adapter(session)
        payload = base64.b64encode(b"\x00\x01\x02").decode("ascii")
        adapter.execute(
            "backblaze_b2.upload_file",
            {
                "bucket_id": "b1",
                "file_name": "bin",
                "content": payload,
                "content_encoding": "base64",
            },
            CREDS,
        )
        upload_call = session.request.call_args_list[1]
        assert upload_call.kwargs["data"] == b"\x00\x01\x02"

    def test_upload_url_encodes_file_name(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uploadUrl": "https://pod.backblazeb2.com/up",
                        "authorizationToken": "upload-tok",
                    },
                ),
                FakeResponse(200, json_body={"fileId": "f1"}),
            ]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.upload_file",
            {
                "bucket_id": "b1",
                "file_name": "weird path/with spaces & symbols.txt",
                "content": "x",
            },
            CREDS,
        )
        headers = session.request.call_args_list[1].kwargs["headers"]
        assert "%20" in headers["X-Bz-File-Name"]
        assert "%2F" in headers["X-Bz-File-Name"]


class TestDownload:
    def test_download_by_name_text(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"hello",
                    headers={
                        "Content-Type": "text/plain",
                        "X-Bz-File-Id": "f1",
                        "X-Bz-File-Name": "hello.txt",
                        "X-Bz-Content-Sha1": "deadbeef",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.download_file_by_name",
            {"bucket_name": "mybucket", "file_name": "hello.txt"},
            CREDS,
        )
        assert result["content"] == "hello"
        assert result["content_encoding"] == "text"
        assert result["sha1"] == "deadbeef"
        assert result["size"] == 5

        url = session.request.call_args.args[1]
        assert url.startswith("https://f001.backblazeb2.com/file/mybucket/")

    @pytest.mark.parametrize(
        "bucket_name,file_name",
        [
            ("mybucket", "../otherbucket/secret.txt"),
            ("mybucket", "a/./b"),
            ("mybucket", "a//b"),
            ("..", "x"),
        ],
    )
    def test_download_by_name_rejects_traversal(self, bucket_name, file_name):
        session = fake_session([])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.download_file_by_name",
                {"bucket_name": bucket_name, "file_name": file_name},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_download_by_name_keeps_folder_separators(self):
        session = fake_session([FakeResponse(200, content=b"x", headers={})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.download_file_by_name",
            {"bucket_name": "mybucket", "file_name": "photos/a b?.jpg"},
            CREDS,
        )
        url = session.request.call_args.args[1]
        assert url == "https://f001.backblazeb2.com/file/mybucket/photos/a%20b%3F.jpg"

    def test_download_binary_falls_back_to_base64(self):
        session = fake_session([FakeResponse(200, content=b"\xff\x00\x80", headers={})])
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.download_file_by_name",
            {"bucket_name": "b", "file_name": "data.bin"},
            CREDS,
        )
        assert result["content_encoding"] == "base64"
        assert base64.b64decode(result["content"]) == b"\xff\x00\x80"

    def test_download_with_range(self):
        session = fake_session([FakeResponse(206, content=b"abc", headers={})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.download_file_by_id",
            {"file_id": "f1", "range_bytes": "bytes=0-2"},
            CREDS,
        )
        # B2 returns 206 for ranged GET; HTTPClient classifies as success
        # (2xx range). Validate Range header passthrough.
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Range"] == "bytes=0-2"


class TestDeleteHideCopy:
    def test_delete_file_version(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileId": "f1", "fileName": "x"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.delete_file_version",
            {
                "file_id": "f1",
                "file_name": "x",
                "bypass_governance": True,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["fileId"] == "f1"
        assert body["bypassGovernance"] is True

    def test_hide_file(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileName": "x", "action": "hide"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.hide_file",
            {"bucket_id": "b1", "file_name": "x"},
            CREDS,
        )
        assert result["action"] == "hide"

    def test_copy_file_cross_bucket(self):
        session = fake_session([FakeResponse(200, json_body={"fileId": "copy1"})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.copy_file",
            {
                "source_file_id": "src",
                "file_name": "dest.txt",
                "destination_bucket_id": "b2",
                "metadata_directive": "REPLACE",
                "content_type": "text/plain",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["sourceFileId"] == "src"
        assert body["destinationBucketId"] == "b2"
        assert body["metadataDirective"] == "REPLACE"
        assert body["contentType"] == "text/plain"


class TestDownloadAuthorization:
    def test_clamps_duration(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "bucketId": "b1",
                        "fileNamePrefix": "p/",
                        "authorizationToken": "dl-tok",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.get_download_authorization",
            {
                "bucket_id": "b1",
                "file_name_prefix": "p/",
                "valid_duration_in_seconds": 9_999_999,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["validDurationInSeconds"] == 604800


class TestApplicationKeys:
    def test_list_keys_scrubs_secret(self):
        # Defensive scrub: drop applicationKey if upstream ever echoes it.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "keys": [
                            {
                                "applicationKeyId": "K1",
                                "keyName": "ci",
                                "applicationKey": "SHOULD_NOT_LEAK",
                                "capabilities": ["listFiles"],
                            }
                        ],
                        "nextApplicationKeyId": "",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("backblaze_b2.list_application_keys", {}, CREDS)
        key = result["keys"][0]
        assert key["applicationKeyId"] == "K1"
        assert "applicationKey" not in key

    def test_create_key_returns_secret_once(self):
        # The create endpoint is the documented exception — return the
        # secret unscrubbed so the operator can capture it.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "applicationKeyId": "K2",
                        "applicationKey": "K001NEWSECRET",
                        "keyName": "ci",
                        "capabilities": ["listFiles"],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.create_application_key",
            {"key_name": "ci", "capabilities": ["listFiles"]},
            CREDS,
        )
        assert result["applicationKey"] == "K001NEWSECRET"

    def test_delete_key_scrubs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "applicationKeyId": "K2",
                        "applicationKey": "SHOULD_NOT_LEAK",
                        "keyName": "ci",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.delete_application_key",
            {"application_key_id": "K2"},
            CREDS,
        )
        assert result["applicationKeyId"] == "K2"
        assert "applicationKey" not in result


class TestFileLock:
    def test_update_file_legal_hold(self):
        session = fake_session([FakeResponse(200, json_body={"legalHold": "on"})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.update_file_legal_hold",
            {"file_id": "f1", "file_name": "x", "legal_hold": "on"},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["legalHold"] == "on"

    def test_update_file_retention_converts_snake_case(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileRetention": {"mode": "governance"}})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.update_file_retention",
            {
                "file_id": "f1",
                "file_name": "x",
                "file_retention": {
                    "mode": "governance",
                    "retain_until_timestamp": 1234567890,
                },
                "bypass_governance": True,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["fileRetention"]["mode"] == "governance"
        assert body["fileRetention"]["retainUntilTimestamp"] == 1234567890
        assert body["bypassGovernance"] is True


class TestErrorMapping:
    def test_429_rate_limited(self):
        # 4 responses: HTTPClient retries 429 up to 3 times then surfaces.
        session = fake_session(
            [FakeResponse(200, json_body=AUTHORIZE_BODY)]
            + [FakeResponse(429) for _ in range(4)]
        )
        adapter = _adapter(session, seeded=False)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("backblaze_b2.list_buckets", {}, CREDS)
        assert exc.value.code == RATE_LIMITED

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"message": "no such bucket"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("backblaze_b2.get_file_info", {"file_id": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestBucketUpdateExtras:
    def test_update_bucket_object_lock_and_replication(self):
        session = fake_session([FakeResponse(200, json_body={"bucketId": "b1"})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.update_bucket",
            {
                "bucket_id": "b1",
                "file_lock_enabled": True,
                "default_retention": {
                    "mode": "governance",
                    "period": {"duration": 7, "unit": "days"},
                },
                "replication_configuration": {
                    "asReplicationDestination": {
                        "sourceToDestinationKeyMapping": {"K1": "K2"}
                    }
                },
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["fileLockEnabled"] is True
        assert body["defaultRetention"] == {
            "mode": "governance",
            "period": {"duration": 7, "unit": "days"},
        }
        assert body["replicationConfiguration"]["asReplicationDestination"]

    def test_update_bucket_clears_default_retention(self):
        session = fake_session([FakeResponse(200, json_body={"bucketId": "b1"})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.update_bucket",
            {"bucket_id": "b1", "default_retention": {"mode": "none"}},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["defaultRetention"] == {"mode": None}

    def test_update_bucket_retention_requires_period(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.update_bucket",
                {"bucket_id": "b1", "default_retention": {"mode": "compliance"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_bucket_replication(self):
        session = fake_session([FakeResponse(200, json_body={"bucketId": "b1"})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.create_bucket",
            {
                "bucket_name": "dst",
                "bucket_type": "allPrivate",
                "replication_configuration": {"asReplicationSource": {}},
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["replicationConfiguration"] == {"asReplicationSource": {}}


class TestAccountInfo:
    def test_get_account_info_omits_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        **AUTHORIZE_BODY,
                        "apiInfo": {
                            "storageApi": {
                                **AUTHORIZE_BODY["apiInfo"]["storageApi"],
                                "allowed": {
                                    "capabilities": ["listFiles"],
                                    "bucketId": "b1",
                                    "bucketName": "one",
                                    "namePrefix": None,
                                },
                            }
                        },
                    },
                )
            ]
        )
        adapter = _adapter(session, seeded=False)
        result = adapter.execute("backblaze_b2.get_account_info", {}, CREDS)
        assert result["accountId"] == "acct123"
        assert result["allowed"]["capabilities"] == ["listFiles"]
        assert result["apiUrl"] == "https://api001.backblazeb2.com"
        assert result["recommendedPartSize"] == 100_000_000
        assert "authorizationToken" not in result
        assert "sess-token" not in json.dumps(result)
        assert session.request.call_count == 1


class TestVerify:
    def test_verify_reauthorizes_once_even_when_cached(self):
        session = fake_session([FakeResponse(200, json_body=AUTHORIZE_BODY)])
        adapter = _adapter(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "backblaze_b2.get_account_info"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == AUTHORIZE_URL
        assert call.kwargs["auth"] == (CREDS["key_id"], CREDS["application_key"])

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"code": "unauthorized", "status": 401})]
        )
        adapter = _adapter(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "backblaze_b2.get_account_info" in by_id
        assert not by_id["backblaze_b2.get_account_info"].get("destructive")


class TestLargeFiles:
    def test_start_large_file(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileId": "lf1", "action": "start"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.start_large_file",
            {
                "bucket_id": "b1",
                "file_name": "big.bin",
                "file_info": {"src": "ci"},
                "file_retention": {
                    "mode": "governance",
                    "retain_until_timestamp": 1700000000000,
                },
                "legal_hold": "on",
                "server_side_encryption": {"mode": "SSE-B2"},
            },
            CREDS,
        )
        assert result["fileId"] == "lf1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/b2api/v3/b2_start_large_file")
        body = call.kwargs["json"]
        assert body["bucketId"] == "b1"
        assert body["fileName"] == "big.bin"
        assert body["contentType"] == "b2/x-auto"
        assert body["fileInfo"] == {"src": "ci"}
        assert body["fileRetention"] == {
            "mode": "governance",
            "retainUntilTimestamp": 1700000000000,
        }
        assert body["legalHold"] == "on"
        assert body["serverSideEncryption"] == {"mode": "SSE-B2", "algorithm": "AES256"}

    def test_upload_part_two_step_with_sha1(self):
        part = b"\x00" * 16
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "fileId": "lf1",
                        "uploadUrl": "https://pod-001.backblazeb2.com/b2api/v3/b2_upload_part/lf1/0001",
                        "authorizationToken": "part-tok",
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "fileId": "lf1",
                        "partNumber": 2,
                        "contentSha1": hashlib.sha1(part).hexdigest(),
                    },
                ),
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.upload_part",
            {
                "file_id": "lf1",
                "part_number": 2,
                "content": base64.b64encode(part).decode("ascii"),
            },
            CREDS,
        )
        assert result["partNumber"] == 2

        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/b2api/v3/b2_get_upload_part_url")
        assert first.kwargs["json"] == {"fileId": "lf1"}

        upload = session.request.call_args_list[1]
        assert upload.args[0] == "POST"
        assert upload.args[1].startswith("https://pod-001.backblazeb2.com/")
        headers = upload.kwargs["headers"]
        assert headers["Authorization"] == "part-tok"
        assert headers["X-Bz-Part-Number"] == "2"
        assert headers["X-Bz-Content-Sha1"] == hashlib.sha1(part).hexdigest()
        assert headers["Content-Length"] == "16"
        assert upload.kwargs["data"] == part

    def test_upload_part_sse_c_headers(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uploadUrl": "https://pod.backblazeb2.com/up",
                        "authorizationToken": "part-tok",
                    },
                ),
                FakeResponse(200, json_body={"partNumber": 1}),
            ]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.upload_part",
            {
                "file_id": "lf1",
                "part_number": 1,
                "content": "abc",
                "content_encoding": "utf8",
                "server_side_encryption": {
                    "mode": "SSE-C",
                    "customer_key": "a2V5",
                    "customer_key_md5": "bWQ1",
                },
            },
            CREDS,
        )
        headers = session.request.call_args_list[1].kwargs["headers"]
        assert headers["X-Bz-Server-Side-Encryption-Customer-Algorithm"] == "AES256"
        assert headers["X-Bz-Server-Side-Encryption-Customer-Key"] == "a2V5"
        assert headers["X-Bz-Server-Side-Encryption-Customer-Key-Md5"] == "bWQ1"
        assert session.request.call_args_list[1].kwargs["data"] == b"abc"

    def test_upload_part_rejects_bad_base64(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.upload_part",
                {"file_id": "lf1", "part_number": 1, "content": "not base64!"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_upload_part_missing_upload_url(self):
        session = fake_session([FakeResponse(200, json_body={"fileId": "lf1"})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.upload_part",
                {"file_id": "lf1", "part_number": 1, "content": "YQ=="},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1

    def test_copy_part(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileId": "lf1", "partNumber": 3})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.copy_part",
            {
                "source_file_id": "src",
                "large_file_id": "lf1",
                "part_number": 3,
                "range_bytes": "bytes=0-99",
                "destination_server_side_encryption": {"mode": "SSE-B2"},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v3/b2_copy_part")
        body = call.kwargs["json"]
        assert body["sourceFileId"] == "src"
        assert body["largeFileId"] == "lf1"
        assert body["partNumber"] == 3
        assert body["range"] == "bytes=0-99"
        assert body["destinationServerSideEncryption"]["mode"] == "SSE-B2"
        assert "sourceServerSideEncryption" not in body

    @pytest.mark.parametrize("part_number", [0, -5, 10001])
    def test_upload_part_rejects_out_of_range_part_number(self, part_number):
        session = fake_session([])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.upload_part",
                {"file_id": "lf1", "part_number": part_number, "content": "YQ=="},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize("part_number", [0, 10001, "x"])
    def test_copy_part_rejects_invalid_part_number(self, part_number):
        session = fake_session([])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.copy_part",
                {
                    "source_file_id": "src",
                    "large_file_id": "lf1",
                    "part_number": part_number,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_finish_large_file(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileId": "lf1", "action": "upload"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.finish_large_file",
            {"file_id": "lf1", "part_sha1_array": ["aa", "bb"]},
            CREDS,
        )
        assert result["action"] == "upload"
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v3/b2_finish_large_file")
        assert call.kwargs["json"] == {"fileId": "lf1", "partSha1Array": ["aa", "bb"]}

    def test_finish_large_file_rejects_empty_sha1s(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.finish_large_file",
                {"file_id": "lf1", "part_sha1_array": "aa"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_cancel_large_file(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fileId": "lf1", "fileName": "big.bin"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.cancel_large_file", {"file_id": "lf1"}, CREDS
        )
        assert result["fileName"] == "big.bin"
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v3/b2_cancel_large_file")
        assert call.kwargs["json"] == {"fileId": "lf1"}

    def test_list_parts_clamps_and_paginates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"parts": [{"partNumber": 1}], "nextPartNumber": 2},
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.list_parts",
            {"file_id": "lf1", "start_part_number": 1, "max_part_count": 5000},
            CREDS,
        )
        assert result == {"parts": [{"partNumber": 1}], "nextPartNumber": 2}
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v3/b2_list_parts")
        body = call.kwargs["json"]
        assert body["maxPartCount"] == 1000
        assert body["startPartNumber"] == 1

    def test_list_unfinished_large_files(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"files": [{"fileId": "lf1"}], "nextFileId": None},
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.list_unfinished_large_files",
            {"bucket_id": "b1", "name_prefix": "big/", "max_file_count": 500},
            CREDS,
        )
        assert result == {"files": [{"fileId": "lf1"}], "nextFileId": ""}
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v3/b2_list_unfinished_large_files")
        body = call.kwargs["json"]
        assert body == {"bucketId": "b1", "maxFileCount": 100, "namePrefix": "big/"}


NOTIFICATION_RULES_BODY = {
    "bucketId": "b1",
    "eventNotificationRules": [
        {
            "name": "uploads",
            "eventTypes": ["b2:ObjectCreated:*"],
            "objectNamePrefix": "",
            "isEnabled": True,
            "isSuspended": False,
            "suspensionReason": "",
            "targetConfiguration": {
                "targetType": "webhook",
                "url": "https://hooks.example.com/b2",
                "hmacSha256SigningSecret": "SHOULD_NOT_LEAK_0123456789abcdef",
                "customHeaders": [{"name": "X-Token", "value": "SHOULD_NOT_LEAK"}],
                "maxEventsPerBatch": 1,
            },
        }
    ],
}


class TestNotificationRules:
    def test_get_rules_uses_get_and_scrubs_secrets(self):
        session = fake_session([FakeResponse(200, json_body=NOTIFICATION_RULES_BODY)])
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.get_bucket_notification_rules", {"bucket_id": "b1"}, CREDS
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/b2api/v3/b2_get_bucket_notification_rules")
        assert call.kwargs["params"] == {"bucketId": "b1"}
        target = result["eventNotificationRules"][0]["targetConfiguration"]
        assert target["url"] == "https://hooks.example.com/b2"
        assert "hmacSha256SigningSecret" not in target
        assert "customHeaders" not in target
        assert target["hasSigningSecret"] is True
        assert target["customHeaderNames"] == ["X-Token"]
        assert "SHOULD_NOT_LEAK" not in json.dumps(result)

    def test_set_rules_translates_and_scrubs(self):
        session = fake_session([FakeResponse(200, json_body=NOTIFICATION_RULES_BODY)])
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.set_bucket_notification_rules",
            {
                "bucket_id": "b1",
                "event_notification_rules": [
                    {
                        "name": "uploads",
                        "event_types": ["b2:ObjectCreated:*"],
                        "target_configuration": {
                            "url": "https://hooks.example.com/b2",
                            "custom_headers": [{"name": "X-Token", "value": "t"}],
                            "hmac_sha256_signing_secret": "s" * 32,
                            "max_events_per_batch": 99,
                        },
                    }
                ],
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/b2api/v3/b2_set_bucket_notification_rules")
        rule = call.kwargs["json"]["eventNotificationRules"][0]
        assert call.kwargs["json"]["bucketId"] == "b1"
        assert rule["name"] == "uploads"
        assert rule["eventTypes"] == ["b2:ObjectCreated:*"]
        assert rule["objectNamePrefix"] == ""
        assert rule["isEnabled"] is True
        assert rule["targetConfiguration"] == {
            "targetType": "webhook",
            "url": "https://hooks.example.com/b2",
            "customHeaders": [{"name": "X-Token", "value": "t"}],
            "hmacSha256SigningSecret": "s" * 32,
            "maxEventsPerBatch": 50,
        }
        assert "SHOULD_NOT_LEAK" not in json.dumps(result)

    def test_set_rules_keeps_scrubbed_secrets_on_round_trip(self):
        current = NOTIFICATION_RULES_BODY
        session = fake_session(
            [
                FakeResponse(200, json_body=current),
                FakeResponse(200, json_body=current),
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.set_bucket_notification_rules",
            {
                "bucket_id": "b1",
                "event_notification_rules": [
                    {
                        "name": "uploads",
                        "event_types": ["b2:ObjectCreated:*"],
                        "target_configuration": {"url": "https://hooks.example.com/b2"},
                    },
                    {
                        "name": "deletes",
                        "event_types": ["b2:ObjectDeleted:*"],
                        "target_configuration": {"url": "https://hooks.example.com/d"},
                    },
                ],
            },
            CREDS,
        )
        get_call, set_call = session.request.call_args_list
        assert get_call.args[0] == "GET"
        assert get_call.args[1].endswith("/b2api/v3/b2_get_bucket_notification_rules")
        assert get_call.kwargs["params"] == {"bucketId": "b1"}
        kept, new = set_call.kwargs["json"]["eventNotificationRules"]
        source = current["eventNotificationRules"][0]["targetConfiguration"]
        assert (
            kept["targetConfiguration"]["hmacSha256SigningSecret"]
            == (source["hmacSha256SigningSecret"])
        )
        assert kept["targetConfiguration"]["customHeaders"] == source["customHeaders"]
        assert "hmacSha256SigningSecret" not in new["targetConfiguration"]
        assert "customHeaders" not in new["targetConfiguration"]
        assert "SHOULD_NOT_LEAK" not in json.dumps(result)

    def test_set_rules_explicit_empty_removes_secrets(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=NOTIFICATION_RULES_BODY),
                FakeResponse(200, json_body=NOTIFICATION_RULES_BODY),
            ]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.set_bucket_notification_rules",
            {
                "bucket_id": "b1",
                "event_notification_rules": [
                    {
                        "name": "uploads",
                        "event_types": ["b2:ObjectCreated:*"],
                        "target_configuration": {
                            "url": "https://hooks.example.com/b2",
                            "hmac_sha256_signing_secret": "",
                            "custom_headers": [],
                        },
                    }
                ],
            },
            CREDS,
        )
        assert session.request.call_count == 1
        target = session.request.call_args.kwargs["json"]["eventNotificationRules"][0][
            "targetConfiguration"
        ]
        assert "hmacSha256SigningSecret" not in target
        assert "customHeaders" not in target

    def test_set_rules_empty_list_clears(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"bucketId": "b1", "eventNotificationRules": []}
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.set_bucket_notification_rules",
            {"bucket_id": "b1", "event_notification_rules": []},
            CREDS,
        )
        assert result["eventNotificationRules"] == []
        assert session.request.call_args.kwargs["json"]["eventNotificationRules"] == []

    def test_set_rules_rejects_non_https_url(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.set_bucket_notification_rules",
                {
                    "bucket_id": "b1",
                    "event_notification_rules": [
                        {
                            "name": "r",
                            "event_types": ["b2:ObjectCreated:*"],
                            "target_configuration": {"url": "http://x.example.com"},
                        }
                    ],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


_UPLOAD_URL_RESPONSE = FakeResponse(
    200,
    json_body={
        "uploadUrl": "https://pod.backblazeb2.com/up",
        "authorizationToken": "upload-tok",
    },
)


class TestUploadObjectLockAndEncryption:
    def test_upload_sets_retention_legal_hold_and_sse_b2(self):
        session = fake_session(
            [_UPLOAD_URL_RESPONSE, FakeResponse(200, json_body={"fileId": "f1"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.upload_file",
            {
                "bucket_id": "b1",
                "file_name": "locked.txt",
                "content": "x",
                "file_retention": {
                    "mode": "governance",
                    "retain_until_timestamp": 1900000000000,
                },
                "legal_hold": "on",
                "server_side_encryption": {"mode": "SSE-B2"},
            },
            CREDS,
        )
        headers = session.request.call_args_list[1].kwargs["headers"]
        assert headers["X-Bz-File-Retention-Mode"] == "governance"
        assert headers["X-Bz-File-Retention-Retain-Until-Timestamp"] == "1900000000000"
        assert headers["X-Bz-File-Legal-Hold"] == "on"
        assert headers["X-Bz-Server-Side-Encryption"] == "AES256"
        assert "X-Bz-Server-Side-Encryption-Customer-Key" not in headers

    def test_upload_sse_c_sends_customer_key_headers(self):
        session = fake_session(
            [_UPLOAD_URL_RESPONSE, FakeResponse(200, json_body={"fileId": "f1"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.upload_file",
            {
                "bucket_id": "b1",
                "file_name": "secret.bin",
                "content": "x",
                "server_side_encryption": {
                    "mode": "SSE-C",
                    "customer_key": "a2V5",
                    "customer_key_md5": "bWQ1",
                },
            },
            CREDS,
        )
        headers = session.request.call_args_list[1].kwargs["headers"]
        assert headers["X-Bz-Server-Side-Encryption-Customer-Algorithm"] == "AES256"
        assert headers["X-Bz-Server-Side-Encryption-Customer-Key"] == "a2V5"
        assert headers["X-Bz-Server-Side-Encryption-Customer-Key-Md5"] == "bWQ1"
        assert "X-Bz-Server-Side-Encryption" not in headers

    def test_upload_sse_c_requires_key_md5(self):
        session = fake_session([_UPLOAD_URL_RESPONSE])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.upload_file",
                {
                    "bucket_id": "b1",
                    "file_name": "secret.bin",
                    "content": "x",
                    "server_side_encryption": {
                        "mode": "SSE-C",
                        "customer_key": "a2V5",
                    },
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_upload_retention_requires_timestamp(self):
        session = fake_session([_UPLOAD_URL_RESPONSE])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.upload_file",
                {
                    "bucket_id": "b1",
                    "file_name": "x",
                    "content": "x",
                    "file_retention": {"mode": "compliance"},
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_copy_file_object_lock_and_encryption(self):
        session = fake_session([FakeResponse(200, json_body={"fileId": "copy1"})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.copy_file",
            {
                "source_file_id": "src",
                "file_name": "dest.txt",
                "file_retention": {
                    "mode": "compliance",
                    "retain_until_timestamp": 1900000000000,
                },
                "legal_hold": "off",
                "source_server_side_encryption": {
                    "mode": "SSE-C",
                    "customer_key": "a2V5",
                    "customer_key_md5": "bWQ1",
                },
                "destination_server_side_encryption": {"mode": "SSE-B2"},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/b2api/v3/b2_copy_file")
        body = call.kwargs["json"]
        assert body["fileRetention"] == {
            "mode": "compliance",
            "retainUntilTimestamp": 1900000000000,
        }
        assert body["legalHold"] == "off"
        assert body["sourceServerSideEncryption"] == {
            "mode": "SSE-C",
            "algorithm": "AES256",
            "customerKey": "a2V5",
            "customerKeyMd5": "bWQ1",
        }
        assert body["destinationServerSideEncryption"] == {
            "mode": "SSE-B2",
            "algorithm": "AES256",
        }


class TestFileInfoByName:
    def test_head_request_shapes_headers(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"",
                    headers={
                        "Content-Type": "text/plain",
                        "Content-Length": "5",
                        "X-Bz-File-Id": "f1",
                        "X-Bz-File-Name": "dir/hello%20world.txt",
                        "X-Bz-Content-Sha1": "deadbeef",
                        "X-Bz-Upload-Timestamp": "1700000000000",
                        "X-Bz-Info-author": "ada%20l",
                        "X-Bz-File-Legal-Hold": "on",
                        "X-Bz-File-Retention-Mode": "governance",
                        "X-Bz-File-Retention-Retain-Until-Timestamp": "1900000000000",
                        "X-Bz-Server-Side-Encryption": "AES256",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.get_file_info_by_name",
            {"bucket_name": "my bucket", "file_name": "dir/hello world.txt"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "HEAD"
        assert (
            call.args[1]
            == "https://f001.backblazeb2.com/file/my%20bucket/dir/hello%20world.txt"
        )
        assert call.kwargs["headers"]["Authorization"] == "sess-token"
        assert result == {
            "fileId": "f1",
            "fileName": "dir/hello world.txt",
            "contentType": "text/plain",
            "contentLength": 5,
            "contentSha1": "deadbeef",
            "uploadTimestamp": 1700000000000,
            "fileInfo": {"author": "ada l"},
            "legalHold": "on",
            "fileRetention": {
                "mode": "governance",
                "retainUntilTimestamp": 1900000000000,
            },
            "serverSideEncryption": "AES256",
        }

    def test_head_sends_sse_c_headers(self):
        session = fake_session([FakeResponse(200, content=b"", headers={})])
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.get_file_info_by_name",
            {
                "bucket_name": "b",
                "file_name": "x",
                "server_side_encryption": {
                    "mode": "SSE-C",
                    "customer_key": "a2V5",
                    "customer_key_md5": "bWQ1",
                },
            },
            CREDS,
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Bz-Server-Side-Encryption-Customer-Key"] == "a2V5"
        assert result["fileInfo"] == {}
        assert "legalHold" not in result

    def test_head_404_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, content=b"", headers={})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.get_file_info_by_name",
                {"bucket_name": "b", "file_name": "missing"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_download_by_id_sends_sse_c_headers(self):
        session = fake_session([FakeResponse(200, content=b"abc", headers={})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.download_file_by_id",
            {
                "file_id": "f1",
                "server_side_encryption": {
                    "mode": "SSE-C",
                    "customer_key": "a2V5",
                    "customer_key_md5": "bWQ1",
                },
            },
            CREDS,
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Bz-Server-Side-Encryption-Customer-Algorithm"] == "AES256"
        assert headers["X-Bz-Server-Side-Encryption-Customer-Key-Md5"] == "bWQ1"


class TestMultiBucketKeys:
    def test_list_keys_v4_includes_bucket_ids_and_scrubs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "keys": [
                            {
                                "applicationKeyId": "K3",
                                "keyName": "multi",
                                "bucketIds": ["b1", "b2"],
                                "applicationKey": "SHOULD_NOT_LEAK",
                            }
                        ],
                        "nextApplicationKeyId": "K4",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.list_application_keys",
            {"include_multi_bucket_keys": True, "max_key_count": 50},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v4/b2_list_keys")
        assert call.kwargs["json"] == {"accountId": "acct123", "maxKeyCount": 50}
        assert result["keys"][0]["bucketIds"] == ["b1", "b2"]
        assert "applicationKey" not in result["keys"][0]
        assert result["nextApplicationKeyId"] == "K4"

    def test_list_keys_defaults_to_v4(self):
        session = fake_session([FakeResponse(200, json_body={"keys": []})])
        adapter = _adapter(session)
        adapter.execute("backblaze_b2.list_application_keys", {}, CREDS)
        assert session.request.call_args.args[1].endswith("/b2api/v4/b2_list_keys")

    def test_list_keys_v3_when_multi_bucket_excluded(self):
        session = fake_session([FakeResponse(200, json_body={"keys": []})])
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.list_application_keys",
            {"include_multi_bucket_keys": False},
            CREDS,
        )
        assert session.request.call_args.args[1].endswith("/b2api/v3/b2_list_keys")

    def test_delete_key_falls_back_to_v4_on_v3_rejection(self):
        session = fake_session(
            [
                FakeResponse(400, json_body={"code": "bad_request"}),
                FakeResponse(
                    200,
                    json_body={
                        "applicationKeyId": "K3",
                        "bucketIds": ["b1", "b2"],
                        "applicationKey": "SHOULD_NOT_LEAK",
                    },
                ),
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.delete_application_key",
            {"application_key_id": "K3", "multi_bucket_key": False},
            CREDS,
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/b2api/v3/b2_delete_key")
        assert calls[1].args[1].endswith("/b2api/v4/b2_delete_key")
        assert calls[1].kwargs["json"] == {"applicationKeyId": "K3"}
        assert result["bucketIds"] == ["b1", "b2"]
        assert "applicationKey" not in result

    def test_delete_key_reports_v3_error_when_v4_also_fails(self):
        session = fake_session(
            [
                FakeResponse(400, json_body={"code": "bad_request", "message": "v3"}),
                FakeResponse(400, json_body={"code": "bad_request", "message": "v4"}),
            ]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.delete_application_key",
                {"application_key_id": "missing"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "v3" in exc.value.message
        assert session.request.call_count == 2

    def test_delete_key_does_not_retry_non_bad_request(self):
        session = fake_session([FakeResponse(404, json_body={"code": "not_found"})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.delete_application_key",
                {"application_key_id": "K9"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_create_key_with_bucket_ids_uses_v4(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "applicationKeyId": "K5",
                        "applicationKey": "K005SECRET",
                        "bucketIds": ["b1", "b2"],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.create_application_key",
            {
                "key_name": "multi",
                "capabilities": ["listFiles", "readFiles"],
                "bucket_ids": ["b1", "b2"],
                "name_prefix": "logs/",
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v4/b2_create_key")
        body = call.kwargs["json"]
        assert body["bucketIds"] == ["b1", "b2"]
        assert "bucketId" not in body
        assert body["namePrefix"] == "logs/"
        assert result["applicationKey"] == "K005SECRET"

    def test_create_key_single_bucket_stays_v3(self):
        session = fake_session(
            [FakeResponse(200, json_body={"applicationKeyId": "K6"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "backblaze_b2.create_application_key",
            {"key_name": "one", "capabilities": ["listFiles"], "bucket_id": "b1"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v3/b2_create_key")
        assert call.kwargs["json"]["bucketId"] == "b1"

    def test_create_key_rejects_bucket_id_and_bucket_ids(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "backblaze_b2.create_application_key",
                {
                    "key_name": "bad",
                    "capabilities": ["listFiles"],
                    "bucket_id": "b1",
                    "bucket_ids": ["b2"],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_multi_bucket_key_uses_v4_and_scrubs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "applicationKeyId": "K3",
                        "bucketIds": ["b1"],
                        "applicationKey": "SHOULD_NOT_LEAK",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "backblaze_b2.delete_application_key",
            {"application_key_id": "K3", "multi_bucket_key": True},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/b2api/v4/b2_delete_key")
        assert call.kwargs["json"] == {"applicationKeyId": "K3"}
        assert result["bucketIds"] == ["b1"]
        assert "applicationKey" not in result


def test_capabilities_module_loads():
    """Smoke-check that capability declarations are well-formed."""
    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    # No duplicates.
    assert len(ids) == len(set(ids))
    # All start with the namespace.
    assert all(i.startswith("backblaze_b2.") for i in ids)
    expected_mutating = {
        "backblaze_b2.create_bucket",
        "backblaze_b2.update_bucket",
        "backblaze_b2.upload_file",
        "backblaze_b2.hide_file",
        "backblaze_b2.copy_file",
        "backblaze_b2.create_application_key",
        "backblaze_b2.delete_application_key",
        "backblaze_b2.update_file_legal_hold",
        "backblaze_b2.update_file_retention",
        "backblaze_b2.delete_bucket",
        "backblaze_b2.delete_file_version",
        "backblaze_b2.start_large_file",
        "backblaze_b2.upload_part",
        "backblaze_b2.copy_part",
        "backblaze_b2.finish_large_file",
        "backblaze_b2.cancel_large_file",
        "backblaze_b2.set_bucket_notification_rules",
    }
    for c in CAPABILITIES:
        if c["capability_id"] in expected_mutating:
            assert c["effect"] != "read", c["capability_id"]
        else:
            assert c.get("destructive") is not True
    # Verify JSON-serializable.
    json.dumps(CAPABILITIES)
