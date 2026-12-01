"""Tests for the GCP adapter. Mocks the requests session."""

import json as _json
import re
import urllib.parse
from unittest.mock import patch

import pytest
from adapter import GCPAdapter
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)

CREDS = {"access_token": "ya29.test", "project_id": "my-project"}


class MockResponse:
    def __init__(self, status_code, json_data=None, headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.content = b"x" if json_data is not None else b""
        self.text = _json.dumps(json_data) if json_data is not None else ""
        self.headers = headers or {}

    def json(self):
        return self._json


def _make_adapter() -> GCPAdapter:
    a = GCPAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# --- Storage ---


class TestStorage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_buckets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "alpha",
                        "location": "US",
                        "storageClass": "STANDARD",
                        "timeCreated": "2026-01-01T00:00:00Z",
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.storage.list_buckets", {}, CREDS)
        assert result["buckets"][0]["name"] == "alpha"
        assert result["buckets"][0]["storage_class"] == "STANDARD"

    @patch("adapter.requests.Session.request")
    def test_list_objects(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "file.txt",
                        "bucket": "alpha",
                        "size": "1024",
                        "contentType": "text/plain",
                        "etag": "e1",
                        "md5Hash": "deadbeef",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.storage.list_objects",
            {"bucket": "alpha", "prefix": "logs/"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["prefix"] == "logs/"
        assert result["objects"][0]["size"] == 1024

    def test_list_objects_missing_bucket(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.storage.list_objects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_object_url_encodes_slashes(self, mock_request):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.storage.delete_object",
            {"bucket": "alpha", "object": "a/b/c.txt"},
            CREDS,
        )
        args, _ = mock_request.call_args
        # The path should have %2F-encoded the slashes in the object name.
        assert "/b/alpha/o/a%2Fb%2Fc.txt" in args[1]


# --- Compute ---


class TestCompute:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_instances(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "111",
                        "name": "vm-1",
                        "status": "RUNNING",
                        "zone": "projects/my-project/zones/us-central1-a",
                        "machineType": "n1-standard-1",
                        "networkInterfaces": [
                            {
                                "networkIP": "10.0.0.5",
                                "accessConfigs": [{"natIP": "1.2.3.4"}],
                            }
                        ],
                        "labels": {"env": "prod"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.compute.list_instances",
            {"zone": "us-central1-a"},
            CREDS,
        )
        inst = result["instances"][0]
        assert inst["name"] == "vm-1"
        assert inst["private_ip"] == "10.0.0.5"
        assert inst["public_ip"] == "1.2.3.4"
        assert inst["labels"] == {"env": "prod"}

    def test_list_instances_missing_zone(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.compute.list_instances", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_start_instance(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "op-123", "status": "RUNNING"}
        )
        result = self.adapter.execute(
            "gcp.compute.start_instance",
            {"zone": "us-central1-a", "name": "vm-1"},
            CREDS,
        )
        assert result["operation"] == "op-123"
        assert result["status"] == "accepted"


# --- Functions ---


class TestFunctions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "functions": [
                    {
                        "name": "projects/p/locations/us-central1/functions/fn-a",
                        "state": "ACTIVE",
                        "url": "https://fn-a.example.run",
                        "environment": "GEN_2",
                        "buildConfig": {"runtime": "python312", "entryPoint": "main"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.functions.list", {"location": "us-central1"}, CREDS
        )
        assert result["functions"][0]["state"] == "ACTIVE"
        assert result["functions"][0]["build_config"]["runtime"] == "python312"


# --- Logging ---


class TestLogging:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_log_entries(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "entries": [
                    {
                        "logName": "projects/p/logs/foo",
                        "severity": "ERROR",
                        "timestamp": "2026-01-01T00:00:00Z",
                        "resource": {"type": "gce_instance"},
                        "textPayload": "boom",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.logging.list_log_entries",
            {"filter": "severity>=ERROR", "order_by": "timestamp desc"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["filter"] == "severity>=ERROR"
        assert body["orderBy"] == "timestamp desc"
        assert body["resourceNames"] == ["projects/my-project"]
        assert result["entries"][0]["severity"] == "ERROR"


# --- Projects ---


class TestProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_projects(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projects": [
                    {
                        "name": "projects/p1",
                        "projectId": "p1",
                        "displayName": "Prod",
                        "state": "ACTIVE",
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.projects.list", {}, CREDS)
        assert result["projects"][0]["project_id"] == "p1"
        assert result["projects"][0]["state"] == "ACTIVE"

    @patch("adapter.requests.Session.request")
    def test_get_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project",
                "projectId": "my-project",
                "state": "ACTIVE",
            },
        )
        result = self.adapter.execute("gcp.projects.get", {}, CREDS)
        assert result["project"]["project_id"] == "my-project"


# --- Error mapping ---


class TestErrors:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.projects.list", {}, {"project_id": "p"})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_401_maps_to_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(
            401, {"error": {"message": "bad token"}}
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.projects.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_maps_to_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.projects.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_maps_to_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.get_instance",
                {"zone": "us-central1-a", "name": "missing"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_500_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.projects.list", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True


# --- Verify ---


class TestVerify:
    """verify() probes gcp.tokeninfo once.

    tokeninfo is called through module-level `requests.get`, outside the
    HTTPClient session. Patch at the module attribute to intercept.
    """

    def setup_method(self):
        self.adapter = _make_adapter()

    def _patch_get(self, monkeypatch, response):
        calls = []

        def fake_get(url, params=None, timeout=None):
            calls.append((url, params))
            return response

        import adapter as adapter_module

        monkeypatch.setattr(adapter_module.requests, "get", fake_get)
        return calls

    @patch("adapter.requests.Session.request")
    def test_200_means_verified_with_one_request(self, mock_request, monkeypatch):
        calls = self._patch_get(
            monkeypatch,
            MockResponse(
                200,
                {
                    "aud": "cid",
                    "scope": "https://www.googleapis.com/auth/cloud-platform",
                },
            ),
        )

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["error_code"] == ""
        assert result["verified_capability_id"] == "gcp.tokeninfo"
        assert calls == [
            (
                "https://oauth2.googleapis.com/tokeninfo",
                {"access_token": "ya29.test"},
            )
        ]
        mock_request.assert_not_called()

    def test_400_means_invalid_token(self, monkeypatch):
        resp = MockResponse(400, {"error": "invalid_token"})
        resp.text = "invalid_token"
        calls = self._patch_get(monkeypatch, resp)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert "invalid_token" in result["upstream_error"]
        assert len(calls) == 1

    @patch("adapter.requests.Session.request")
    def test_401_is_invalid_token_without_fallback(self, mock_request, monkeypatch):
        resp = MockResponse(401, {"error": "unauthorized"})
        resp.text = "unauthorized"
        calls = self._patch_get(monkeypatch, resp)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert "unauthorized" in result["upstream_error"]
        assert len(calls) == 1
        mock_request.assert_not_called()

    def test_missing_access_token(self):
        result = self.adapter.verify({"project_id": "p"})
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN

    def test_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "gcp.tokeninfo" in by_id
        assert not by_id["gcp.tokeninfo"].get("destructive")


# --- Spec-audit additions ---


class TestStorageExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_object_text(self, mock_request):
        class Raw:
            status_code = 200
            content = b"hello world"
            text = "hello world"
            headers = {}

            def json(self):
                return {}

        mock_request.return_value = Raw()
        result = self.adapter.execute(
            "gcp.storage.get_object",
            {"bucket": "b", "object": "file.txt", "as": "text"},
            CREDS,
        )
        assert result["encoding"] == "utf8"
        assert result["content"] == "hello world"

    @patch("adapter.requests.Session.request")
    def test_get_object_binary_autodetect(self, mock_request):
        class Raw:
            status_code = 200
            content = b"\xff\xfe\x00\x01"
            text = ""
            headers = {}

            def json(self):
                return {}

        mock_request.return_value = Raw()
        result = self.adapter.execute(
            "gcp.storage.get_object",
            {"bucket": "b", "object": "img.bin"},
            CREDS,
        )
        assert result["encoding"] == "base64"

    def test_get_object_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.storage.get_object", {"bucket": "b"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_put_object(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "file.txt",
                "bucket": "b",
                "size": "11",
                "etag": "e1",
                "md5Hash": "m1",
                "generation": "1",
            },
        )
        result = self.adapter.execute(
            "gcp.storage.put_object",
            {"bucket": "b", "object": "file.txt", "content": "hello world"},
            CREDS,
        )
        assert result["object"] == "file.txt"
        assert result["size"] == 11
        _, kwargs = mock_request.call_args
        assert kwargs["data"] == b"hello world"

    def test_put_object_missing_content(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.put_object",
                {"bucket": "b", "object": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_bucket(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"name": "new-bucket", "location": "US", "storageClass": "STANDARD"},
        )
        result = self.adapter.execute(
            "gcp.storage.create_bucket",
            {"project_id": "p1", "name": "new-bucket", "location": "US"},
            CREDS,
        )
        assert result["bucket"]["name"] == "new-bucket"

    def test_create_bucket_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.create_bucket", {"project_id": "p1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_bucket(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "gcp.storage.delete_bucket", {"bucket": "b"}, CREDS
        )
        assert result["status"] == "deleted"

    def test_delete_bucket_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.storage.delete_bucket", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestComputeExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_reset_instance(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "op-123", "status": "RUNNING"}
        )
        result = self.adapter.execute(
            "gcp.compute.reset_instance",
            {"zone": "us-central1-a", "name": "web-1"},
            CREDS,
        )
        assert result["status"] == "accepted"
        assert result["operation"] == "op-123"

    def test_reset_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.compute.reset_instance", {"zone": "z"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_zones(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {"name": "us-central1-a", "region": "us-central1", "status": "UP"}
                ]
            },
        )
        result = self.adapter.execute("gcp.compute.list_zones", {}, CREDS)
        assert result["zones"][0]["name"] == "us-central1-a"

    @patch("adapter.requests.Session.request")
    def test_list_regions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "us-central1", "status": "UP", "zones": []}]}
        )
        result = self.adapter.execute("gcp.compute.list_regions", {}, CREDS)
        assert result["regions"][0]["name"] == "us-central1"

    @patch("adapter.requests.Session.request")
    def test_list_disks(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "disk-1",
                        "sizeGb": "10",
                        "type": "pd-ssd",
                        "status": "READY",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.compute.list_disks", {"zone": "us-central1-a"}, CREDS
        )
        assert result["disks"][0]["size_gb"] == 10

    def test_list_disks_missing_zone(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.compute.list_disks", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_snapshot(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "op-snap", "status": "RUNNING"}
        )
        result = self.adapter.execute(
            "gcp.compute.create_snapshot",
            {
                "zone": "us-central1-a",
                "disk": "disk-1",
                "snapshot_name": "snap-1",
            },
            CREDS,
        )
        assert result["status"] == "accepted"

    def test_create_snapshot_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.create_snapshot",
                {"zone": "z", "disk": "d"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestFunctionsCall:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_call(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"result": "ok", "executionId": "e1"}
        )
        result = self.adapter.execute(
            "gcp.functions.call",
            {"location": "us-central1", "name": "hello", "data": {"x": 1}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://cloudfunctions.googleapis.com/v1/projects/my-project"
            "/locations/us-central1/functions/hello:call",
        )
        assert kwargs["json"] == {"data": '{"x": 1}'}
        assert result["result"] == "ok"
        assert result["execution_id"] == "e1"

    def test_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.functions.call", {"location": "us-central1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCloudRun:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_services(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "services": [
                    {
                        "name": "projects/p/locations/us-central1/services/svc",
                        "uid": "u1",
                        "uri": "https://svc.run.app",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.run.list_services", {"location": "us-central1"}, CREDS
        )
        assert result["services"][0]["uri"] == "https://svc.run.app"

    def test_list_services_missing_location(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.run.list_services", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_service(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/p/locations/us-central1/services/svc"}
        )
        result = self.adapter.execute(
            "gcp.run.get_service",
            {"location": "us-central1", "name": "svc"},
            CREDS,
        )
        assert "svc" in result["service"]["name"]

    def test_get_service_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.run.get_service", {"location": "us-central1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestBigQuery:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_datasets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "datasets": [
                    {
                        "id": "p:d1",
                        "datasetReference": {"datasetId": "d1", "projectId": "p"},
                        "location": "US",
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.bigquery.list_datasets", {}, CREDS)
        assert result["datasets"][0]["dataset_id"] == "d1"

    @patch("adapter.requests.Session.request")
    def test_list_tables(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "tables": [
                    {
                        "id": "p:d1.t1",
                        "tableReference": {"tableId": "t1"},
                        "type": "TABLE",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.list_tables", {"dataset_id": "d1"}, CREDS
        )
        assert result["tables"][0]["table_id"] == "t1"

    def test_list_tables_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.bigquery.list_tables", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_query(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "jobComplete": True,
                "totalRows": "2",
                "schema": {"fields": [{"name": "a", "type": "STRING"}]},
                "rows": [{"f": [{"v": "x"}]}, {"f": [{"v": "y"}]}],
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.query", {"query": "SELECT 1"}, CREDS
        )
        assert result["total_rows"] == 2
        assert result["job_complete"] is True
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["query"] == "SELECT 1"

    def test_query_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.bigquery.query", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPubSub:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_topics(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"topics": [{"name": "projects/p/topics/t1"}]}
        )
        result = self.adapter.execute("gcp.pubsub.list_topics", {}, CREDS)
        assert result["topics"][0]["name"] == "projects/p/topics/t1"

    @patch("adapter.requests.Session.request")
    def test_publish(self, mock_request):
        mock_request.return_value = MockResponse(200, {"messageIds": ["mid-1"]})
        result = self.adapter.execute(
            "gcp.pubsub.publish",
            {"topic": "projects/my-project/topics/t1", "data": "hello"},
            CREDS,
        )
        assert result["message_ids"] == ["mid-1"]
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/projects/my-project/topics/t1:publish")
        # Body must have base64 data
        import base64 as _b64

        msg = kwargs["json"]["messages"][0]
        assert _b64.b64decode(msg["data"]) == b"hello"

    def test_publish_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.pubsub.publish", {"topic": "t"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_subs_by_topic(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"subscriptions": ["projects/p/subscriptions/s1"]}
        )
        result = self.adapter.execute(
            "gcp.pubsub.list_subscriptions",
            {"topic": "projects/my-project/topics/t1"},
            CREDS,
        )
        assert result["subscriptions"][0]["name"] == "projects/p/subscriptions/s1"

    @patch("adapter.requests.Session.request")
    def test_list_subs_all(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "subscriptions": [
                    {
                        "name": "projects/p/subscriptions/s1",
                        "topic": "projects/p/topics/t1",
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.pubsub.list_subscriptions", {}, CREDS)
        assert result["subscriptions"][0]["topic"] == "projects/p/topics/t1"


class TestTokeninfoCapability:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_returns_info(self, monkeypatch):
        class R:
            status_code = 200
            content = b"x"
            text = ""
            headers = {}

            def json(self):
                return {
                    "scope": "https://www.googleapis.com/auth/cloud-platform",
                    "expires_in": "3599",
                    "audience": "id",
                }

        def fake_get(url, params=None, timeout=None):
            return R()

        import adapter as adapter_module

        monkeypatch.setattr(adapter_module.requests, "get", fake_get)
        result = self.adapter.execute("gcp.tokeninfo", {}, CREDS)
        assert "cloud-platform" in result["scope"]

    def test_drops_access_token(self, monkeypatch):
        class R:
            status_code = 200
            content = b"x"
            text = ""
            headers = {}

            def json(self):
                return {"scope": "x", "access_token": "should-be-dropped"}

        import adapter as adapter_module

        monkeypatch.setattr(adapter_module.requests, "get", lambda *a, **kw: R())
        result = self.adapter.execute("gcp.tokeninfo", {}, CREDS)
        assert "access_token" not in result

    def test_invalid_token(self, monkeypatch):
        class R:
            status_code = 401
            content = b"x"
            text = "unauthorized"
            headers = {}

            def json(self):
                return {}

        import adapter as adapter_module

        monkeypatch.setattr(adapter_module.requests, "get", lambda *a, **kw: R())
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.tokeninfo", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


# --- Storage: buckets and object management ---


class TestStorageManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_bucket(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "alpha",
                "location": "US",
                "versioning": {"enabled": True},
                "iamConfiguration": {"uniformBucketLevelAccess": {"enabled": True}},
            },
        )
        result = self.adapter.execute(
            "gcp.storage.get_bucket", {"bucket": "alpha"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/storage/v1/b/alpha")
        assert result["bucket"]["versioning_enabled"] is True
        assert result["bucket"]["uniform_access"] is True

    def test_get_bucket_rejects_traversal(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.storage.get_bucket", {"bucket": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_bucket(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "alpha", "labels": {"env": "prod"}}
        )
        result = self.adapter.execute(
            "gcp.storage.update_bucket",
            {"bucket": "alpha", "labels": {"env": "prod"}, "versioning_enabled": False},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert kwargs["json"] == {
            "labels": {"env": "prod"},
            "versioning": {"enabled": False},
        }
        assert result["bucket"]["labels"] == {"env": "prod"}

    def test_update_bucket_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.update_bucket", {"bucket": "alpha"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_bucket_iam_policy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "bindings": [{"role": "roles/storage.admin", "members": ["user:a"]}],
                "etag": "CAE=",
                "version": 1,
            },
        )
        result = self.adapter.execute(
            "gcp.storage.get_bucket_iam_policy", {"bucket": "alpha"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/b/alpha/iam")
        assert kwargs["params"] == {"optionsRequestedPolicyVersion": 3}
        assert result["bindings"][0]["role"] == "roles/storage.admin"

    @patch("adapter.requests.Session.request")
    def test_copy_object(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "done": True,
                "totalBytesRewritten": "10",
                "objectSize": "10",
                "resource": {"name": "dst/b.txt", "bucket": "beta", "size": "10"},
            },
        )
        result = self.adapter.execute(
            "gcp.storage.copy_object",
            {
                "source_bucket": "alpha",
                "source_object": "src/a.txt",
                "destination_bucket": "beta",
                "destination_object": "dst/b.txt",
            },
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert "/b/alpha/o/src%2Fa.txt/rewriteTo/b/beta/o/dst%2Fb.txt" in args[1]
        assert result["done"] is True
        assert result["object"]["size"] == 10

    @patch("adapter.requests.Session.request")
    def test_copy_object_continues_with_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"done": False, "rewriteToken": "tok-2"}
        )
        result = self.adapter.execute(
            "gcp.storage.copy_object",
            {
                "source_bucket": "a",
                "source_object": "x",
                "destination_bucket": "b",
                "destination_object": "y",
                "rewrite_token": "tok-1",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"rewriteToken": "tok-1"}
        assert result["rewrite_token"] == "tok-2"
        assert result["object"] is None

    @patch("adapter.requests.Session.request")
    def test_compose_object(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "all.log", "bucket": "alpha", "size": "20"}
        )
        result = self.adapter.execute(
            "gcp.storage.compose_object",
            {
                "bucket": "alpha",
                "source_objects": ["a.log", "b.log"],
                "destination_object": "all.log",
                "content_type": "text/plain",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/b/alpha/o/all.log/compose")
        assert kwargs["json"]["sourceObjects"] == [{"name": "a.log"}, {"name": "b.log"}]
        assert kwargs["json"]["destination"] == {"contentType": "text/plain"}
        assert result["object"]["size"] == 20

    def test_compose_object_limits_sources(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.compose_object",
                {
                    "bucket": "alpha",
                    "source_objects": [f"p{i}" for i in range(33)],
                    "destination_object": "x",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_object_metadata(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "a/b.txt", "metadata": {"owner": "ops"}}
        )
        result = self.adapter.execute(
            "gcp.storage.update_object_metadata",
            {"bucket": "alpha", "object": "a/b.txt", "metadata": {"owner": "ops"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert args[1].endswith("/b/alpha/o/a%2Fb.txt")
        assert kwargs["json"] == {"metadata": {"owner": "ops"}}
        assert result["object"]["metadata"] == {"owner": "ops"}

    @patch("adapter.requests.Session.request")
    def test_list_notifications(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "1",
                        "topic": "//pubsub.googleapis.com/projects/p/topics/t",
                        "event_types": ["OBJECT_FINALIZE"],
                        "payload_format": "JSON_API_V1",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.storage.list_notifications", {"bucket": "alpha"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/b/alpha/notificationConfigs")
        assert result["notifications"][0]["event_types"] == ["OBJECT_FINALIZE"]


# --- Capability declarations ---

_LEGACY_IDS = {
    "gcp.storage.list_buckets",
    "gcp.storage.list_objects",
    "gcp.storage.get_object_metadata",
    "gcp.storage.delete_object",
    "gcp.compute.list_instances",
    "gcp.compute.get_instance",
    "gcp.compute.start_instance",
    "gcp.compute.stop_instance",
    "gcp.functions.list",
    "gcp.functions.get",
    "gcp.logging.list_log_entries",
    "gcp.projects.list",
    "gcp.projects.get",
    "gcp.storage.get_object",
    "gcp.storage.put_object",
    "gcp.storage.create_bucket",
    "gcp.storage.delete_bucket",
    "gcp.compute.reset_instance",
    "gcp.compute.list_zones",
    "gcp.compute.list_regions",
    "gcp.compute.list_disks",
    "gcp.compute.create_snapshot",
    "gcp.functions.call",
    "gcp.run.list_services",
    "gcp.run.get_service",
    "gcp.bigquery.list_datasets",
    "gcp.bigquery.list_tables",
    "gcp.bigquery.query",
    "gcp.pubsub.list_topics",
    "gcp.pubsub.publish",
    "gcp.pubsub.list_subscriptions",
    "gcp.tokeninfo",
}


class TestCapabilityDeclarations:
    def setup_method(self):
        from capabilities import CAPABILITIES

        self.caps = CAPABILITIES
        self.ids = [c["capability_id"] for c in CAPABILITIES]

    def test_ids_unique(self):
        assert len(self.ids) == len(set(self.ids))

    def test_enum_from_targets_exist(self):
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(self.caps)

    def test_every_scoped_capability_in_scope_option(self):
        listed = set()
        for option in self.caps[0]["scope_options"]:
            listed.update(option["capabilities"])
        for cap in self.caps:
            if cap["required_scopes"]:
                assert cap["capability_id"] in listed, cap["capability_id"]

    def test_new_parameter_descriptions(self):
        for cap in self.caps:
            if cap["capability_id"] in _LEGACY_IDS:
                continue
            assert len(cap["description"]) <= 100, cap["capability_id"]
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                desc = prop.get("description", "")
                assert desc, (cap["capability_id"], name)
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc

    def test_writes_are_not_read(self):
        read_verbs = (
            "list",
            "get",
            "search",
            "aggregated",
            "test_",
            "validate",
            "query",
            "batch_get",
        )
        for cap in self.caps:
            if cap["capability_id"] in _LEGACY_IDS:
                continue
            verb = cap["capability_id"].split(".")[-1]
            if not verb.startswith(read_verbs) and verb != "encrypt":
                assert cap["effect"] != "read", cap["capability_id"]

    @patch("adapter.requests.Session.request")
    def test_every_capability_has_handler(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        adapter = _make_adapter()
        for cap_id in self.ids:
            if cap_id == "gcp.tokeninfo":
                continue
            try:
                adapter.execute(cap_id, {}, CREDS)
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap_id
            except Exception:
                pass

    def test_read_only_scope_matches_api_scopes(self):
        from capabilities import SCOPE_CLOUD_PLATFORM_READONLY

        for cap in self.caps:
            if cap["required_scopes"] != [SCOPE_CLOUD_PLATFORM_READONLY]:
                continue
            calls = _replay(cap)
            assert calls, cap["capability_id"]
            for method, url in calls:
                parsed = urllib.parse.urlsplit(url)
                assert parsed.netloc in _READ_ONLY_APIS, (cap["capability_id"], url)
                rejected = _READ_ONLY_APIS[parsed.netloc]
                assert not (rejected and rejected.search(parsed.path)), (
                    cap["capability_id"],
                    method,
                    url,
                )

    def test_legacy_write_effects(self):
        effects = {c["capability_id"]: c["effect"] for c in self.caps}
        assert effects["gcp.storage.delete_object"] == "destructive"
        assert effects["gcp.bigquery.query"] == "destructive"
        assert effects["gcp.compute.start_instance"] == "write"
        assert effects["gcp.compute.stop_instance"] == "write"


# APIs whose discovery docs accept cloud-platform.read-only, with the paths
# inside them whose methods still need cloud-platform. Compute, Pub/Sub, Run,
# Functions and the rest list only cloud-platform or their own read scopes.
_READ_ONLY_APIS = {
    "storage.googleapis.com": re.compile(
        r"/b/[^/]+/(iam|acl(/[^/]+)?|defaultObjectAcl(/[^/]+)?|o/[^/]+/acl(/[^/]+)?)$"
    ),
    "logging.googleapis.com": None,
    "dns.googleapis.com": re.compile(r"/operations(/[^/]+)?$"),
    "artifactregistry.googleapis.com": None,
    "cloudresourcemanager.googleapis.com": re.compile(
        r"/(tagKeys|tagValues|folders)/[^/]+:testIamPermissions$|/capabilities/"
    ),
    "serviceusage.googleapis.com": re.compile(r"/operations(/[^/]+)?$"),
    "bigquery.googleapis.com": None,
    "bigquerydatatransfer.googleapis.com": None,
}


_REPLAY_PARAMS = {"gcp.folders.list": {"parent": "folders/1"}}


def _dummy(prop):
    if "enum" in prop:
        return prop["enum"][0]
    kind = prop.get("type")
    if kind in ("integer", "number"):
        return prop.get("minimum", 1)
    if kind == "boolean":
        return True
    if kind == "array":
        return [_dummy(prop.get("items", {}))]
    if kind == "object":
        return {"k": "v"}
    return "x1"


def _replay(cap):
    schema = cap["parameter_schema"]
    params = {
        k: _dummy(schema["properties"].get(k, {})) for k in schema.get("required", [])
    }
    params.update(_REPLAY_PARAMS.get(cap["capability_id"], {}))
    with patch("adapter.requests.Session.request") as mock_request:
        mock_request.return_value = MockResponse(200, {})
        try:
            _make_adapter().execute(cap["capability_id"], params, CREDS)
        except ExecutionError:
            pass
    return [(c.args[0], c.args[1]) for c in mock_request.call_args_list]


# --- Compute: lifecycle, disks, snapshots, network ---

ZI = {"zone": "us-central1-a", "name": "vm-1"}
INSTANCE_PATH = "/compute/v1/projects/my-project/zones/us-central1-a/instances/vm-1"


class TestComputeManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_aggregated_list_instances(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": {
                    "zones/us-central1-a": {"instances": [{"name": "vm-1"}]},
                    "zones/us-east1-b": {"warning": {"code": "NO_RESULTS_ON_PAGE"}},
                    "zones/europe-west1-b": {"instances": [{"name": "vm-2"}]},
                },
                "unreachables": ["zones/asia-east1-a"],
            },
        )
        result = self.adapter.execute(
            "gcp.compute.aggregated_list_instances", {"filter": "status=RUNNING"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/projects/my-project/aggregated/instances")
        assert kwargs["params"]["filter"] == "status=RUNNING"
        assert kwargs["params"]["returnPartialSuccess"] is True
        assert [i["name"] for i in result["instances"]] == ["vm-1", "vm-2"]
        assert result["unreachable"] == ["zones/asia-east1-a"]

    @pytest.mark.parametrize(
        "cap,method,suffix",
        [
            ("gcp.compute.delete_instance", "DELETE", ""),
            ("gcp.compute.suspend_instance", "POST", "/suspend"),
            ("gcp.compute.resume_instance", "POST", "/resume"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_instance_actions(self, mock_request, cap, method, suffix):
        mock_request.return_value = MockResponse(
            200, {"name": "op-1", "status": "RUNNING"}
        )
        result = self.adapter.execute(cap, ZI, CREDS)
        args, _ = mock_request.call_args
        assert args[0] == method
        assert args[1].endswith(INSTANCE_PATH + suffix)
        assert result == {
            "status": "accepted",
            "operation": "op-1",
            "operation_status": "RUNNING",
        }

    def test_instance_name_cannot_escape_path(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.delete_instance", {"zone": "z", "name": ".."}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_set_instance_labels_uses_fingerprint(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, {"name": "vm-1", "labelFingerprint": "fp=="}),
            MockResponse(200, {"name": "op-2", "status": "PENDING"}),
        ]
        result = self.adapter.execute(
            "gcp.compute.set_instance_labels", {**ZI, "labels": {"env": "dev"}}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith(INSTANCE_PATH + "/setLabels")
        assert kwargs["json"] == {"labels": {"env": "dev"}, "labelFingerprint": "fp=="}
        assert result["operation"] == "op-2"

    @patch("adapter.requests.Session.request")
    def test_set_machine_type(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-3"})
        self.adapter.execute(
            "gcp.compute.set_machine_type", {**ZI, "machine_type": "e2-medium"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith(INSTANCE_PATH + "/setMachineType")
        assert kwargs["json"] == {
            "machineType": "zones/us-central1-a/machineTypes/e2-medium"
        }

    @patch("adapter.requests.Session.request")
    def test_get_serial_port_output(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"contents": "boot ok", "start": "0", "next": "7"}
        )
        result = self.adapter.execute(
            "gcp.compute.get_serial_port_output", {**ZI, "port": 2}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith(INSTANCE_PATH + "/serialPort")
        assert kwargs["params"] == {"port": 2}
        assert result == {"contents": "boot ok", "start": 0, "next": 7}

    @patch("adapter.requests.Session.request")
    def test_get_disk(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "disk-1", "sizeGb": "50", "status": "READY"}
        )
        result = self.adapter.execute(
            "gcp.compute.get_disk", {"zone": "us-central1-a", "disk": "disk-1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/zones/us-central1-a/disks/disk-1")
        assert result["disk"]["size_gb"] == 50

    @patch("adapter.requests.Session.request")
    def test_resize_disk(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-r"})
        self.adapter.execute(
            "gcp.compute.resize_disk",
            {"zone": "us-central1-a", "disk": "disk-1", "size_gb": 100},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/disks/disk-1/resize")
        assert kwargs["json"] == {"sizeGb": "100"}

    def test_resize_disk_requires_size(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.resize_disk", {"zone": "z", "disk": "d"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_disk(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-d"})
        self.adapter.execute(
            "gcp.compute.delete_disk", {"zone": "us-central1-a", "disk": "d1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/zones/us-central1-a/disks/d1")

    @patch("adapter.requests.Session.request")
    def test_list_snapshots(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [{"name": "snap-1", "diskSizeGb": "10", "status": "READY"}],
                "nextPageToken": "n2",
            },
        )
        result = self.adapter.execute(
            "gcp.compute.list_snapshots", {"page_size": 900}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/projects/my-project/global/snapshots")
        assert kwargs["params"]["maxResults"] == 500
        assert result["snapshots"][0]["disk_size_gb"] == 10
        assert result["next_page_token"] == "n2"

    @patch("adapter.requests.Session.request")
    def test_get_and_delete_snapshot(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "snap-1"})
        result = self.adapter.execute(
            "gcp.compute.get_snapshot", {"snapshot": "snap-1"}, CREDS
        )
        assert result["snapshot"]["name"] == "snap-1"
        self.adapter.execute(
            "gcp.compute.delete_snapshot", {"snapshot": "snap-1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/global/snapshots/snap-1")

    @patch("adapter.requests.Session.request")
    def test_list_images_public_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "debian-12-v1", "family": "debian-12"}]}
        )
        result = self.adapter.execute(
            "gcp.compute.list_images", {"image_project": "debian-cloud"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/projects/debian-cloud/global/images")
        assert result["images"][0]["family"] == "debian-12"

    @patch("adapter.requests.Session.request")
    def test_list_machine_types(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "e2-medium", "guestCpus": 2, "memoryMb": 4096}]}
        )
        result = self.adapter.execute(
            "gcp.compute.list_machine_types", {"zone": "us-central1-a"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/zones/us-central1-a/machineTypes")
        assert result["machine_types"][0]["memory_mb"] == 4096

    @patch("adapter.requests.Session.request")
    def test_list_networks_and_subnetworks(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "default", "ipCidrRange": "10.128.0.0/20"}]}
        )
        nets = self.adapter.execute("gcp.compute.list_networks", {}, CREDS)
        assert nets["networks"][0]["name"] == "default"
        subs = self.adapter.execute(
            "gcp.compute.list_subnetworks", {"region": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/regions/us-central1/subnetworks")
        assert subs["subnetworks"][0]["ip_cidr_range"] == "10.128.0.0/20"

    @patch("adapter.requests.Session.request")
    def test_list_firewalls(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "allow-ssh",
                        "allowed": [{"IPProtocol": "tcp", "ports": ["22"]}],
                        "sourceRanges": ["0.0.0.0/0"],
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.compute.list_firewalls", {}, CREDS)
        assert result["firewalls"][0]["source_ranges"] == ["0.0.0.0/0"]

    @patch("adapter.requests.Session.request")
    def test_create_firewall(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-fw"})
        result = self.adapter.execute(
            "gcp.compute.create_firewall",
            {
                "name": "allow-web",
                "allowed": [{"protocol": "tcp", "ports": ["80", "443"]}],
                "source_ranges": ["0.0.0.0/0"],
                "target_tags": ["web"],
                "priority": 900,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/projects/my-project/global/firewalls")
        body = kwargs["json"]
        assert body["network"] == "projects/my-project/global/networks/default"
        assert body["direction"] == "INGRESS"
        assert body["allowed"] == [{"IPProtocol": "tcp", "ports": ["80", "443"]}]
        assert body["sourceRanges"] == ["0.0.0.0/0"]
        assert body["targetTags"] == ["web"]
        assert body["priority"] == 900
        assert result["operation"] == "op-fw"

    def test_create_firewall_requires_rules(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.compute.create_firewall", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_firewall(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-del"})
        self.adapter.execute(
            "gcp.compute.delete_firewall", {"firewall": "allow-web"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/global/firewalls/allow-web")

    @patch("adapter.requests.Session.request")
    def test_list_addresses_regional_and_global(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "ip-1", "address": "34.1.2.3"}]}
        )
        result = self.adapter.execute(
            "gcp.compute.list_addresses", {"region": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/regions/us-central1/addresses")
        assert result["addresses"][0]["address"] == "34.1.2.3"
        self.adapter.execute("gcp.compute.list_addresses", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/global/addresses")

    @pytest.mark.parametrize(
        "extra,scope",
        [
            ({"zone": "us-central1-a"}, "zones/us-central1-a"),
            ({"region": "us-central1"}, "regions/us-central1"),
            ({}, "global"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_get_operation(self, mock_request, extra, scope):
        mock_request.return_value = MockResponse(
            200, {"name": "op-1", "status": "DONE", "progress": 100}
        )
        result = self.adapter.execute(
            "gcp.compute.get_operation", {"operation": "op-1", **extra}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith(f"/projects/my-project/{scope}/operations/op-1")
        assert result["operation"]["status"] == "DONE"


class TestFunctionsManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/p/locations/us-central1/operations/op-1"}
        )
        result = self.adapter.execute(
            "gcp.functions.delete",
            {
                "location": "us-central1",
                "name": "projects/my-project/locations/us-central1/functions/fn-a",
            },
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1] == (
            "https://cloudfunctions.googleapis.com/v2/projects/my-project"
            "/locations/us-central1/functions/fn-a"
        )
        assert result["status"] == "accepted"
        assert result["done"] is False

    @patch("adapter.requests.Session.request")
    def test_list_runtimes(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "runtimes": [
                    {
                        "name": "python312",
                        "displayName": "Python 3.12",
                        "stage": "GA",
                        "environment": "GEN_2",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.functions.list_runtimes", {"location": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/locations/us-central1/runtimes")
        assert result["runtimes"][0]["display_name"] == "Python 3.12"

    def test_list_runtimes_requires_location(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.functions.list_runtimes", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Cloud Run: revisions, jobs, executions ---

RUN_BASE = "https://run.googleapis.com/v2/projects/my-project/locations/us-central1"


class TestCloudRunManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_delete_service(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-1", "done": False})
        result = self.adapter.execute(
            "gcp.run.delete_service", {"location": "us-central1", "name": "svc"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", RUN_BASE + "/services/svc")
        assert result["operation"] == "op-1"

    @patch("adapter.requests.Session.request")
    def test_list_revisions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "revisions": [
                    {
                        "name": "projects/p/locations/l/services/svc/revisions/svc-1",
                        "containers": [{"image": "gcr.io/p/app:1"}],
                    }
                ],
                "nextPageToken": "t2",
            },
        )
        result = self.adapter.execute(
            "gcp.run.list_revisions",
            {"location": "us-central1", "service": "svc", "page_size": 5},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == RUN_BASE + "/services/svc/revisions"
        assert kwargs["params"] == {"pageSize": 5}
        assert result["revisions"][0]["images"] == ["gcr.io/p/app:1"]
        assert result["next_page_token"] == "t2"

    @patch("adapter.requests.Session.request")
    def test_get_and_delete_revision(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "svc-1", "done": True})
        got = self.adapter.execute(
            "gcp.run.get_revision",
            {"location": "us-central1", "service": "svc", "revision": "svc-1"},
            CREDS,
        )
        assert got["revision"]["name"] == "svc-1"
        deleted = self.adapter.execute(
            "gcp.run.delete_revision",
            {"location": "us-central1", "service": "svc", "revision": "svc-1"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (
            "DELETE",
            RUN_BASE + "/services/svc/revisions/svc-1",
        )
        assert deleted["done"] is True

    @patch("adapter.requests.Session.request")
    def test_list_and_get_jobs(self, mock_request):
        job = {
            "name": "projects/p/locations/l/jobs/nightly",
            "executionCount": 3,
            "template": {
                "taskCount": 2,
                "template": {"containers": [{"image": "gcr.io/p/job:1"}]},
            },
        }
        mock_request.return_value = MockResponse(200, {"jobs": [job]})
        listed = self.adapter.execute(
            "gcp.run.list_jobs", {"location": "us-central1"}, CREDS
        )
        assert listed["jobs"][0]["images"] == ["gcr.io/p/job:1"]
        assert listed["jobs"][0]["task_count"] == 2
        mock_request.return_value = MockResponse(200, job)
        got = self.adapter.execute(
            "gcp.run.get_job", {"location": "us-central1", "job": "nightly"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == RUN_BASE + "/jobs/nightly"
        assert got["job"]["execution_count"] == 3

    @patch("adapter.requests.Session.request")
    def test_run_job_with_overrides(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-run"})
        result = self.adapter.execute(
            "gcp.run.run_job",
            {
                "location": "us-central1",
                "job": "nightly",
                "args": ["--full"],
                "task_count": 4,
                "timeout_seconds": 600,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", RUN_BASE + "/jobs/nightly:run")
        assert kwargs["json"] == {
            "overrides": {
                "containerOverrides": [{"args": ["--full"]}],
                "taskCount": 4,
                "timeout": "600s",
            }
        }
        assert result["operation"] == "op-run"

    @patch("adapter.requests.Session.request")
    def test_run_job_without_overrides(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-run"})
        self.adapter.execute(
            "gcp.run.run_job", {"location": "us-central1", "job": "nightly"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {}

    @patch("adapter.requests.Session.request")
    def test_delete_job(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "op-del"})
        self.adapter.execute(
            "gcp.run.delete_job", {"location": "us-central1", "job": "nightly"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", RUN_BASE + "/jobs/nightly")

    @patch("adapter.requests.Session.request")
    def test_executions(self, mock_request):
        execution = {
            "name": "projects/p/locations/l/jobs/nightly/executions/nightly-abc",
            "taskCount": 2,
            "succeededCount": 2,
            "logUri": "https://console.cloud.google.com/logs",
        }
        mock_request.return_value = MockResponse(200, {"executions": [execution]})
        listed = self.adapter.execute(
            "gcp.run.list_executions",
            {"location": "us-central1", "job": "nightly"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == RUN_BASE + "/jobs/nightly/executions"
        assert listed["executions"][0]["succeeded_count"] == 2
        mock_request.return_value = MockResponse(200, execution)
        got = self.adapter.execute(
            "gcp.run.get_execution",
            {"location": "us-central1", "job": "nightly", "execution": "nightly-abc"},
            CREDS,
        )
        assert got["execution"]["failed_count"] == 0
        mock_request.return_value = MockResponse(200, {"name": "op-cancel"})
        cancelled = self.adapter.execute(
            "gcp.run.cancel_execution",
            {"location": "us-central1", "job": "nightly", "execution": "nightly-abc"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            RUN_BASE + "/jobs/nightly/executions/nightly-abc:cancel",
        )
        assert cancelled["operation"] == "op-cancel"

    def test_missing_job(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.run.get_job", {"location": "us-central1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Logging: logs, sinks, metrics ---


class TestLoggingManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_write_entry_text(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "gcp.logging.write_entry",
            {"log_id": "my-app", "text": "deployed", "severity": "INFO"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://logging.googleapis.com/v2/entries:write",
        )
        body = kwargs["json"]
        assert body["logName"] == "projects/my-project/logs/my-app"
        assert body["resource"] == {"type": "global", "labels": {}}
        assert body["entries"] == [{"severity": "INFO", "textPayload": "deployed"}]
        assert result["status"] == "written"

    @patch("adapter.requests.Session.request")
    def test_write_entry_json(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.logging.write_entry",
            {"log_id": "app", "json_payload": {"event": "x"}, "labels": {"k": "v"}},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        entry = kwargs["json"]["entries"][0]
        assert entry["jsonPayload"] == {"event": "x"}
        assert entry["labels"] == {"k": "v"}
        assert "textPayload" not in entry

    def test_write_entry_requires_payload(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.logging.write_entry", {"log_id": "a"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_logs(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"logNames": ["projects/my-project/logs/syslog"]}
        )
        result = self.adapter.execute("gcp.logging.list_logs", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/v2/projects/my-project/logs")
        assert result["log_names"] == ["projects/my-project/logs/syslog"]

    @patch("adapter.requests.Session.request")
    def test_delete_log_encodes_id(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "gcp.logging.delete_log",
            {"log_id": "projects/my-project/logs/cloudaudit.googleapis.com%2Factivity"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/logs/cloudaudit.googleapis.com%2Factivity")
        assert result["log_id"] == "cloudaudit.googleapis.com/activity"

    @patch("adapter.requests.Session.request")
    def test_sinks(self, mock_request):
        sink = {
            "name": "to-bq",
            "destination": "bigquery.googleapis.com/projects/p/datasets/logs",
            "writerIdentity": "serviceAccount:sink@x.iam.gserviceaccount.com",
        }
        mock_request.return_value = MockResponse(200, {"sinks": [sink]})
        listed = self.adapter.execute("gcp.logging.list_sinks", {}, CREDS)
        assert listed["sinks"][0]["destination"].startswith("bigquery")
        mock_request.return_value = MockResponse(200, sink)
        got = self.adapter.execute("gcp.logging.get_sink", {"sink": "to-bq"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/projects/my-project/sinks/to-bq")
        assert got["sink"]["writer_identity"].startswith("serviceAccount:")
        mock_request.return_value = MockResponse(204)
        deleted = self.adapter.execute(
            "gcp.logging.delete_sink", {"sink": "to-bq"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert deleted == {"status": "deleted", "sink": "to-bq"}

    @patch("adapter.requests.Session.request")
    def test_list_metrics(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "metrics": [
                    {
                        "name": "error_count",
                        "filter": "severity>=ERROR",
                        "metricDescriptor": {
                            "metricKind": "DELTA",
                            "valueType": "INT64",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.logging.list_metrics", {}, CREDS)
        assert result["metrics"][0]["metric_kind"] == "DELTA"


# --- Resource Manager: projects, folders, organizations ---

CRM = "https://cloudresourcemanager.googleapis.com/v3"


class TestResourceManager:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_search_projects(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"projects": [{"projectId": "p1", "labels": {"env": "prod"}}]},
        )
        result = self.adapter.execute(
            "gcp.projects.search", {"query": "labels.env:prod"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == CRM + "/projects:search"
        assert kwargs["params"] == {"query": "labels.env:prod"}
        assert result["projects"][0]["labels"] == {"env": "prod"}

    @patch("adapter.requests.Session.request")
    def test_get_iam_policy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"bindings": [{"role": "roles/owner", "members": ["user:a@x.com"]}]},
        )
        result = self.adapter.execute("gcp.projects.get_iam_policy", {}, CREDS)
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/projects/my-project:getIamPolicy")
        assert kwargs["json"] == {"options": {"requestedPolicyVersion": 3}}
        assert result["bindings"][0]["role"] == "roles/owner"

    @patch("adapter.requests.Session.request")
    def test_test_iam_permissions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"permissions": ["compute.instances.list"]}
        )
        result = self.adapter.execute(
            "gcp.projects.test_iam_permissions",
            {"permissions": ["compute.instances.list", "compute.instances.delete"]},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert len(kwargs["json"]["permissions"]) == 2
        assert result == {
            "granted": ["compute.instances.list"],
            "missing": ["compute.instances.delete"],
        }

    @patch("adapter.requests.Session.request")
    def test_update_project(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/1"})
        result = self.adapter.execute(
            "gcp.projects.update",
            {"display_name": "Prod", "labels": {"env": "prod"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", CRM + "/projects/my-project")
        assert kwargs["params"] == {"updateMask": "displayName,labels"}
        assert kwargs["json"] == {"displayName": "Prod", "labels": {"env": "prod"}}
        assert result["operation"] == "operations/1"

    def test_update_project_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.projects.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_and_undelete(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/2"})
        self.adapter.execute("gcp.projects.delete", {"project_id": "old"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", CRM + "/projects/old")
        self.adapter.execute("gcp.projects.undelete", {"project_id": "old"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/projects/old:undelete")

    @patch("adapter.requests.Session.request")
    def test_folders(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"folders": [{"name": "folders/42", "displayName": "Eng"}]}
        )
        listed = self.adapter.execute(
            "gcp.folders.list", {"parent": "organizations/1"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"parent": "organizations/1"}
        assert listed["folders"][0]["folder_id"] == "42"
        mock_request.return_value = MockResponse(200, {"name": "folders/42"})
        got = self.adapter.execute(
            "gcp.folders.get", {"folder_id": "folders/42"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == CRM + "/folders/42"
        assert got["folder"]["name"] == "folders/42"

    def test_folders_list_rejects_bad_parent(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.folders.list", {"parent": "projects/../x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_organizations(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"organizations": [{"name": "organizations/9", "displayName": "x.com"}]},
        )
        listed = self.adapter.execute("gcp.organizations.search", {}, CREDS)
        assert listed["organizations"][0]["organization_id"] == "9"
        mock_request.return_value = MockResponse(200, {"name": "organizations/9"})
        self.adapter.execute("gcp.organizations.get", {"organization_id": "9"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == CRM + "/organizations/9"


# --- BigQuery: datasets, tables, rows, jobs ---

BQ = "https://bigquery.googleapis.com/bigquery/v2/projects/my-project"


class TestBigQueryManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_dataset(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "datasetReference": {"datasetId": "d1", "projectId": "my-project"},
                "location": "EU",
                "defaultTableExpirationMs": "3600000",
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.get_dataset", {"dataset_id": "d1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == BQ + "/datasets/d1"
        assert result["dataset"]["default_table_expiration_ms"] == 3600000

    @patch("adapter.requests.Session.request")
    def test_create_dataset(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"datasetReference": {"datasetId": "d2"}, "location": "EU"}
        )
        result = self.adapter.execute(
            "gcp.bigquery.create_dataset",
            {"dataset_id": "d2", "location": "EU", "labels": {"team": "data"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", BQ + "/datasets")
        assert kwargs["json"] == {
            "datasetReference": {"projectId": "my-project", "datasetId": "d2"},
            "location": "EU",
            "labels": {"team": "data"},
        }
        assert result["dataset"]["dataset_id"] == "d2"

    @patch("adapter.requests.Session.request")
    def test_delete_dataset(self, mock_request):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.bigquery.delete_dataset",
            {"dataset_id": "d1", "delete_contents": True},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", BQ + "/datasets/d1")
        assert kwargs["params"] == {"deleteContents": True}

    @patch("adapter.requests.Session.request")
    def test_get_table(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "tableReference": {"tableId": "t1", "datasetId": "d1"},
                "schema": {"fields": [{"name": "id", "type": "INT64"}]},
                "numRows": "42",
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.get_table", {"dataset_id": "d1", "table_id": "t1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == BQ + "/datasets/d1/tables/t1"
        assert result["table"]["num_rows"] == 42
        assert result["table"]["schema"][0]["name"] == "id"

    @patch("adapter.requests.Session.request")
    def test_create_table(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"tableReference": {"tableId": "events"}}
        )
        self.adapter.execute(
            "gcp.bigquery.create_table",
            {
                "dataset_id": "d1",
                "table_id": "events",
                "fields": [
                    {"name": "ts", "type": "TIMESTAMP", "mode": "REQUIRED"},
                    {
                        "name": "user",
                        "type": "RECORD",
                        "fields": [{"name": "id", "type": "STRING"}],
                    },
                ],
                "partition_field": "ts",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", BQ + "/datasets/d1/tables")
        body = kwargs["json"]
        assert body["tableReference"]["tableId"] == "events"
        assert body["schema"]["fields"][0] == {
            "name": "ts",
            "type": "TIMESTAMP",
            "mode": "REQUIRED",
        }
        assert body["schema"]["fields"][1]["fields"] == [
            {"name": "id", "type": "STRING"}
        ]
        assert body["timePartitioning"] == {"type": "DAY", "field": "ts"}

    @patch("adapter.requests.Session.request")
    def test_delete_table(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "gcp.bigquery.delete_table", {"dataset_id": "d1", "table_id": "t1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", BQ + "/datasets/d1/tables/t1")
        assert result["status"] == "deleted"

    @patch("adapter.requests.Session.request")
    def test_list_table_data(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"totalRows": "2", "rows": [{"f": [{"v": "1"}]}], "pageToken": "p2"}
        )
        result = self.adapter.execute(
            "gcp.bigquery.list_table_data",
            {
                "dataset_id": "d1",
                "table_id": "t1",
                "max_results": 1,
                "selected_fields": ["id", "name"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BQ + "/datasets/d1/tables/t1/data"
        assert kwargs["params"] == {"maxResults": 1, "selectedFields": "id,name"}
        assert result["total_rows"] == 2
        assert result["next_page_token"] == "p2"

    @patch("adapter.requests.Session.request")
    def test_insert_rows(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"insertErrors": [{"index": 1, "errors": [{"reason": "invalid"}]}]},
        )
        result = self.adapter.execute(
            "gcp.bigquery.insert_rows",
            {
                "dataset_id": "d1",
                "table_id": "t1",
                "rows": [
                    {"json": {"id": 1}, "insert_id": "row-1"},
                    {"json": {"id": "bad"}},
                ],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BQ + "/datasets/d1/tables/t1/insertAll"
        assert kwargs["json"]["rows"] == [
            {"json": {"id": 1}, "insertId": "row-1"},
            {"json": {"id": "bad"}},
        ]
        assert result["inserted"] == 1
        assert result["errors"][0]["index"] == 1

    def test_insert_rows_validates_shape(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.bigquery.insert_rows",
                {"dataset_id": "d1", "table_id": "t1", "rows": [{"id": 1}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_jobs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "jobs": [
                    {
                        "jobReference": {"jobId": "job_1", "location": "US"},
                        "state": "DONE",
                        "configuration": {"jobType": "QUERY"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.list_jobs", {"state_filter": "done", "all_users": True}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BQ + "/jobs"
        assert kwargs["params"] == {
            "projection": "minimal",
            "allUsers": True,
            "stateFilter": "done",
        }
        assert result["jobs"][0]["state"] == "DONE"
        assert result["jobs"][0]["job_type"] == "QUERY"

    @patch("adapter.requests.Session.request")
    def test_get_and_cancel_job(self, mock_request):
        job = {"jobReference": {"jobId": "job_1"}, "status": {"state": "RUNNING"}}
        mock_request.return_value = MockResponse(200, job)
        got = self.adapter.execute(
            "gcp.bigquery.get_job", {"job_id": "job_1", "location": "EU"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"location": "EU"}
        assert got["job"]["state"] == "RUNNING"
        mock_request.return_value = MockResponse(200, {"job": job})
        cancelled = self.adapter.execute(
            "gcp.bigquery.cancel_job", {"job_id": "job_1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", BQ + "/jobs/job_1/cancel")
        assert cancelled["status"] == "cancel_requested"

    @patch("adapter.requests.Session.request")
    def test_get_query_results(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "jobComplete": True,
                "totalRows": "1",
                "rows": [{"f": [{"v": "x"}]}],
                "pageToken": "pt",
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.get_query_results",
            {"job_id": "job_1", "max_results": 50, "timeout_ms": 1000},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BQ + "/queries/job_1"
        assert kwargs["params"] == {"maxResults": 50, "timeoutMs": 1000}
        assert result["total_rows"] == 1
        assert result["next_page_token"] == "pt"


# --- Pub/Sub: topic and subscription management ---

PUBSUB = "https://pubsub.googleapis.com/v1/projects/my-project"


class TestPubSubManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_topic_accepts_full_name(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/my-project/topics/orders"}
        )
        result = self.adapter.execute(
            "gcp.pubsub.get_topic",
            {"topic": "projects/my-project/topics/orders"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == PUBSUB + "/topics/orders"
        assert result["topic"]["name"].endswith("/orders")

    @patch("adapter.requests.Session.request")
    def test_create_topic(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/my-project/topics/orders"}
        )
        self.adapter.execute(
            "gcp.pubsub.create_topic",
            {"topic": "orders", "labels": {"a": "b"}, "message_retention_seconds": 600},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", PUBSUB + "/topics/orders")
        assert kwargs["json"] == {
            "labels": {"a": "b"},
            "messageRetentionDuration": "600s",
        }

    @patch("adapter.requests.Session.request")
    def test_delete_topic(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "gcp.pubsub.delete_topic", {"topic": "orders"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert result["topic"] == "projects/my-project/topics/orders"

    @patch("adapter.requests.Session.request")
    def test_create_subscription(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/subscriptions/workers",
                "topic": "projects/my-project/topics/orders",
                "ackDeadlineSeconds": 30,
            },
        )
        result = self.adapter.execute(
            "gcp.pubsub.create_subscription",
            {
                "subscription": "workers",
                "topic": "orders",
                "ack_deadline_seconds": 30,
                "push_endpoint": "https://example.com/push",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", PUBSUB + "/subscriptions/workers")
        assert kwargs["json"] == {
            "topic": "projects/my-project/topics/orders",
            "ackDeadlineSeconds": 30,
            "pushConfig": {"pushEndpoint": "https://example.com/push"},
        }
        assert result["subscription"]["ack_deadline_seconds"] == 30

    @patch("adapter.requests.Session.request")
    def test_create_subscription_cross_project_topic(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "s"})
        self.adapter.execute(
            "gcp.pubsub.create_subscription",
            {"subscription": "s", "topic": "projects/other-proj/topics/events"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["topic"] == "projects/other-proj/topics/events"

    @patch("adapter.requests.Session.request")
    def test_get_and_delete_subscription(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/my-project/subscriptions/workers"}
        )
        got = self.adapter.execute(
            "gcp.pubsub.get_subscription", {"subscription": "workers"}, CREDS
        )
        assert got["subscription"]["name"].endswith("/workers")
        self.adapter.execute(
            "gcp.pubsub.delete_subscription", {"subscription": "workers"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", PUBSUB + "/subscriptions/workers")

    @patch("adapter.requests.Session.request")
    def test_pull_decodes_messages(self, mock_request):
        import base64 as _b64

        mock_request.return_value = MockResponse(
            200,
            {
                "receivedMessages": [
                    {
                        "ackId": "ack-1",
                        "message": {
                            "data": _b64.b64encode(b"hello").decode(),
                            "messageId": "m1",
                            "attributes": {"k": "v"},
                        },
                    },
                    {
                        "ackId": "ack-2",
                        "message": {"data": _b64.b64encode(b"\xff\x00").decode()},
                    },
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.pubsub.pull", {"subscription": "workers", "max_messages": 5}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == PUBSUB + "/subscriptions/workers:pull"
        assert kwargs["json"] == {"maxMessages": 5}
        assert result["messages"][0]["data"] == "hello"
        assert result["messages"][0]["attributes"] == {"k": "v"}
        assert result["messages"][1]["encoding"] == "base64"

    @patch("adapter.requests.Session.request")
    def test_acknowledge(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "gcp.pubsub.acknowledge",
            {"subscription": "workers", "ack_ids": ["ack-1", "ack-2"]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == PUBSUB + "/subscriptions/workers:acknowledge"
        assert kwargs["json"] == {"ackIds": ["ack-1", "ack-2"]}
        assert result["count"] == 2

    def test_acknowledge_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.pubsub.acknowledge", {"subscription": "workers"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Secret Manager ---

SM = "https://secretmanager.googleapis.com/v1/projects/my-project/secrets"


class TestSecretManager:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "secrets": [
                    {
                        "name": "projects/my-project/secrets/db-pass",
                        "replication": {"automatic": {}},
                    }
                ],
                "totalSize": 1,
            },
        )
        result = self.adapter.execute(
            "gcp.secrets.list", {"filter": "labels.env=prod"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SM
        assert kwargs["params"] == {"filter": "labels.env=prod"}
        assert result["secrets"][0]["secret_id"] == "db-pass"
        assert result["secrets"][0]["replication"] == "automatic"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/my-project/secrets/db-pass"}
        )
        self.adapter.execute("gcp.secrets.get", {"secret": "db-pass"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == SM + "/db-pass"

    @patch("adapter.requests.Session.request")
    def test_create_user_managed(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/secrets/api-key",
                "replication": {"userManaged": {}},
            },
        )
        result = self.adapter.execute(
            "gcp.secrets.create",
            {"secret_id": "api-key", "replica_locations": ["us-east1"]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SM)
        assert kwargs["params"] == {"secretId": "api-key"}
        assert kwargs["json"] == {
            "replication": {"userManaged": {"replicas": [{"location": "us-east1"}]}}
        }
        assert result["secret"]["replication"] == "user_managed"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute("gcp.secrets.delete", {"secret": "db-pass"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", SM + "/db-pass")

    @patch("adapter.requests.Session.request")
    def test_list_versions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "versions": [
                    {
                        "name": "projects/my-project/secrets/db-pass/versions/3",
                        "state": "ENABLED",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.secrets.list_versions", {"secret": "db-pass"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == SM + "/db-pass/versions"
        assert result["versions"][0]["version"] == "3"

    @patch("adapter.requests.Session.request")
    def test_add_version_encodes_and_drops_payload(self, mock_request):
        import base64 as _b64

        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/secrets/db-pass/versions/4",
                "state": "ENABLED",
                "payload": {"data": "c2VjcmV0"},
            },
        )
        result = self.adapter.execute(
            "gcp.secrets.add_version", {"secret": "db-pass", "value": "s3cret"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SM + "/db-pass:addVersion"
        assert _b64.b64decode(kwargs["json"]["payload"]["data"]) == b"s3cret"
        assert "payload" not in result["version"]
        assert "s3cret" not in str(result)
        assert result["version"]["version"] == "4"

    @pytest.mark.parametrize("action", ["disable", "enable", "destroy"])
    @patch("adapter.requests.Session.request")
    def test_version_actions(self, mock_request, action):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/secrets/db-pass/versions/2",
                "state": action.upper() + "D",
            },
        )
        result = self.adapter.execute(
            f"gcp.secrets.{action}_version",
            {"secret": "db-pass", "version": "2"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SM + f"/db-pass/versions/2:{action}")
        assert result["version"]["version"] == "2"


# --- IAM ---

IAM = "https://iam.googleapis.com/v1"
SA_EMAIL = "bot@my-project.iam.gserviceaccount.com"


class TestIAM:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_service_accounts(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"accounts": [{"email": SA_EMAIL, "displayName": "Bot"}]}
        )
        result = self.adapter.execute(
            "gcp.iam.list_service_accounts", {"page_size": 500}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == IAM + "/projects/my-project/serviceAccounts"
        assert kwargs["params"] == {"pageSize": 100}
        assert result["service_accounts"][0]["email"] == SA_EMAIL

    @patch("adapter.requests.Session.request")
    def test_get_service_account(self, mock_request):
        mock_request.return_value = MockResponse(200, {"email": SA_EMAIL})
        self.adapter.execute("gcp.iam.get_service_account", {"email": SA_EMAIL}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == IAM + f"/projects/my-project/serviceAccounts/{SA_EMAIL}"

    @patch("adapter.requests.Session.request")
    def test_create_service_account(self, mock_request):
        mock_request.return_value = MockResponse(200, {"email": SA_EMAIL})
        result = self.adapter.execute(
            "gcp.iam.create_service_account",
            {"account_id": "bot", "display_name": "Bot"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "accountId": "bot",
            "serviceAccount": {"displayName": "Bot"},
        }
        assert result["service_account"]["email"] == SA_EMAIL

    @pytest.mark.parametrize(
        "cap,method,suffix,status",
        [
            ("gcp.iam.delete_service_account", "DELETE", "", "deleted"),
            ("gcp.iam.disable_service_account", "POST", ":disable", "disabled"),
            ("gcp.iam.enable_service_account", "POST", ":enable", "enabled"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_service_account_actions(self, mock_request, cap, method, suffix, status):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(cap, {"email": SA_EMAIL}, CREDS)
        args, _ = mock_request.call_args
        assert args[0] == method
        assert args[1].endswith(f"/serviceAccounts/{SA_EMAIL}{suffix}")
        assert result["status"] == status

    @patch("adapter.requests.Session.request")
    def test_list_keys_drops_key_material(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "keys": [
                    {
                        "name": f"projects/p/serviceAccounts/{SA_EMAIL}/keys/abc",
                        "keyType": "USER_MANAGED",
                        "privateKeyData": "LEAK",
                        "publicKeyData": "PUB",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.iam.list_service_account_keys",
            {"email": SA_EMAIL, "key_type": "USER_MANAGED"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"keyTypes": "USER_MANAGED"}
        assert result["keys"][0]["key_id"] == "abc"
        assert "LEAK" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_list_roles(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"roles": [{"name": "roles/viewer", "title": "Viewer"}]}
        )
        result = self.adapter.execute("gcp.iam.list_roles", {}, CREDS)
        args, kwargs = mock_request.call_args
        assert args[1] == IAM + "/roles"
        assert kwargs["params"] == {"view": "BASIC"}
        assert result["roles"][0]["title"] == "Viewer"
        self.adapter.execute(
            "gcp.iam.list_roles", {"custom": True, "include_permissions": True}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == IAM + "/projects/my-project/roles"
        assert kwargs["params"] == {"view": "FULL"}

    @patch("adapter.requests.Session.request")
    def test_get_role(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "roles/viewer", "includedPermissions": ["a.b.get"]}
        )
        result = self.adapter.execute(
            "gcp.iam.get_role", {"role": "roles/viewer"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == IAM + "/roles/viewer"
        assert result["role"]["included_permissions"] == ["a.b.get"]

    def test_get_role_rejects_bad_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.iam.get_role", {"role": "roles/../projects"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Service Usage ---

SU = "https://serviceusage.googleapis.com/v1/projects/my-project/services"


class TestServiceUsage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_services(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "services": [
                    {
                        "name": "projects/123/services/compute.googleapis.com",
                        "config": {
                            "name": "compute.googleapis.com",
                            "title": "Compute Engine API",
                        },
                        "state": "ENABLED",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.serviceusage.list_services", {"state": "ENABLED"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SU
        assert kwargs["params"] == {"filter": "state:ENABLED"}
        assert result["services"][0]["service"] == "compute.googleapis.com"

    @patch("adapter.requests.Session.request")
    def test_get_service(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"name": "projects/123/services/run.googleapis.com", "state": "DISABLED"},
        )
        result = self.adapter.execute(
            "gcp.serviceusage.get_service", {"service": "run.googleapis.com"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == SU + "/run.googleapis.com"
        assert result["service"]["state"] == "DISABLED"

    @patch("adapter.requests.Session.request")
    def test_enable_and_disable(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/x"})
        enabled = self.adapter.execute(
            "gcp.serviceusage.enable_service", {"service": "run.googleapis.com"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SU + "/run.googleapis.com:enable")
        assert enabled["operation"] == "operations/x"
        self.adapter.execute(
            "gcp.serviceusage.disable_service",
            {"service": "run.googleapis.com", "disable_dependent_services": True},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SU + "/run.googleapis.com:disable"
        assert kwargs["json"] == {
            "disableDependentServices": True,
            "checkIfServiceHasUsage": "CHECK",
        }


# --- Cloud Monitoring ---

MON = "https://monitoring.googleapis.com/v3/projects/my-project"


class TestMonitoring:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_time_series(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "timeSeries": [
                    {
                        "metric": {"type": "cpu", "labels": {"instance_name": "vm-1"}},
                        "resource": {"type": "gce_instance", "labels": {}},
                        "metricKind": "GAUGE",
                        "valueType": "DOUBLE",
                        "points": [
                            {
                                "interval": {"endTime": "2026-01-01T00:01:00Z"},
                                "value": {"doubleValue": 0.42},
                            },
                            {"interval": {}, "value": {"int64Value": "7"}},
                        ],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.monitoring.list_time_series",
            {
                "filter": 'metric.type="cpu"',
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-01-01T01:00:00Z",
                "alignment_period_seconds": 300,
                "per_series_aligner": "ALIGN_MEAN",
                "group_by_fields": ["resource.labels.zone"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == MON + "/timeSeries"
        assert kwargs["params"] == {
            "filter": 'metric.type="cpu"',
            "interval.startTime": "2026-01-01T00:00:00Z",
            "interval.endTime": "2026-01-01T01:00:00Z",
            "aggregation.alignmentPeriod": "300s",
            "aggregation.perSeriesAligner": "ALIGN_MEAN",
            "aggregation.groupByFields": ["resource.labels.zone"],
        }
        series = result["time_series"][0]
        assert series["metric_labels"] == {"instance_name": "vm-1"}
        assert series["points"][0]["value"] == 0.42
        assert series["points"][1]["value"] == 7

    @patch("adapter.requests.Session.request")
    def test_list_time_series_defaults_end_time(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.monitoring.list_time_series",
            {"filter": "x", "start_time": "2026-01-01T00:00:00Z"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["interval.endTime"].endswith("Z")

    def test_list_time_series_requires_window(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.monitoring.list_time_series", {"filter": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_metric_descriptors(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "metricDescriptors": [
                    {
                        "type": "compute.googleapis.com/instance/cpu/utilization",
                        "metricKind": "GAUGE",
                        "labels": [{"key": "instance_name"}],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.monitoring.list_metric_descriptors", {}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == MON + "/metricDescriptors"
        assert result["metric_descriptors"][0]["labels"] == ["instance_name"]

    @patch("adapter.requests.Session.request")
    def test_list_alert_policies(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "alertPolicies": [
                    {
                        "name": "projects/p/alertPolicies/1",
                        "displayName": "High CPU",
                        "enabled": True,
                        "conditions": [{"name": "c1", "displayName": "cpu > 90%"}],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.monitoring.list_alert_policies", {"filter": "enabled = true"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"filter": "enabled = true"}
        assert (
            result["alert_policies"][0]["conditions"][0]["display_name"] == "cpu > 90%"
        )


# --- GKE ---

GKE = "https://container.googleapis.com/v1/projects/my-project/locations"


class TestGKE:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_clusters_all_locations(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "clusters": [
                    {
                        "name": "prod",
                        "location": "us-central1",
                        "status": "RUNNING",
                        "autopilot": {"enabled": True},
                        "masterAuth": {"clientKey": "SECRET", "password": "pw"},
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.container.list_clusters", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GKE + "/-/clusters"
        assert result["clusters"][0]["autopilot"] is True
        assert "SECRET" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_get_cluster(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "prod",
                "nodePools": [{"name": "default-pool"}],
                "masterAuth": {"clusterCaCertificate": "x", "clientKey": "k"},
            },
        )
        result = self.adapter.execute(
            "gcp.container.get_cluster",
            {"location": "us-central1", "cluster": "prod"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == GKE + "/us-central1/clusters/prod"
        assert result["cluster"]["node_pools"] == ["default-pool"]
        assert "master_auth" not in result["cluster"]

    @patch("adapter.requests.Session.request")
    def test_list_node_pools(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "nodePools": [
                    {
                        "name": "default-pool",
                        "config": {"machineType": "e2-standard-4"},
                        "autoscaling": {
                            "enabled": True,
                            "minNodeCount": 1,
                            "maxNodeCount": 5,
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.container.list_node_pools",
            {"location": "us-central1", "cluster": "prod"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == GKE + "/us-central1/clusters/prod/nodePools"
        pool = result["node_pools"][0]
        assert pool["machine_type"] == "e2-standard-4"
        assert pool["max_node_count"] == 5


# --- Cloud SQL ---

SQL = "https://sqladmin.googleapis.com/v1/projects/my-project/instances"


class TestCloudSQL:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_instances(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "pg-main",
                        "databaseVersion": "POSTGRES_16",
                        "settings": {
                            "tier": "db-custom-2-7680",
                            "dataDiskSizeGb": "100",
                        },
                        "ipAddresses": [{"type": "PRIMARY", "ipAddress": "34.1.1.1"}],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.sql.list_instances", {"page_size": 10}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SQL
        assert kwargs["params"] == {"maxResults": 10}
        inst = result["instances"][0]
        assert inst["tier"] == "db-custom-2-7680"
        assert inst["data_disk_size_gb"] == 100
        assert inst["ip_addresses"][0]["ip_address"] == "34.1.1.1"

    @patch("adapter.requests.Session.request")
    def test_get_instance_and_databases(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "pg-main"})
        self.adapter.execute("gcp.sql.get_instance", {"instance": "pg-main"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == SQL + "/pg-main"
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "app", "charset": "UTF8"}]}
        )
        result = self.adapter.execute(
            "gcp.sql.list_databases", {"instance": "pg-main"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == SQL + "/pg-main/databases"
        assert result["databases"][0]["charset"] == "UTF8"

    @patch("adapter.requests.Session.request")
    def test_restart_instance(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "op-sql", "status": "PENDING"}
        )
        result = self.adapter.execute(
            "gcp.sql.restart_instance", {"instance": "pg-main"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SQL + "/pg-main/restart")
        assert result["operation_status"] == "PENDING"

    @patch("adapter.requests.Session.request")
    def test_list_backup_runs(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"id": "1", "status": "SUCCESSFUL", "type": "AUTOMATED"}]}
        )
        result = self.adapter.execute(
            "gcp.sql.list_backup_runs", {"instance": "pg-main"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == SQL + "/pg-main/backupRuns"
        assert result["backup_runs"][0]["status"] == "SUCCESSFUL"


# --- Cloud Build ---

CB = "https://cloudbuild.googleapis.com/v1/projects/my-project"


class TestCloudBuild:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_builds_global_and_regional(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "builds": [
                    {
                        "id": "b1",
                        "status": "FAILURE",
                        "steps": [{"name": "gcr.io/cloud-builders/docker"}],
                        "substitutions": {"_TOKEN": "hidden"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.cloudbuild.list_builds", {"filter": 'status="FAILURE"'}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == CB + "/builds"
        assert kwargs["params"] == {"filter": 'status="FAILURE"'}
        assert result["builds"][0]["status"] == "FAILURE"
        assert "hidden" not in str(result)
        self.adapter.execute(
            "gcp.cloudbuild.list_builds", {"location": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == CB + "/locations/us-central1/builds"

    @patch("adapter.requests.Session.request")
    def test_get_and_cancel_build(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "b1", "status": "WORKING"})
        got = self.adapter.execute(
            "gcp.cloudbuild.get_build", {"build_id": "b1"}, CREDS
        )
        assert got["build"]["status"] == "WORKING"
        mock_request.return_value = MockResponse(
            200, {"id": "b1", "status": "CANCELLED"}
        )
        cancelled = self.adapter.execute(
            "gcp.cloudbuild.cancel_build", {"build_id": "b1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CB + "/builds/b1:cancel")
        assert cancelled["build"]["status"] == "CANCELLED"

    @patch("adapter.requests.Session.request")
    def test_list_triggers(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"triggers": [{"id": "t1", "name": "deploy-main"}]}
        )
        result = self.adapter.execute("gcp.cloudbuild.list_triggers", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == CB + "/triggers"
        assert result["triggers"][0]["name"] == "deploy-main"

    @patch("adapter.requests.Session.request")
    def test_run_trigger_global(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "operations/build/p/abc",
                "metadata": {"build": {"id": "b9", "status": "QUEUED"}},
            },
        )
        result = self.adapter.execute(
            "gcp.cloudbuild.run_trigger", {"trigger_id": "t1", "branch": "main"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CB + "/triggers/t1:run")
        assert kwargs["json"] == {"branchName": "main"}
        assert result["build"]["id"] == "b9"

    @patch("adapter.requests.Session.request")
    def test_run_trigger_regional(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/x"})
        self.adapter.execute(
            "gcp.cloudbuild.run_trigger",
            {"trigger_id": "t1", "location": "us-central1", "tag": "v1"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == CB + "/locations/us-central1/triggers/t1:run"
        assert kwargs["json"] == {
            "projectId": "my-project",
            "triggerId": "t1",
            "source": {"tagName": "v1"},
        }

    def test_run_trigger_one_ref_only(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.cloudbuild.run_trigger",
                {"trigger_id": "t1", "branch": "main", "tag": "v1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Cloud Scheduler ---

SCHED = (
    "https://cloudscheduler.googleapis.com/v1/projects/my-project/locations/us-central1"
)


class TestScheduler:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_jobs_hides_target_secrets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "jobs": [
                    {
                        "name": "projects/p/locations/l/jobs/nightly",
                        "schedule": "0 3 * * *",
                        "state": "ENABLED",
                        "httpTarget": {
                            "uri": "https://example.com/run",
                            "httpMethod": "POST",
                            "headers": {"Authorization": "Bearer SECRET"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.scheduler.list_jobs", {"location": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == SCHED + "/jobs"
        job = result["jobs"][0]
        assert job["target"] == {
            "type": "http",
            "uri": "https://example.com/run",
            "http_method": "POST",
        }
        assert "SECRET" not in str(result)

    @pytest.mark.parametrize("action", ["pause", "resume", "run"])
    @patch("adapter.requests.Session.request")
    def test_job_actions(self, mock_request, action):
        mock_request.return_value = MockResponse(
            200, {"name": "nightly", "pubsubTarget": {"topicName": "t"}}
        )
        result = self.adapter.execute(
            f"gcp.scheduler.{action}_job",
            {"location": "us-central1", "job": "nightly"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SCHED + f"/jobs/nightly:{action}")
        assert result["job"]["target"]["type"] == "pubsub"

    @patch("adapter.requests.Session.request")
    def test_get_and_delete_job(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "nightly"})
        self.adapter.execute(
            "gcp.scheduler.get_job",
            {"location": "us-central1", "job": "nightly"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == SCHED + "/jobs/nightly"
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.scheduler.delete_job",
            {"location": "us-central1", "job": "nightly"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


# --- Artifact Registry ---

AR = "https://artifactregistry.googleapis.com/v1/projects/my-project/locations/us"


class TestArtifactRegistry:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_repositories(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "repositories": [
                    {
                        "name": "projects/p/locations/us/repositories/app",
                        "format": "DOCKER",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.artifactregistry.list_repositories", {"location": "us"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == AR + "/repositories"
        assert result["repositories"][0]["format"] == "DOCKER"

    @patch("adapter.requests.Session.request")
    def test_list_packages(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"packages": [{"name": "x/packages/web"}], "nextPageToken": "n"}
        )
        result = self.adapter.execute(
            "gcp.artifactregistry.list_packages",
            {"location": "us", "repository": "app", "page_size": 20},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == AR + "/repositories/app/packages"
        assert kwargs["params"] == {"pageSize": 20}
        assert result["next_page_token"] == "n"

    @patch("adapter.requests.Session.request")
    def test_list_docker_images(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "dockerImages": [
                    {
                        "uri": "us-docker.pkg.dev/p/app/web@sha256:abc",
                        "tags": ["latest"],
                        "imageSizeBytes": "1024",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.artifactregistry.list_docker_images",
            {"location": "us", "repository": "app", "order_by": "update_time desc"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == AR + "/repositories/app/dockerImages"
        assert kwargs["params"] == {"orderBy": "update_time desc"}
        assert result["docker_images"][0]["image_size_bytes"] == 1024


# --- Cloud DNS ---

DNS = "https://dns.googleapis.com/dns/v1/projects/my-project/managedZones"


class TestCloudDNS:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_and_get_zones(self, mock_request):
        zone = {
            "name": "example",
            "dnsName": "example.com.",
            "nameServers": ["ns-cloud-a1.googledomains.com."],
        }
        mock_request.return_value = MockResponse(200, {"managedZones": [zone]})
        listed = self.adapter.execute(
            "gcp.dns.list_managed_zones", {"dns_name": "example.com."}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == DNS
        assert kwargs["params"] == {"dnsName": "example.com."}
        assert listed["managed_zones"][0]["dns_name"] == "example.com."
        mock_request.return_value = MockResponse(200, zone)
        got = self.adapter.execute(
            "gcp.dns.get_managed_zone", {"zone": "example"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == DNS + "/example"
        assert got["managed_zone"]["name_servers"]

    @patch("adapter.requests.Session.request")
    def test_list_record_sets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "rrsets": [
                    {
                        "name": "www.example.com.",
                        "type": "A",
                        "ttl": 300,
                        "rrdatas": ["1.2.3.4"],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.dns.list_record_sets",
            {"zone": "example", "name": "www.example.com.", "type": "A"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == DNS + "/example/rrsets"
        assert kwargs["params"] == {"name": "www.example.com.", "type": "A"}
        assert result["record_sets"][0]["rrdatas"] == ["1.2.3.4"]

    @patch("adapter.requests.Session.request")
    def test_create_record_set_adds_trailing_dot(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "api.example.com.", "type": "CNAME", "ttl": 60}
        )
        self.adapter.execute(
            "gcp.dns.create_record_set",
            {
                "zone": "example",
                "name": "api.example.com",
                "type": "CNAME",
                "ttl": 60,
                "rrdatas": ["ghs.googlehosted.com."],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", DNS + "/example/rrsets")
        assert kwargs["json"] == {
            "name": "api.example.com.",
            "type": "CNAME",
            "ttl": 60,
            "rrdatas": ["ghs.googlehosted.com."],
        }

    def test_create_record_set_requires_values(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.dns.create_record_set",
                {"zone": "example", "name": "a.example.com.", "type": "A"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_record_set(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "gcp.dns.delete_record_set",
            {"zone": "example", "name": "www.example.com.", "type": "A"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (
            "DELETE",
            DNS + "/example/rrsets/www.example.com./A",
        )
        assert result["status"] == "deleted"


# --- Cloud Billing ---


class TestBilling:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_accounts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "billingAccounts": [
                    {
                        "name": "billingAccounts/0123-4567-89AB",
                        "displayName": "Main",
                        "open": True,
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.billing.list_accounts", {"filter": "open=true"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == "https://cloudbilling.googleapis.com/v1/billingAccounts"
        assert kwargs["params"] == {"filter": "open=true"}
        assert result["billing_accounts"][0]["account_id"] == "0123-4567-89AB"

    @patch("adapter.requests.Session.request")
    def test_get_project_billing_info(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projectId": "my-project",
                "billingAccountName": "billingAccounts/0123-4567-89AB",
                "billingEnabled": True,
            },
        )
        result = self.adapter.execute("gcp.billing.get_project_billing_info", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/v1/projects/my-project/billingInfo")
        assert result["billing_enabled"] is True


# --- Cloud Storage: IAM, retention, notifications, ACLs, HMAC keys ---

GCS = "https://storage.googleapis.com/storage/v1"


class TestStorageAccess:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_set_bucket_iam_policy(self, mock_request):
        bindings = [{"role": "roles/storage.objectViewer", "members": ["allUsers"]}]
        mock_request.return_value = MockResponse(
            200, {"bindings": bindings, "etag": "e2", "version": 3}
        )
        result = self.adapter.execute(
            "gcp.storage.set_bucket_iam_policy",
            {"bucket": "alpha", "bindings": bindings, "etag": "e1"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", GCS + "/b/alpha/iam")
        assert kwargs["json"] == {"bindings": bindings, "version": 3, "etag": "e1"}
        assert result["etag"] == "e2"

    def test_set_bucket_iam_policy_requires_bindings(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.set_bucket_iam_policy", {"bucket": "alpha"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_test_bucket_iam_permissions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"permissions": ["storage.objects.get"]}
        )
        result = self.adapter.execute(
            "gcp.storage.test_bucket_iam_permissions",
            {
                "bucket": "alpha",
                "permissions": ["storage.objects.get", "storage.objects.delete"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("GET", GCS + "/b/alpha/iam/testPermissions")
        assert kwargs["params"]["permissions"] == [
            "storage.objects.get",
            "storage.objects.delete",
        ]
        assert result["missing"] == ["storage.objects.delete"]

    @patch("adapter.requests.Session.request")
    def test_lock_retention_policy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "alpha",
                "metageneration": "8",
                "retentionPolicy": {"isLocked": True},
            },
        )
        result = self.adapter.execute(
            "gcp.storage.lock_retention_policy",
            {"bucket": "alpha", "metageneration": "7"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GCS + "/b/alpha/lockRetentionPolicy")
        assert kwargs["params"] == {"ifMetagenerationMatch": "7"}
        assert result["bucket"]["retention_policy"] == {"isLocked": True}
        assert result["bucket"]["metageneration"] == "8"

    def test_lock_retention_policy_requires_metageneration(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.lock_retention_policy", {"bucket": "alpha"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_notification_expands_topic(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "5",
                "topic": "//pubsub.googleapis.com/projects/my-project/topics/uploads",
                "event_types": ["OBJECT_FINALIZE"],
                "payload_format": "JSON_API_V1",
            },
        )
        result = self.adapter.execute(
            "gcp.storage.create_notification",
            {
                "bucket": "alpha",
                "topic": "uploads",
                "event_types": ["OBJECT_FINALIZE"],
                "object_name_prefix": "in/",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GCS + "/b/alpha/notificationConfigs")
        assert kwargs["json"] == {
            "topic": "//pubsub.googleapis.com/projects/my-project/topics/uploads",
            "payload_format": "JSON_API_V1",
            "event_types": ["OBJECT_FINALIZE"],
            "object_name_prefix": "in/",
        }
        assert result["notification"]["id"] == "5"

    @patch("adapter.requests.Session.request")
    def test_get_and_delete_notification(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "5", "topic": "t"})
        got = self.adapter.execute(
            "gcp.storage.get_notification",
            {"bucket": "alpha", "notification_id": "5"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == GCS + "/b/alpha/notificationConfigs/5"
        assert got["notification"]["topic"] == "t"
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.storage.delete_notification",
            {"bucket": "alpha", "notification_id": "5"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GCS + "/b/alpha/notificationConfigs/5")

    @pytest.mark.parametrize(
        "kind,params,path",
        [
            ("bucket", {}, "/b/alpha/acl"),
            ("default_object", {}, "/b/alpha/defaultObjectAcl"),
            ("object", {"object": "a/b.txt"}, "/b/alpha/o/a%2Fb.txt/acl"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_acl_list_grant_revoke(self, mock_request, kind, params, path):
        base = {"bucket": "alpha", **params}
        mock_request.return_value = MockResponse(
            200, {"items": [{"entity": "allUsers", "role": "READER", "etag": "x"}]}
        )
        listed = self.adapter.execute(f"gcp.storage.list_{kind}_acl", base, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", GCS + path)
        assert listed["acl"][0] == {
            "entity": "allUsers",
            "role": "READER",
            "email": None,
            "domain": None,
            "entity_id": None,
            "project_team": None,
        }
        mock_request.return_value = MockResponse(
            200, {"entity": "user-ana@example.com", "role": "OWNER"}
        )
        granted = self.adapter.execute(
            f"gcp.storage.grant_{kind}_acl",
            {**base, "entity": "user-ana@example.com", "role": "OWNER"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GCS + path)
        assert kwargs["json"] == {"entity": "user-ana@example.com", "role": "OWNER"}
        assert granted["acl"]["role"] == "OWNER"
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            f"gcp.storage.revoke_{kind}_acl",
            {**base, "entity": "user-ana@example.com"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GCS + path + "/user-ana@example.com")

    def test_object_acl_requires_object(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.list_object_acl", {"bucket": "alpha"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_hmac_keys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "accessId": "GOOG1EXAMPLE",
                        "serviceAccountEmail": "bot@x.iam.gserviceaccount.com",
                        "state": "ACTIVE",
                        "secret": "should-not-appear",
                    }
                ],
                "nextPageToken": "n",
            },
        )
        result = self.adapter.execute(
            "gcp.storage.list_hmac_keys",
            {"service_account_email": "bot@x.iam.gserviceaccount.com", "page_size": 5},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == GCS + "/projects/my-project/hmacKeys"
        assert kwargs["params"] == {
            "maxResults": 5,
            "serviceAccountEmail": "bot@x.iam.gserviceaccount.com",
        }
        assert result["hmac_keys"][0]["access_id"] == "GOOG1EXAMPLE"
        assert "should-not-appear" not in str(result)
        assert result["next_page_token"] == "n"

    @patch("adapter.requests.Session.request")
    def test_get_update_delete_hmac_key(self, mock_request):
        path = GCS + "/projects/my-project/hmacKeys/GOOG1EXAMPLE"
        mock_request.return_value = MockResponse(
            200, {"accessId": "GOOG1EXAMPLE", "state": "ACTIVE", "etag": "e"}
        )
        got = self.adapter.execute(
            "gcp.storage.get_hmac_key", {"access_id": "GOOG1EXAMPLE"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", path)
        assert got["hmac_key"]["state"] == "ACTIVE"
        mock_request.return_value = MockResponse(
            200, {"accessId": "GOOG1EXAMPLE", "state": "INACTIVE"}
        )
        updated = self.adapter.execute(
            "gcp.storage.update_hmac_key",
            {"access_id": "GOOG1EXAMPLE", "state": "INACTIVE", "etag": "e"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", path)
        assert kwargs["json"] == {"state": "INACTIVE", "etag": "e"}
        assert updated["hmac_key"]["state"] == "INACTIVE"
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.storage.delete_hmac_key", {"access_id": "GOOG1EXAMPLE"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", path)

    def test_update_hmac_key_rejects_bad_state(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.storage.update_hmac_key",
                {"access_id": "GOOG1EXAMPLE", "state": "DELETED"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Compute: provisioning, templates, groups, load balancing ---

GCE = "https://compute.googleapis.com/compute/v1/projects/my-project"
OP = {"name": "op-9", "status": "RUNNING"}


class TestComputeProvisioning:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_instance_builds_body(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        result = self.adapter.execute(
            "gcp.compute.create_instance",
            {
                "zone": "us-central1-a",
                "name": "vm-2",
                "machine_type": "e2-small",
                "source_image": "projects/debian-cloud/global/images/family/debian-12",
                "disk_size_gb": 20,
                "disk_type": "pd-ssd",
                "subnetwork": "apps",
                "tags": ["web"],
                "metadata": {"startup-script": "echo hi"},
                "spot": True,
                "request_id": "11111111-2222-3333-4444-555555555555",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            GCE + "/zones/us-central1-a/instances",
        )
        assert kwargs["params"] == {"requestId": "11111111-2222-3333-4444-555555555555"}
        body = kwargs["json"]
        assert body["machineType"] == "zones/us-central1-a/machineTypes/e2-small"
        assert body["disks"][0]["initializeParams"] == {
            "sourceImage": "projects/debian-cloud/global/images/family/debian-12",
            "diskSizeGb": "20",
            "diskType": "zones/us-central1-a/diskTypes/pd-ssd",
        }
        nic = body["networkInterfaces"][0]
        assert nic["network"] == "projects/my-project/global/networks/default"
        assert nic["subnetwork"] == (
            "projects/my-project/regions/us-central1/subnetworks/apps"
        )
        assert nic["accessConfigs"][0]["type"] == "ONE_TO_ONE_NAT"
        assert body["tags"] == {"items": ["web"]}
        assert body["metadata"] == {
            "items": [{"key": "startup-script", "value": "echo hi"}]
        }
        assert body["scheduling"]["provisioningModel"] == "SPOT"
        assert result["operation"] == "op-9"

    @patch("adapter.requests.Session.request")
    def test_create_instance_generates_request_id(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.create_instance",
            {
                "zone": "us-central1-a",
                "name": "vm-2",
                "machine_type": "e2-small",
                "source_image": "img",
                "external_ip": False,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert len(kwargs["params"]["requestId"]) == 36
        assert "accessConfigs" not in kwargs["json"]["networkInterfaces"][0]

    @patch("adapter.requests.Session.request")
    def test_create_instance_keeps_shared_vpc_host(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.create_instance",
            {
                "zone": "us-central1-a",
                "name": "vm-2",
                "machine_type": "e2-small",
                "source_image": "img",
                "network": "projects/host-proj/global/networks/shared-vpc",
                "subnetwork": "https://www.googleapis.com/compute/v1/projects/host-proj"
                "/regions/us-central1/subnetworks/apps",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == GCE + "/zones/us-central1-a/instances"
        nic = kwargs["json"]["networkInterfaces"][0]
        assert nic["network"] == "projects/host-proj/global/networks/shared-vpc"
        assert nic["subnetwork"] == (
            "projects/host-proj/regions/us-central1/subnetworks/apps"
        )

    def test_create_instance_rejects_malformed_network(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.create_instance",
                {
                    "zone": "us-central1-a",
                    "name": "vm-2",
                    "machine_type": "e2-small",
                    "source_image": "img",
                    "network": "projects/host-proj/global/subnetworks/apps",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_instance_requires_image(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.create_instance",
                {"zone": "us-central1-a", "name": "vm", "machine_type": "e2-small"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_set_metadata_merges_with_fingerprint(self, mock_request):
        mock_request.side_effect = [
            MockResponse(
                200,
                {
                    "metadata": {
                        "fingerprint": "fp1",
                        "items": [
                            {"key": "a", "value": "1"},
                            {"key": "b", "value": "2"},
                        ],
                    }
                },
            ),
            MockResponse(200, OP),
        ]
        self.adapter.execute(
            "gcp.compute.set_instance_metadata",
            {**ZI, "metadata": {"b": None, "c": "3"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://compute.googleapis.com" + INSTANCE_PATH + "/setMetadata",
        )
        assert kwargs["json"] == {
            "fingerprint": "fp1",
            "items": [{"key": "a", "value": "1"}, {"key": "c", "value": "3"}],
        }

    @patch("adapter.requests.Session.request")
    def test_set_tags_uses_fingerprint(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, {"tags": {"fingerprint": "tfp", "items": ["old"]}}),
            MockResponse(200, OP),
        ]
        self.adapter.execute(
            "gcp.compute.set_instance_tags", {**ZI, "tags": ["web", "ssh"]}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith(INSTANCE_PATH + "/setTags")
        assert kwargs["json"] == {"items": ["web", "ssh"], "fingerprint": "tfp"}

    @patch("adapter.requests.Session.request")
    def test_attach_and_detach_disk(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.attach_disk",
            {**ZI, "disk": "data-1", "device_name": "data", "mode": "READ_ONLY"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith(INSTANCE_PATH + "/attachDisk")
        assert kwargs["json"] == {
            "source": "projects/my-project/zones/us-central1-a/disks/data-1",
            "mode": "READ_ONLY",
            "autoDelete": False,
            "deviceName": "data",
        }
        self.adapter.execute(
            "gcp.compute.detach_disk", {**ZI, "device_name": "data"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith(INSTANCE_PATH + "/detachDisk")
        assert kwargs["params"] == {"deviceName": "data"}

    @patch("adapter.requests.Session.request")
    def test_create_disk_from_snapshot(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.create_disk",
            {
                "zone": "us-central1-a",
                "disk": "restored",
                "size_gb": 50,
                "type": "pd-balanced",
                "source_snapshot": "snap-1",
                "request_id": "rid",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GCE + "/zones/us-central1-a/disks")
        assert kwargs["params"] == {"requestId": "rid"}
        assert kwargs["json"] == {
            "name": "restored",
            "sizeGb": "50",
            "type": "zones/us-central1-a/diskTypes/pd-balanced",
            "sourceSnapshot": "projects/my-project/global/snapshots/snap-1",
        }

    @patch("adapter.requests.Session.request")
    def test_instance_templates(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "web-v1",
                        "properties": {
                            "machineType": "e2-small",
                            "disks": [{"initializeParams": {"sourceImage": "img"}}],
                            "tags": {"items": ["web"]},
                        },
                    }
                ]
            },
        )
        listed = self.adapter.execute("gcp.compute.list_instance_templates", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/instanceTemplates"
        template = listed["instance_templates"][0]
        assert template["source_images"] == ["img"]
        assert template["tags"] == ["web"]
        mock_request.return_value = MockResponse(200, {"name": "web-v1"})
        self.adapter.execute(
            "gcp.compute.get_instance_template", {"template": "web-v1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", GCE + "/global/instanceTemplates/web-v1")
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.delete_instance_template", {"template": "web-v1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_instance_group_managers(self, mock_request):
        mig = GCE + "/zones/us-central1-a/instanceGroupManagers"
        mock_request.return_value = MockResponse(
            200,
            {"items": [{"name": "web", "targetSize": 3, "status": {"isStable": True}}]},
        )
        listed = self.adapter.execute(
            "gcp.compute.list_instance_group_managers",
            {"zone": "us-central1-a"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == mig
        assert listed["instance_group_managers"][0]["is_stable"] is True
        mock_request.return_value = MockResponse(200, {"name": "web", "targetSize": 3})
        got = self.adapter.execute(
            "gcp.compute.get_instance_group_manager",
            {"zone": "us-central1-a", "group": "web"},
            CREDS,
        )
        assert got["instance_group_manager"]["target_size"] == 3
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.resize_instance_group_manager",
            {"zone": "us-central1-a", "group": "web", "size": 5},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", mig + "/web/resize")
        assert kwargs["params"] == {"size": 5}
        mock_request.return_value = MockResponse(
            200,
            {
                "managedInstances": [
                    {
                        "instance": "i1",
                        "instanceStatus": "RUNNING",
                        "currentAction": "NONE",
                    }
                ]
            },
        )
        managed = self.adapter.execute(
            "gcp.compute.list_managed_instances",
            {"zone": "us-central1-a", "group": "web"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", mig + "/web/listManagedInstances")
        assert managed["managed_instances"][0]["instance_status"] == "RUNNING"

    def test_resize_requires_size(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.resize_instance_group_manager",
                {"zone": "us-central1-a", "group": "web"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_backend_services_drop_iap_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "web-be",
                        "protocol": "HTTPS",
                        "backends": [{"group": "g", "balancingMode": "UTILIZATION"}],
                        "iap": {"enabled": True, "oauth2ClientSecret": "TOPSECRET"},
                    }
                ]
            },
        )
        listed = self.adapter.execute("gcp.compute.list_backend_services", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/backendServices"
        assert listed["backend_services"][0]["iap_enabled"] is True
        assert "TOPSECRET" not in str(listed)
        mock_request.return_value = MockResponse(200, {"name": "web-be"})
        self.adapter.execute(
            "gcp.compute.get_backend_service", {"backend_service": "web-be"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/backendServices/web-be"

    @patch("adapter.requests.Session.request")
    def test_forwarding_rules_regional_and_global(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "fr", "IPAddress": "1.2.3.4", "portRange": "443"}]}
        )
        result = self.adapter.execute("gcp.compute.list_forwarding_rules", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/forwardingRules"
        assert result["forwarding_rules"][0]["ip_address"] == "1.2.3.4"
        self.adapter.execute(
            "gcp.compute.list_forwarding_rules", {"region": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/regions/us-central1/forwardingRules"

    @patch("adapter.requests.Session.request")
    def test_routers_and_status(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "nat-router",
                        "bgpPeers": [{"name": "peer", "md5AuthenticationKeyName": "k"}],
                        "md5AuthenticationKeys": [{"name": "k", "key": "SECRETKEY"}],
                        "nats": [{"name": "nat", "natIpAllocateOption": "AUTO_ONLY"}],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.compute.list_routers", {"region": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/regions/us-central1/routers"
        assert result["routers"][0]["bgp_peers"] == ["peer"]
        assert "SECRETKEY" not in str(result)
        mock_request.return_value = MockResponse(
            200,
            {"result": {"bgpPeerStatus": [{"name": "peer", "status": "UP"}]}},
        )
        status = self.adapter.execute(
            "gcp.compute.get_router_status",
            {"region": "us-central1", "router": "nat-router"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (
            args[1] == GCE + "/regions/us-central1/routers/nat-router/getRouterStatus"
        )
        assert status["bgp_peer_status"][0]["status"] == "UP"

    @patch("adapter.requests.Session.request")
    def test_routes(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "r1", "destRange": "0.0.0.0/0", "priority": 1000}]}
        )
        result = self.adapter.execute("gcp.compute.list_routes", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/routes"
        assert result["routes"][0]["dest_range"] == "0.0.0.0/0"
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute("gcp.compute.delete_route", {"route": "r1"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GCE + "/global/routes/r1")

    @patch("adapter.requests.Session.request")
    def test_ssl_certificates_drop_key_material(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "cert",
                        "type": "MANAGED",
                        "certificate": "-----BEGIN CERTIFICATE-----",
                        "privateKey": "-----BEGIN PRIVATE KEY-----",
                        "managed": {"domains": ["a.example.com"], "status": "ACTIVE"},
                    }
                ]
            },
        )
        result = self.adapter.execute("gcp.compute.list_ssl_certificates", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/sslCertificates"
        assert result["ssl_certificates"][0]["managed_domains"] == ["a.example.com"]
        assert "BEGIN" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_health_checks(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "hc", "type": "HTTP", "checkIntervalSec": 5}]}
        )
        result = self.adapter.execute("gcp.compute.list_health_checks", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GCE + "/global/healthChecks"
        assert result["health_checks"][0]["check_interval_sec"] == 5

    @patch("adapter.requests.Session.request")
    def test_create_and_delete_network(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.create_network", {"name": "vpc-a", "mtu": 1500}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GCE + "/global/networks")
        assert kwargs["json"] == {
            "name": "vpc-a",
            "autoCreateSubnetworks": False,
            "routingConfig": {"routingMode": "REGIONAL"},
            "mtu": 1500,
        }
        self.adapter.execute("gcp.compute.delete_network", {"network": "vpc-a"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GCE + "/global/networks/vpc-a")

    @patch("adapter.requests.Session.request")
    def test_reserve_and_release_address(self, mock_request):
        mock_request.return_value = MockResponse(200, OP)
        self.adapter.execute(
            "gcp.compute.reserve_address",
            {
                "region": "us-central1",
                "name": "int-ip",
                "address_type": "INTERNAL",
                "subnetwork": "apps",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GCE + "/regions/us-central1/addresses")
        assert kwargs["json"] == {
            "name": "int-ip",
            "addressType": "INTERNAL",
            "subnetwork": "projects/my-project/regions/us-central1/subnetworks/apps",
        }
        self.adapter.execute(
            "gcp.compute.release_address", {"address_name": "lb-ip"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GCE + "/global/addresses/lb-ip")

    def test_reserve_internal_without_region_fails(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.compute.reserve_address",
                {"name": "x", "subnetwork": "apps"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Cloud Functions and Cloud Run: create and update ---

FN = (
    "https://cloudfunctions.googleapis.com/v2/projects/my-project/locations/us-central1"
)
LRO = {"name": "operations/op-1", "done": False}


class TestServerlessDeploy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_function_pubsub_trigger(self, mock_request):
        mock_request.return_value = MockResponse(200, LRO)
        result = self.adapter.execute(
            "gcp.functions.create",
            {
                "location": "us-central1",
                "name": "hello",
                "runtime": "python312",
                "entry_point": "main",
                "source_bucket": "src",
                "source_object": "hello.zip",
                "memory": "512M",
                "max_instances": 3,
                "trigger_topic": "events",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", FN + "/functions")
        assert kwargs["params"] == {"functionId": "hello"}
        body = kwargs["json"]
        assert body["buildConfig"] == {
            "runtime": "python312",
            "entryPoint": "main",
            "source": {"storageSource": {"bucket": "src", "object": "hello.zip"}},
        }
        assert body["serviceConfig"] == {
            "availableMemory": "512M",
            "maxInstanceCount": 3,
        }
        assert body["environment"] == "GEN_2"
        assert (
            body["eventTrigger"]["pubsubTopic"] == "projects/my-project/topics/events"
        )
        assert result == {
            "status": "accepted",
            "operation": "operations/op-1",
            "done": False,
            "error": None,
        }

    def test_create_function_requires_source(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.functions.create",
                {
                    "location": "us-central1",
                    "name": "hello",
                    "runtime": "python312",
                    "entry_point": "main",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_function_mask(self, mock_request):
        mock_request.return_value = MockResponse(200, LRO)
        self.adapter.execute(
            "gcp.functions.update",
            {
                "location": "us-central1",
                "name": "hello",
                "timeout_seconds": 120,
                "environment_variables": {"MODE": "prod"},
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", FN + "/functions/hello")
        assert kwargs["params"] == {
            "updateMask": "serviceConfig.timeoutSeconds,"
            "serviceConfig.environmentVariables"
        }
        assert kwargs["json"] == {
            "serviceConfig": {
                "timeoutSeconds": 120,
                "environmentVariables": {"MODE": "prod"},
            }
        }

    def test_update_function_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.functions.update",
                {"location": "us-central1", "name": "hello"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_service(self, mock_request):
        mock_request.return_value = MockResponse(200, LRO)
        self.adapter.execute(
            "gcp.run.create_service",
            {
                "location": "us-central1",
                "name": "api",
                "image": "us-docker.pkg.dev/p/r/api:1",
                "env": {"MODE": "prod"},
                "memory": "1Gi",
                "max_instances": 4,
                "ingress": "INGRESS_TRAFFIC_ALL",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", RUN_BASE + "/services")
        assert kwargs["params"] == {"serviceId": "api"}
        assert kwargs["json"] == {
            "template": {
                "containers": [
                    {
                        "image": "us-docker.pkg.dev/p/r/api:1",
                        "env": [{"name": "MODE", "value": "prod"}],
                        "resources": {"limits": {"memory": "1Gi"}},
                    }
                ],
                "scaling": {"maxInstanceCount": 4},
            },
            "ingress": "INGRESS_TRAFFIC_ALL",
        }

    @patch("adapter.requests.Session.request")
    def test_update_service_read_modify_write(self, mock_request):
        current = {
            "name": "projects/my-project/locations/us-central1/services/api",
            "etag": "e1",
            "template": {
                "containers": [
                    {
                        "image": "img:1",
                        "env": [
                            {"name": "KEEP", "value": "1"},
                            {"name": "DROP", "value": "2"},
                        ],
                    }
                ]
            },
        }
        mock_request.side_effect = [MockResponse(200, current), MockResponse(200, LRO)]
        self.adapter.execute(
            "gcp.run.update_service",
            {
                "location": "us-central1",
                "name": "api",
                "image": "img:2",
                "env": {"DROP": None, "NEW": "3"},
                "send_all_traffic_to_latest": True,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", RUN_BASE + "/services/api")
        body = kwargs["json"]
        assert body["etag"] == "e1"
        container = body["template"]["containers"][0]
        assert container["image"] == "img:2"
        assert container["env"] == [
            {"name": "KEEP", "value": "1"},
            {"name": "NEW", "value": "3"},
        ]
        assert body["traffic"][0]["percent"] == 100

    @patch("adapter.requests.Session.request")
    def test_update_service_needs_a_field(self, mock_request):
        mock_request.return_value = MockResponse(200, {"template": {}})
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.run.update_service",
                {"location": "us-central1", "name": "api"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_service_iam_policy(self, mock_request):
        bindings = [{"role": "roles/run.invoker", "members": ["allUsers"]}]
        mock_request.return_value = MockResponse(
            200, {"bindings": bindings, "etag": "BwX"}
        )
        got = self.adapter.execute(
            "gcp.run.get_service_iam_policy",
            {"location": "us-central1", "name": "api"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("GET", RUN_BASE + "/services/api:getIamPolicy")
        assert kwargs["params"] == {"options.requestedPolicyVersion": 3}
        assert got["bindings"] == bindings
        self.adapter.execute(
            "gcp.run.set_service_iam_policy",
            {
                "location": "us-central1",
                "name": "api",
                "bindings": bindings,
                "etag": "BwX",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", RUN_BASE + "/services/api:setIamPolicy")
        assert kwargs["json"] == {
            "policy": {"bindings": bindings, "version": 3, "etag": "BwX"}
        }

    @patch("adapter.requests.Session.request")
    def test_create_job(self, mock_request):
        mock_request.return_value = MockResponse(200, LRO)
        self.adapter.execute(
            "gcp.run.create_job",
            {
                "location": "us-central1",
                "job": "nightly",
                "image": "img:1",
                "args": ["--full"],
                "task_count": 4,
                "max_retries": 1,
                "timeout_seconds": 600,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", RUN_BASE + "/jobs")
        assert kwargs["params"] == {"jobId": "nightly"}
        assert kwargs["json"] == {
            "template": {
                "template": {
                    "containers": [{"image": "img:1", "args": ["--full"]}],
                    "maxRetries": 1,
                    "timeout": "600s",
                },
                "taskCount": 4,
            }
        }

    @patch("adapter.requests.Session.request")
    def test_update_job(self, mock_request):
        current = {
            "name": "nightly",
            "template": {"template": {"containers": [{"image": "img:1"}]}},
        }
        mock_request.side_effect = [MockResponse(200, current), MockResponse(200, LRO)]
        self.adapter.execute(
            "gcp.run.update_job",
            {"location": "us-central1", "job": "nightly", "parallelism": 2},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", RUN_BASE + "/jobs/nightly")
        assert kwargs["json"]["template"]["parallelism"] == 2
        assert kwargs["json"]["template"]["template"]["containers"][0]["image"] == (
            "img:1"
        )


# --- Cloud Logging: sink writes, exclusions, metrics, log buckets ---

LOGGING = "https://logging.googleapis.com/v2/projects/my-project"


class TestLoggingConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_sink(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "errors",
                "destination": "storage.googleapis.com/logs",
                "writerIdentity": "serviceAccount:p-123@gcp-sa-logging.iam",
            },
        )
        result = self.adapter.execute(
            "gcp.logging.create_sink",
            {
                "sink": "errors",
                "destination": "storage.googleapis.com/logs",
                "filter": "severity>=ERROR",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", LOGGING + "/sinks")
        assert kwargs["params"] == {"uniqueWriterIdentity": True}
        assert kwargs["json"] == {
            "destination": "storage.googleapis.com/logs",
            "filter": "severity>=ERROR",
            "name": "errors",
        }
        assert result["sink"]["writer_identity"].startswith("serviceAccount:")

    @patch("adapter.requests.Session.request")
    def test_update_sink_mask(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "errors"})
        self.adapter.execute(
            "gcp.logging.update_sink", {"sink": "errors", "disabled": True}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", LOGGING + "/sinks/errors")
        assert kwargs["params"]["updateMask"] == "disabled"
        assert kwargs["json"] == {"disabled": True}

    def test_update_sink_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.logging.update_sink", {"sink": "errors"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_exclusions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"exclusions": [{"name": "noisy", "filter": "severity<INFO"}]}
        )
        listed = self.adapter.execute("gcp.logging.list_exclusions", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == LOGGING + "/exclusions"
        assert listed["exclusions"][0]["filter"] == "severity<INFO"
        mock_request.return_value = MockResponse(200, {"name": "noisy"})
        self.adapter.execute(
            "gcp.logging.create_exclusion",
            {"exclusion": "noisy", "filter": "severity<INFO"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", LOGGING + "/exclusions")
        assert kwargs["json"] == {"filter": "severity<INFO", "name": "noisy"}
        self.adapter.execute(
            "gcp.logging.update_exclusion",
            {"exclusion": "noisy", "description": "debug spam"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", LOGGING + "/exclusions/noisy")
        assert kwargs["params"] == {"updateMask": "description"}
        self.adapter.execute("gcp.logging.get_exclusion", {"exclusion": "noisy"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", LOGGING + "/exclusions/noisy")
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.logging.delete_exclusion", {"exclusion": "noisy"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", LOGGING + "/exclusions/noisy")

    @patch("adapter.requests.Session.request")
    def test_metrics(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "errors",
                "filter": "severity>=ERROR",
                "metricDescriptor": {"metricKind": "DELTA", "valueType": "INT64"},
            },
        )
        got = self.adapter.execute(
            "gcp.logging.get_metric", {"metric": "errors"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == LOGGING + "/metrics/errors"
        assert got["metric"]["metric_kind"] == "DELTA"
        self.adapter.execute(
            "gcp.logging.create_metric",
            {"metric": "errors", "filter": "severity>=ERROR"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", LOGGING + "/metrics")
        assert kwargs["json"] == {"name": "errors", "filter": "severity>=ERROR"}
        self.adapter.execute(
            "gcp.logging.update_metric",
            {"metric": "errors", "filter": "severity>=CRITICAL"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", LOGGING + "/metrics/errors")
        assert kwargs["json"]["filter"] == "severity>=CRITICAL"
        assert kwargs["json"]["metricDescriptor"]["valueType"] == "INT64"
        self.adapter.execute("gcp.logging.delete_metric", {"metric": "errors"}, CREDS)
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_log_buckets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "buckets": [
                    {
                        "name": "projects/p/locations/global/buckets/_Default",
                        "retentionDays": 30,
                        "locked": False,
                    }
                ]
            },
        )
        listed = self.adapter.execute("gcp.logging.list_log_buckets", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == LOGGING + "/locations/-/buckets"
        assert listed["log_buckets"][0]["retention_days"] == 30
        base = LOGGING + "/locations/global/buckets"
        mock_request.return_value = MockResponse(200, {"name": "audit"})
        self.adapter.execute(
            "gcp.logging.create_log_bucket",
            {"log_bucket": "audit", "retention_days": 400},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", base)
        assert kwargs["params"] == {"bucketId": "audit"}
        assert kwargs["json"] == {"retentionDays": 400}
        self.adapter.execute(
            "gcp.logging.update_log_bucket",
            {"log_bucket": "audit", "location": "us-central1", "description": "x"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "PATCH",
            LOGGING + "/locations/us-central1/buckets/audit",
        )
        assert kwargs["params"] == {"updateMask": "description"}
        self.adapter.execute(
            "gcp.logging.get_log_bucket", {"log_bucket": "audit"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", base + "/audit")
        self.adapter.execute(
            "gcp.logging.delete_log_bucket", {"log_bucket": "audit"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", base + "/audit")
        mock_request.return_value = MockResponse(
            200, {"views": [{"name": "_AllLogs", "filter": ""}]}
        )
        views = self.adapter.execute(
            "gcp.logging.list_log_views", {"log_bucket": "_Default"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == base + "/_Default/views"
        assert views["views"][0]["name"] == "_AllLogs"


# --- Resource Manager: project writes, IAM, folders, tags, liens ---


class TestResourceManagerWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_and_move_project(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/cp.1"})
        result = self.adapter.execute(
            "gcp.projects.create",
            {
                "new_project_id": "new-proj-1",
                "display_name": "New",
                "parent": "folders/123",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/projects")
        assert kwargs["json"] == {
            "projectId": "new-proj-1",
            "displayName": "New",
            "parent": "folders/123",
        }
        assert result["operation"] == "operations/cp.1"
        self.adapter.execute(
            "gcp.projects.move", {"destination_parent": "organizations/9"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/projects/my-project:move")
        assert kwargs["json"] == {"destinationParent": "organizations/9"}

    def test_parent_is_validated(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.projects.move", {"destination_parent": "evil/../x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_set_iam_policy_requires_etag(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.projects.set_iam_policy", {"bindings": []}, CREDS)
        assert exc.value.code == BAD_REQUEST
        mock_request.return_value = MockResponse(200, {"bindings": [], "etag": "e2"})
        result = self.adapter.execute(
            "gcp.projects.set_iam_policy", {"bindings": [], "etag": "e1"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/projects/my-project:setIamPolicy")
        assert kwargs["json"] == {
            "policy": {"bindings": [], "etag": "e1", "version": 3}
        }
        assert result["etag"] == "e2"

    @patch("adapter.requests.Session.request")
    def test_add_iam_binding_appends_member(self, mock_request):
        mock_request.side_effect = [
            MockResponse(
                200,
                {
                    "etag": "e1",
                    "version": 1,
                    "bindings": [{"role": "roles/viewer", "members": ["user:a@x.com"]}],
                },
            ),
            MockResponse(200, {"etag": "e2"}),
        ]
        result = self.adapter.execute(
            "gcp.projects.add_iam_binding",
            {"role": "roles/viewer", "member": "user:b@x.com"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == CRM + "/projects/my-project:setIamPolicy"
        assert kwargs["json"]["policy"]["etag"] == "e1"
        assert kwargs["json"]["policy"]["bindings"] == [
            {"role": "roles/viewer", "members": ["user:a@x.com", "user:b@x.com"]}
        ]
        assert result["status"] == "added"

    @patch("adapter.requests.Session.request")
    def test_add_iam_binding_noop_when_present(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"etag": "e1", "bindings": [{"role": "roles/viewer", "members": ["u"]}]},
        )
        result = self.adapter.execute(
            "gcp.projects.add_iam_binding",
            {"role": "roles/viewer", "member": "u"},
            CREDS,
        )
        assert result == {"status": "unchanged", "etag": "e1"}
        assert mock_request.call_count == 1

    @patch("adapter.requests.Session.request")
    def test_remove_iam_binding_drops_empty_role(self, mock_request):
        mock_request.side_effect = [
            MockResponse(
                200,
                {
                    "etag": "e1",
                    "bindings": [
                        {"role": "roles/editor", "members": ["user:a@x.com"]},
                        {"role": "roles/viewer", "members": ["user:b@x.com"]},
                    ],
                },
            ),
            MockResponse(200, {"etag": "e2"}),
        ]
        result = self.adapter.execute(
            "gcp.projects.remove_iam_binding",
            {"role": "roles/editor", "member": "user:a@x.com"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["policy"]["bindings"] == [
            {"role": "roles/viewer", "members": ["user:b@x.com"]}
        ]
        assert result["status"] == "removed"

    @patch("adapter.requests.Session.request")
    def test_liens(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"liens": [{"name": "liens/l1", "reason": "prod"}]}
        )
        listed = self.adapter.execute("gcp.projects.list_liens", {}, CREDS)
        args, kwargs = mock_request.call_args
        assert args[1] == CRM + "/liens"
        assert kwargs["params"] == {"parent": "projects/my-project"}
        assert listed["liens"][0]["reason"] == "prod"
        mock_request.return_value = MockResponse(200, {"name": "liens/l2"})
        self.adapter.execute("gcp.projects.create_lien", {"reason": "prod"}, CREDS)
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/liens")
        assert kwargs["json"]["restrictions"] == ["resourcemanager.projects.delete"]
        self.adapter.execute("gcp.projects.delete_lien", {"lien": "liens/l2"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", CRM + "/liens/l2")

    @patch("adapter.requests.Session.request")
    def test_folder_writes(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/f"})
        self.adapter.execute(
            "gcp.folders.create",
            {"display_name": "Team", "parent": "organizations/1"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/folders")
        assert kwargs["json"] == {"displayName": "Team", "parent": "organizations/1"}
        self.adapter.execute(
            "gcp.folders.update",
            {"folder_id": "folders/5", "display_name": "T2"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", CRM + "/folders/5")
        assert kwargs["params"] == {"updateMask": "displayName"}
        self.adapter.execute(
            "gcp.folders.move",
            {"folder_id": "5", "destination_parent": "folders/6"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == CRM + "/folders/5:move"
        self.adapter.execute("gcp.folders.delete", {"folder_id": "5"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", CRM + "/folders/5")
        self.adapter.execute("gcp.folders.undelete", {"folder_id": "5"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == CRM + "/folders/5:undelete"

    @patch("adapter.requests.Session.request")
    def test_tag_keys_and_values(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"tagKeys": [{"name": "tagKeys/1", "shortName": "env"}]},
        )
        keys = self.adapter.execute(
            "gcp.tags.list_keys", {"parent": "organizations/9"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == CRM + "/tagKeys"
        assert kwargs["params"] == {"parent": "organizations/9"}
        assert keys["tag_keys"][0]["short_name"] == "env"
        self.adapter.execute("gcp.tags.list_keys", {}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"parent": "projects/my-project"}
        mock_request.return_value = MockResponse(200, {"name": "tagKeys/1"})
        self.adapter.execute("gcp.tags.get_key", {"tag_key": "tagKeys/1"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == CRM + "/tagKeys/1"
        mock_request.return_value = MockResponse(200, {"name": "operations/t"})
        self.adapter.execute("gcp.tags.create_key", {"short_name": "env"}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"parent": "projects/my-project", "shortName": "env"}
        self.adapter.execute("gcp.tags.delete_key", {"tag_key": "tagKeys/1"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", CRM + "/tagKeys/1")
        mock_request.return_value = MockResponse(
            200, {"tagValues": [{"name": "tagValues/7", "shortName": "prod"}]}
        )
        values = self.adapter.execute(
            "gcp.tags.list_values", {"tag_key": "tagKeys/1"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"parent": "tagKeys/1"}
        assert values["tag_values"][0]["short_name"] == "prod"
        mock_request.return_value = MockResponse(200, {"name": "operations/t"})
        self.adapter.execute(
            "gcp.tags.create_value",
            {"tag_key": "tagKeys/1", "short_name": "prod"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/tagValues")
        assert kwargs["json"] == {"parent": "tagKeys/1", "shortName": "prod"}
        self.adapter.execute(
            "gcp.tags.delete_value", {"tag_value": "tagValues/7"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", CRM + "/tagValues/7")

    @patch("adapter.requests.Session.request")
    def test_tag_bindings(self, mock_request):
        resource = "//cloudresourcemanager.googleapis.com/projects/123"
        mock_request.return_value = MockResponse(
            200,
            {
                "tagBindings": [
                    {
                        "name": "tagBindings/%2F%2Fcloudresourcemanager.googleapis.com"
                        "%2Fprojects%2F123/tagValues/7",
                        "parent": resource,
                        "tagValue": "tagValues/7",
                    }
                ]
            },
        )
        listed = self.adapter.execute(
            "gcp.tags.list_bindings", {"resource": resource}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"parent": resource}
        binding = listed["tag_bindings"][0]["name"]
        mock_request.return_value = MockResponse(200, {"name": "operations/b"})
        self.adapter.execute(
            "gcp.tags.create_binding", {"tag_value": "tagValues/7"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CRM + "/tagBindings")
        assert kwargs["json"] == {
            "parent": "//cloudresourcemanager.googleapis.com/projects/my-project",
            "tagValue": "tagValues/7",
        }
        self.adapter.execute("gcp.tags.delete_binding", {"binding": binding}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (
            "DELETE",
            CRM + "/tagBindings/%2F%2Fcloudresourcemanager.googleapis.com"
            "%2Fprojects%2F123/tagValues/7",
        )

    def test_tag_binding_resource_must_be_full_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.tags.list_bindings", {"resource": "projects/123"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- BigQuery: updates, copy/load/export jobs, routines, models ---


class TestBigQueryJobsAndObjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_dataset_and_table(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"datasetReference": {"datasetId": "ds"}, "description": "d"}
        )
        result = self.adapter.execute(
            "gcp.bigquery.update_dataset",
            {"dataset_id": "ds", "description": "d", "labels": {"t": "x"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", BQ + "/datasets/ds")
        assert kwargs["json"] == {"description": "d", "labels": {"t": "x"}}
        assert result["dataset"]["description"] == "d"
        mock_request.return_value = MockResponse(200, {"tableReference": {}})
        self.adapter.execute(
            "gcp.bigquery.update_table",
            {
                "dataset_id": "ds",
                "table_id": "t",
                "fields": [{"name": "id", "type": "INT64", "mode": "REQUIRED"}],
                "expiration_ms": 1900000000000,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", BQ + "/datasets/ds/tables/t")
        assert kwargs["json"] == {
            "expirationTime": "1900000000000",
            "schema": {"fields": [{"name": "id", "type": "INT64", "mode": "REQUIRED"}]},
        }

    def test_update_dataset_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.bigquery.update_dataset", {"dataset_id": "ds"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_copy_table_job(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "jobReference": {"jobId": "copy-1", "location": "US"},
                "status": {"state": "RUNNING"},
            },
        )
        result = self.adapter.execute(
            "gcp.bigquery.copy_table",
            {
                "source_dataset_id": "a",
                "source_table_id": "t",
                "destination_project_id": "other-proj",
                "destination_dataset_id": "b",
                "destination_table_id": "t2",
                "write_disposition": "WRITE_TRUNCATE",
                "job_id": "copy-1",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", BQ + "/jobs")
        assert kwargs["json"] == {
            "jobReference": {"projectId": "my-project", "jobId": "copy-1"},
            "configuration": {
                "copy": {
                    "sourceTable": {
                        "projectId": "my-project",
                        "datasetId": "a",
                        "tableId": "t",
                    },
                    "destinationTable": {
                        "projectId": "other-proj",
                        "datasetId": "b",
                        "tableId": "t2",
                    },
                    "writeDisposition": "WRITE_TRUNCATE",
                    "createDisposition": "CREATE_IF_NEEDED",
                }
            },
        }
        assert result["job"]["state"] == "RUNNING"

    @patch("adapter.requests.Session.request")
    def test_export_and_load_generate_job_id(self, mock_request):
        mock_request.return_value = MockResponse(200, {"jobReference": {"jobId": "j"}})
        self.adapter.execute(
            "gcp.bigquery.export_table",
            {
                "dataset_id": "a",
                "table_id": "t",
                "destination_uris": ["gs://b/out-*.json"],
                "format": "NEWLINE_DELIMITED_JSON",
                "compression": "GZIP",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["jobReference"]["jobId"].startswith("constellation_")
        assert kwargs["json"]["configuration"]["extract"] == {
            "sourceTable": {
                "projectId": "my-project",
                "datasetId": "a",
                "tableId": "t",
            },
            "destinationUris": ["gs://b/out-*.json"],
            "destinationFormat": "NEWLINE_DELIMITED_JSON",
            "compression": "GZIP",
        }
        self.adapter.execute(
            "gcp.bigquery.load_table",
            {
                "dataset_id": "a",
                "table_id": "t",
                "source_uris": ["gs://b/in.csv"],
                "skip_leading_rows": 1,
                "location": "EU",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["jobReference"]["location"] == "EU"
        load = kwargs["json"]["configuration"]["load"]
        assert load["sourceUris"] == ["gs://b/in.csv"]
        assert load["autodetect"] is True
        assert load["skipLeadingRows"] == 1
        assert load["writeDisposition"] == "WRITE_APPEND"

    def test_load_rejects_non_gcs_uri(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.bigquery.load_table",
                {"dataset_id": "a", "table_id": "t", "source_uris": ["http://x"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_job(self, mock_request):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.bigquery.delete_job", {"job_id": "j1", "location": "EU"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", BQ + "/jobs/j1/delete")
        assert kwargs["params"] == {"location": "EU"}

    @patch("adapter.requests.Session.request")
    def test_routines(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "routines": [
                    {
                        "routineReference": {"routineId": "fn", "datasetId": "a"},
                        "routineType": "SCALAR_FUNCTION",
                        "language": "SQL",
                    }
                ]
            },
        )
        listed = self.adapter.execute(
            "gcp.bigquery.list_routines", {"dataset_id": "a"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == BQ + "/datasets/a/routines"
        assert listed["routines"][0]["routine_type"] == "SCALAR_FUNCTION"
        mock_request.return_value = MockResponse(
            200, {"routineReference": {"routineId": "fn"}, "definitionBody": "x + 1"}
        )
        got = self.adapter.execute(
            "gcp.bigquery.get_routine", {"dataset_id": "a", "routine_id": "fn"}, CREDS
        )
        assert got["routine"]["definition_body"] == "x + 1"
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.bigquery.delete_routine",
            {"dataset_id": "a", "routine_id": "fn"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", BQ + "/datasets/a/routines/fn")

    @patch("adapter.requests.Session.request")
    def test_models(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "models": [
                    {
                        "modelReference": {"modelId": "m", "datasetId": "a"},
                        "modelType": "LINEAR_REGRESSION",
                    }
                ]
            },
        )
        listed = self.adapter.execute(
            "gcp.bigquery.list_models", {"dataset_id": "a", "page_size": 5}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BQ + "/datasets/a/models"
        assert kwargs["params"] == {"maxResults": 5}
        assert listed["models"][0]["model_type"] == "LINEAR_REGRESSION"
        self.adapter.execute(
            "gcp.bigquery.get_model", {"dataset_id": "a", "model_id": "m"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == BQ + "/datasets/a/models/m"
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "gcp.bigquery.delete_model", {"dataset_id": "a", "model_id": "m"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


# --- Pub/Sub: updates, ack deadlines, seek, snapshots, schemas ---


class TestPubSubAdvanced:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_topic(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/my-project/topics/t", "labels": {"a": "b"}}
        )
        result = self.adapter.execute(
            "gcp.pubsub.update_topic",
            {"topic": "t", "labels": {"a": "b"}, "message_retention_seconds": 3600},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", PUBSUB + "/topics/t")
        assert kwargs["json"] == {
            "topic": {"labels": {"a": "b"}, "messageRetentionDuration": "3600s"},
            "updateMask": "labels,messageRetentionDuration",
        }
        assert result["topic"]["labels"] == {"a": "b"}

    @patch("adapter.requests.Session.request")
    def test_list_topic_subscriptions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"subscriptions": ["projects/my-project/subscriptions/s"]}
        )
        result = self.adapter.execute(
            "gcp.pubsub.list_topic_subscriptions", {"topic": "t"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == PUBSUB + "/topics/t/subscriptions"
        assert result["subscriptions"] == ["projects/my-project/subscriptions/s"]

    @patch("adapter.requests.Session.request")
    def test_update_subscription_dead_letter(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "s"})
        self.adapter.execute(
            "gcp.pubsub.update_subscription",
            {
                "subscription": "s",
                "push_endpoint": "",
                "dead_letter_topic": "dlq",
                "max_delivery_attempts": 10,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", PUBSUB + "/subscriptions/s")
        assert kwargs["json"] == {
            "subscription": {
                "pushConfig": {},
                "deadLetterPolicy": {
                    "deadLetterTopic": "projects/my-project/topics/dlq",
                    "maxDeliveryAttempts": 10,
                },
            },
            "updateMask": "pushConfig,deadLetterPolicy",
        }

    def test_update_subscription_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.pubsub.update_subscription", {"subscription": "s"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_detach_and_modify_ack_deadline(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.pubsub.detach_subscription", {"subscription": "s"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", PUBSUB + "/subscriptions/s:detach")
        result = self.adapter.execute(
            "gcp.pubsub.modify_ack_deadline",
            {"subscription": "s", "ack_ids": ["a1", "a2"], "ack_deadline_seconds": 0},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == PUBSUB + "/subscriptions/s:modifyAckDeadline"
        assert kwargs["json"] == {"ackIds": ["a1", "a2"], "ackDeadlineSeconds": 0}
        assert result["count"] == 2

    @patch("adapter.requests.Session.request")
    def test_seek(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.pubsub.seek",
            {"subscription": "s", "time": "2026-01-01T00:00:00Z"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", PUBSUB + "/subscriptions/s:seek")
        assert kwargs["json"] == {"time": "2026-01-01T00:00:00Z"}
        self.adapter.execute(
            "gcp.pubsub.seek", {"subscription": "s", "snapshot": "snap"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"snapshot": "projects/my-project/snapshots/snap"}

    def test_seek_needs_exactly_one_target(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.pubsub.seek", {"subscription": "s"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_snapshots(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"snapshots": [{"name": "projects/p/snapshots/snap", "topic": "t"}]}
        )
        listed = self.adapter.execute("gcp.pubsub.list_snapshots", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == PUBSUB + "/snapshots"
        assert listed["snapshots"][0]["topic"] == "t"
        mock_request.return_value = MockResponse(200, {"name": "snap"})
        self.adapter.execute(
            "gcp.pubsub.create_snapshot",
            {"snapshot": "snap", "subscription": "s"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", PUBSUB + "/snapshots/snap")
        assert kwargs["json"] == {"subscription": "projects/my-project/subscriptions/s"}
        self.adapter.execute("gcp.pubsub.get_snapshot", {"snapshot": "snap"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", PUBSUB + "/snapshots/snap")
        self.adapter.execute("gcp.pubsub.delete_snapshot", {"snapshot": "snap"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", PUBSUB + "/snapshots/snap")

    @patch("adapter.requests.Session.request")
    def test_schemas(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"schemas": [{"name": "projects/p/schemas/order", "type": "AVRO"}]}
        )
        listed = self.adapter.execute("gcp.pubsub.list_schemas", {}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"view": "BASIC"}
        assert listed["schemas"][0]["type"] == "AVRO"
        mock_request.return_value = MockResponse(200, {"name": "order"})
        self.adapter.execute(
            "gcp.pubsub.create_schema",
            {"schema": "order", "definition": '{"type": "record"}'},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", PUBSUB + "/schemas")
        assert kwargs["params"] == {"schemaId": "order"}
        assert kwargs["json"] == {"type": "AVRO", "definition": '{"type": "record"}'}
        self.adapter.execute("gcp.pubsub.get_schema", {"schema": "order"}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"view": "FULL"}
        self.adapter.execute("gcp.pubsub.delete_schema", {"schema": "order"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", PUBSUB + "/schemas/order")

    @patch("adapter.requests.Session.request")
    def test_validate_message(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        ok = self.adapter.execute(
            "gcp.pubsub.validate_message",
            {"schema": "order", "message": '{"id": 1}'},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == PUBSUB + "/schemas:validateMessage"
        assert kwargs["json"] == {
            "name": "projects/my-project/schemas/order",
            "message": "eyJpZCI6IDF9",
            "encoding": "JSON",
        }
        assert ok == {"valid": True, "error": None}
        mock_request.return_value = MockResponse(
            400, {"error": {"message": "Invalid data in message"}}
        )
        bad = self.adapter.execute(
            "gcp.pubsub.validate_message", {"schema": "order", "message": "x"}, CREDS
        )
        assert bad == {"valid": False, "error": "Invalid data in message"}


# --- IAM: account updates, keys, policies, custom roles ---

SA_PATH = IAM + "/projects/my-project/serviceAccounts/" + SA_EMAIL


class TestIAMManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_and_undelete_service_account(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"email": SA_EMAIL, "displayName": "Bot"}
        )
        result = self.adapter.execute(
            "gcp.iam.update_service_account",
            {"email": SA_EMAIL, "display_name": "Bot"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", SA_PATH)
        assert kwargs["json"] == {
            "serviceAccount": {"displayName": "Bot"},
            "updateMask": "displayName",
        }
        assert result["service_account"]["display_name"] == "Bot"
        mock_request.return_value = MockResponse(
            200, {"restoredAccount": {"email": SA_EMAIL}}
        )
        restored = self.adapter.execute(
            "gcp.iam.undelete_service_account", {"unique_id": "1234567890"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (
            args[1] == IAM + "/projects/my-project/serviceAccounts/1234567890:undelete"
        )
        assert restored["service_account"]["email"] == SA_EMAIL

    def test_undelete_needs_numeric_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.iam.undelete_service_account", {"unique_id": "../x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_service_account_iam_policy(self, mock_request):
        bindings = [{"role": "roles/iam.serviceAccountUser", "members": ["user:a"]}]
        mock_request.return_value = MockResponse(
            200, {"bindings": bindings, "etag": "e"}
        )
        got = self.adapter.execute(
            "gcp.iam.get_service_account_iam_policy", {"email": SA_EMAIL}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SA_PATH + ":getIamPolicy")
        assert got["bindings"] == bindings
        self.adapter.execute(
            "gcp.iam.set_service_account_iam_policy",
            {"email": SA_EMAIL, "bindings": bindings, "etag": "e"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SA_PATH + ":setIamPolicy"
        assert kwargs["json"] == {
            "policy": {"bindings": bindings, "version": 3, "etag": "e"}
        }

    @pytest.mark.parametrize(
        "action,method,suffix",
        [
            ("delete", "DELETE", ""),
            ("disable", "POST", ":disable"),
            ("enable", "POST", ":enable"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_key_actions(self, mock_request, action, method, suffix):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            f"gcp.iam.{action}_service_account_key",
            {"email": SA_EMAIL, "key_id": "abc123"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (method, SA_PATH + "/keys/abc123" + suffix)
        assert result["key_id"] == "abc123"

    @patch("adapter.requests.Session.request")
    def test_custom_roles(self, mock_request):
        roles = IAM + "/projects/my-project/roles"
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/roles/deployer",
                "title": "Deployer",
                "includedPermissions": ["run.services.update"],
            },
        )
        created = self.adapter.execute(
            "gcp.iam.create_role",
            {
                "role_id": "deployer",
                "title": "Deployer",
                "permissions": ["run.services.update"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", roles)
        assert kwargs["json"] == {
            "roleId": "deployer",
            "role": {
                "title": "Deployer",
                "includedPermissions": ["run.services.update"],
                "stage": "GA",
            },
        }
        assert created["role"]["included_permissions"] == ["run.services.update"]
        self.adapter.execute(
            "gcp.iam.update_role",
            {"role_id": "deployer", "permissions": ["run.services.get"], "etag": "e"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", roles + "/deployer")
        assert kwargs["params"] == {"updateMask": "includedPermissions"}
        assert kwargs["json"] == {
            "includedPermissions": ["run.services.get"],
            "etag": "e",
        }
        self.adapter.execute("gcp.iam.delete_role", {"role_id": "deployer"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", roles + "/deployer")
        self.adapter.execute("gcp.iam.undelete_role", {"role_id": "deployer"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", roles + "/deployer:undelete")

    def test_create_role_validates_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.iam.create_role",
                {"role_id": "a/b", "permissions": ["x.y.z"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_query_grantable_roles(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"roles": [{"name": "roles/viewer", "title": "Viewer"}]}
        )
        result = self.adapter.execute("gcp.iam.query_grantable_roles", {}, CREDS)
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", IAM + "/roles:queryGrantableRoles")
        assert kwargs["json"] == {
            "fullResourceName": "//cloudresourcemanager.googleapis.com/projects/my-project",
            "view": "BASIC",
        }
        assert result["roles"][0]["title"] == "Viewer"


# --- Cloud Monitoring: alert writes, channels, uptime checks, groups ---


class TestMonitoringConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_alert_policy_crud(self, mock_request):
        cond = {"displayName": "cpu", "conditionThreshold": {"filter": "x"}}
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/alertPolicies/42",
                "displayName": "High CPU",
                "conditions": [cond],
                "enabled": True,
            },
        )
        created = self.adapter.execute(
            "gcp.monitoring.create_alert_policy",
            {
                "display_name": "High CPU",
                "conditions": [cond],
                "notification_channels": ["projects/my-project/notificationChannels/1"],
                "severity": "WARNING",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", MON + "/alertPolicies")
        assert kwargs["json"] == {
            "displayName": "High CPU",
            "conditions": [cond],
            "combiner": "OR",
            "enabled": True,
            "notificationChannels": ["projects/my-project/notificationChannels/1"],
            "severity": "WARNING",
        }
        assert created["alert_policy"]["conditions"] == [cond]
        self.adapter.execute(
            "gcp.monitoring.update_alert_policy",
            {"policy": "projects/my-project/alertPolicies/42", "enabled": False},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", MON + "/alertPolicies/42")
        assert kwargs["params"] == {"updateMask": "enabled"}
        assert kwargs["json"] == {"enabled": False}
        self.adapter.execute("gcp.monitoring.get_alert_policy", {"policy": "42"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", MON + "/alertPolicies/42")
        self.adapter.execute(
            "gcp.monitoring.delete_alert_policy", {"policy": "42"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", MON + "/alertPolicies/42")

    def test_create_alert_policy_needs_conditions(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.monitoring.create_alert_policy", {"display_name": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_notification_channels_drop_secrets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "notificationChannels": [
                    {
                        "name": "projects/my-project/notificationChannels/1",
                        "type": "slack",
                        "labels": {"channel_name": "#ops", "auth_token": "xoxb-SECRET"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "gcp.monitoring.list_notification_channels", {}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == MON + "/notificationChannels"
        assert result["notification_channels"][0]["labels"] == {"channel_name": "#ops"}
        assert "SECRET" not in str(result)
        self.adapter.execute(
            "gcp.monitoring.get_notification_channel", {"channel": "1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == MON + "/notificationChannels/1"

    @patch("adapter.requests.Session.request")
    def test_create_and_delete_channel(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "c", "type": "email"})
        self.adapter.execute(
            "gcp.monitoring.create_notification_channel",
            {"type": "email", "labels": {"email_address": "ops@example.com"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", MON + "/notificationChannels")
        assert kwargs["json"] == {
            "type": "email",
            "displayName": "email",
            "labels": {"email_address": "ops@example.com"},
            "enabled": True,
        }
        self.adapter.execute(
            "gcp.monitoring.delete_notification_channel",
            {"channel": "1", "force": True},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", MON + "/notificationChannels/1")
        assert kwargs["params"] == {"force": True}

    def test_create_channel_rejects_unknown_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.monitoring.create_notification_channel",
                {"type": "slack", "labels": {"x": "y"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_uptime_checks(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uptimeCheckConfigs": [
                    {
                        "name": "projects/my-project/uptimeCheckConfigs/home",
                        "monitoredResource": {"labels": {"host": "example.com"}},
                        "httpCheck": {
                            "path": "/",
                            "port": 443,
                            "useSsl": True,
                            "authInfo": {"username": "u", "password": "PW"},
                        },
                    }
                ]
            },
        )
        listed = self.adapter.execute("gcp.monitoring.list_uptime_checks", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == MON + "/uptimeCheckConfigs"
        assert listed["uptime_checks"][0]["host"] == "example.com"
        assert "PW" not in str(listed)
        mock_request.return_value = MockResponse(200, {"name": "home"})
        self.adapter.execute(
            "gcp.monitoring.create_uptime_check",
            {
                "display_name": "Home",
                "host": "example.com",
                "path": "/health",
                "content_match": "ok",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", MON + "/uptimeCheckConfigs")
        assert kwargs["json"] == {
            "displayName": "Home",
            "monitoredResource": {
                "type": "uptime_url",
                "labels": {"project_id": "my-project", "host": "example.com"},
            },
            "httpCheck": {
                "path": "/health",
                "port": 443,
                "useSsl": True,
                "validateSsl": True,
                "requestMethod": "GET",
            },
            "period": "60s",
            "timeout": "10s",
            "contentMatchers": [{"content": "ok"}],
        }
        self.adapter.execute(
            "gcp.monitoring.get_uptime_check", {"check": "home"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == MON + "/uptimeCheckConfigs/home"
        self.adapter.execute(
            "gcp.monitoring.delete_uptime_check", {"check": "home"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_groups(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"group": [{"name": "projects/p/groups/1", "displayName": "web"}]}
        )
        listed = self.adapter.execute("gcp.monitoring.list_groups", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == MON + "/groups"
        assert listed["groups"][0]["display_name"] == "web"
        mock_request.return_value = MockResponse(200, {"name": "projects/p/groups/1"})
        self.adapter.execute("gcp.monitoring.get_group", {"group": "1"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == MON + "/groups/1"


# --- GKE: cluster and node pool lifecycle ---

GKE_C = GKE + "/us-central1/clusters/prod"
GKE_OP = {"name": "operation-1", "status": "RUNNING"}


class TestGKELifecycle:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_standard_cluster(self, mock_request):
        mock_request.return_value = MockResponse(200, GKE_OP)
        result = self.adapter.execute(
            "gcp.container.create_cluster",
            {
                "location": "us-central1",
                "name": "prod",
                "node_count": 2,
                "machine_type": "e2-standard-4",
                "release_channel": "REGULAR",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GKE + "/us-central1/clusters")
        assert kwargs["json"] == {
            "cluster": {
                "name": "prod",
                "nodePools": [
                    {
                        "name": "default-pool",
                        "initialNodeCount": 2,
                        "config": {"machineType": "e2-standard-4"},
                    }
                ],
                "releaseChannel": {"channel": "REGULAR"},
            }
        }
        assert result["operation"] == "operation-1"

    @patch("adapter.requests.Session.request")
    def test_create_autopilot_cluster(self, mock_request):
        mock_request.return_value = MockResponse(200, GKE_OP)
        self.adapter.execute(
            "gcp.container.create_cluster",
            {"location": "us-central1", "name": "ap", "autopilot": True},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "cluster": {"name": "ap", "autopilot": {"enabled": True}}
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_cluster(self, mock_request):
        mock_request.return_value = MockResponse(200, GKE_OP)
        base = {"location": "us-central1", "cluster": "prod"}
        self.adapter.execute(
            "gcp.container.update_cluster", {**base, "master_version": "latest"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", GKE_C)
        assert kwargs["json"] == {"update": {"desiredMasterVersion": "latest"}}
        self.adapter.execute("gcp.container.delete_cluster", base, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GKE_C)

    def test_update_cluster_one_change_only(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.container.update_cluster",
                {
                    "location": "us-central1",
                    "cluster": "prod",
                    "master_version": "latest",
                    "release_channel": "STABLE",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_node_pool_lifecycle(self, mock_request):
        base = {"location": "us-central1", "cluster": "prod"}
        mock_request.return_value = MockResponse(200, GKE_OP)
        self.adapter.execute(
            "gcp.container.create_node_pool",
            {**base, "node_pool": "spot", "spot": True, "max_nodes": 5},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", GKE_C + "/nodePools")
        assert kwargs["json"] == {
            "nodePool": {
                "name": "spot",
                "initialNodeCount": 1,
                "config": {"spot": True},
                "autoscaling": {"enabled": True, "minNodeCount": 0, "maxNodeCount": 5},
            }
        }
        pool = {**base, "node_pool": "spot"}
        self.adapter.execute(
            "gcp.container.set_node_pool_size", {**pool, "node_count": 4}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == GKE_C + "/nodePools/spot:setSize"
        assert kwargs["json"] == {"nodeCount": 4}
        self.adapter.execute(
            "gcp.container.set_node_pool_autoscaling", {**pool, "enabled": False}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == GKE_C + "/nodePools/spot:setAutoscaling"
        assert kwargs["json"] == {"autoscaling": {"enabled": False}}
        mock_request.return_value = MockResponse(
            200, {"name": "spot", "status": "RUNNING"}
        )
        got = self.adapter.execute("gcp.container.get_node_pool", pool, CREDS)
        assert got["node_pool"]["status"] == "RUNNING"
        mock_request.return_value = MockResponse(200, GKE_OP)
        self.adapter.execute("gcp.container.delete_node_pool", pool, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", GKE_C + "/nodePools/spot")

    def test_enable_autoscaling_needs_max(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.container.set_node_pool_autoscaling",
                {"location": "us-central1", "cluster": "prod", "node_pool": "p"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_operations_and_server_config(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"operations": [{"name": "op-1", "operationType": "UPGRADE_MASTER"}]},
        )
        listed = self.adapter.execute("gcp.container.list_operations", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == GKE + "/-/operations"
        assert listed["operations"][0]["operation_type"] == "UPGRADE_MASTER"
        mock_request.return_value = MockResponse(
            200, {"name": "op-1", "status": "DONE"}
        )
        got = self.adapter.execute(
            "gcp.container.get_operation",
            {"location": "us-central1", "operation": "op-1"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == GKE + "/us-central1/operations/op-1"
        assert got["operation"]["status"] == "DONE"
        mock_request.return_value = MockResponse(
            200,
            {
                "defaultClusterVersion": "1.30.1",
                "channels": [{"channel": "STABLE", "defaultVersion": "1.29.5"}],
            },
        )
        cfg = self.adapter.execute(
            "gcp.container.get_server_config", {"location": "us-central1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == GKE + "/us-central1/serverConfig"
        assert cfg["channels"][0]["default_version"] == "1.29.5"


# --- Cloud SQL: instance lifecycle, users, backups, import/export ---

SQL_OP = {"name": "op-sql-2", "status": "PENDING"}
SQL_I = {"instance": "pg-main"}


class TestCloudSQLLifecycle:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_instance(self, mock_request):
        mock_request.return_value = MockResponse(200, SQL_OP)
        result = self.adapter.execute(
            "gcp.sql.create_instance",
            {
                "name": "pg-new",
                "database_version": "POSTGRES_16",
                "tier": "db-custom-1-3840",
                "region": "us-central1",
                "disk_size_gb": 20,
                "backups_enabled": True,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SQL)
        assert kwargs["json"] == {
            "name": "pg-new",
            "databaseVersion": "POSTGRES_16",
            "region": "us-central1",
            "settings": {
                "tier": "db-custom-1-3840",
                "dataDiskSizeGb": "20",
                "backupConfiguration": {"enabled": True},
            },
        }
        assert result["operation"] == "op-sql-2"

    def test_create_instance_requires_tier(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.sql.create_instance",
                {"name": "x", "database_version": "POSTGRES_16", "region": "r"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_instance(self, mock_request):
        mock_request.return_value = MockResponse(200, SQL_OP)
        self.adapter.execute(
            "gcp.sql.update_instance", {**SQL_I, "activation_policy": "NEVER"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", SQL + "/pg-main")
        assert kwargs["json"] == {"settings": {"activationPolicy": "NEVER"}}
        self.adapter.execute("gcp.sql.delete_instance", SQL_I, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", SQL + "/pg-main")

    @patch("adapter.requests.Session.request")
    def test_databases(self, mock_request):
        mock_request.return_value = MockResponse(200, SQL_OP)
        self.adapter.execute(
            "gcp.sql.create_database", {**SQL_I, "database": "app"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SQL + "/pg-main/databases")
        assert kwargs["json"] == {"name": "app"}
        self.adapter.execute(
            "gcp.sql.delete_database", {**SQL_I, "database": "app"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", SQL + "/pg-main/databases/app")

    @patch("adapter.requests.Session.request")
    def test_users(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {"name": "app", "host": "", "type": "BUILT_IN", "password": "x"}
                ]
            },
        )
        listed = self.adapter.execute("gcp.sql.list_users", SQL_I, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == SQL + "/pg-main/users"
        assert listed["users"][0]["name"] == "app"
        assert "password" not in listed["users"][0]
        mock_request.return_value = MockResponse(200, SQL_OP)
        self.adapter.execute(
            "gcp.sql.create_user", {**SQL_I, "user": "app", "password": "pw"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SQL + "/pg-main/users")
        assert kwargs["json"] == {"name": "app", "type": "BUILT_IN", "password": "pw"}
        self.adapter.execute(
            "gcp.sql.delete_user", {**SQL_I, "user": "app", "host": "%"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", SQL + "/pg-main/users")
        assert kwargs["params"] == {"name": "app", "host": "%"}

    def test_builtin_user_needs_password(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("gcp.sql.create_user", {**SQL_I, "user": "a"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_backups(self, mock_request):
        mock_request.return_value = MockResponse(200, SQL_OP)
        self.adapter.execute(
            "gcp.sql.create_backup", {**SQL_I, "description": "pre-migration"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SQL + "/pg-main/backupRuns")
        assert kwargs["json"] == {"description": "pre-migration"}
        self.adapter.execute(
            "gcp.sql.delete_backup", {**SQL_I, "backup_id": "1700000000"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", SQL + "/pg-main/backupRuns/1700000000")

    def test_delete_backup_numeric_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.sql.delete_backup", {**SQL_I, "backup_id": "../x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_export_and_import(self, mock_request):
        mock_request.return_value = MockResponse(200, SQL_OP)
        self.adapter.execute(
            "gcp.sql.export_instance",
            {**SQL_I, "uri": "gs://b/dump.sql.gz", "databases": ["app"]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SQL + "/pg-main/export")
        assert kwargs["json"] == {
            "exportContext": {
                "uri": "gs://b/dump.sql.gz",
                "fileType": "SQL",
                "databases": ["app"],
            }
        }
        self.adapter.execute(
            "gcp.sql.import_instance",
            {
                **SQL_I,
                "uri": "gs://b/rows.csv",
                "file_type": "CSV",
                "database": "app",
                "table": "users",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == SQL + "/pg-main/import"
        assert kwargs["json"] == {
            "importContext": {
                "uri": "gs://b/rows.csv",
                "fileType": "CSV",
                "database": "app",
                "csvImportOptions": {"table": "users"},
            }
        }

    def test_export_requires_gcs_uri(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.sql.export_instance", {**SQL_I, "uri": "https://x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_operations_and_tiers(self, mock_request):
        ops = "https://sqladmin.googleapis.com/v1/projects/my-project/operations"
        mock_request.return_value = MockResponse(
            200, {"items": [{"name": "op1", "operationType": "BACKUP_VOLUME"}]}
        )
        listed = self.adapter.execute(
            "gcp.sql.list_operations", {"instance": "pg-main"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == ops
        assert kwargs["params"] == {"instance": "pg-main"}
        assert listed["operations"][0]["operation_type"] == "BACKUP_VOLUME"
        mock_request.return_value = MockResponse(200, {"name": "op1", "status": "DONE"})
        got = self.adapter.execute("gcp.sql.get_operation", {"operation": "op1"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == ops + "/op1"
        assert got["operation"]["status"] == "DONE"
        mock_request.return_value = MockResponse(
            200, {"items": [{"tier": "db-f1-micro", "RAM": "644245094"}]}
        )
        tiers = self.adapter.execute("gcp.sql.list_tiers", {}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/projects/my-project/tiers")
        assert tiers["tiers"][0]["ram_bytes"] == 644245094


# --- Cloud Scheduler: create and update; Cloud Billing: project account ---


class TestSchedulerWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_http_job(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "nightly",
                "httpTarget": {
                    "uri": "https://example.com/run",
                    "httpMethod": "POST",
                    "headers": {"X-Key": "SECRETHDR"},
                },
            },
        )
        result = self.adapter.execute(
            "gcp.scheduler.create_job",
            {
                "location": "us-central1",
                "job": "nightly",
                "schedule": "0 3 * * *",
                "time_zone": "Europe/Copenhagen",
                "http_uri": "https://example.com/run",
                "body": "{}",
                "oidc_service_account_email": "bot@p.iam.gserviceaccount.com",
                "retry_count": 2,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SCHED + "/jobs")
        assert kwargs["json"] == {
            "schedule": "0 3 * * *",
            "timeZone": "Europe/Copenhagen",
            "retryConfig": {"retryCount": 2},
            "httpTarget": {
                "uri": "https://example.com/run",
                "httpMethod": "POST",
                "body": "e30=",
                "oidcToken": {"serviceAccountEmail": "bot@p.iam.gserviceaccount.com"},
            },
            "name": "projects/my-project/locations/us-central1/jobs/nightly",
        }
        assert "SECRETHDR" not in str(result)

    def test_create_needs_a_target(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.scheduler.create_job",
                {"location": "us-central1", "job": "j", "schedule": "* * * * *"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_to_pubsub(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "nightly", "pubsubTarget": {"topicName": "t"}}
        )
        self.adapter.execute(
            "gcp.scheduler.update_job",
            {
                "location": "us-central1",
                "job": "nightly",
                "schedule": "*/5 * * * *",
                "pubsub_topic": "ticks",
                "body": "go",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", SCHED + "/jobs/nightly")
        assert kwargs["params"] == {"updateMask": "schedule,pubsubTarget"}
        assert kwargs["json"]["pubsubTarget"] == {
            "topicName": "projects/my-project/topics/ticks",
            "data": "Z28=",
        }

    def test_update_rejects_both_targets(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.scheduler.update_job",
                {
                    "location": "us-central1",
                    "job": "nightly",
                    "http_uri": "https://x",
                    "pubsub_topic": "t",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestBillingAccountChange:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_attach_and_detach(self, mock_request):
        url = "https://cloudbilling.googleapis.com/v1/projects/my-project/billingInfo"
        mock_request.return_value = MockResponse(
            200,
            {
                "projectId": "my-project",
                "billingAccountName": "billingAccounts/012345-6789AB-CDEF01",
                "billingEnabled": True,
            },
        )
        result = self.adapter.execute(
            "gcp.billing.update_project_billing_info",
            {"billing_account": "billingAccounts/012345-6789AB-CDEF01"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", url)
        assert kwargs["json"] == {
            "billingAccountName": "billingAccounts/012345-6789AB-CDEF01"
        }
        assert result["billing_enabled"] is True
        mock_request.return_value = MockResponse(
            200, {"projectId": "my-project", "billingEnabled": False}
        )
        self.adapter.execute(
            "gcp.billing.update_project_billing_info", {"billing_account": ""}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"billingAccountName": ""}

    def test_rejects_malformed_account(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.billing.update_project_billing_info",
                {"billing_account": "../../x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Cloud Build: submit, retry, approve, trigger management ---


class TestCloudBuildWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_build(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "operations/build/p/b1",
                "metadata": {"build": {"id": "b1", "status": "QUEUED"}},
            },
        )
        result = self.adapter.execute(
            "gcp.cloudbuild.create_build",
            {
                "steps": [
                    {
                        "name": "gcr.io/cloud-builders/docker",
                        "args": ["build", "-t", "img", "."],
                        "ignored": "x",
                    }
                ],
                "source_bucket": "src",
                "source_object": "app.tgz",
                "images": ["img"],
                "timeout_seconds": 900,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CB + "/builds")
        assert kwargs["json"] == {
            "steps": [
                {
                    "name": "gcr.io/cloud-builders/docker",
                    "args": ["build", "-t", "img", "."],
                }
            ],
            "source": {"storageSource": {"bucket": "src", "object": "app.tgz"}},
            "images": ["img"],
            "timeout": "900s",
        }
        assert result["build"]["id"] == "b1"

    def test_create_build_step_needs_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.cloudbuild.create_build", {"steps": [{"args": ["x"]}]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_retry_and_approve(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "operations/x"})
        self.adapter.execute("gcp.cloudbuild.retry_build", {"build_id": "b1"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CB + "/builds/b1:retry")
        self.adapter.execute(
            "gcp.cloudbuild.approve_build",
            {"build_id": "b1", "decision": "APPROVED", "comment": "ok"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == CB + "/builds/b1:approve"
        assert kwargs["json"] == {
            "approvalResult": {"decision": "APPROVED", "comment": "ok"}
        }

    def test_approve_needs_valid_decision(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.cloudbuild.approve_build",
                {"build_id": "b1", "decision": "MAYBE"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_trigger_crud(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "t1",
                "name": "deploy",
                "github": {
                    "owner": "acme",
                    "name": "web",
                    "push": {"branch": "^main$"},
                },
                "substitutions": {"_TOKEN": "HIDDEN"},
            },
        )
        created = self.adapter.execute(
            "gcp.cloudbuild.create_trigger",
            {
                "name": "deploy",
                "github_owner": "acme",
                "github_repo": "web",
                "branch_pattern": "^main$",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", CB + "/triggers")
        assert kwargs["json"] == {
            "filename": "cloudbuild.yaml",
            "github": {"owner": "acme", "name": "web", "push": {"branch": "^main$"}},
            "name": "deploy",
        }
        assert "HIDDEN" not in str(created)
        self.adapter.execute(
            "gcp.cloudbuild.update_trigger",
            {"trigger_id": "t1", "disabled": True, "branch_pattern": "^release$"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", CB + "/triggers/t1")
        assert kwargs["json"]["disabled"] is True
        assert kwargs["json"]["github"] == {
            "owner": "acme",
            "name": "web",
            "push": {"branch": "^release$"},
        }
        self.adapter.execute("gcp.cloudbuild.get_trigger", {"trigger_id": "t1"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", CB + "/triggers/t1")
        self.adapter.execute(
            "gcp.cloudbuild.delete_trigger",
            {"trigger_id": "t1", "location": "us-central1"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (
            "DELETE",
            CB + "/locations/us-central1/triggers/t1",
        )

    def test_create_trigger_needs_github_source(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.cloudbuild.create_trigger",
                {"name": "x", "github_owner": "acme", "github_repo": "web"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Artifact Registry: repository writes, versions, tags ---


class TestArtifactRegistryWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_repository_crud(self, mock_request):
        base = {"location": "us", "repository": "app"}
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "app",
                "format": "DOCKER",
                "dockerConfig": {"immutableTags": True},
            },
        )
        got = self.adapter.execute("gcp.artifactregistry.get_repository", base, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", AR + "/repositories/app")
        assert got["repository"]["immutable_tags"] is True
        mock_request.return_value = MockResponse(200, {"name": "operations/r"})
        self.adapter.execute(
            "gcp.artifactregistry.create_repository",
            {**base, "format": "DOCKER", "immutable_tags": True},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", AR + "/repositories")
        assert kwargs["params"] == {"repositoryId": "app"}
        assert kwargs["json"] == {
            "format": "DOCKER",
            "dockerConfig": {"immutableTags": True},
        }
        self.adapter.execute(
            "gcp.artifactregistry.update_repository",
            {**base, "description": "web images"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", AR + "/repositories/app")
        assert kwargs["params"] == {"updateMask": "description"}
        self.adapter.execute("gcp.artifactregistry.delete_repository", base, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", AR + "/repositories/app")

    @patch("adapter.requests.Session.request")
    def test_nested_package_names_are_encoded_once(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"versions": [{"name": "v1", "relatedTags": [{"name": "tags/latest"}]}]},
        )
        listed = self.adapter.execute(
            "gcp.artifactregistry.list_versions",
            {
                "location": "us",
                "repository": "app",
                "package": "projects/my-project/locations/us/repositories/app/packages/team%2Fweb",
            },
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == AR + "/repositories/app/packages/team%2Fweb/versions"
        assert listed["versions"][0]["related_tags"] == ["tags/latest"]

    @patch("adapter.requests.Session.request")
    def test_delete_package_version_tag(self, mock_request):
        pkg = {"location": "us", "repository": "app", "package": "web"}
        path = AR + "/repositories/app/packages/web"
        mock_request.return_value = MockResponse(200, {"name": "operations/d"})
        self.adapter.execute(
            "gcp.artifactregistry.delete_version",
            {**pkg, "version": "sha256:abc", "force": True},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", path + "/versions/sha256:abc")
        assert kwargs["params"] == {"force": True}
        mock_request.return_value = MockResponse(
            200, {"tags": [{"name": "latest", "version": "sha256:abc"}]}
        )
        tags = self.adapter.execute("gcp.artifactregistry.list_tags", pkg, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == path + "/tags"
        assert tags["tags"][0]["version"] == "sha256:abc"
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "gcp.artifactregistry.delete_tag", {**pkg, "tag": "latest"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", path + "/tags/latest")
        mock_request.return_value = MockResponse(200, {"name": "operations/p"})
        self.adapter.execute("gcp.artifactregistry.delete_package", pkg, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", path)

    def test_package_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.artifactregistry.delete_package",
                {"location": "us", "repository": "app", "package": ".."},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Cloud DNS: zone writes, record updates, change history ---


class TestCloudDNSWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_private_zone(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "corp", "dnsName": "corp.internal.", "visibility": "private"}
        )
        result = self.adapter.execute(
            "gcp.dns.create_managed_zone",
            {
                "zone": "corp",
                "dns_name": "corp.internal",
                "visibility": "private",
                "networks": ["default"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", DNS)
        assert kwargs["json"] == {
            "name": "corp",
            "dnsName": "corp.internal.",
            "description": "",
            "visibility": "private",
            "privateVisibilityConfig": {
                "networks": [
                    {
                        "networkUrl": "https://www.googleapis.com/compute/v1/projects/"
                        "my-project/global/networks/default"
                    }
                ]
            },
        }
        assert result["managed_zone"]["visibility"] == "private"

    def test_private_zone_needs_networks(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gcp.dns.create_managed_zone",
                {"zone": "corp", "dns_name": "corp.internal", "visibility": "private"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_zone_update_record_changes(self, mock_request):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute("gcp.dns.delete_managed_zone", {"zone": "corp"}, CREDS)
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("DELETE", DNS + "/corp")
        mock_request.return_value = MockResponse(
            200, {"name": "www.example.com.", "type": "A", "rrdatas": ["203.0.113.7"]}
        )
        updated = self.adapter.execute(
            "gcp.dns.update_record_set",
            {
                "zone": "ex",
                "name": "www.example.com",
                "type": "A",
                "rrdatas": ["203.0.113.7"],
                "ttl": 60,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", DNS + "/ex/rrsets/www.example.com./A")
        assert kwargs["json"] == {
            "name": "www.example.com.",
            "type": "A",
            "rrdatas": ["203.0.113.7"],
            "ttl": 60,
        }
        assert updated["record_set"]["rrdatas"] == ["203.0.113.7"]
        mock_request.return_value = MockResponse(
            200,
            {
                "changes": [
                    {
                        "id": "3",
                        "status": "done",
                        "additions": [
                            {"name": "a.", "type": "A", "rrdatas": ["1.1.1.1"]}
                        ],
                    }
                ]
            },
        )
        changes = self.adapter.execute("gcp.dns.list_changes", {"zone": "ex"}, CREDS)
        args, kwargs = mock_request.call_args
        assert args[1] == DNS + "/ex/changes"
        assert kwargs["params"] == {"sortBy": "changeSequence"}
        assert changes["changes"][0]["additions"][0]["rrdatas"] == ["1.1.1.1"]


class TestSecretManagerExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "projects/my-project/secrets/db", "labels": {"env": "prod"}}
        )
        result = self.adapter.execute(
            "gcp.secrets.update",
            {"secret": "db", "labels": {"env": "prod"}, "version_aliases": {"cur": 3}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PATCH", SM + "/db")
        assert kwargs["params"] == {"updateMask": "labels,versionAliases"}
        assert result["secret"]["labels"] == {"env": "prod"}

    @patch("adapter.requests.Session.request")
    def test_get_version_metadata_only(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "projects/my-project/secrets/db/versions/3",
                "state": "ENABLED",
                "payload": {"data": "c2VjcmV0"},
            },
        )
        result = self.adapter.execute(
            "gcp.secrets.get_version", {"secret": "db", "version": "3"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == SM + "/db/versions/3"
        assert result["version"]["state"] == "ENABLED"
        assert "c2VjcmV0" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_secret_iam_policy(self, mock_request):
        bindings = [
            {"role": "roles/secretmanager.secretAccessor", "members": ["user:a"]}
        ]
        mock_request.return_value = MockResponse(
            200, {"bindings": bindings, "etag": "e"}
        )
        got = self.adapter.execute(
            "gcp.secrets.get_iam_policy", {"secret": "db"}, CREDS
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == ("GET", SM + "/db:getIamPolicy")
        assert got["bindings"] == bindings
        self.adapter.execute(
            "gcp.secrets.set_iam_policy",
            {"secret": "db", "bindings": bindings, "etag": "e"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", SM + "/db:setIamPolicy")
        assert kwargs["json"] == {
            "policy": {"bindings": bindings, "version": 3, "etag": "e"}
        }


# --- Pub/Sub: access policies and schema revisions ---


def _call(cap, params, response=None):
    with patch("adapter.requests.Session.request") as mock_request:
        mock_request.return_value = MockResponse(
            200, {} if response is None else response
        )
        result = _make_adapter().execute(cap, params, CREDS)
    args, kwargs = mock_request.call_args
    return result, args[0], args[1], kwargs


def _subset(expected, actual):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), actual
        for key, value in expected.items():
            assert key in actual, key
            _subset(value, actual[key])
    elif isinstance(expected, list):
        assert isinstance(actual, list) and len(expected) == len(actual), actual
        for e, a in zip(expected, actual):
            _subset(e, a)
    else:
        assert expected == actual, (expected, actual)


def _assert_case(cap, params, response, method, url, sent, expect):
    result, sent_method, sent_url, kwargs = _call(cap, params, response)
    assert (sent_method, sent_url) == (method, url)
    for key, value in sent.items():
        assert kwargs.get(key) == value, key
    _subset(expect, result)
    return result


POLICY = {"bindings": [{"role": "roles/viewer", "members": ["user:a@x.io"]}]}
POLICY_OUT = {"bindings": POLICY["bindings"], "etag": "BwX", "version": 3}
GET_V3 = {"params": {"options.requestedPolicyVersion": 3}}
SET_V3 = {"json": {"policy": {**POLICY, "version": 3, "etag": "BwX"}}}
POLICY_RESP = {**POLICY, "etag": "BwX", "version": 3}


PUBSUB_P3_CASES = [
    (
        "gcp.pubsub.get_topic_iam_policy",
        {"topic": "events"},
        POLICY_RESP,
        "GET",
        PUBSUB + "/topics/events:getIamPolicy",
        GET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.pubsub.set_topic_iam_policy",
        {"topic": "projects/my-project/topics/events", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        PUBSUB + "/topics/events:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.pubsub.get_subscription_iam_policy",
        {"subscription": "events-sub"},
        POLICY_RESP,
        "GET",
        PUBSUB + "/subscriptions/events-sub:getIamPolicy",
        GET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.pubsub.set_subscription_iam_policy",
        {"subscription": "events-sub", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        PUBSUB + "/subscriptions/events-sub:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.pubsub.list_schema_revisions",
        {"schema": "order", "page_size": 5, "include_definition": True},
        {"schemas": [{"name": "s", "revisionId": "r2"}], "nextPageToken": "n"},
        "GET",
        PUBSUB + "/schemas/order:listRevisions",
        {"params": {"pageSize": 5, "view": "FULL"}},
        {"schemas": [{"revision_id": "r2"}], "next_page_token": "n"},
    ),
    (
        "gcp.pubsub.commit_schema",
        {"schema": "order", "type": "AVRO", "definition": "{}"},
        {"name": "s", "revisionId": "r3"},
        "POST",
        PUBSUB + "/schemas/order:commit",
        {
            "json": {
                "schema": {
                    "name": "projects/my-project/schemas/order",
                    "type": "AVRO",
                    "definition": "{}",
                }
            }
        },
        {"schema": {"revision_id": "r3"}},
    ),
    (
        "gcp.pubsub.rollback_schema",
        {"schema": "order", "revision_id": "r1"},
        {"name": "s", "revisionId": "r4"},
        "POST",
        PUBSUB + "/schemas/order:rollback",
        {"json": {"revisionId": "r1"}},
        {"schema": {"revision_id": "r4"}},
    ),
    (
        "gcp.pubsub.delete_schema_revision",
        {"schema": "order", "revision_id": "r1"},
        {"name": "s", "revisionId": "r1"},
        "DELETE",
        PUBSUB + "/schemas/order:deleteRevision",
        {"params": {"revisionId": "r1"}},
        {"schema": {"revision_id": "r1"}},
    ),
]


class TestCrossProjectNames:
    @patch("adapter.requests.Session.request")
    def test_foreign_full_name_is_rejected(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "gcp.pubsub.set_topic_iam_policy",
                {"topic": "projects/other-proj/topics/events", **POLICY},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "other-proj" in exc.value.message
        mock_request.assert_not_called()

    def test_foreign_artifact_package_is_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "gcp.artifactregistry.delete_package",
                {
                    "location": "us",
                    "repository": "app",
                    "package": "projects/other-proj/locations/us/repositories/app"
                    "/packages/web",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_matching_project_id_param_is_used(self):
        _assert_case(
            "gcp.pubsub.set_topic_iam_policy",
            {
                "project_id": "other-proj",
                "topic": "projects/other-proj/topics/events",
                **POLICY,
            },
            POLICY_RESP,
            "POST",
            "https://pubsub.googleapis.com/v1/projects/other-proj/topics/events"
            ":setIamPolicy",
            {},
            POLICY_OUT,
        )

    def test_project_number_in_name_is_allowed(self):
        _assert_case(
            "gcp.pubsub.get_topic_iam_policy",
            {"topic": "projects/123456/topics/events"},
            POLICY_RESP,
            "GET",
            PUBSUB + "/topics/events:getIamPolicy",
            GET_V3,
            POLICY_OUT,
        )


@pytest.mark.parametrize("case", PUBSUB_P3_CASES, ids=lambda c: c[0])
def test_pubsub_policies_and_revisions(case):
    _assert_case(*case)


def test_set_iam_requires_bindings():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.pubsub.set_topic_iam_policy", {"topic": "events"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST


def test_schema_revision_rejects_traversal():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.pubsub.rollback_schema", {"schema": "..", "revision_id": "r"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST


# --- Cloud Run: job access policies and worker pools ---


RUN_P3_CASES = [
    (
        "gcp.run.get_job_iam_policy",
        {"location": "us-central1", "job": "nightly"},
        POLICY_RESP,
        "GET",
        RUN_BASE + "/jobs/nightly:getIamPolicy",
        GET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.run.set_job_iam_policy",
        {"location": "us-central1", "job": "nightly", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        RUN_BASE + "/jobs/nightly:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.run.list_worker_pools",
        {"location": "us-central1", "show_deleted": True, "page_size": 10},
        {
            "workerPools": [
                {
                    "name": "projects/p/locations/us-central1/workerPools/wp",
                    "scaling": {"manualInstanceCount": 2},
                    "template": {"containers": [{"image": "gcr.io/p/w:1"}]},
                }
            ],
            "nextPageToken": "n",
        },
        "GET",
        RUN_BASE + "/workerPools",
        {"params": {"pageSize": 10, "showDeleted": True}},
        {
            "worker_pools": [{"manual_instance_count": 2, "images": ["gcr.io/p/w:1"]}],
            "next_page_token": "n",
        },
    ),
    (
        "gcp.run.get_worker_pool",
        {"location": "us-central1", "worker_pool": "wp"},
        {"name": "wp", "latestReadyRevision": "wp-001"},
        "GET",
        RUN_BASE + "/workerPools/wp",
        {},
        {"worker_pool": {"name": "wp", "latest_ready_revision": "wp-001"}},
    ),
    (
        "gcp.run.delete_worker_pool",
        {"location": "us-central1", "worker_pool": "wp"},
        {"name": "operations/op-1"},
        "DELETE",
        RUN_BASE + "/workerPools/wp",
        {},
        {"status": "accepted", "operation": "operations/op-1"},
    ),
]


@pytest.mark.parametrize("case", RUN_P3_CASES, ids=lambda c: c[0])
def test_run_job_policies_and_worker_pools(case):
    _assert_case(*case)


def test_worker_pool_needs_location():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute("gcp.run.get_worker_pool", {"worker_pool": "wp"}, CREDS)
    assert exc.value.code == BAD_REQUEST


# --- Resource Manager: folder and org policies, tag edits ---


CRM_P3_CASES = [
    (
        "gcp.folders.get_iam_policy",
        {"folder_id": "folders/123"},
        POLICY_RESP,
        "POST",
        CRM + "/folders/123:getIamPolicy",
        {"json": {"options": {"requestedPolicyVersion": 3}}},
        POLICY_OUT,
    ),
    (
        "gcp.folders.set_iam_policy",
        {"folder_id": "123", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        CRM + "/folders/123:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.organizations.get_iam_policy",
        {"organization_id": "456"},
        POLICY_RESP,
        "POST",
        CRM + "/organizations/456:getIamPolicy",
        {"json": {"options": {"requestedPolicyVersion": 3}}},
        POLICY_OUT,
    ),
    (
        "gcp.organizations.set_iam_policy",
        {"organization_id": "organizations/456", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        CRM + "/organizations/456:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.tags.update_key",
        {"tag_key": "tagKeys/123", "description": "env", "etag": "e1"},
        {"name": "operations/t1"},
        "PATCH",
        CRM + "/tagKeys/123",
        {
            "params": {"updateMask": "description"},
            "json": {"description": "env", "etag": "e1"},
        },
        {"status": "accepted", "operation": "operations/t1"},
    ),
    (
        "gcp.tags.update_value",
        {"tag_value": "tagValues/9", "description": "prod"},
        {"name": "operations/t2", "done": True},
        "PATCH",
        CRM + "/tagValues/9",
        {"json": {"description": "prod"}},
        {"done": True},
    ),
    (
        "gcp.tags.list_effective",
        {"page_size": 50},
        {
            "effectiveTags": [
                {
                    "tagValue": "tagValues/9",
                    "namespacedTagKey": "p/env",
                    "inherited": True,
                }
            ]
        },
        "GET",
        CRM + "/effectiveTags",
        {
            "params": {
                "pageSize": 50,
                "parent": "//cloudresourcemanager.googleapis.com/projects/my-project",
            }
        },
        {
            "effective_tags": [
                {
                    "tag_value": "tagValues/9",
                    "namespaced_tag_key": "p/env",
                    "inherited": True,
                }
            ]
        },
    ),
]


@pytest.mark.parametrize("case", CRM_P3_CASES, ids=lambda c: c[0])
def test_crm_policies_and_tags(case):
    _assert_case(*case)


@pytest.mark.parametrize(
    "cap,params",
    [
        ("gcp.folders.set_iam_policy", {"folder_id": "1", **POLICY}),
        ("gcp.organizations.set_iam_policy", {"organization_id": "1", **POLICY}),
    ],
)
def test_parent_policy_writes_need_etag(cap, params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(cap, params, CREDS)
    assert exc.value.code == BAD_REQUEST


# --- Artifact Registry: files, tag writes, repository policy ---


AR_P3_CASES = [
    (
        "gcp.artifactregistry.list_files",
        {"location": "us", "repository": "docker", "filter": 'owner="x"'},
        {
            "files": [
                {
                    "name": "f1",
                    "sizeBytes": "2048",
                    "hashes": [{"type": "SHA256", "value": "abc"}],
                }
            ]
        },
        "GET",
        AR + "/repositories/docker/files",
        {"params": {"filter": 'owner="x"'}},
        {"files": [{"name": "f1", "size_bytes": 2048, "hashes": [{"value": "abc"}]}]},
    ),
    (
        "gcp.artifactregistry.get_file",
        {"location": "us", "repository": "docker", "file": "lib%2Fa.jar"},
        {"name": "lib/a.jar", "owner": "o"},
        "GET",
        AR + "/repositories/docker/files/lib%2Fa.jar",
        {},
        {"file": {"name": "lib/a.jar", "owner": "o"}},
    ),
    (
        "gcp.artifactregistry.create_tag",
        {
            "location": "us",
            "repository": "docker",
            "package": "app",
            "tag": "latest",
            "version": "sha256:abc",
        },
        {"name": "t", "version": "v"},
        "POST",
        AR + "/repositories/docker/packages/app/tags",
        {
            "params": {"tagId": "latest"},
            "json": {
                "version": "projects/my-project/locations/us/repositories/docker/"
                "packages/app/versions/sha256:abc"
            },
        },
        {"tag": {"name": "t", "version": "v"}},
    ),
    (
        "gcp.artifactregistry.update_tag",
        {
            "location": "us",
            "repository": "docker",
            "package": "app",
            "tag": "latest",
            "version": "sha256:def",
        },
        {"name": "t", "version": "v2"},
        "PATCH",
        AR + "/repositories/docker/packages/app/tags/latest",
        {"params": {"updateMask": "version"}},
        {"tag": {"version": "v2"}},
    ),
    (
        "gcp.artifactregistry.get_repository_iam_policy",
        {"location": "us", "repository": "docker"},
        POLICY_RESP,
        "GET",
        AR + "/repositories/docker:getIamPolicy",
        GET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.artifactregistry.set_repository_iam_policy",
        {"location": "us", "repository": "docker", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        AR + "/repositories/docker:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
]


@pytest.mark.parametrize("case", AR_P3_CASES, ids=lambda c: c[0])
def test_artifact_registry_files_tags_policy(case):
    _assert_case(*case)


# --- BigQuery: routine and model writes, table access, row policies ---


BQ_P3_CASES = [
    (
        "gcp.bigquery.create_routine",
        {
            "dataset_id": "sales",
            "routine_id": "double_it",
            "definition_body": "x * 2",
            "arguments": [{"name": "x", "type": "INT64"}],
            "return_type": "INT64",
        },
        {
            "routineReference": {"routineId": "double_it"},
            "routineType": "SCALAR_FUNCTION",
        },
        "POST",
        BQ + "/datasets/sales/routines",
        {
            "json": {
                "routineReference": {
                    "projectId": "my-project",
                    "datasetId": "sales",
                    "routineId": "double_it",
                },
                "routineType": "SCALAR_FUNCTION",
                "language": "SQL",
                "definitionBody": "x * 2",
                "arguments": [{"name": "x", "dataType": {"typeKind": "INT64"}}],
                "returnType": {"typeKind": "INT64"},
            }
        },
        {"routine": {"routine_id": "double_it", "routine_type": "SCALAR_FUNCTION"}},
    ),
    (
        "gcp.bigquery.update_model",
        {
            "dataset_id": "ml",
            "model_id": "churn",
            "description": "v2",
            "expiration_ms": 5,
        },
        {"modelReference": {"modelId": "churn"}, "description": "v2"},
        "PATCH",
        BQ + "/datasets/ml/models/churn",
        {"json": {"description": "v2", "expirationTime": "5"}},
        {"model": {"model_id": "churn", "description": "v2"}},
    ),
    (
        "gcp.bigquery.get_table_iam_policy",
        {"dataset_id": "sales", "table_id": "orders"},
        POLICY_RESP,
        "POST",
        BQ + "/datasets/sales/tables/orders:getIamPolicy",
        {"json": {"options": {"requestedPolicyVersion": 3}}},
        POLICY_OUT,
    ),
    (
        "gcp.bigquery.set_table_iam_policy",
        {"dataset_id": "sales", "table_id": "orders", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        BQ + "/datasets/sales/tables/orders:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.bigquery.list_row_access_policies",
        {"dataset_id": "sales", "table_id": "orders", "page_size": 20},
        {
            "rowAccessPolicies": [
                {
                    "rowAccessPolicyReference": {"policyId": "eu_only"},
                    "filterPredicate": "region = 'EU'",
                }
            ]
        },
        "GET",
        BQ + "/datasets/sales/tables/orders/rowAccessPolicies",
        {"params": {"pageSize": 20}},
        {
            "row_access_policies": [
                {"policy_id": "eu_only", "filter_predicate": "region = 'EU'"}
            ]
        },
    ),
    (
        "gcp.bigquery.get_row_access_policy",
        {"dataset_id": "sales", "table_id": "orders", "policy_id": "eu_only"},
        {
            "rowAccessPolicyReference": {"policyId": "eu_only"},
            "grantees": ["group:eu@x.io"],
        },
        "GET",
        BQ + "/datasets/sales/tables/orders/rowAccessPolicies/eu_only",
        {},
        {"row_access_policy": {"grantees": ["group:eu@x.io"]}},
    ),
    (
        "gcp.bigquery.create_row_access_policy",
        {
            "dataset_id": "sales",
            "table_id": "orders",
            "policy_id": "eu_only",
            "filter_predicate": "region = 'EU'",
            "grantees": ["group:eu@x.io"],
        },
        {"rowAccessPolicyReference": {"policyId": "eu_only"}},
        "POST",
        BQ + "/datasets/sales/tables/orders/rowAccessPolicies",
        {
            "json": {
                "rowAccessPolicyReference": {
                    "projectId": "my-project",
                    "datasetId": "sales",
                    "tableId": "orders",
                    "policyId": "eu_only",
                },
                "filterPredicate": "region = 'EU'",
                "grantees": ["group:eu@x.io"],
            }
        },
        {"row_access_policy": {"policy_id": "eu_only"}},
    ),
    (
        "gcp.bigquery.update_row_access_policy",
        {
            "dataset_id": "sales",
            "table_id": "orders",
            "policy_id": "eu_only",
            "filter_predicate": "TRUE",
            "grantees": ["group:all@x.io"],
        },
        {
            "rowAccessPolicyReference": {"policyId": "eu_only"},
            "filterPredicate": "TRUE",
        },
        "PUT",
        BQ + "/datasets/sales/tables/orders/rowAccessPolicies/eu_only",
        {},
        {"row_access_policy": {"filter_predicate": "TRUE"}},
    ),
    (
        "gcp.bigquery.delete_row_access_policy",
        {"dataset_id": "sales", "table_id": "orders", "policy_id": "eu_only"},
        None,
        "DELETE",
        BQ + "/datasets/sales/tables/orders/rowAccessPolicies/eu_only",
        {},
        {"status": "deleted", "policy_id": "eu_only"},
    ),
]


@pytest.mark.parametrize("case", BQ_P3_CASES, ids=lambda c: c[0])
def test_bigquery_routines_models_policies(case):
    _assert_case(*case)


@patch("adapter.requests.Session.request")
def test_bigquery_update_routine_merges_current_definition(mock_request):
    mock_request.side_effect = [
        MockResponse(
            200,
            {
                "routineReference": {"routineId": "f"},
                "routineType": "SCALAR_FUNCTION",
                "language": "SQL",
                "definitionBody": "x + 1",
                "etag": "drop-me",
            },
        ),
        MockResponse(200, {"routineReference": {"routineId": "f"}, "description": "d"}),
    ]
    result = _make_adapter().execute(
        "gcp.bigquery.update_routine",
        {"dataset_id": "sales", "routine_id": "f", "description": "d"},
        CREDS,
    )
    method, url = mock_request.call_args.args[:2]
    assert (method, url) == ("PUT", BQ + "/datasets/sales/routines/f")
    assert mock_request.call_args.kwargs["json"] == {
        "routineReference": {"routineId": "f"},
        "routineType": "SCALAR_FUNCTION",
        "language": "SQL",
        "definitionBody": "x + 1",
        "description": "d",
    }
    assert result["routine"]["description"] == "d"


def test_bigquery_row_policy_needs_grantees():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.bigquery.create_row_access_policy",
            {
                "dataset_id": "s",
                "table_id": "t",
                "policy_id": "p",
                "filter_predicate": "TRUE",
            },
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


# --- BigQuery Data Transfer: scheduled queries and transfers ---


BQDTS = (
    "https://bigquerydatatransfer.googleapis.com/v1/projects/my-project/locations/us"
)
BQDTS_P3_CASES = [
    (
        "gcp.bigquery.list_transfer_data_sources",
        {"location": "us"},
        {
            "dataSources": [
                {"dataSourceId": "scheduled_query", "displayName": "Scheduled Query"}
            ]
        },
        "GET",
        BQDTS + "/dataSources",
        {},
        {"data_sources": [{"data_source_id": "scheduled_query"}]},
    ),
    (
        "gcp.bigquery.list_transfer_configs",
        {"location": "us", "data_source_ids": ["amazon_s3"], "page_size": 10},
        {
            "transferConfigs": [
                {
                    "name": "c1",
                    "dataSourceId": "amazon_s3",
                    "params": {
                        "access_key_id": "AKIA",
                        "secret_access_key": "SHHH",
                        "data_path": "s3://b/*",
                    },
                    "ownerInfo": {"email": "ana@example.com"},
                }
            ]
        },
        "GET",
        BQDTS + "/transferConfigs",
        {"params": {"pageSize": 10, "dataSourceIds": ["amazon_s3"]}},
        {
            "transfer_configs": [
                {
                    "name": "c1",
                    "owner_email": "ana@example.com",
                    "params": {"access_key_id": "AKIA", "data_path": "s3://b/*"},
                }
            ]
        },
    ),
    (
        "gcp.bigquery.get_transfer_config",
        {
            "location": "us",
            "transfer_config": "projects/1/locations/us/transferConfigs/abc",
        },
        {"name": "abc", "schedule": "every 24 hours"},
        "GET",
        BQDTS + "/transferConfigs/abc",
        {},
        {"transfer_config": {"schedule": "every 24 hours"}},
    ),
    (
        "gcp.bigquery.create_transfer_config",
        {
            "location": "us",
            "data_source_id": "scheduled_query",
            "display_name": "nightly",
            "destination_dataset_id": "sales",
            "params": {"query": "SELECT 1"},
            "schedule": "every 24 hours",
            "service_account_email": "bot@p.iam.gserviceaccount.com",
        },
        {"name": "abc", "displayName": "nightly"},
        "POST",
        BQDTS + "/transferConfigs",
        {
            "params": {"serviceAccountName": "bot@p.iam.gserviceaccount.com"},
            "json": {
                "displayName": "nightly",
                "destinationDatasetId": "sales",
                "params": {"query": "SELECT 1"},
                "schedule": "every 24 hours",
                "dataSourceId": "scheduled_query",
            },
        },
        {"transfer_config": {"display_name": "nightly"}},
    ),
    (
        "gcp.bigquery.update_transfer_config",
        {"location": "us", "transfer_config": "abc", "disabled": True},
        {"name": "abc", "disabled": True},
        "PATCH",
        BQDTS + "/transferConfigs/abc",
        {"params": {"updateMask": "disabled"}, "json": {"disabled": True}},
        {"transfer_config": {"disabled": True}},
    ),
    (
        "gcp.bigquery.delete_transfer_config",
        {"location": "us", "transfer_config": "abc"},
        None,
        "DELETE",
        BQDTS + "/transferConfigs/abc",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.bigquery.start_transfer_runs",
        {
            "location": "us",
            "transfer_config": "abc",
            "start_time": "2026-10-01T00:00:00Z",
            "end_time": "2026-10-03T00:00:00Z",
        },
        {"runs": [{"name": "r1", "state": "PENDING"}]},
        "POST",
        BQDTS + "/transferConfigs/abc:startManualRuns",
        {
            "json": {
                "requestedTimeRange": {
                    "startTime": "2026-10-01T00:00:00Z",
                    "endTime": "2026-10-03T00:00:00Z",
                }
            }
        },
        {"runs": [{"name": "r1", "state": "PENDING"}]},
    ),
    (
        "gcp.bigquery.list_transfer_runs",
        {"location": "us", "transfer_config": "abc", "states": ["FAILED"]},
        {"transferRuns": [{"name": "r1", "errorStatus": {"message": "boom"}}]},
        "GET",
        BQDTS + "/transferConfigs/abc/runs",
        {"params": {"states": ["FAILED"]}},
        {"transfer_runs": [{"name": "r1", "error": "boom"}]},
    ),
]


@pytest.mark.parametrize("case", BQDTS_P3_CASES, ids=lambda c: c[0])
def test_bigquery_data_transfer(case):
    _assert_case(*case)


def test_transfer_backfill_needs_both_ends():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.bigquery.start_transfer_runs",
            {"location": "us", "transfer_config": "abc", "start_time": "x"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


def test_transfer_run_now_defaults_to_current_time():
    _, _, _, kwargs = _call(
        "gcp.bigquery.start_transfer_runs",
        {"location": "us", "transfer_config": "abc"},
        {"runs": []},
    )
    assert kwargs["json"]["requestedRunTime"].endswith("Z")


# --- Compute Engine: images, subnets, templates, load balancing ---


GCE_RID = {"request_id": "rid-1"}
COMPUTE_P3_CASES = [
    (
        "gcp.compute.get_image",
        {"image_project": "debian-cloud", "image": "debian-12-v1"},
        {"name": "debian-12-v1", "diskSizeGb": "10", "family": "debian-12"},
        "GET",
        "https://compute.googleapis.com/compute/v1/projects/debian-cloud/global/images/"
        "debian-12-v1",
        {},
        {"image": {"name": "debian-12-v1", "disk_size_gb": 10, "family": "debian-12"}},
    ),
    (
        "gcp.compute.create_image",
        {
            "name": "web-v2",
            "zone": "us-central1-a",
            "source_disk": "web-1",
            "family": "web",
            **GCE_RID,
        },
        OP,
        "POST",
        GCE + "/global/images",
        {
            "params": {"requestId": "rid-1"},
            "json": {
                "name": "web-v2",
                "sourceDisk": "projects/my-project/zones/us-central1-a/disks/web-1",
                "family": "web",
            },
        },
        {"status": "accepted", "operation": "op-9"},
    ),
    (
        "gcp.compute.delete_image",
        {"image": "web-v1", **GCE_RID},
        OP,
        "DELETE",
        GCE + "/global/images/web-v1",
        {"params": {"requestId": "rid-1"}},
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.deprecate_image",
        {
            "image": "web-v1",
            "state": "DEPRECATED",
            "replacement": "projects/p/global/images/web-v2",
        },
        OP,
        "POST",
        GCE + "/global/images/web-v1/deprecate",
        {
            "json": {
                "state": "DEPRECATED",
                "replacement": "projects/p/global/images/web-v2",
            }
        },
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.create_subnetwork",
        {
            "region": "us-central1",
            "name": "apps",
            "network": "prod",
            "ip_cidr_range": "10.10.0.0/24",
            "private_ip_google_access": True,
            "flow_logs": True,
            **GCE_RID,
        },
        OP,
        "POST",
        GCE + "/regions/us-central1/subnetworks",
        {
            "json": {
                "name": "apps",
                "network": "projects/my-project/global/networks/prod",
                "ipCidrRange": "10.10.0.0/24",
                "privateIpGoogleAccess": True,
                "logConfig": {"enable": True},
            }
        },
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.expand_subnetwork",
        {
            "region": "us-central1",
            "subnetwork": "apps",
            "ip_cidr_range": "10.10.0.0/20",
        },
        OP,
        "POST",
        GCE + "/regions/us-central1/subnetworks/apps/expandIpCidrRange",
        {"json": {"ipCidrRange": "10.10.0.0/20"}},
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.delete_subnetwork",
        {"region": "us-central1", "subnetwork": "apps"},
        OP,
        "DELETE",
        GCE + "/regions/us-central1/subnetworks/apps",
        {},
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.update_firewall",
        {
            "firewall": "allow-ssh",
            "allowed": [{"protocol": "tcp", "ports": ["22"]}],
            "source_ranges": ["10.0.0.0/8"],
            "disabled": False,
            **GCE_RID,
        },
        OP,
        "PATCH",
        GCE + "/global/firewalls/allow-ssh",
        {
            "params": {"requestId": "rid-1"},
            "json": {
                "sourceRanges": ["10.0.0.0/8"],
                "allowed": [{"IPProtocol": "tcp", "ports": ["22"]}],
                "disabled": False,
            },
        },
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.create_instance_template",
        {
            "name": "web-t2",
            "machine_type": "e2-small",
            "source_image": "projects/debian-cloud/global/images/family/debian-12",
            "external_ip": False,
            "tags": ["http"],
            **GCE_RID,
        },
        OP,
        "POST",
        GCE + "/global/instanceTemplates",
        {
            "json": {
                "name": "web-t2",
                "properties": {
                    "machineType": "e2-small",
                    "disks": [
                        {
                            "boot": True,
                            "autoDelete": True,
                            "initializeParams": {
                                "sourceImage": "projects/debian-cloud/global/images/"
                                "family/debian-12"
                            },
                        }
                    ],
                    "networkInterfaces": [
                        {"network": "projects/my-project/global/networks/default"}
                    ],
                    "tags": {"items": ["http"]},
                },
            }
        },
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.set_instance_group_template",
        {"zone": "us-central1-a", "group": "web", "template": "web-t2"},
        OP,
        "POST",
        GCE + "/zones/us-central1-a/instanceGroupManagers/web/setInstanceTemplate",
        {
            "json": {
                "instanceTemplate": "projects/my-project/global/instanceTemplates/web-t2"
            }
        },
        {"operation": "op-9"},
    ),
    (
        "gcp.compute.list_instance_groups",
        {"zone": "us-central1-a", "page_size": 5},
        {"items": [{"name": "web", "size": 3}], "nextPageToken": "n"},
        "GET",
        GCE + "/zones/us-central1-a/instanceGroups",
        {"params": {"maxResults": 5}},
        {"instance_groups": [{"name": "web", "size": 3}], "next_page_token": "n"},
    ),
    (
        "gcp.compute.list_instance_group_instances",
        {"zone": "us-central1-a", "group": "web", "running_only": True},
        {"items": [{"instance": "https://x/instances/vm-1", "status": "RUNNING"}]},
        "POST",
        GCE + "/zones/us-central1-a/instanceGroups/web/listInstances",
        {"json": {"instanceState": "RUNNING"}},
        {"instances": [{"status": "RUNNING"}]},
    ),
    (
        "gcp.compute.list_disk_types",
        {"zone": "us-central1-a"},
        {"items": [{"name": "pd-ssd", "defaultDiskSizeGb": "100"}]},
        "GET",
        GCE + "/zones/us-central1-a/diskTypes",
        {},
        {"disk_types": [{"name": "pd-ssd", "default_disk_size_gb": "100"}]},
    ),
    (
        "gcp.compute.list_target_https_proxies",
        {},
        {"items": [{"name": "lb", "sslCertificates": ["c1"]}]},
        "GET",
        GCE + "/global/targetHttpsProxies",
        {},
        {"target_https_proxies": [{"name": "lb", "ssl_certificates": ["c1"]}]},
    ),
    (
        "gcp.compute.list_target_http_proxies",
        {},
        {"items": [{"name": "lb", "urlMap": "u"}]},
        "GET",
        GCE + "/global/targetHttpProxies",
        {},
        {"target_http_proxies": [{"url_map": "u"}]},
    ),
    (
        "gcp.compute.list_url_maps",
        {"filter": "name = web-*"},
        {"items": [{"name": "web", "defaultService": "bs"}]},
        "GET",
        GCE + "/global/urlMaps",
        {"params": {"filter": "name = web-*"}},
        {"url_maps": [{"default_service": "bs"}]},
    ),
    (
        "gcp.compute.get_url_map",
        {"url_map": "web"},
        {"name": "web", "pathMatchers": [{"name": "pm"}]},
        "GET",
        GCE + "/global/urlMaps/web",
        {},
        {"url_map": {"name": "web", "path_matchers": [{"name": "pm"}]}},
    ),
    (
        "gcp.compute.list_security_policies",
        {},
        {"items": [{"name": "armor", "rules": [{}, {}]}]},
        "GET",
        GCE + "/global/securityPolicies",
        {},
        {"security_policies": [{"name": "armor", "rule_count": 2}]},
    ),
    (
        "gcp.compute.get_security_policy",
        {"security_policy": "armor"},
        {"name": "armor", "rules": [{"priority": 1000, "action": "deny(403)"}]},
        "GET",
        GCE + "/global/securityPolicies/armor",
        {},
        {"security_policy": {"rules": [{"priority": 1000, "action": "deny(403)"}]}},
    ),
    (
        "gcp.compute.list_interconnects",
        {},
        {"items": [{"name": "ic", "state": "ACTIVE"}]},
        "GET",
        GCE + "/global/interconnects",
        {},
        {"interconnects": [{"state": "ACTIVE"}]},
    ),
    (
        "gcp.compute.list_target_pools",
        {"region": "us-central1"},
        {"items": [{"name": "tp", "instances": ["i1"]}]},
        "GET",
        GCE + "/regions/us-central1/targetPools",
        {},
        {"target_pools": [{"name": "tp", "instances": ["i1"]}]},
    ),
    (
        "gcp.compute.list_vpn_gateways",
        {"region": "us-central1"},
        {"items": [{"name": "gw", "vpnInterfaces": [{"ipAddress": "34.1.1.1"}]}]},
        "GET",
        GCE + "/regions/us-central1/vpnGateways",
        {},
        {"vpn_gateways": [{"interfaces": ["34.1.1.1"]}]},
    ),
    (
        "gcp.compute.list_vpn_tunnels",
        {"region": "us-central1"},
        {
            "items": [
                {"name": "t1", "status": "ESTABLISHED", "sharedSecret": "*************"}
            ]
        },
        "GET",
        GCE + "/regions/us-central1/vpnTunnels",
        {},
        {"vpn_tunnels": [{"name": "t1", "status": "ESTABLISHED"}]},
    ),
    (
        "gcp.compute.list_resource_policies",
        {"region": "us-central1"},
        {
            "items": [
                {
                    "name": "daily",
                    "snapshotSchedulePolicy": {"schedule": {"dailySchedule": {}}},
                }
            ]
        },
        "GET",
        GCE + "/regions/us-central1/resourcePolicies",
        {},
        {
            "resource_policies": [
                {"name": "daily", "snapshot_schedule": {"dailySchedule": {}}}
            ]
        },
    ),
]


@pytest.mark.parametrize("case", COMPUTE_P3_CASES, ids=lambda c: c[0])
def test_compute_images_networks_templates_lb(case):
    _assert_case(*case)


def test_compute_vpn_tunnel_listing_omits_shared_secret():
    result, _, _, _ = _call(
        "gcp.compute.list_vpn_tunnels",
        {"region": "us-central1"},
        {"items": [{"name": "t1", "sharedSecret": "s", "sharedSecretHash": "h"}]},
    )
    assert "shared_secret" not in result["vpn_tunnels"][0]
    assert "s" not in result["vpn_tunnels"][0].values()


def test_compute_create_image_needs_a_source():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute("gcp.compute.create_image", {"name": "x"}, CREDS)
    assert exc.value.code == BAD_REQUEST


def test_compute_create_image_generates_request_id():
    _, _, _, kwargs = _call(
        "gcp.compute.create_image",
        {"name": "x", "source_image": "projects/p/global/images/i"},
        OP,
    )
    assert len(kwargs["params"]["requestId"]) == 36


@patch("adapter.requests.Session.request")
def test_compute_update_subnetwork_sends_fingerprint(mock_request):
    mock_request.side_effect = [
        MockResponse(200, {"name": "apps", "fingerprint": "fp1"}),
        MockResponse(200, OP),
    ]
    _make_adapter().execute(
        "gcp.compute.update_subnetwork",
        {"region": "us-central1", "subnetwork": "apps", "flow_logs": False},
        CREDS,
    )
    method, url = mock_request.call_args.args[:2]
    assert (method, url) == ("PATCH", GCE + "/regions/us-central1/subnetworks/apps")
    assert mock_request.call_args.kwargs["json"] == {
        "logConfig": {"enable": False},
        "fingerprint": "fp1",
    }


# --- GKE: labels, maintenance, node pool upgrades, cancel ---


GKE_P3_CASES = [
    (
        "gcp.container.update_node_pool",
        {
            "location": "us-central1",
            "cluster": "prod",
            "node_pool": "default-pool",
            "machine_type": "e2-standard-4",
            "labels": {"team": "web"},
        },
        GKE_OP,
        "PUT",
        GKE_C + "/nodePools/default-pool",
        {
            "json": {
                "nodeVersion": "-",
                "machineType": "e2-standard-4",
                "labels": {"labels": {"team": "web"}},
            }
        },
        {"operation": {"name": "operation-1", "status": "RUNNING"}},
    ),
    (
        "gcp.container.cancel_operation",
        {"location": "us-central1", "operation": "operation-1"},
        None,
        "POST",
        GKE + "/us-central1/operations/operation-1:cancel",
        {"json": {}},
        {"status": "cancelled", "operation": "operation-1"},
    ),
]


@pytest.mark.parametrize("case", GKE_P3_CASES, ids=lambda c: c[0])
def test_gke_node_pools_and_operations(case):
    _assert_case(*case)


@patch("adapter.requests.Session.request")
def test_gke_set_labels_uses_fingerprint(mock_request):
    mock_request.side_effect = [
        MockResponse(200, {"name": "prod", "labelFingerprint": "fp9"}),
        MockResponse(200, GKE_OP),
    ]
    result = _make_adapter().execute(
        "gcp.container.set_resource_labels",
        {"location": "us-central1", "cluster": "prod", "labels": {"env": "prod"}},
        CREDS,
    )
    method, url = mock_request.call_args.args[:2]
    assert (method, url) == ("POST", GKE_C + ":setResourceLabels")
    assert mock_request.call_args.kwargs["json"] == {
        "resourceLabels": {"env": "prod"},
        "labelFingerprint": "fp9",
    }
    assert result["operation"]["name"] == "operation-1"


@patch("adapter.requests.Session.request")
def test_gke_recurring_maintenance_window(mock_request):
    mock_request.side_effect = [
        MockResponse(200, {"maintenancePolicy": {"resourceVersion": "rv1"}}),
        MockResponse(200, GKE_OP),
    ]
    _make_adapter().execute(
        "gcp.container.set_maintenance_policy",
        {
            "location": "us-central1",
            "cluster": "prod",
            "start_time": "2026-01-03T01:00:00Z",
            "end_time": "2026-01-03T05:00:00Z",
            "recurrence": "FREQ=WEEKLY;BYDAY=SA",
        },
        CREDS,
    )
    method, url = mock_request.call_args.args[:2]
    assert (method, url) == ("POST", GKE_C + ":setMaintenancePolicy")
    assert mock_request.call_args.kwargs["json"] == {
        "maintenancePolicy": {
            "window": {
                "recurringWindow": {
                    "window": {
                        "startTime": "2026-01-03T01:00:00Z",
                        "endTime": "2026-01-03T05:00:00Z",
                    },
                    "recurrence": "FREQ=WEEKLY;BYDAY=SA",
                }
            },
            "resourceVersion": "rv1",
        }
    }


def test_gke_maintenance_needs_a_window():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.container.set_maintenance_policy",
            {"location": "us-central1", "cluster": "prod", "start_time": "x"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


# --- Cloud SQL: clone, failover, replicas, restore, users, certs ---


SQL_P3_CASES = [
    (
        "gcp.sql.clone_instance",
        {
            "instance": "pg-main",
            "destination_instance": "pg-copy",
            "point_in_time": "2026-10-01T00:00:00Z",
        },
        SQL_OP,
        "POST",
        SQL + "/pg-main/clone",
        {
            "json": {
                "cloneContext": {
                    "destinationInstanceName": "pg-copy",
                    "pointInTime": "2026-10-01T00:00:00Z",
                }
            }
        },
        {"operation": {"name": "op-sql-2", "status": "PENDING"}},
    ),
    (
        "gcp.sql.promote_replica",
        {"instance": "pg-replica"},
        SQL_OP,
        "POST",
        SQL + "/pg-replica/promoteReplica",
        {},
        {"operation": {"name": "op-sql-2"}},
    ),
    (
        "gcp.sql.restore_backup",
        {"instance": "pg-main", "backup_id": 1700},
        SQL_OP,
        "POST",
        SQL + "/pg-main/restoreBackup",
        {
            "json": {
                "restoreBackupContext": {
                    "backupRunId": "1700",
                    "instanceId": "pg-main",
                    "project": "my-project",
                }
            }
        },
        {"operation": {"name": "op-sql-2"}},
    ),
    (
        "gcp.sql.update_user",
        {"instance": "pg-main", "user": "app", "password": "n3w-pass"},
        SQL_OP,
        "PUT",
        SQL + "/pg-main/users",
        {"params": {"name": "app"}, "json": {"name": "app", "password": "n3w-pass"}},
        {"operation": {"name": "op-sql-2"}},
    ),
    (
        "gcp.sql.list_ssl_certs",
        {"instance": "pg-main"},
        {
            "items": [
                {
                    "commonName": "laptop",
                    "sha1Fingerprint": "ab12",
                    "cert": "-----BEGIN CERTIFICATE-----",
                }
            ]
        },
        "GET",
        SQL + "/pg-main/sslCerts",
        {},
        {"ssl_certs": [{"common_name": "laptop", "sha1_fingerprint": "ab12"}]},
    ),
    (
        "gcp.sql.delete_ssl_cert",
        {"instance": "pg-main", "sha1_fingerprint": "ab12"},
        SQL_OP,
        "DELETE",
        SQL + "/pg-main/sslCerts/ab12",
        {},
        {"operation": {"name": "op-sql-2"}},
    ),
]


@pytest.mark.parametrize("case", SQL_P3_CASES, ids=lambda c: c[0])
def test_sql_clone_restore_users_certs(case):
    _assert_case(*case)


@patch("adapter.requests.Session.request")
def test_sql_failover_sends_settings_version(mock_request):
    mock_request.side_effect = [
        MockResponse(200, {"name": "pg-main", "settings": {"settingsVersion": "17"}}),
        MockResponse(200, SQL_OP),
    ]
    _make_adapter().execute("gcp.sql.failover_instance", {"instance": "pg-main"}, CREDS)
    method, url = mock_request.call_args.args[:2]
    assert (method, url) == ("POST", SQL + "/pg-main/failover")
    assert mock_request.call_args.kwargs["json"] == {
        "failoverContext": {"settingsVersion": "17"}
    }


def test_sql_clone_needs_destination():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.sql.clone_instance", {"instance": "pg-main"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST


# --- Cloud Logging: log views, linked datasets, settings ---


LOG_BUCKET = LOGGING + "/locations/global/buckets/_Default"
LOGGING_P3_CASES = [
    (
        "gcp.logging.create_log_view",
        {"log_bucket": "_Default", "view": "web", "filter": 'LOG_ID("stdout")'},
        {"name": "v", "filter": 'LOG_ID("stdout")'},
        "POST",
        LOG_BUCKET + "/views",
        {"params": {"viewId": "web"}, "json": {"filter": 'LOG_ID("stdout")'}},
        {"view": {"filter": 'LOG_ID("stdout")'}},
    ),
    (
        "gcp.logging.update_log_view",
        {"log_bucket": "_Default", "view": "web", "description": "d"},
        {"name": "v", "description": "d"},
        "PATCH",
        LOG_BUCKET + "/views/web",
        {"params": {"updateMask": "description"}, "json": {"description": "d"}},
        {"view": {"description": "d"}},
    ),
    (
        "gcp.logging.delete_log_view",
        {"log_bucket": "_Default", "view": "web"},
        None,
        "DELETE",
        LOG_BUCKET + "/views/web",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.logging.list_links",
        {"log_bucket": "_Default"},
        {"links": [{"name": "l", "bigqueryDataset": {"datasetId": "app_logs"}}]},
        "GET",
        LOG_BUCKET + "/links",
        {},
        {"links": [{"name": "l", "dataset": "app_logs"}]},
    ),
    (
        "gcp.logging.create_link",
        {"log_bucket": "_Default", "link": "app_logs"},
        LRO,
        "POST",
        LOG_BUCKET + "/links",
        {"params": {"linkId": "app_logs"}, "json": {}},
        {"status": "accepted", "operation": "operations/op-1"},
    ),
    (
        "gcp.logging.delete_link",
        {"log_bucket": "_Default", "link": "app_logs"},
        LRO,
        "DELETE",
        LOG_BUCKET + "/links/app_logs",
        {},
        {"status": "accepted"},
    ),
    (
        "gcp.logging.get_settings",
        {},
        {"name": "s", "storageLocation": "europe-west1"},
        "GET",
        LOGGING + "/settings",
        {},
        {"settings": {"storage_location": "europe-west1"}},
    ),
    (
        "gcp.logging.update_settings",
        {"storage_location": "europe-west1", "disable_default_sink": True},
        {"storageLocation": "europe-west1", "disableDefaultSink": True},
        "PATCH",
        LOGGING + "/settings",
        {
            "params": {"updateMask": "storageLocation,disableDefaultSink"},
            "json": {"storageLocation": "europe-west1", "disableDefaultSink": True},
        },
        {"settings": {"disable_default_sink": True}},
    ),
    (
        "gcp.logging.get_cmek_settings",
        {},
        {"kmsKeyName": "k", "serviceAccountId": "sa@x"},
        "GET",
        LOGGING + "/cmekSettings",
        {},
        {"cmek_settings": {"kms_key_name": "k", "service_account_id": "sa@x"}},
    ),
]


@pytest.mark.parametrize("case", LOGGING_P3_CASES, ids=lambda c: c[0])
def test_logging_views_links_settings(case):
    _assert_case(*case)


# --- Service Usage batches; Cloud Billing accounts and catalog ---


SU_P3_CASES = [
    (
        "gcp.serviceusage.batch_enable_services",
        {"services": ["run.googleapis.com", "pubsub.googleapis.com"]},
        LRO,
        "POST",
        "https://serviceusage.googleapis.com/v1/projects/my-project/services:batchEnable",
        {"json": {"serviceIds": ["run.googleapis.com", "pubsub.googleapis.com"]}},
        {"status": "accepted", "operation": "operations/op-1"},
    ),
    (
        "gcp.serviceusage.batch_get_services",
        {"services": ["run.googleapis.com"]},
        {
            "services": [
                {"name": "projects/1/services/run.googleapis.com", "state": "ENABLED"}
            ]
        },
        "GET",
        "https://serviceusage.googleapis.com/v1/projects/my-project/services:batchGet",
        {"params": {"names": ["projects/my-project/services/run.googleapis.com"]}},
        {"services": [{"state": "ENABLED"}]},
    ),
    (
        "gcp.serviceusage.get_operation",
        {"operation": "operations/acf.p2-123"},
        {"name": "operations/acf.p2-123", "done": True, "metadata": {"k": "v"}},
        "GET",
        "https://serviceusage.googleapis.com/v1/operations/acf.p2-123",
        {},
        {"done": True, "metadata": {"k": "v"}},
    ),
    (
        "gcp.billing.get_account",
        {"billing_account": "billingAccounts/012345-6789AB-CDEF01"},
        {
            "name": "billingAccounts/012345-6789AB-CDEF01",
            "open": True,
            "currencyCode": "EUR",
        },
        "GET",
        "https://cloudbilling.googleapis.com/v1/billingAccounts/012345-6789AB-CDEF01",
        {},
        {
            "billing_account": {
                "open": True,
                "currency_code": "EUR",
                "account_id": "012345-6789AB-CDEF01",
            }
        },
    ),
    (
        "gcp.billing.list_services",
        {"page_size": 100},
        {
            "services": [
                {"serviceId": "6F81-5844-456A", "displayName": "Compute Engine"}
            ]
        },
        "GET",
        "https://cloudbilling.googleapis.com/v1/services",
        {"params": {"pageSize": 100}},
        {"services": [{"service_id": "6F81-5844-456A"}]},
    ),
    (
        "gcp.billing.list_skus",
        {"service": "services/6F81-5844-456A", "currency_code": "EUR"},
        {"skus": [{"skuId": "s1", "category": {"resourceFamily": "Compute"}}]},
        "GET",
        "https://cloudbilling.googleapis.com/v1/services/6F81-5844-456A/skus",
        {"params": {"currencyCode": "EUR"}},
        {"skus": [{"sku_id": "s1", "category": {"resourceFamily": "Compute"}}]},
    ),
]


@pytest.mark.parametrize("case", SU_P3_CASES, ids=lambda c: c[0])
def test_service_usage_batches_and_billing_catalog(case):
    _assert_case(*case)


def test_batch_enable_caps_at_twenty():
    names = [f"s{n}.googleapis.com" for n in range(21)]
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.serviceusage.batch_enable_services", {"services": names}, CREDS
        )
    assert exc.value.code == BAD_REQUEST


# --- IAM: workload identity federation and deny policies ---


WIF = IAM + "/projects/my-project/locations/global/workloadIdentityPools"
DENY_BASE = (
    "https://iam.googleapis.com/v2/policies/"
    "cloudresourcemanager.googleapis.com%2Fprojects%2Fmy-project/denypolicies"
)
IAM_P3_CASES = [
    (
        "gcp.iam.list_workload_identity_pools",
        {"show_deleted": True},
        {"workloadIdentityPools": [{"name": "p", "state": "ACTIVE"}]},
        "GET",
        WIF,
        {"params": {"showDeleted": True}},
        {"workload_identity_pools": [{"state": "ACTIVE"}]},
    ),
    (
        "gcp.iam.get_workload_identity_pool",
        {"pool": "github"},
        {"name": "p", "displayName": "GitHub"},
        "GET",
        WIF + "/github",
        {},
        {"pool": {"display_name": "GitHub"}},
    ),
    (
        "gcp.iam.create_workload_identity_pool",
        {"pool": "github", "display_name": "GitHub"},
        LRO,
        "POST",
        WIF,
        {
            "params": {"workloadIdentityPoolId": "github"},
            "json": {"displayName": "GitHub"},
        },
        {"status": "accepted"},
    ),
    (
        "gcp.iam.update_workload_identity_pool",
        {"pool": "github", "disabled": True},
        LRO,
        "PATCH",
        WIF + "/github",
        {"params": {"updateMask": "disabled"}, "json": {"disabled": True}},
        {"status": "accepted"},
    ),
    (
        "gcp.iam.delete_workload_identity_pool",
        {"pool": "github"},
        LRO,
        "DELETE",
        WIF + "/github",
        {},
        {"status": "accepted"},
    ),
    (
        "gcp.iam.undelete_workload_identity_pool",
        {"pool": "github"},
        LRO,
        "POST",
        WIF + "/github:undelete",
        {"json": {}},
        {"status": "accepted"},
    ),
    (
        "gcp.iam.list_workload_identity_providers",
        {"pool": "github"},
        {
            "workloadIdentityPoolProviders": [
                {"name": "gh", "oidc": {"issuerUri": "https://t"}}
            ]
        },
        "GET",
        WIF + "/github/providers",
        {},
        {"workload_identity_pool_providers": [{"issuer_uri": "https://t"}]},
    ),
    (
        "gcp.iam.get_workload_identity_provider",
        {"pool": "github", "provider": "actions"},
        {"name": "gh", "attributeMapping": {"google.subject": "assertion.sub"}},
        "GET",
        WIF + "/github/providers/actions",
        {},
        {"provider": {"attribute_mapping": {"google.subject": "assertion.sub"}}},
    ),
    (
        "gcp.iam.create_workload_identity_provider",
        {
            "pool": "github",
            "provider": "actions",
            "issuer_uri": "https://token.actions.githubusercontent.com",
            "attribute_mapping": {"google.subject": "assertion.sub"},
            "attribute_condition": "assertion.repository_owner == 'acme'",
        },
        LRO,
        "POST",
        WIF + "/github/providers",
        {
            "params": {"workloadIdentityPoolProviderId": "actions"},
            "json": {
                "attributeMapping": {"google.subject": "assertion.sub"},
                "attributeCondition": "assertion.repository_owner == 'acme'",
                "oidc": {"issuerUri": "https://token.actions.githubusercontent.com"},
            },
        },
        {"status": "accepted"},
    ),
    (
        "gcp.iam.delete_workload_identity_provider",
        {"pool": "github", "provider": "actions"},
        LRO,
        "DELETE",
        WIF + "/github/providers/actions",
        {},
        {"status": "accepted"},
    ),
    (
        "gcp.iam.list_deny_policies",
        {},
        {"policies": [{"name": "policies/x/denypolicies/no-delete", "etag": "e"}]},
        "GET",
        DENY_BASE,
        {},
        {"policies": [{"etag": "e"}]},
    ),
    (
        "gcp.iam.get_deny_policy",
        {
            "resource": "//cloudresourcemanager.googleapis.com/folders/123",
            "policy": "no-delete",
        },
        {"name": "n", "rules": [{"denyRule": {"deniedPrincipals": ["a"]}}]},
        "GET",
        "https://iam.googleapis.com/v2/policies/"
        "cloudresourcemanager.googleapis.com%2Ffolders%2F123/denypolicies/no-delete",
        {},
        {"policy": {"rules": [{"deniedPrincipals": ["a"]}]}},
    ),
    (
        "gcp.iam.create_deny_policy",
        {
            "policy": "no-delete",
            "rules": [
                {
                    "denied_principals": ["principalSet://goog/public:all"],
                    "denied_permissions": [
                        "cloudresourcemanager.googleapis.com/projects.delete"
                    ],
                }
            ],
        },
        LRO,
        "POST",
        DENY_BASE,
        {
            "params": {"policyId": "no-delete"},
            "json": {
                "rules": [
                    {
                        "denyRule": {
                            "deniedPrincipals": ["principalSet://goog/public:all"],
                            "deniedPermissions": [
                                "cloudresourcemanager.googleapis.com/projects.delete"
                            ],
                        }
                    }
                ]
            },
        },
        {"status": "accepted"},
    ),
    (
        "gcp.iam.delete_deny_policy",
        {"policy": "no-delete", "etag": "e"},
        LRO,
        "DELETE",
        DENY_BASE + "/no-delete",
        {"params": {"etag": "e"}},
        {"status": "accepted"},
    ),
]


@pytest.mark.parametrize("case", IAM_P3_CASES, ids=lambda c: c[0])
def test_iam_federation_and_deny_policies(case):
    _assert_case(*case)


@pytest.mark.parametrize(
    "params",
    [
        {"pool": "github", "provider": "actions", "attribute_mapping": {}},
        {
            "pool": "github",
            "provider": "actions",
            "issuer_uri": "https://x",
            "aws_account_id": "1",
            "attribute_mapping": {},
        },
        {"pool": "github", "provider": "A!", "issuer_uri": "https://x"},
    ],
)
def test_iam_provider_validation(params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.iam.create_workload_identity_provider", params, CREDS
        )
    assert exc.value.code == BAD_REQUEST


def test_iam_deny_rule_needs_permissions():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.iam.create_deny_policy",
            {"policy": "p", "rules": [{"denied_principals": ["x"]}]},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


# --- Cloud Monitoring: services, SLOs, snoozes, dashboards, metrics ---


MON_V1 = "https://monitoring.googleapis.com/v1/projects/my-project"
MON_P3_CASES = [
    (
        "gcp.monitoring.list_services",
        {"filter": "cloud_run:*"},
        {"services": [{"name": "s", "displayName": "API", "cloudRun": {}}]},
        "GET",
        MON + "/services",
        {"params": {"filter": "cloud_run:*"}},
        {"services": [{"display_name": "API", "kind": "cloudRun"}]},
    ),
    (
        "gcp.monitoring.get_service",
        {"service": "checkout"},
        {"name": "s", "custom": {}},
        "GET",
        MON + "/services/checkout",
        {},
        {"service": {"kind": "custom"}},
    ),
    (
        "gcp.monitoring.create_service",
        {"service": "checkout", "display_name": "Checkout"},
        {"name": "s", "displayName": "Checkout", "custom": {}},
        "POST",
        MON + "/services",
        {
            "params": {"serviceId": "checkout"},
            "json": {"displayName": "Checkout", "custom": {}},
        },
        {"service": {"display_name": "Checkout"}},
    ),
    (
        "gcp.monitoring.delete_service",
        {"service": "checkout"},
        None,
        "DELETE",
        MON + "/services/checkout",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.monitoring.list_slos",
        {"service": "checkout"},
        {"serviceLevelObjectives": [{"name": "o", "goal": 0.99}]},
        "GET",
        MON + "/services/checkout/serviceLevelObjectives",
        {},
        {"service_level_objectives": [{"goal": 0.99}]},
    ),
    (
        "gcp.monitoring.get_slo",
        {"service": "checkout", "slo": "avail"},
        {"name": "o", "rollingPeriod": "2419200s"},
        "GET",
        MON + "/services/checkout/serviceLevelObjectives/avail",
        {},
        {"slo": {"rolling_period": "2419200s"}},
    ),
    (
        "gcp.monitoring.create_slo",
        {
            "service": "checkout",
            "slo": "avail",
            "goal": 0.995,
            "rolling_period_days": 7,
            "good_filter": "g",
            "total_filter": "t",
        },
        {"name": "o", "goal": 0.995},
        "POST",
        MON + "/services/checkout/serviceLevelObjectives",
        {
            "params": {"serviceLevelObjectiveId": "avail"},
            "json": {
                "goal": 0.995,
                "serviceLevelIndicator": {
                    "requestBased": {
                        "goodTotalRatio": {
                            "goodServiceFilter": "g",
                            "totalServiceFilter": "t",
                        }
                    }
                },
                "rollingPeriod": "604800s",
            },
        },
        {"slo": {"goal": 0.995}},
    ),
    (
        "gcp.monitoring.delete_slo",
        {"service": "checkout", "slo": "avail"},
        None,
        "DELETE",
        MON + "/services/checkout/serviceLevelObjectives/avail",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.monitoring.list_snoozes",
        {},
        {"snoozes": [{"name": "z", "interval": {"endTime": "e"}}]},
        "GET",
        MON + "/snoozes",
        {},
        {"snoozes": [{"end_time": "e"}]},
    ),
    (
        "gcp.monitoring.create_snooze",
        {
            "display_name": "DB upgrade",
            "alert_policies": ["projects/my-project/alertPolicies/123"],
            "start_time": "2026-11-01T00:00:00Z",
            "end_time": "2026-11-01T02:00:00Z",
        },
        {"name": "z", "criteria": {"policies": ["p"]}},
        "POST",
        MON + "/snoozes",
        {
            "json": {
                "displayName": "DB upgrade",
                "criteria": {"policies": ["projects/my-project/alertPolicies/123"]},
                "interval": {
                    "startTime": "2026-11-01T00:00:00Z",
                    "endTime": "2026-11-01T02:00:00Z",
                },
            }
        },
        {"snooze": {"alert_policies": ["p"]}},
    ),
    (
        "gcp.monitoring.update_snooze",
        {"snooze": "z1", "display_name": "renamed"},
        {"name": "z", "displayName": "renamed"},
        "PATCH",
        MON + "/snoozes/z1",
        {"params": {"updateMask": "display_name"}, "json": {"displayName": "renamed"}},
        {"snooze": {"display_name": "renamed"}},
    ),
    (
        "gcp.monitoring.list_dashboards",
        {"page_size": 10},
        {"dashboards": [{"name": "d", "displayName": "Ops", "gridLayout": {}}]},
        "GET",
        MON_V1 + "/dashboards",
        {"params": {"pageSize": 10}},
        {"dashboards": [{"display_name": "Ops"}]},
    ),
    (
        "gcp.monitoring.get_dashboard",
        {"dashboard": "projects/1/dashboards/abc"},
        {"name": "d", "gridLayout": {"columns": "2"}},
        "GET",
        MON_V1 + "/dashboards/abc",
        {},
        {"dashboard": {"gridLayout": {"columns": "2"}}},
    ),
    (
        "gcp.monitoring.create_dashboard",
        {"display_name": "Ops", "layout_type": "gridLayout", "layout": {"columns": 2}},
        {"name": "d", "displayName": "Ops"},
        "POST",
        MON_V1 + "/dashboards",
        {"json": {"displayName": "Ops", "gridLayout": {"columns": 2}}},
        {"dashboard": {"name": "d"}},
    ),
    (
        "gcp.monitoring.delete_dashboard",
        {"dashboard": "abc"},
        None,
        "DELETE",
        MON_V1 + "/dashboards/abc",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.monitoring.create_metric_descriptor",
        {
            "type": "custom.googleapis.com/checkout/latency",
            "metric_kind": "GAUGE",
            "value_type": "DOUBLE",
            "unit": "ms",
            "labels": ["region"],
        },
        {"type": "custom.googleapis.com/checkout/latency", "metricKind": "GAUGE"},
        "POST",
        MON + "/metricDescriptors",
        {
            "json": {
                "type": "custom.googleapis.com/checkout/latency",
                "metricKind": "GAUGE",
                "valueType": "DOUBLE",
                "unit": "ms",
                "labels": [{"key": "region", "valueType": "STRING"}],
            }
        },
        {"metric_descriptor": {"metric_kind": "GAUGE"}},
    ),
    (
        "gcp.monitoring.delete_metric_descriptor",
        {"type": "custom.googleapis.com/checkout/latency"},
        None,
        "DELETE",
        MON + "/metricDescriptors/custom.googleapis.com/checkout/latency",
        {},
        {"status": "deleted"},
    ),
]


@pytest.mark.parametrize("case", MON_P3_CASES, ids=lambda c: c[0])
def test_monitoring_slos_snoozes_dashboards(case):
    _assert_case(*case)


@pytest.mark.parametrize(
    "cap,params",
    [
        (
            "gcp.monitoring.delete_metric_descriptor",
            {"type": "compute.googleapis.com/x"},
        ),
        (
            "gcp.monitoring.create_metric_descriptor",
            {"type": "x", "metric_kind": "GAUGE"},
        ),
        (
            "gcp.monitoring.create_dashboard",
            {"display_name": "d", "layout_type": "x", "layout": {}},
        ),
    ],
)
def test_monitoring_rejects_bad_input(cap, params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(cap, params, CREDS)
    assert exc.value.code == BAD_REQUEST


@patch("adapter.requests.Session.request")
def test_monitoring_end_snooze_keeps_start(mock_request):
    mock_request.side_effect = [
        MockResponse(200, {"interval": {"startTime": "s", "endTime": "e"}}),
        MockResponse(200, {"name": "z"}),
    ]
    _make_adapter().execute(
        "gcp.monitoring.update_snooze", {"snooze": "z1", "end_time": "now"}, CREDS
    )
    assert mock_request.call_args.kwargs["json"] == {
        "interval": {"startTime": "s", "endTime": "now"}
    }
    assert mock_request.call_args.kwargs["params"] == {"updateMask": "interval"}


# --- Cloud Build: private worker pools and repository connections ---


CB_LOC = CB + "/locations/us-central1"
CB_V2 = "https://cloudbuild.googleapis.com/v2/projects/my-project/locations/us-central1"
CB_P3_CASES = [
    (
        "gcp.cloudbuild.list_worker_pools",
        {"location": "us-central1"},
        {
            "workerPools": [
                {
                    "name": "wp",
                    "privatePoolV1Config": {
                        "workerConfig": {"machineType": "e2-standard-4"}
                    },
                }
            ]
        },
        "GET",
        CB_LOC + "/workerPools",
        {},
        {"worker_pools": [{"machine_type": "e2-standard-4"}]},
    ),
    (
        "gcp.cloudbuild.get_worker_pool",
        {"location": "us-central1", "worker_pool": "wp"},
        {"name": "wp", "state": "RUNNING"},
        "GET",
        CB_LOC + "/workerPools/wp",
        {},
        {"worker_pool": {"state": "RUNNING"}},
    ),
    (
        "gcp.cloudbuild.create_worker_pool",
        {
            "location": "us-central1",
            "worker_pool": "wp",
            "machine_type": "e2-standard-4",
            "disk_size_gb": 200,
            "no_external_ip": True,
        },
        LRO,
        "POST",
        CB_LOC + "/workerPools",
        {
            "params": {"workerPoolId": "wp"},
            "json": {
                "privatePoolV1Config": {
                    "workerConfig": {
                        "machineType": "e2-standard-4",
                        "diskSizeGb": "200",
                    },
                    "networkConfig": {"egressOption": "NO_PUBLIC_EGRESS"},
                }
            },
        },
        {"status": "accepted"},
    ),
    (
        "gcp.cloudbuild.delete_worker_pool",
        {"location": "us-central1", "worker_pool": "wp"},
        LRO,
        "DELETE",
        CB_LOC + "/workerPools/wp",
        {},
        {"status": "accepted"},
    ),
    (
        "gcp.cloudbuild.list_connections",
        {"location": "us-central1"},
        {
            "connections": [
                {
                    "name": "gh",
                    "githubConfig": {
                        "authorizerCredential": {
                            "oauthTokenSecretVersion": "projects/p/secrets/t/versions/1"
                        }
                    },
                    "installationState": {"stage": "COMPLETE"},
                }
            ]
        },
        "GET",
        CB_V2 + "/connections",
        {},
        {"connections": [{"host": "github", "installation_stage": "COMPLETE"}]},
    ),
    (
        "gcp.cloudbuild.get_connection",
        {"location": "us-central1", "connection": "gh"},
        {"name": "gh", "gitlabConfig": {}},
        "GET",
        CB_V2 + "/connections/gh",
        {},
        {"connection": {"host": "gitlab"}},
    ),
    (
        "gcp.cloudbuild.delete_connection",
        {"location": "us-central1", "connection": "gh"},
        LRO,
        "DELETE",
        CB_V2 + "/connections/gh",
        {},
        {"status": "accepted"},
    ),
    (
        "gcp.cloudbuild.list_repositories",
        {"location": "us-central1", "connection": "gh"},
        {
            "repositories": [
                {"name": "r", "remoteUri": "https://github.com/acme/app.git"}
            ]
        },
        "GET",
        CB_V2 + "/connections/gh/repositories",
        {},
        {"repositories": [{"remote_uri": "https://github.com/acme/app.git"}]},
    ),
]


@pytest.mark.parametrize("case", CB_P3_CASES, ids=lambda c: c[0])
def test_cloud_build_pools_and_connections(case):
    _assert_case(*case)


def test_cloud_build_connection_hides_secret_references():
    result, _, _, _ = _call(
        "gcp.cloudbuild.get_connection",
        {"location": "us-central1", "connection": "gh"},
        {
            "name": "gh",
            "githubConfig": {
                "authorizerCredential": {
                    "oauthTokenSecretVersion": "projects/p/secrets/t"
                }
            },
        },
    )
    assert "secrets" not in str(result)


# --- Cloud DNS: zone edits, server policies, response policies ---


DNS_PROJECT = "https://dns.googleapis.com/dns/v1/projects/my-project"
NET_URL = (
    "https://www.googleapis.com/compute/v1/projects/my-project/global/networks/prod"
)
DNS_P3_CASES = [
    (
        "gcp.dns.update_managed_zone",
        {"zone": "example-com", "description": "public"},
        {"id": "7", "status": "pending", "type": "UPDATE"},
        "PATCH",
        DNS + "/example-com",
        {"json": {"description": "public"}},
        {"operation": {"id": "7", "status": "pending"}},
    ),
    (
        "gcp.dns.list_policies",
        {"page_size": 5},
        {"policies": [{"name": "fwd", "networks": [{"networkUrl": NET_URL}]}]},
        "GET",
        DNS_PROJECT + "/policies",
        {"params": {"maxResults": 5}},
        {"policies": [{"name": "fwd", "networks": [NET_URL]}]},
    ),
    (
        "gcp.dns.get_policy",
        {"policy": "fwd"},
        {"name": "fwd", "enableLogging": True},
        "GET",
        DNS_PROJECT + "/policies/fwd",
        {},
        {"policy": {"enable_logging": True}},
    ),
    (
        "gcp.dns.create_policy",
        {
            "policy": "fwd",
            "networks": ["prod"],
            "enable_inbound_forwarding": True,
            "alternative_name_servers": ["10.0.0.53"],
        },
        {"name": "fwd"},
        "POST",
        DNS_PROJECT + "/policies",
        {
            "json": {
                "name": "fwd",
                "networks": [{"networkUrl": NET_URL}],
                "enableInboundForwarding": True,
                "enableLogging": False,
                "description": "",
                "alternativeNameServerConfig": {
                    "targetNameServers": [{"ipv4Address": "10.0.0.53"}]
                },
            }
        },
        {"policy": {"name": "fwd"}},
    ),
    (
        "gcp.dns.delete_policy",
        {"policy": "fwd"},
        None,
        "DELETE",
        DNS_PROJECT + "/policies/fwd",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.dns.list_response_policies",
        {},
        {"responsePolicies": [{"responsePolicyName": "rp"}]},
        "GET",
        DNS_PROJECT + "/responsePolicies",
        {},
        {"response_policies": [{"response_policy_name": "rp"}]},
    ),
    (
        "gcp.dns.create_response_policy",
        {"response_policy": "rp", "networks": ["prod"]},
        {"responsePolicyName": "rp"},
        "POST",
        DNS_PROJECT + "/responsePolicies",
        {
            "json": {
                "responsePolicyName": "rp",
                "networks": [{"networkUrl": NET_URL}],
                "description": "",
            }
        },
        {"response_policy": {"response_policy_name": "rp"}},
    ),
    (
        "gcp.dns.delete_response_policy",
        {"response_policy": "rp"},
        None,
        "DELETE",
        DNS_PROJECT + "/responsePolicies/rp",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.dns.list_response_policy_rules",
        {"response_policy": "rp"},
        {
            "responsePolicyRules": [
                {"ruleName": "api", "behavior": "bypassResponsePolicy"}
            ]
        },
        "GET",
        DNS_PROJECT + "/responsePolicies/rp/rules",
        {},
        {"response_policy_rules": [{"rule_name": "api"}]},
    ),
    (
        "gcp.dns.create_response_policy_rule",
        {
            "response_policy": "rp",
            "rule": "api",
            "dns_name": "api.example.com",
            "type": "A",
            "rrdatas": ["10.0.0.5"],
        },
        {"ruleName": "api"},
        "POST",
        DNS_PROJECT + "/responsePolicies/rp/rules",
        {
            "json": {
                "ruleName": "api",
                "dnsName": "api.example.com.",
                "localData": {
                    "localDatas": [
                        {
                            "name": "api.example.com.",
                            "type": "A",
                            "ttl": 300,
                            "rrdatas": ["10.0.0.5"],
                        }
                    ]
                },
            }
        },
        {"rule": {"rule_name": "api"}},
    ),
    (
        "gcp.dns.delete_response_policy_rule",
        {"response_policy": "rp", "rule": "api"},
        None,
        "DELETE",
        DNS_PROJECT + "/responsePolicies/rp/rules/api",
        {},
        {"status": "deleted"},
    ),
]


@pytest.mark.parametrize("case", DNS_P3_CASES, ids=lambda c: c[0])
def test_dns_policies_and_response_policies(case):
    _assert_case(*case)


def test_dns_bypass_rule_has_no_local_data():
    _, _, _, kwargs = _call(
        "gcp.dns.create_response_policy_rule",
        {
            "response_policy": "rp",
            "rule": "r",
            "dns_name": "x.example.com.",
            "bypass": True,
        },
        {"ruleName": "r"},
    )
    assert kwargs["json"] == {
        "ruleName": "r",
        "dnsName": "x.example.com.",
        "behavior": "bypassResponsePolicy",
    }


# --- Cloud KMS: key rings, keys, versions, encrypt, access ---


KMS = "https://cloudkms.googleapis.com/v1/projects/my-project/locations/global/keyRings"
KMS_KEY = {"location": "global", "key_ring": "prod", "crypto_key": "db"}
KMS_VER = {**KMS_KEY, "version": "3"}
KMS_P3_CASES = [
    (
        "gcp.kms.list_key_rings",
        {"location": "global"},
        {"keyRings": [{"name": "projects/p/locations/global/keyRings/prod"}]},
        "GET",
        KMS,
        {},
        {"key_rings": [{"name": "projects/p/locations/global/keyRings/prod"}]},
    ),
    (
        "gcp.kms.get_key_ring",
        {"location": "global", "key_ring": "prod"},
        {"name": "r", "createTime": "t"},
        "GET",
        KMS + "/prod",
        {},
        {"key_ring": {"create_time": "t"}},
    ),
    (
        "gcp.kms.create_key_ring",
        {"location": "global", "key_ring": "prod"},
        {"name": "r"},
        "POST",
        KMS,
        {"params": {"keyRingId": "prod"}, "json": {}},
        {"key_ring": {"name": "r"}},
    ),
    (
        "gcp.kms.list_crypto_keys",
        {"location": "global", "key_ring": "prod", "filter": "purpose=ENCRYPT_DECRYPT"},
        {"cryptoKeys": [{"name": "k", "primary": {"name": "v1", "state": "ENABLED"}}]},
        "GET",
        KMS + "/prod/cryptoKeys",
        {"params": {"filter": "purpose=ENCRYPT_DECRYPT"}},
        {"crypto_keys": [{"primary": {"state": "ENABLED"}}]},
    ),
    (
        "gcp.kms.get_crypto_key",
        KMS_KEY,
        {"name": "k", "versionTemplate": {"algorithm": "GOOGLE_SYMMETRIC_ENCRYPTION"}},
        "GET",
        KMS + "/prod/cryptoKeys/db",
        {},
        {"crypto_key": {"algorithm": "GOOGLE_SYMMETRIC_ENCRYPTION", "primary": None}},
    ),
    (
        "gcp.kms.create_crypto_key",
        {
            "location": "global",
            "key_ring": "prod",
            "crypto_key": "db",
            "protection_level": "HSM",
        },
        {"name": "k", "purpose": "ENCRYPT_DECRYPT"},
        "POST",
        KMS + "/prod/cryptoKeys",
        {
            "params": {"cryptoKeyId": "db"},
            "json": {
                "purpose": "ENCRYPT_DECRYPT",
                "versionTemplate": {
                    "protectionLevel": "HSM",
                    "algorithm": "GOOGLE_SYMMETRIC_ENCRYPTION",
                },
            },
        },
        {"crypto_key": {"purpose": "ENCRYPT_DECRYPT"}},
    ),
    (
        "gcp.kms.update_crypto_key",
        {**KMS_KEY, "labels": {"team": "data"}},
        {"name": "k", "labels": {"team": "data"}},
        "PATCH",
        KMS + "/prod/cryptoKeys/db",
        {"params": {"updateMask": "labels"}, "json": {"labels": {"team": "data"}}},
        {"crypto_key": {"labels": {"team": "data"}}},
    ),
    (
        "gcp.kms.list_crypto_key_versions",
        {**KMS_KEY, "filter": "state=ENABLED"},
        {"cryptoKeyVersions": [{"name": "v", "state": "ENABLED"}]},
        "GET",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions",
        {"params": {"filter": "state=ENABLED"}},
        {"crypto_key_versions": [{"state": "ENABLED"}]},
    ),
    (
        "gcp.kms.create_crypto_key_version",
        KMS_KEY,
        {"name": "v4", "state": "PENDING_GENERATION"},
        "POST",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions",
        {"json": {}},
        {"version": {"state": "PENDING_GENERATION"}},
    ),
    (
        "gcp.kms.set_primary_version",
        KMS_VER,
        {"name": "k", "primary": {"name": "v3"}},
        "POST",
        KMS + "/prod/cryptoKeys/db:updatePrimaryVersion",
        {"json": {"cryptoKeyVersionId": "3"}},
        {"crypto_key": {"primary": {"name": "v3"}}},
    ),
    (
        "gcp.kms.disable_crypto_key_version",
        KMS_VER,
        {"name": "v3", "state": "DISABLED"},
        "PATCH",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions/3",
        {"params": {"updateMask": "state"}, "json": {"state": "DISABLED"}},
        {"version": {"state": "DISABLED"}},
    ),
    (
        "gcp.kms.enable_crypto_key_version",
        KMS_VER,
        {"name": "v3", "state": "ENABLED"},
        "PATCH",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions/3",
        {"json": {"state": "ENABLED"}},
        {"version": {"state": "ENABLED"}},
    ),
    (
        "gcp.kms.destroy_crypto_key_version",
        KMS_VER,
        {"name": "v3", "state": "DESTROY_SCHEDULED"},
        "POST",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions/3:destroy",
        {"json": {}},
        {"version": {"state": "DESTROY_SCHEDULED"}},
    ),
    (
        "gcp.kms.restore_crypto_key_version",
        KMS_VER,
        {"name": "v3", "state": "DISABLED"},
        "POST",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions/3:restore",
        {"json": {}},
        {"version": {"state": "DISABLED"}},
    ),
    (
        "gcp.kms.get_public_key",
        KMS_VER,
        {"pem": "-----BEGIN PUBLIC KEY-----", "algorithm": "EC_SIGN_P256_SHA256"},
        "GET",
        KMS + "/prod/cryptoKeys/db/cryptoKeyVersions/3/publicKey",
        {},
        {"public_key": {"pem": "-----BEGIN PUBLIC KEY-----"}},
    ),
    (
        "gcp.kms.encrypt",
        {**KMS_KEY, "plaintext": "hi", "additional_authenticated_data": "ctx"},
        {"name": "v3", "ciphertext": "CiQA"},
        "POST",
        KMS + "/prod/cryptoKeys/db:encrypt",
        {"json": {"plaintext": "aGk=", "additionalAuthenticatedData": "Y3R4"}},
        {"ciphertext": "CiQA", "version": "v3"},
    ),
    (
        "gcp.kms.get_crypto_key_iam_policy",
        KMS_KEY,
        POLICY_RESP,
        "GET",
        KMS + "/prod/cryptoKeys/db:getIamPolicy",
        GET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.kms.set_crypto_key_iam_policy",
        {**KMS_KEY, **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        KMS + "/prod/cryptoKeys/db:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
]


@pytest.mark.parametrize("case", KMS_P3_CASES, ids=lambda c: c[0])
def test_kms_keys_versions_access(case):
    _assert_case(*case)


def test_kms_rotation_sets_next_rotation_time():
    _, _, _, kwargs = _call(
        "gcp.kms.update_crypto_key",
        {**KMS_KEY, "rotation_period_days": 90},
        {"name": "k"},
    )
    assert kwargs["params"] == {"updateMask": "rotationPeriod,nextRotationTime"}
    assert kwargs["json"]["rotationPeriod"] == "7776000s"
    assert kwargs["json"]["nextRotationTime"].endswith("Z")


def test_kms_asymmetric_key_needs_algorithm():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.kms.create_crypto_key",
            {**KMS_KEY, "purpose": "ASYMMETRIC_SIGN"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


# --- Cloud Tasks: queues and HTTP tasks ---


TASKS = "https://cloudtasks.googleapis.com/v2/projects/my-project/locations/us-central1/queues"
TQ = {"location": "us-central1", "queue": "emails"}
TASKS_P3_CASES = [
    (
        "gcp.tasks.list_queues",
        {"location": "us-central1", "filter": "state: PAUSED"},
        {"queues": [{"name": "q", "state": "PAUSED"}]},
        "GET",
        TASKS,
        {"params": {"filter": "state: PAUSED"}},
        {"queues": [{"state": "PAUSED"}]},
    ),
    (
        "gcp.tasks.get_queue",
        TQ,
        {"name": "q", "rateLimits": {"maxDispatchesPerSecond": 5}},
        "GET",
        TASKS + "/emails",
        {},
        {"queue": {"rate_limits": {"maxDispatchesPerSecond": 5}}},
    ),
    (
        "gcp.tasks.create_queue",
        {**TQ, "max_concurrent_dispatches": 10, "max_attempts": 3},
        {"name": "q"},
        "POST",
        TASKS,
        {
            "json": {
                "rateLimits": {"maxConcurrentDispatches": 10},
                "retryConfig": {"maxAttempts": 3},
                "name": "projects/my-project/locations/us-central1/queues/emails",
            }
        },
        {"queue": {"name": "q"}},
    ),
    (
        "gcp.tasks.update_queue",
        {**TQ, "max_dispatches_per_second": 2},
        {"name": "q"},
        "PATCH",
        TASKS + "/emails",
        {
            "params": {"updateMask": "rateLimits.maxDispatchesPerSecond"},
            "json": {"rateLimits": {"maxDispatchesPerSecond": 2.0}},
        },
        {"queue": {"name": "q"}},
    ),
    (
        "gcp.tasks.delete_queue",
        TQ,
        None,
        "DELETE",
        TASKS + "/emails",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.tasks.pause_queue",
        TQ,
        {"state": "PAUSED"},
        "POST",
        TASKS + "/emails:pause",
        {"json": {}},
        {"queue": {"state": "PAUSED"}},
    ),
    (
        "gcp.tasks.resume_queue",
        TQ,
        {"state": "RUNNING"},
        "POST",
        TASKS + "/emails:resume",
        {"json": {}},
        {"queue": {"state": "RUNNING"}},
    ),
    (
        "gcp.tasks.purge_queue",
        TQ,
        {"purgeTime": "t"},
        "POST",
        TASKS + "/emails:purge",
        {"json": {}},
        {"queue": {"purge_time": "t"}},
    ),
    (
        "gcp.tasks.list_tasks",
        {**TQ, "page_size": 50},
        {
            "tasks": [
                {
                    "name": "t1",
                    "httpRequest": {
                        "url": "https://x",
                        "headers": {"Authorization": "Bearer s"},
                    },
                }
            ]
        },
        "GET",
        TASKS + "/emails/tasks",
        {"params": {"pageSize": 50}},
        {"tasks": [{"name": "t1", "url": "https://x"}]},
    ),
    (
        "gcp.tasks.get_task",
        {**TQ, "task": "t1"},
        {"name": "t1", "dispatchCount": 2},
        "GET",
        TASKS + "/emails/tasks/t1",
        {},
        {"task": {"dispatch_count": 2}},
    ),
    (
        "gcp.tasks.create_task",
        {
            **TQ,
            "url": "https://api.example.com/jobs",
            "body": "{}",
            "oidc_service_account_email": "bot@p.iam.gserviceaccount.com",
            "task": "send-42",
        },
        {"name": "t"},
        "POST",
        TASKS + "/emails/tasks",
        {
            "json": {
                "task": {
                    "httpRequest": {
                        "url": "https://api.example.com/jobs",
                        "httpMethod": "POST",
                        "body": "e30=",
                        "oidcToken": {
                            "serviceAccountEmail": "bot@p.iam.gserviceaccount.com"
                        },
                    },
                    "name": "projects/my-project/locations/us-central1/queues/emails/tasks/send-42",
                }
            }
        },
        {"task": {"name": "t"}},
    ),
    (
        "gcp.tasks.delete_task",
        {**TQ, "task": "t1"},
        None,
        "DELETE",
        TASKS + "/emails/tasks/t1",
        {},
        {"status": "deleted"},
    ),
    (
        "gcp.tasks.run_task",
        {**TQ, "task": "t1"},
        {"name": "t1"},
        "POST",
        TASKS + "/emails/tasks/t1:run",
        {"json": {}},
        {"task": {"name": "t1"}},
    ),
]


@pytest.mark.parametrize("case", TASKS_P3_CASES, ids=lambda c: c[0])
def test_cloud_tasks_queues_and_tasks(case):
    _assert_case(*case)


def test_cloud_tasks_hides_request_headers():
    result, _, _, _ = _call(
        "gcp.tasks.get_task",
        {**TQ, "task": "t1"},
        {"name": "t1", "httpRequest": {"headers": {"Authorization": "Bearer SECRET"}}},
    )
    assert "SECRET" not in str(result)


def test_cloud_tasks_rejects_non_http_url():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.tasks.create_task", {**TQ, "url": "file:///etc"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST


# --- Workflows: definitions and executions ---


WFL = "https://workflows.googleapis.com/v1/projects/my-project/locations/us-central1/workflows"
WFX = (
    "https://workflowexecutions.googleapis.com/v1/projects/my-project/locations/"
    "us-central1/workflows/export/executions"
)
WFP = {"location": "us-central1", "workflow": "export"}
WORKFLOWS_P3_CASES = [
    (
        "gcp.workflows.list",
        {"location": "us-central1", "filter": "state=ACTIVE"},
        {"workflows": [{"name": "w", "userEnvVars": {"TOKEN": "s3cret"}}]},
        "GET",
        WFL,
        {"params": {"filter": "state=ACTIVE"}},
        {"workflows": [{"name": "w"}]},
    ),
    (
        "gcp.workflows.get",
        WFP,
        {"name": "w", "sourceContents": "main: {}"},
        "GET",
        WFL + "/export",
        {},
        {"workflow": {"source_contents": "main: {}"}},
    ),
    (
        "gcp.workflows.create",
        {
            **WFP,
            "source_contents": "main: {}",
            "service_account_email": "bot@p.iam.gserviceaccount.com",
        },
        LRO,
        "POST",
        WFL,
        {
            "params": {"workflowId": "export"},
            "json": {
                "sourceContents": "main: {}",
                "serviceAccount": "bot@p.iam.gserviceaccount.com",
            },
        },
        {"status": "accepted"},
    ),
    (
        "gcp.workflows.update",
        {**WFP, "description": "nightly"},
        LRO,
        "PATCH",
        WFL + "/export",
        {"params": {"updateMask": "description"}, "json": {"description": "nightly"}},
        {"status": "accepted"},
    ),
    (
        "gcp.workflows.delete",
        WFP,
        LRO,
        "DELETE",
        WFL + "/export",
        {},
        {"status": "accepted"},
    ),
    (
        "gcp.workflows.list_executions",
        {**WFP, "filter": 'state="FAILED"'},
        {
            "executions": [
                {"name": "e", "state": "FAILED", "error": {"payload": "boom"}}
            ]
        },
        "GET",
        WFX,
        {"params": {"filter": 'state="FAILED"'}},
        {"executions": [{"state": "FAILED", "error": "boom"}]},
    ),
    (
        "gcp.workflows.get_execution",
        {**WFP, "execution": "e1"},
        {"name": "e1", "result": '"ok"'},
        "GET",
        WFX + "/e1",
        {},
        {"execution": {"result": '"ok"'}},
    ),
    (
        "gcp.workflows.run",
        {**WFP, "argument": '{"date": "2026-10-01"}'},
        {"name": "e2", "state": "ACTIVE"},
        "POST",
        WFX,
        {"json": {"argument": '{"date": "2026-10-01"}'}},
        {"execution": {"state": "ACTIVE"}},
    ),
    (
        "gcp.workflows.cancel_execution",
        {**WFP, "execution": "e2"},
        {"name": "e2", "state": "CANCELLED"},
        "POST",
        WFX + "/e2:cancel",
        {"json": {}},
        {"execution": {"state": "CANCELLED"}},
    ),
]


@pytest.mark.parametrize("case", WORKFLOWS_P3_CASES, ids=lambda c: c[0])
def test_workflows_definitions_and_runs(case):
    _assert_case(*case)


def test_workflows_hides_env_vars():
    result, _, _, _ = _call(
        "gcp.workflows.get", WFP, {"name": "w", "userEnvVars": {"TOKEN": "s3cret"}}
    )
    assert "s3cret" not in str(result)


# --- Cloud Functions: access policies ---


FN_P3_CASES = [
    (
        "gcp.functions.get_iam_policy",
        {"location": "us-central1", "name": "hook"},
        POLICY_RESP,
        "GET",
        FN + "/functions/hook:getIamPolicy",
        GET_V3,
        POLICY_OUT,
    ),
    (
        "gcp.functions.set_iam_policy",
        {"location": "us-central1", "name": "hook", **POLICY, "etag": "BwX"},
        POLICY_RESP,
        "POST",
        FN + "/functions/hook:setIamPolicy",
        SET_V3,
        POLICY_OUT,
    ),
]


@pytest.mark.parametrize("case", FN_P3_CASES, ids=lambda c: c[0])
def test_functions_access_policy(case):
    _assert_case(*case)


# --- Artifact Registry: package and version lookups ---


AR_GET_CASES = [
    (
        "gcp.artifactregistry.get_package",
        {"location": "us", "repository": "app", "package": "team/web"},
        {"name": "p", "updateTime": "2026-10-01T00:00:00Z"},
        "GET",
        AR + "/repositories/app/packages/team%2Fweb",
        {},
        {"package": {"update_time": "2026-10-01T00:00:00Z"}},
    ),
    (
        "gcp.artifactregistry.get_version",
        {
            "location": "us",
            "repository": "app",
            "package": "web",
            "version": "sha256:abc",
        },
        {"name": "v", "relatedTags": [{"name": "tags/latest"}]},
        "GET",
        AR + "/repositories/app/packages/web/versions/sha256:abc",
        {"params": {"view": "FULL"}},
        {"version": {"related_tags": ["tags/latest"]}},
    ),
]


@pytest.mark.parametrize("case", AR_GET_CASES, ids=lambda c: c[0])
def test_artifact_registry_lookups(case):
    _assert_case(*case)


# --- Compute Engine: network resource lookups ---


GCE_GET_CASES = [
    (
        "gcp.compute.get_firewall",
        {"firewall": "allow-ssh"},
        {"name": "allow-ssh", "direction": "INGRESS", "sourceRanges": ["0.0.0.0/0"]},
        "GET",
        GCE + "/global/firewalls/allow-ssh",
        {},
        {"firewall": {"direction": "INGRESS", "source_ranges": ["0.0.0.0/0"]}},
    ),
    (
        "gcp.compute.get_network",
        {"network": "projects/my-project/global/networks/default"},
        {"name": "default", "autoCreateSubnetworks": True, "mtu": 1460},
        "GET",
        GCE + "/global/networks/default",
        {},
        {"network": {"auto_create_subnetworks": True, "mtu": 1460}},
    ),
    (
        "gcp.compute.get_subnetwork",
        {"region": "us-central1", "subnetwork": "apps"},
        {"name": "apps", "ipCidrRange": "10.0.0.0/24"},
        "GET",
        GCE + "/regions/us-central1/subnetworks/apps",
        {},
        {"subnetwork": {"ip_cidr_range": "10.0.0.0/24"}},
    ),
    (
        "gcp.compute.get_address",
        {"region": "us-central1", "address_name": "lb-ip"},
        {"name": "lb-ip", "address": "34.1.2.3", "status": "IN_USE"},
        "GET",
        GCE + "/regions/us-central1/addresses/lb-ip",
        {},
        {"address": {"address": "34.1.2.3", "status": "IN_USE"}},
    ),
    (
        "gcp.compute.get_address",
        {"address_name": "global-ip"},
        {"name": "global-ip"},
        "GET",
        GCE + "/global/addresses/global-ip",
        {},
        {"address": {"name": "global-ip"}},
    ),
]


@pytest.mark.parametrize("case", GCE_GET_CASES, ids=lambda c: c[0])
def test_compute_network_lookups(case):
    _assert_case(*case)


# --- Cloud Logging: view and link lookup ---


LOGGING_GET_CASES = [
    (
        "gcp.logging.get_log_view",
        {"log_bucket": "_Default", "view": "_AllLogs"},
        {"name": "v", "filter": 'SOURCE("projects/my-project")'},
        "GET",
        LOGGING + "/locations/global/buckets/_Default/views/_AllLogs",
        {},
        {"view": {"name": "v", "filter": 'SOURCE("projects/my-project")'}},
    ),
    (
        "gcp.logging.get_link",
        {"location": "us-central1", "log_bucket": "app", "link": "analytics"},
        {
            "name": "l",
            "lifecycleState": "ACTIVE",
            "bigqueryDataset": {"datasetId": "bigquery.googleapis.com/x"},
        },
        "GET",
        LOGGING + "/locations/us-central1/buckets/app/links/analytics",
        {},
        {
            "link": {
                "lifecycle_state": "ACTIVE",
                "dataset": "bigquery.googleapis.com/x",
            }
        },
    ),
]


@pytest.mark.parametrize("case", LOGGING_GET_CASES, ids=lambda c: c[0])
def test_logging_view_and_link_lookup(case):
    _assert_case(*case)


# --- Cloud DNS: response policy lookup ---


def test_dns_get_response_policy():
    _assert_case(
        "gcp.dns.get_response_policy",
        {"response_policy": "blocklist"},
        {
            "id": "9",
            "responsePolicyName": "blocklist",
            "networks": [{"networkUrl": "projects/my-project/global/networks/default"}],
        },
        "GET",
        DNS_PROJECT + "/responsePolicies/blocklist",
        {},
        {
            "response_policy": {
                "response_policy_name": "blocklist",
                "networks": ["projects/my-project/global/networks/default"],
            }
        },
    )


# --- Cloud Build: worker pool updates ---


def test_cloud_build_update_worker_pool():
    _assert_case(
        "gcp.cloudbuild.update_worker_pool",
        {
            "location": "us-central1",
            "worker_pool": "private-builds",
            "machine_type": "e2-standard-8",
            "no_external_ip": False,
        },
        {"name": "operations/p1"},
        "PATCH",
        CB + "/locations/us-central1/workerPools/private-builds",
        {
            "params": {
                "updateMask": "privatePoolV1Config.workerConfig.machineType,"
                "privatePoolV1Config.networkConfig.egressOption"
            },
            "json": {
                "privatePoolV1Config": {
                    "workerConfig": {"machineType": "e2-standard-8"},
                    "networkConfig": {"egressOption": "PUBLIC_EGRESS"},
                }
            },
        },
        {"operation": "operations/p1"},
    )


@patch("adapter.requests.Session.request")
def test_cloud_build_update_worker_pool_needs_a_change(mock_request):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.cloudbuild.update_worker_pool",
            {"location": "us-central1", "worker_pool": "private-builds"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST
    mock_request.assert_not_called()


# --- Cloud Run: worker pool writes ---


def test_run_create_worker_pool():
    _assert_case(
        "gcp.run.create_worker_pool",
        {
            "location": "us-central1",
            "worker_pool": "consumer",
            "image": "us-docker.pkg.dev/p/r/consumer:1",
            "env": {"QUEUE": "orders"},
            "memory": "1Gi",
            "instance_count": 2,
            "service_account_email": "runner@my-project.iam.gserviceaccount.com",
        },
        {"name": "operations/w1", "done": False},
        "POST",
        RUN_BASE + "/workerPools",
        {
            "params": {"workerPoolId": "consumer"},
            "json": {
                "template": {
                    "containers": [
                        {
                            "image": "us-docker.pkg.dev/p/r/consumer:1",
                            "env": [{"name": "QUEUE", "value": "orders"}],
                            "resources": {"limits": {"memory": "1Gi"}},
                        }
                    ],
                    "serviceAccount": "runner@my-project.iam.gserviceaccount.com",
                },
                "scaling": {"manualInstanceCount": 2},
            },
        },
        {"operation": "operations/w1"},
    )


@patch("adapter.requests.Session.request")
def test_run_update_worker_pool_merges_current(mock_request):
    current = {
        "name": "projects/my-project/locations/us-central1/workerPools/consumer",
        "etag": "e1",
        "scaling": {"manualInstanceCount": 1},
        "template": {
            "containers": [{"image": "old", "env": [{"name": "A", "value": "1"}]}]
        },
    }
    mock_request.side_effect = [
        MockResponse(200, current),
        MockResponse(200, {"name": "operations/w2"}),
    ]
    _make_adapter().execute(
        "gcp.run.update_worker_pool",
        {"location": "us-central1", "worker_pool": "consumer", "instance_count": 0},
        CREDS,
    )
    get, patch_call = mock_request.call_args_list
    assert get.args[:2] == ("GET", RUN_BASE + "/workerPools/consumer")
    assert patch_call.args[:2] == ("PATCH", RUN_BASE + "/workerPools/consumer")
    sent = patch_call.kwargs["json"]
    assert sent["scaling"] == {"manualInstanceCount": 0}
    assert sent["etag"] == "e1"
    assert sent["template"]["containers"][0]["image"] == "old"


@patch("adapter.requests.Session.request")
def test_run_update_worker_pool_needs_a_change(mock_request):
    mock_request.return_value = MockResponse(200, {"template": {}})
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "gcp.run.update_worker_pool",
            {"location": "us-central1", "worker_pool": "consumer"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


# --- Cloud Monitoring: updates and metric type lookup ---


MON_UPDATE_CASES = [
    (
        "gcp.monitoring.update_notification_channel",
        {"channel": "projects/my-project/notificationChannels/7", "enabled": False},
        {"name": "n7", "enabled": False, "labels": {"url": "u", "auth_token": "s"}},
        "PATCH",
        MON + "/notificationChannels/7",
        {"params": {"updateMask": "enabled"}, "json": {"enabled": False}},
        {"notification_channel": {"enabled": False, "labels": {"url": "u"}}},
    ),
    (
        "gcp.monitoring.update_uptime_check",
        {"check": "home", "timeout_seconds": 5, "content_match": "", "regions": []},
        {"name": "u", "displayName": "Home", "timeout": "5s"},
        "PATCH",
        MON + "/uptimeCheckConfigs/home",
        {
            "params": {"updateMask": "timeout,contentMatchers,selectedRegions"},
            "json": {"timeout": "5s", "contentMatchers": [], "selectedRegions": []},
        },
        {"uptime_check": {"display_name": "Home", "timeout": "5s"}},
    ),
    (
        "gcp.monitoring.get_metric_descriptor",
        {"type": "custom.googleapis.com/shop/orders"},
        {"type": "custom.googleapis.com/shop/orders", "metricKind": "GAUGE"},
        "GET",
        MON + "/metricDescriptors/custom.googleapis.com/shop/orders",
        {},
        {"metric_descriptor": {"metric_kind": "GAUGE"}},
    ),
]


@pytest.mark.parametrize("case", MON_UPDATE_CASES, ids=lambda c: c[0])
def test_monitoring_updates(case):
    _assert_case(*case)


@patch("adapter.requests.Session.request")
def test_monitoring_update_dashboard_replaces_layout(mock_request):
    mock_request.side_effect = [
        MockResponse(
            200,
            {"name": "d", "displayName": "Old", "gridLayout": {}, "etag": "e1"},
        ),
        MockResponse(200, {"name": "d", "displayName": "Ops", "etag": "e2"}),
    ]
    result = _make_adapter().execute(
        "gcp.monitoring.update_dashboard",
        {
            "dashboard": "ops",
            "display_name": "Ops",
            "layout_type": "mosaicLayout",
            "layout": {"columns": 12},
        },
        CREDS,
    )
    get, patch_call = mock_request.call_args_list
    assert get.args[:2] == ("GET", MON_V1 + "/dashboards/ops")
    assert patch_call.args[:2] == ("PATCH", MON_V1 + "/dashboards/ops")
    assert patch_call.kwargs["json"] == {
        "name": "d",
        "displayName": "Ops",
        "mosaicLayout": {"columns": 12},
        "etag": "e1",
    }
    assert result["dashboard"] == {"name": "d", "display_name": "Ops", "etag": "e2"}


@pytest.mark.parametrize(
    "cap,params",
    [
        ("gcp.monitoring.update_notification_channel", {"channel": "7"}),
        ("gcp.monitoring.update_uptime_check", {"check": "home"}),
        ("gcp.monitoring.update_dashboard", {"dashboard": "ops"}),
        ("gcp.monitoring.update_dashboard", {"dashboard": "ops", "layout": {}}),
        (
            "gcp.monitoring.get_metric_descriptor",
            {"type": "custom.googleapis.com/../x"},
        ),
    ],
)
@patch("adapter.requests.Session.request")
def test_monitoring_updates_reject_bad_input(mock_request, cap, params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(cap, params, CREDS)
    assert exc.value.code == BAD_REQUEST
    mock_request.assert_not_called()


class TestPathTraversal:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("gcp.compute.stop_instance", {"zone": "us-central1-a", "name": ".."}),
            ("gcp.compute.reset_instance", {"zone": "..", "name": "vm-1"}),
            ("gcp.storage.delete_object", {"bucket": "alpha", "object": ".."}),
            ("gcp.storage.delete_bucket", {"bucket": ".."}),
            ("gcp.pubsub.publish", {"topic": "t/..", "data": "x"}),
            ("gcp.iam.get_role", {"role": "projects/my-project/roles/.."}),
            ("gcp.iam.get_role", {"role": "roles/viewer\n"}),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_dot_segments_rejected(self, mock_request, capability, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @pytest.mark.parametrize(
        "capability,params,expected",
        [
            (
                "gcp.compute.stop_instance",
                {
                    "zone": "us-central1-a",
                    "name": "vm-1/../../../../other/zones/z/instances/victim",
                },
                "/projects/my-project/zones/us-central1-a/instances/victim/stop",
            ),
            (
                "gcp.compute.start_instance",
                {"zone": "../../../other/zones/z", "name": "vm-1"},
                "/projects/my-project/zones/z/instances/vm-1/start",
            ),
            (
                "gcp.storage.delete_bucket",
                {"bucket": "alpha/../../b/victim"},
                "/b/victim",
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_traversal_stays_in_scope(self, mock_request, capability, params, expected):
        mock_request.return_value = MockResponse(200, {"name": "op"})
        self.adapter.execute(capability, params, CREDS)
        url = mock_request.call_args[0][1]
        assert urllib.parse.urlparse(url).path.endswith(expected)
        assert ".." not in url
