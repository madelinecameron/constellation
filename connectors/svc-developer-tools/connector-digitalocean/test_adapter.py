"""Tests for the DigitalOcean adapter. Uses unittest.mock to mock the requests library."""

import json as _json
from unittest.mock import patch

import pytest
from adapter import DigitalOceanAdapter
from capabilities import CAPABILITIES
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    ExecutionError,
)

CREDS = {"access_token": "test-bearer-token"}


class MockResponse:
    def __init__(self, status_code, json_data=None, headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.content = b"content" if json_data else b""
        self.text = _json.dumps(json_data) if json_data else ""
        self.headers = headers or {}

    def json(self):
        return self._json


def _make_adapter() -> DigitalOceanAdapter:
    a = DigitalOceanAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


def make_droplet(id=1, name="web-1", status="active"):
    return {
        "id": id,
        "name": name,
        "status": status,
        "memory": 1024,
        "vcpus": 1,
        "disk": 25,
        "region": {"slug": "nyc1"},
        "image": {"slug": "ubuntu-22-04-x64"},
        "size_slug": "s-1vcpu-1gb",
        "tags": ["web"],
        "created_at": "2026-01-01T00:00:00Z",
        "vpc_uuid": "vpc-123",
        "networks": {
            "v4": [
                {"ip_address": "10.0.0.1", "type": "private"},
                {"ip_address": "203.0.113.1", "type": "public"},
            ],
        },
    }


# --- Droplets ---


class TestGetAccount:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_account(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "account": {
                    "uuid": "abc-uuid",
                    "email": "owner@example.com",
                    "email_verified": True,
                    "status": "active",
                    "droplet_limit": 25,
                    "team": {"uuid": "team-uuid", "name": "Acme"},
                }
            },
        )

        result = self.adapter.execute("digitalocean.get_account", {}, CREDS)

        assert result["account"]["uuid"] == "abc-uuid"
        assert result["account"]["email"] == "owner@example.com"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/account")
        assert kwargs["headers"]["Authorization"] == "Bearer test-bearer-token"

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.get_account", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_issues_one_get_account_request(self, mock_request):
        mock_request.return_value = MockResponse(200, {"account": {"uuid": "u"}})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "digitalocean.get_account"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/v2/account")

    @patch("adapter.requests.Session.request")
    def test_verify_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "digitalocean.get_account"
        )
        assert not cap.get("destructive", False)


class TestListDroplets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_droplets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "droplets": [make_droplet()],
            },
        )

        result = self.adapter.execute("digitalocean.droplets.list", {}, CREDS)

        assert len(result["droplets"]) == 1
        assert result["droplets"][0]["name"] == "web-1"
        assert result["droplets"][0]["status"] == "active"
        assert result["droplets"][0]["public_ip"] == "203.0.113.1"
        assert result["droplets"][0]["private_ip"] == "10.0.0.1"
        assert result["droplets"][0]["region"] == "nyc1"

    @patch("adapter.requests.Session.request")
    def test_passes_filter_params(self, mock_request):
        mock_request.return_value = MockResponse(200, {"droplets": []})

        self.adapter.execute(
            "digitalocean.droplets.list",
            {
                "tag_name": "web",
                "per_page": 50,
                "page": 2,
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["tag_name"] == "web"
        assert kwargs["params"]["per_page"] == 50
        assert kwargs["params"]["page"] == 2


class TestGetDroplet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_droplet_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "droplet": make_droplet(id=42, name="db-1"),
            },
        )

        result = self.adapter.execute(
            "digitalocean.droplets.get", {"droplet_id": 42}, CREDS
        )

        assert result["droplet"]["id"] == 42
        assert result["droplet"]["name"] == "db-1"

    def test_missing_droplet_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateDroplet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_droplet(self, mock_request):
        mock_request.return_value = MockResponse(
            202,
            {
                "droplet": make_droplet(id=99, name="new-server"),
            },
        )

        result = self.adapter.execute(
            "digitalocean.droplets.create",
            {
                "name": "new-server",
                "region": "sfo3",
                "size": "s-1vcpu-1gb",
                "image": "ubuntu-22-04-x64",
                "ssh_keys": ["key1"],
                "tags": ["web"],
            },
            CREDS,
        )

        assert result["droplet"]["id"] == 99

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["name"] == "new-server"
        assert body["region"] == "sfo3"
        assert body["ssh_keys"] == ["key1"]

    def test_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.droplets.create",
                {
                    "region": "nyc1",
                    "size": "s-1vcpu-1gb",
                    "image": "ubuntu",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_region(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.droplets.create",
                {
                    "name": "test",
                    "size": "s-1vcpu-1gb",
                    "image": "ubuntu",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_size(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.droplets.create",
                {
                    "name": "test",
                    "region": "nyc1",
                    "image": "ubuntu",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_image(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.droplets.create",
                {
                    "name": "test",
                    "region": "nyc1",
                    "size": "s-1vcpu-1gb",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteDroplet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_droplet(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "digitalocean.droplets.delete", {"droplet_id": 42}, CREDS
        )

        assert result["deleted"] is True

    def test_missing_droplet_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDropletAction:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_performs_action(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "action": {
                    "id": 100,
                    "status": "in-progress",
                    "type": "reboot",
                    "started_at": "2026-01-01T00:00:00Z",
                    "completed_at": None,
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.droplets.action",
            {
                "droplet_id": 42,
                "type": "reboot",
            },
            CREDS,
        )

        assert result["action"]["type"] == "reboot"
        assert result["action"]["status"] == "in-progress"

    def test_missing_droplet_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.droplets.action", {"type": "reboot"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.droplets.action", {"droplet_id": 42}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Domains ---


class TestListDomains:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_domains(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "domains": [
                    {"name": "example.com", "ttl": 1800, "zone_file": "zone data"},
                ],
            },
        )

        result = self.adapter.execute("digitalocean.domains.list", {}, CREDS)

        assert len(result["domains"]) == 1
        assert result["domains"][0]["name"] == "example.com"


class TestGetDomain:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_domain_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "domain": {
                    "name": "example.com",
                    "ttl": 1800,
                    "zone_file": "zone data",
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.domains.get", {"domain_name": "example.com"}, CREDS
        )

        assert result["domain"]["name"] == "example.com"

    def test_missing_domain_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.domains.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- DNS Records ---


class TestListDomainRecords:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_records(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "domain_records": [
                    {
                        "id": 1,
                        "type": "A",
                        "name": "www",
                        "data": "1.2.3.4",
                        "ttl": 1800,
                        "priority": None,
                        "port": None,
                        "weight": None,
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "digitalocean.domains.records.list",
            {
                "domain_name": "example.com",
            },
            CREDS,
        )

        assert len(result["records"]) == 1
        assert result["records"][0]["type"] == "A"
        assert result["records"][0]["data"] == "1.2.3.4"

    def test_missing_domain_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.domains.records.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateDomainRecord:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_record(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "domain_record": {
                    "id": 10,
                    "type": "A",
                    "name": "api",
                    "data": "5.6.7.8",
                    "ttl": 3600,
                    "priority": None,
                    "port": None,
                    "weight": None,
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.domains.records.create",
            {
                "domain_name": "example.com",
                "type": "A",
                "name": "api",
                "data": "5.6.7.8",
                "ttl": 3600,
            },
            CREDS,
        )

        assert result["record"]["id"] == 10
        assert result["record"]["name"] == "api"

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["type"] == "A"
        assert body["data"] == "5.6.7.8"
        assert body["ttl"] == 3600

    def test_missing_domain_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.create",
                {
                    "type": "A",
                    "name": "www",
                    "data": "1.2.3.4",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.create",
                {
                    "domain_name": "example.com",
                    "name": "www",
                    "data": "1.2.3.4",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_data(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.create",
                {
                    "domain_name": "example.com",
                    "type": "A",
                    "name": "www",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateDomainRecord:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_updates_record(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "domain_record": {
                    "id": 10,
                    "type": "A",
                    "name": "api",
                    "data": "9.10.11.12",
                    "ttl": 3600,
                    "priority": None,
                    "port": None,
                    "weight": None,
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.domains.records.update",
            {
                "domain_name": "example.com",
                "record_id": 10,
                "data": "9.10.11.12",
            },
            CREDS,
        )

        assert result["record"]["data"] == "9.10.11.12"

    def test_missing_domain_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.update", {"record_id": 10}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_record_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.update",
                {"domain_name": "example.com"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteDomainRecord:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_record(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "digitalocean.domains.records.delete",
            {
                "domain_name": "example.com",
                "record_id": 10,
            },
            CREDS,
        )

        assert result["deleted"] is True

    def test_missing_domain_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.delete", {"record_id": 10}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_record_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.domains.records.delete",
                {"domain_name": "example.com"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Databases ---


class TestListDatabases:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_databases(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "databases": [
                    {
                        "id": "db-uuid-1",
                        "name": "my-pg",
                        "engine": "pg",
                        "version": "15",
                        "status": "online",
                        "size": "db-s-1vcpu-1gb",
                        "region": "nyc1",
                        "num_nodes": 1,
                        "created_at": "2026-01-01T00:00:00Z",
                        "db_names": ["defaultdb"],
                    },
                ],
            },
        )

        result = self.adapter.execute("digitalocean.databases.list", {}, CREDS)

        assert len(result["databases"]) == 1
        assert result["databases"][0]["engine"] == "pg"
        assert result["databases"][0]["status"] == "online"


class TestGetDatabase:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_database_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "database": {
                    "id": "db-uuid-1",
                    "name": "my-pg",
                    "engine": "pg",
                    "version": "15",
                    "status": "online",
                    "size": "db-s-1vcpu-1gb",
                    "region": "nyc1",
                    "num_nodes": 1,
                    "created_at": "2026-01-01T00:00:00Z",
                    "db_names": ["defaultdb"],
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.databases.get", {"database_id": "db-uuid-1"}, CREDS
        )

        assert result["database"]["id"] == "db-uuid-1"
        assert result["database"]["name"] == "my-pg"

    def test_missing_database_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.databases.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- App Platform ---


class TestListApps:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_apps(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "apps": [
                    {
                        "id": "app-uuid-1",
                        "default_ingress": "https://app.ondigitalocean.app",
                        "live_url": "https://app.ondigitalocean.app",
                        "created_at": "2026-01-01T00:00:00Z",
                        "updated_at": "2026-01-02T00:00:00Z",
                        "active_deployment": {"id": "dep-1"},
                        "spec": {"name": "my-app"},
                        "region": {"slug": "nyc"},
                    },
                ],
            },
        )

        result = self.adapter.execute("digitalocean.apps.list", {}, CREDS)

        assert len(result["apps"]) == 1
        assert result["apps"][0]["spec_name"] == "my-app"
        assert result["apps"][0]["active_deployment_id"] == "dep-1"


class TestGetApp:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_app_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "app": {
                    "id": "app-uuid-1",
                    "default_ingress": "https://app.ondigitalocean.app",
                    "live_url": "https://app.ondigitalocean.app",
                    "created_at": "2026-01-01T00:00:00Z",
                    "updated_at": "2026-01-02T00:00:00Z",
                    "active_deployment": {"id": "dep-1"},
                    "spec": {"name": "my-app"},
                    "region": {"slug": "nyc"},
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.apps.get", {"app_id": "app-uuid-1"}, CREDS
        )

        assert result["app"]["id"] == "app-uuid-1"

    def test_missing_app_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.apps.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateAppDeployment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_deployment(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "deployment": {
                    "id": "dep-2",
                    "phase": "BUILDING",
                    "created_at": "2026-01-02T00:00:00Z",
                    "updated_at": "2026-01-02T00:00:00Z",
                    "cause": "Manual",
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.apps.create_deployment",
            {
                "app_id": "app-uuid-1",
                "force_build": True,
            },
            CREDS,
        )

        assert result["deployment"]["id"] == "dep-2"
        assert result["deployment"]["phase"] == "BUILDING"

    def test_missing_app_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.apps.create_deployment", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Volumes ---


class TestListVolumes:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_volumes(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "volumes": [
                    {
                        "id": "vol-uuid-1",
                        "name": "data-vol",
                        "size_gigabytes": 100,
                        "region": {"slug": "nyc1"},
                        "droplet_ids": [42],
                        "filesystem_type": "ext4",
                        "filesystem_label": "data",
                        "created_at": "2026-01-01T00:00:00Z",
                        "description": "Data volume",
                    },
                ],
            },
        )

        result = self.adapter.execute("digitalocean.volumes.list", {}, CREDS)

        assert len(result["volumes"]) == 1
        assert result["volumes"][0]["name"] == "data-vol"
        assert result["volumes"][0]["size_gigabytes"] == 100
        assert result["volumes"][0]["region"] == "nyc1"

    @patch("adapter.requests.Session.request")
    def test_passes_filter_params(self, mock_request):
        mock_request.return_value = MockResponse(200, {"volumes": []})

        self.adapter.execute(
            "digitalocean.volumes.list",
            {
                "region": "nyc1",
                "name": "data-vol",
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["region"] == "nyc1"
        assert kwargs["params"]["name"] == "data-vol"


class TestGetVolume:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_volume_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "volume": {
                    "id": "vol-uuid-1",
                    "name": "data-vol",
                    "size_gigabytes": 100,
                    "region": {"slug": "nyc1"},
                    "droplet_ids": [42],
                    "filesystem_type": "ext4",
                    "filesystem_label": "data",
                    "created_at": "2026-01-01T00:00:00Z",
                    "description": "Data volume",
                },
            },
        )

        result = self.adapter.execute(
            "digitalocean.volumes.get", {"volume_id": "vol-uuid-1"}, CREDS
        )

        assert result["volume"]["id"] == "vol-uuid-1"

    def test_missing_volume_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.volumes.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Error Handling ---


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_422_raises_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(422, {"message": "Invalid input"})

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list", {}, CREDS)
        assert exc.value.retryable is True


# --- Spec-audit additions ---


class TestSnapshotDroplet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_snapshots_droplet(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {"action": {"id": 7, "status": "in-progress", "type": "snapshot"}},
        )
        result = self.adapter.execute(
            "digitalocean.droplets.snapshot",
            {"droplet_id": 42, "name": "snap-1"},
            CREDS,
        )
        assert result["action"]["type"] == "snapshot"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["type"] == "snapshot"
        assert kwargs["json"]["name"] == "snap-1"

    def test_missing_droplet_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.snapshot", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListDropletSnapshots:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_lists(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"snapshots": [{"id": "abc", "name": "snap", "regions": ["nyc1"]}]},
        )
        result = self.adapter.execute(
            "digitalocean.droplets.list_snapshots", {"droplet_id": 42}, CREDS
        )
        assert result["snapshots"][0]["id"] == "abc"

    def test_missing_droplet_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.droplets.list_snapshots", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListSnapshots:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_filters_by_resource_type(self, mock_request):
        mock_request.return_value = MockResponse(200, {"snapshots": []})
        self.adapter.execute(
            "digitalocean.snapshots.list", {"resource_type": "droplet"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["resource_type"] == "droplet"


class TestDeleteSnapshot:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "digitalocean.snapshots.delete", {"snapshot_id": "abc"}, CREDS
        )
        assert result["deleted"] is True

    def test_missing_snapshot_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.snapshots.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListImages:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_lists(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "images": [
                    {
                        "id": 1,
                        "name": "Ubuntu 22.04",
                        "slug": "ubuntu-22-04-x64",
                        "distribution": "Ubuntu",
                        "public": True,
                        "regions": ["nyc1"],
                        "type": "distribution",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "digitalocean.images.list", {"type": "distribution"}, CREDS
        )
        assert result["images"][0]["slug"] == "ubuntu-22-04-x64"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["type"] == "distribution"


class TestSSHKeys:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_keys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"ssh_keys": [{"id": 1, "name": "laptop", "fingerprint": "aa:bb"}]},
        )
        result = self.adapter.execute("digitalocean.ssh_keys.list", {}, CREDS)
        assert result["ssh_keys"][0]["name"] == "laptop"

    @patch("adapter.requests.Session.request")
    def test_create_key(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"ssh_key": {"id": 2, "name": "ci", "fingerprint": "cc:dd"}}
        )
        result = self.adapter.execute(
            "digitalocean.ssh_keys.create",
            {"name": "ci", "public_key": "ssh-rsa AAAA..."},
            CREDS,
        )
        assert result["ssh_key"]["id"] == 2

    def test_create_missing_public_key(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.ssh_keys.create", {"name": "ci"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_key(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "digitalocean.ssh_keys.delete", {"ssh_key_id": "aa:bb"}, CREDS
        )
        assert result["deleted"] is True

    def test_delete_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.ssh_keys.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegionsAndSizes:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_regions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"regions": [{"slug": "nyc1", "name": "New York 1", "available": True}]},
        )
        result = self.adapter.execute("digitalocean.regions.list", {}, CREDS)
        assert result["regions"][0]["slug"] == "nyc1"

    @patch("adapter.requests.Session.request")
    def test_sizes(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"sizes": [{"slug": "s-1vcpu-1gb", "memory": 1024, "vcpus": 1}]},
        )
        result = self.adapter.execute("digitalocean.sizes.list", {}, CREDS)
        assert result["sizes"][0]["vcpus"] == 1


class TestDatabaseExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_firewall_rules(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"rules": [{"type": "ip_addr", "value": "1.2.3.4"}]}
        )
        result = self.adapter.execute(
            "digitalocean.databases.list_firewall_rules",
            {"database_id": "db-1"},
            CREDS,
        )
        assert result["rules"][0]["value"] == "1.2.3.4"

    def test_list_firewall_rules_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.databases.list_firewall_rules", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_backups(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "backups": [
                    {"created_at": "2026-01-01T00:00:00Z", "size_gigabytes": 1.2}
                ]
            },
        )
        result = self.adapter.execute(
            "digitalocean.databases.list_backups", {"database_id": "db-1"}, CREDS
        )
        assert len(result["backups"]) == 1


class TestAppPlatformExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_deployments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"deployments": [{"id": "d1", "phase": "ACTIVE", "cause": "Manual"}]},
        )
        result = self.adapter.execute(
            "digitalocean.apps.list_deployments", {"app_id": "a1"}, CREDS
        )
        assert result["deployments"][0]["phase"] == "ACTIVE"

    @patch("adapter.requests.Session.request")
    def test_get_deployment(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"deployment": {"id": "d1", "phase": "ACTIVE"}}
        )
        result = self.adapter.execute(
            "digitalocean.apps.get_deployment",
            {"app_id": "a1", "deployment_id": "d1"},
            CREDS,
        )
        assert result["deployment"]["id"] == "d1"

    def test_get_deployment_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.apps.get_deployment", {"app_id": "a1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_logs_scrubs_urls(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "historic_urls": ["https://signed.example/log?token=secret"],
                "live_url": "wss://signed.example/live?token=secret",
                "other": "ok",
            },
        )
        result = self.adapter.execute(
            "digitalocean.apps.get_logs",
            {"app_id": "a1", "deployment_id": "d1"},
            CREDS,
        )
        assert "historic_urls" not in result
        assert "live_url" not in result
        assert result["other"] == "ok"


class TestKubernetes:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_clusters(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "kubernetes_clusters": [
                    {
                        "id": "c1",
                        "name": "prod",
                        "region": "nyc1",
                        "version": "1.30.0",
                        "status": {"state": "running"},
                        "node_pools": [
                            {
                                "id": "np1",
                                "name": "default",
                                "size": "s-1vcpu-2gb",
                                "count": 3,
                            }
                        ],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "digitalocean.kubernetes.list_clusters", {}, CREDS
        )
        assert result["kubernetes_clusters"][0]["status"] == "running"
        assert result["kubernetes_clusters"][0]["node_pools"][0]["count"] == 3

    @patch("adapter.requests.Session.request")
    def test_get_cluster(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"kubernetes_cluster": {"id": "c1", "name": "prod", "region": "nyc1"}},
        )
        result = self.adapter.execute(
            "digitalocean.kubernetes.get_cluster", {"cluster_id": "c1"}, CREDS
        )
        assert result["kubernetes_cluster"]["name"] == "prod"

    def test_get_cluster_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.kubernetes.get_cluster", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_kubeconfig_scrubs_token(self, mock_request):
        yaml = """apiVersion: v1
clusters:
- cluster:
    server: https://example.com
users:
- name: do-user
  user:
    token: secret-token-here
    client-certificate-data: AAAA
"""

        class Resp:
            status_code = 200
            content = yaml.encode()
            text = yaml
            headers = {}

            def json(self):  # not used
                return {}

        mock_request.return_value = Resp()
        result = self.adapter.execute(
            "digitalocean.kubernetes.get_kubeconfig", {"cluster_id": "c1"}, CREDS
        )
        assert "secret-token-here" not in result["kubeconfig"]
        assert "AAAA" not in result["kubeconfig"]
        assert "token: ***" in result["kubeconfig"]

    @patch("adapter.requests.Session.request")
    def test_delete_cluster(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "digitalocean.kubernetes.delete_cluster", {"cluster_id": "c1"}, CREDS
        )
        assert result["deleted"] is True


class TestLoadBalancers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "load_balancers": [
                    {
                        "id": "lb1",
                        "name": "web-lb",
                        "ip": "1.2.3.4",
                        "status": "active",
                        "algorithm": "round_robin",
                        "region": {"slug": "nyc1"},
                        "droplet_ids": [42],
                    }
                ]
            },
        )
        result = self.adapter.execute("digitalocean.load_balancers.list", {}, CREDS)
        assert result["load_balancers"][0]["region"] == "nyc1"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"load_balancer": {"id": "lb1", "name": "web-lb", "ip": "1.2.3.4"}},
        )
        result = self.adapter.execute(
            "digitalocean.load_balancers.get", {"lb_id": "lb1"}, CREDS
        )
        assert result["load_balancer"]["ip"] == "1.2.3.4"

    def test_get_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.load_balancers.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestActions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_action(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "action": {
                    "id": 100,
                    "status": "completed",
                    "type": "create",
                    "resource_id": 42,
                    "resource_type": "droplet",
                    "region_slug": "nyc1",
                }
            },
        )
        result = self.adapter.execute(
            "digitalocean.actions.get", {"action_id": 100}, CREDS
        )
        assert result["action"]["status"] == "completed"

    def test_missing_action_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.actions.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestProjectsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projects": [
                    {
                        "id": "p1",
                        "name": "main",
                        "purpose": "Web Application",
                        "environment": "Production",
                        "is_default": True,
                    }
                ]
            },
        )
        result = self.adapter.execute("digitalocean.projects.list", {}, CREDS)
        assert result["projects"][0]["is_default"] is True


# --- Expanded API coverage ---

ACTION = {"id": 9, "status": "in-progress", "type": "x", "region_slug": "nyc3"}

API_CASES = [
    # (capability, params, response json, method, path, query, body, result key)
    (
        "digitalocean.actions.list",
        {"page": 2},
        {"actions": [ACTION]},
        "GET",
        "/actions",
        {"page": 2},
        None,
        "actions",
    ),
    (
        "digitalocean.ssh_keys.get",
        {"ssh_key_id": "aa:bb"},
        {"ssh_key": {"id": 1, "public_key": "ssh-ed25519 A"}},
        "GET",
        "/account/keys/aa%3Abb",
        None,
        None,
        "ssh_key",
    ),
    (
        "digitalocean.ssh_keys.update",
        {"ssh_key_id": 1, "name": "laptop"},
        {"ssh_key": {"id": 1, "name": "laptop"}},
        "PUT",
        "/account/keys/1",
        None,
        {"name": "laptop"},
        "ssh_key",
    ),
    (
        "digitalocean.snapshots.get",
        {"snapshot_id": "s1"},
        {"snapshot": {"id": "s1"}},
        "GET",
        "/snapshots/s1",
        None,
        None,
        "snapshot",
    ),
    (
        "digitalocean.images.get",
        {"image_id": "ubuntu-22-04-x64"},
        {"image": {"id": 7}},
        "GET",
        "/images/ubuntu-22-04-x64",
        None,
        None,
        "image",
    ),
    (
        "digitalocean.images.create",
        {"name": "n", "url": "https://x/i.qcow2", "region": "nyc3", "tags": ["a"]},
        {"image": {"id": 7}},
        "POST",
        "/images",
        None,
        {"name": "n", "url": "https://x/i.qcow2", "region": "nyc3", "tags": ["a"]},
        "image",
    ),
    (
        "digitalocean.images.update",
        {"image_id": 7, "name": "new"},
        {"image": {"id": 7}},
        "PUT",
        "/images/7",
        None,
        {"name": "new"},
        "image",
    ),
    (
        "digitalocean.images.delete",
        {"image_id": 7},
        None,
        "DELETE",
        "/images/7",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.images.action",
        {"image_id": 7, "type": "transfer", "region": "sfo3"},
        {"id": 9, "status": "in-progress"},
        "POST",
        "/images/7/actions",
        None,
        {"type": "transfer", "region": "sfo3"},
        "action",
    ),
    (
        "digitalocean.images.list_actions",
        {"image_id": 7},
        {"actions": [ACTION]},
        "GET",
        "/images/7/actions",
        None,
        None,
        "actions",
    ),
    (
        "digitalocean.images.get_action",
        {"image_id": 7, "action_id": 9},
        {"id": 9},
        "GET",
        "/images/7/actions/9",
        None,
        None,
        "action",
    ),
    (
        "digitalocean.one_clicks.list",
        {"type": "kubernetes"},
        {"1_clicks": [{"slug": "monitoring"}]},
        "GET",
        "/1-clicks",
        {"type": "kubernetes"},
        None,
        "one_clicks",
    ),
    (
        "digitalocean.one_clicks.install_kubernetes",
        {"addon_slugs": ["monitoring"], "cluster_uuid": "c1"},
        {"message": "ok"},
        "POST",
        "/1-clicks/kubernetes",
        None,
        {"addon_slugs": ["monitoring"], "cluster_uuid": "c1"},
        "message",
    ),
    (
        "digitalocean.droplets.list_actions",
        {"droplet_id": 3, "per_page": 500},
        {"actions": [ACTION]},
        "GET",
        "/droplets/3/actions",
        {"per_page": 200},
        None,
        "actions",
    ),
    (
        "digitalocean.droplets.get_action",
        {"droplet_id": 3, "action_id": 9},
        {"action": ACTION},
        "GET",
        "/droplets/3/actions/9",
        None,
        None,
        "action",
    ),
    (
        "digitalocean.droplets.action_by_tag",
        {"tag_name": "web", "type": "snapshot", "name": "nightly"},
        {"actions": [ACTION]},
        "POST",
        "/droplets/actions",
        {"tag_name": "web"},
        {"type": "snapshot", "name": "nightly"},
        "actions",
    ),
    (
        "digitalocean.droplets.delete_by_tag",
        {"tag_name": "web"},
        None,
        "DELETE",
        "/droplets",
        {"tag_name": "web"},
        None,
        "deleted",
    ),
    (
        "digitalocean.droplets.list_backups",
        {"droplet_id": 3},
        {"backups": [{"id": 1}]},
        "GET",
        "/droplets/3/backups",
        None,
        None,
        "backups",
    ),
    (
        "digitalocean.droplets.get_backup_policy",
        {"droplet_id": 3},
        {"policy": {"droplet_id": 3}},
        "GET",
        "/droplets/3/backups/policy",
        None,
        None,
        "policy",
    ),
    (
        "digitalocean.droplets.list_backup_policies",
        {},
        {"policies": {"3": {}}},
        "GET",
        "/droplets/backups/policies",
        None,
        None,
        "policies",
    ),
    (
        "digitalocean.droplets.list_supported_backup_policies",
        {},
        {"supported_policies": [{"name": "weekly"}]},
        "GET",
        "/droplets/backups/supported_policies",
        None,
        None,
        "supported_policies",
    ),
    (
        "digitalocean.droplets.list_kernels",
        {"droplet_id": 3},
        {"kernels": [{"id": 1}]},
        "GET",
        "/droplets/3/kernels",
        None,
        None,
        "kernels",
    ),
    (
        "digitalocean.droplets.list_firewalls",
        {"droplet_id": 3},
        {"firewalls": [{"id": "f"}]},
        "GET",
        "/droplets/3/firewalls",
        None,
        None,
        "firewalls",
    ),
    (
        "digitalocean.droplets.list_neighbors",
        {"droplet_id": 3},
        {"droplets": [{"id": 4}]},
        "GET",
        "/droplets/3/neighbors",
        None,
        None,
        "droplets",
    ),
    (
        "digitalocean.droplets.list_neighbor_ids",
        {},
        {"neighbor_ids": [[1, 2]]},
        "GET",
        "/reports/droplet_neighbors_ids",
        None,
        None,
        "neighbor_ids",
    ),
    (
        "digitalocean.droplets.list_associated_resources",
        {"droplet_id": 3},
        {"volumes": [{"id": "v"}]},
        "GET",
        "/droplets/3/destroy_with_associated_resources",
        None,
        None,
        "volumes",
    ),
    (
        "digitalocean.droplets.destroy_with_resources",
        {"droplet_id": 3, "volumes": ["v"]},
        None,
        "DELETE",
        "/droplets/3/destroy_with_associated_resources/selective",
        None,
        {"volumes": ["v"]},
        "accepted",
    ),
    (
        "digitalocean.droplets.get_destroy_status",
        {"droplet_id": 3},
        {"droplet": {"id": "3"}, "completed_at": None, "failures": 0},
        "GET",
        "/droplets/3/destroy_with_associated_resources/status",
        None,
        None,
        "status",
    ),
    (
        "digitalocean.droplets.retry_destroy",
        {"droplet_id": 3},
        None,
        "POST",
        "/droplets/3/destroy_with_associated_resources/retry",
        None,
        None,
        "accepted",
    ),
    (
        "digitalocean.autoscale_pools.list",
        {"name": "p"},
        {"autoscale_pools": [{"id": "p1"}]},
        "GET",
        "/droplets/autoscale",
        {"name": "p"},
        None,
        "autoscale_pools",
    ),
    (
        "digitalocean.autoscale_pools.create",
        {
            "name": "p",
            "config": {"target_number_instances": 2},
            "droplet_template": {"size": "s-1vcpu-1gb"},
        },
        {"autoscale_pool": {"id": "p1"}},
        "POST",
        "/droplets/autoscale",
        None,
        {
            "name": "p",
            "config": {"target_number_instances": 2},
            "droplet_template": {"size": "s-1vcpu-1gb"},
        },
        "autoscale_pool",
    ),
    (
        "digitalocean.autoscale_pools.get",
        {"autoscale_pool_id": "p1"},
        {"autoscale_pool": {"id": "p1"}},
        "GET",
        "/droplets/autoscale/p1",
        None,
        None,
        "autoscale_pool",
    ),
    (
        "digitalocean.autoscale_pools.update",
        {
            "autoscale_pool_id": "p1",
            "name": "p",
            "config": {"min_instances": 1},
            "droplet_template": {"size": "s"},
        },
        {"autoscale_pool": {"id": "p1"}},
        "PUT",
        "/droplets/autoscale/p1",
        None,
        {
            "name": "p",
            "config": {"min_instances": 1},
            "droplet_template": {"size": "s"},
        },
        "autoscale_pool",
    ),
    (
        "digitalocean.autoscale_pools.delete",
        {"autoscale_pool_id": "p1"},
        None,
        "DELETE",
        "/droplets/autoscale/p1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.autoscale_pools.list_members",
        {"autoscale_pool_id": "p1"},
        {"droplets": [{"droplet_id": 1}]},
        "GET",
        "/droplets/autoscale/p1/members",
        None,
        None,
        "droplets",
    ),
    (
        "digitalocean.autoscale_pools.list_history",
        {"autoscale_pool_id": "p1"},
        {"history": [{"history_event_id": "h"}]},
        "GET",
        "/droplets/autoscale/p1/history",
        None,
        None,
        "history",
    ),
    (
        "digitalocean.domains.create",
        {"name": "example.com", "ip_address": "1.2.3.4"},
        {"domain": {"name": "example.com", "ttl": 1800}},
        "POST",
        "/domains",
        None,
        {"name": "example.com", "ip_address": "1.2.3.4"},
        "domain",
    ),
    (
        "digitalocean.domains.delete",
        {"domain_name": "example.com"},
        None,
        "DELETE",
        "/domains/example.com",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.domains.records.get",
        {"domain_name": "example.com", "record_id": 5},
        {"domain_record": {"id": 5, "type": "A"}},
        "GET",
        "/domains/example.com/records/5",
        None,
        None,
        "record",
    ),
    (
        "digitalocean.firewalls.list",
        {},
        {"firewalls": [{"id": "f1"}]},
        "GET",
        "/firewalls",
        None,
        None,
        "firewalls",
    ),
    (
        "digitalocean.firewalls.create",
        {
            "name": "fw",
            "droplet_ids": [3],
            "inbound_rules": [{"protocol": "tcp", "ports": "22"}],
        },
        {"firewall": {"id": "f1"}},
        "POST",
        "/firewalls",
        None,
        {
            "name": "fw",
            "droplet_ids": [3],
            "inbound_rules": [{"protocol": "tcp", "ports": "22"}],
        },
        "firewall",
    ),
    (
        "digitalocean.firewalls.get",
        {"firewall_id": "f1"},
        {"firewall": {"id": "f1"}},
        "GET",
        "/firewalls/f1",
        None,
        None,
        "firewall",
    ),
    (
        "digitalocean.firewalls.update",
        {"firewall_id": "f1", "name": "fw", "tags": ["web"]},
        {"firewall": {"id": "f1"}},
        "PUT",
        "/firewalls/f1",
        None,
        {"name": "fw", "tags": ["web"]},
        "firewall",
    ),
    (
        "digitalocean.firewalls.delete",
        {"firewall_id": "f1"},
        None,
        "DELETE",
        "/firewalls/f1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.firewalls.add_droplets",
        {"firewall_id": "f1", "droplet_ids": [3]},
        None,
        "POST",
        "/firewalls/f1/droplets",
        None,
        {"droplet_ids": [3]},
        "updated",
    ),
    (
        "digitalocean.firewalls.remove_droplets",
        {"firewall_id": "f1", "droplet_ids": [3]},
        None,
        "DELETE",
        "/firewalls/f1/droplets",
        None,
        {"droplet_ids": [3]},
        "updated",
    ),
    (
        "digitalocean.firewalls.add_tags",
        {"firewall_id": "f1", "tags": ["web"]},
        None,
        "POST",
        "/firewalls/f1/tags",
        None,
        {"tags": ["web"]},
        "updated",
    ),
    (
        "digitalocean.firewalls.remove_tags",
        {"firewall_id": "f1", "tags": ["web"]},
        None,
        "DELETE",
        "/firewalls/f1/tags",
        None,
        {"tags": ["web"]},
        "updated",
    ),
    (
        "digitalocean.firewalls.add_rules",
        {"firewall_id": "f1", "inbound_rules": [{"protocol": "tcp"}]},
        None,
        "POST",
        "/firewalls/f1/rules",
        None,
        {"inbound_rules": [{"protocol": "tcp"}]},
        "updated",
    ),
    (
        "digitalocean.firewalls.remove_rules",
        {"firewall_id": "f1", "outbound_rules": [{"protocol": "udp"}]},
        None,
        "DELETE",
        "/firewalls/f1/rules",
        None,
        {"outbound_rules": [{"protocol": "udp"}]},
        "updated",
    ),
    (
        "digitalocean.reserved_ips.list",
        {},
        {"reserved_ips": [{"ip": "1.2.3.4"}]},
        "GET",
        "/reserved_ips",
        None,
        None,
        "reserved_ips",
    ),
    (
        "digitalocean.reserved_ips.create",
        {"region": "nyc3", "project_id": "p"},
        {"reserved_ip": {"ip": "1.2.3.4"}},
        "POST",
        "/reserved_ips",
        None,
        {"region": "nyc3", "project_id": "p"},
        "reserved_ip",
    ),
    (
        "digitalocean.reserved_ips.get",
        {"reserved_ip": "1.2.3.4"},
        {"reserved_ip": {"ip": "1.2.3.4"}},
        "GET",
        "/reserved_ips/1.2.3.4",
        None,
        None,
        "reserved_ip",
    ),
    (
        "digitalocean.reserved_ips.delete",
        {"reserved_ip": "1.2.3.4"},
        None,
        "DELETE",
        "/reserved_ips/1.2.3.4",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.reserved_ips.action",
        {"reserved_ip": "1.2.3.4", "type": "assign", "droplet_id": 3},
        {"action": ACTION},
        "POST",
        "/reserved_ips/1.2.3.4/actions",
        None,
        {"type": "assign", "droplet_id": 3},
        "action",
    ),
    (
        "digitalocean.reserved_ips.list_actions",
        {"reserved_ip": "1.2.3.4"},
        {"actions": [ACTION]},
        "GET",
        "/reserved_ips/1.2.3.4/actions",
        None,
        None,
        "actions",
    ),
    (
        "digitalocean.reserved_ips.get_action",
        {"reserved_ip": "1.2.3.4", "action_id": 9},
        {"action": ACTION},
        "GET",
        "/reserved_ips/1.2.3.4/actions/9",
        None,
        None,
        "action",
    ),
    (
        "digitalocean.reserved_ipv6.list",
        {},
        {"reserved_ipv6s": [{"ip": "2001:db8::1"}]},
        "GET",
        "/reserved_ipv6",
        None,
        None,
        "reserved_ipv6s",
    ),
    (
        "digitalocean.reserved_ipv6.create",
        {"region_slug": "nyc3"},
        {"reserved_ipv6": {"ip": "2001:db8::1"}},
        "POST",
        "/reserved_ipv6",
        None,
        {"region_slug": "nyc3"},
        "reserved_ipv6",
    ),
    (
        "digitalocean.reserved_ipv6.get",
        {"reserved_ipv6": "2001:db8::1"},
        {"reserved_ipv6": {"ip": "2001:db8::1"}},
        "GET",
        "/reserved_ipv6/2001%3Adb8%3A%3A1",
        None,
        None,
        "reserved_ipv6",
    ),
    (
        "digitalocean.reserved_ipv6.delete",
        {"reserved_ipv6": "2001:db8::1"},
        None,
        "DELETE",
        "/reserved_ipv6/2001%3Adb8%3A%3A1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.reserved_ipv6.action",
        {"reserved_ipv6": "2001:db8::1", "type": "unassign"},
        {"action": ACTION},
        "POST",
        "/reserved_ipv6/2001%3Adb8%3A%3A1/actions",
        None,
        {"type": "unassign"},
        "action",
    ),
    (
        "digitalocean.vpcs.list",
        {},
        {"vpcs": [{"id": "v1"}]},
        "GET",
        "/vpcs",
        None,
        None,
        "vpcs",
    ),
    (
        "digitalocean.vpcs.create",
        {"name": "net", "region": "nyc3", "ip_range": "10.0.0.0/24"},
        {"vpc": {"id": "v1"}},
        "POST",
        "/vpcs",
        None,
        {"name": "net", "region": "nyc3", "ip_range": "10.0.0.0/24"},
        "vpc",
    ),
    (
        "digitalocean.vpcs.get",
        {"vpc_id": "v1"},
        {"vpc": {"id": "v1"}},
        "GET",
        "/vpcs/v1",
        None,
        None,
        "vpc",
    ),
    (
        "digitalocean.vpcs.update",
        {"vpc_id": "v1", "default": False},
        {"vpc": {"id": "v1"}},
        "PATCH",
        "/vpcs/v1",
        None,
        {"default": False},
        "vpc",
    ),
    (
        "digitalocean.vpcs.delete",
        {"vpc_id": "v1"},
        None,
        "DELETE",
        "/vpcs/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.vpcs.list_members",
        {"vpc_id": "v1", "resource_type": "droplet"},
        {"members": [{"urn": "do:droplet:1"}]},
        "GET",
        "/vpcs/v1/members",
        {"resource_type": "droplet"},
        None,
        "members",
    ),
    (
        "digitalocean.vpcs.list_peerings",
        {"vpc_id": "v1"},
        {"peerings": [{"id": "pe"}]},
        "GET",
        "/vpcs/v1/peerings",
        None,
        None,
        "peerings",
    ),
    (
        "digitalocean.vpcs.create_peering",
        {"vpc_id": "v1", "name": "pe", "peer_vpc_id": "v2"},
        {"peering": {"id": "pe"}},
        "POST",
        "/vpcs/v1/peerings",
        None,
        {"name": "pe", "vpc_id": "v2"},
        "peering",
    ),
    (
        "digitalocean.vpcs.update_peering",
        {"vpc_id": "v1", "vpc_peering_id": "pe", "name": "n"},
        {"peering": {"id": "pe"}},
        "PATCH",
        "/vpcs/v1/peerings/pe",
        None,
        {"name": "n"},
        "peering",
    ),
    (
        "digitalocean.vpc_peerings.list",
        {"region": "nyc3"},
        {"vpc_peerings": [{"id": "pe"}]},
        "GET",
        "/vpc_peerings",
        {"region": "nyc3"},
        None,
        "vpc_peerings",
    ),
    (
        "digitalocean.vpc_peerings.create",
        {"name": "pe", "vpc_ids": ["v1", "v2"]},
        {"vpc_peering": {"id": "pe"}},
        "POST",
        "/vpc_peerings",
        None,
        {"name": "pe", "vpc_ids": ["v1", "v2"]},
        "vpc_peering",
    ),
    (
        "digitalocean.vpc_peerings.get",
        {"vpc_peering_id": "pe"},
        {"vpc_peering": {"id": "pe"}},
        "GET",
        "/vpc_peerings/pe",
        None,
        None,
        "vpc_peering",
    ),
    (
        "digitalocean.vpc_peerings.update",
        {"vpc_peering_id": "pe", "name": "n"},
        {"vpc_peering": {"id": "pe"}},
        "PATCH",
        "/vpc_peerings/pe",
        None,
        {"name": "n"},
        "vpc_peering",
    ),
    (
        "digitalocean.vpc_peerings.delete",
        {"vpc_peering_id": "pe"},
        {"vpc_peering": {"id": "pe", "status": "DELETING"}},
        "DELETE",
        "/vpc_peerings/pe",
        None,
        None,
        "vpc_peering",
    ),
    (
        "digitalocean.nat_gateways.list",
        {"state": "ACTIVE"},
        {"vpc_nat_gateways": [{"id": "n1"}]},
        "GET",
        "/vpc_nat_gateways",
        {"state": "ACTIVE"},
        None,
        "vpc_nat_gateways",
    ),
    (
        "digitalocean.nat_gateways.create",
        {"name": "gw", "region": "nyc3", "size": 1, "vpcs": [{"vpc_uuid": "v1"}]},
        {"vpc_nat_gateway": {"id": "n1"}},
        "POST",
        "/vpc_nat_gateways",
        None,
        {
            "name": "gw",
            "type": "PUBLIC",
            "region": "nyc3",
            "size": 1,
            "vpcs": [{"vpc_uuid": "v1"}],
        },
        "vpc_nat_gateway",
    ),
    (
        "digitalocean.nat_gateways.get",
        {"nat_gateway_id": "n1"},
        {"vpc_nat_gateway": {"id": "n1"}},
        "GET",
        "/vpc_nat_gateways/n1",
        None,
        None,
        "vpc_nat_gateway",
    ),
    (
        "digitalocean.nat_gateways.update",
        {"nat_gateway_id": "n1", "name": "gw", "size": 2},
        {"vpc_nat_gateway": {"id": "n1"}},
        "PUT",
        "/vpc_nat_gateways/n1",
        None,
        {"name": "gw", "size": 2},
        "vpc_nat_gateway",
    ),
    (
        "digitalocean.nat_gateways.delete",
        {"nat_gateway_id": "n1"},
        None,
        "DELETE",
        "/vpc_nat_gateways/n1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.tags.list",
        {},
        {"tags": [{"name": "web"}]},
        "GET",
        "/tags",
        None,
        None,
        "tags",
    ),
    (
        "digitalocean.tags.create",
        {"name": "web"},
        {"tag": {"name": "web"}},
        "POST",
        "/tags",
        None,
        {"name": "web"},
        "tag",
    ),
    (
        "digitalocean.tags.get",
        {"tag_name": "env:prod"},
        {"tag": {"name": "env:prod"}},
        "GET",
        "/tags/env%3Aprod",
        None,
        None,
        "tag",
    ),
    (
        "digitalocean.tags.delete",
        {"tag_name": "web"},
        None,
        "DELETE",
        "/tags/web",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.tags.tag_resources",
        {
            "tag_name": "web",
            "resources": [{"resource_id": "3", "resource_type": "droplet"}],
        },
        None,
        "POST",
        "/tags/web/resources",
        None,
        {"resources": [{"resource_id": "3", "resource_type": "droplet"}]},
        "updated",
    ),
    (
        "digitalocean.tags.untag_resources",
        {
            "tag_name": "web",
            "resources": [{"resource_id": "3", "resource_type": "droplet"}],
        },
        None,
        "DELETE",
        "/tags/web/resources",
        None,
        {"resources": [{"resource_id": "3", "resource_type": "droplet"}]},
        "updated",
    ),
    (
        "digitalocean.volumes.create",
        {
            "name": "data",
            "size_gigabytes": 10,
            "region": "nyc3",
            "filesystem_type": "ext4",
        },
        {"volume": {"id": "vol1", "name": "data"}},
        "POST",
        "/volumes",
        None,
        {
            "name": "data",
            "size_gigabytes": 10,
            "region": "nyc3",
            "filesystem_type": "ext4",
        },
        "volume",
    ),
    (
        "digitalocean.volumes.delete",
        {"volume_id": "vol1"},
        None,
        "DELETE",
        "/volumes/vol1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.volumes.delete_by_name",
        {"name": "data", "region": "nyc3"},
        None,
        "DELETE",
        "/volumes",
        {"name": "data", "region": "nyc3"},
        None,
        "deleted",
    ),
    (
        "digitalocean.volumes.list_snapshots",
        {"volume_id": "vol1"},
        {"snapshots": [{"id": "s"}]},
        "GET",
        "/volumes/vol1/snapshots",
        None,
        None,
        "snapshots",
    ),
    (
        "digitalocean.volumes.create_snapshot",
        {"volume_id": "vol1", "name": "snap"},
        {"snapshot": {"id": "s"}},
        "POST",
        "/volumes/vol1/snapshots",
        None,
        {"name": "snap"},
        "snapshot",
    ),
    (
        "digitalocean.volumes.get_snapshot",
        {"snapshot_id": "s"},
        {"snapshot": {"id": "s"}},
        "GET",
        "/volumes/snapshots/s",
        None,
        None,
        "snapshot",
    ),
    (
        "digitalocean.volumes.delete_snapshot",
        {"snapshot_id": "s"},
        None,
        "DELETE",
        "/volumes/snapshots/s",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.volumes.action",
        {"volume_id": "vol1", "type": "resize", "size_gigabytes": 20, "region": "nyc3"},
        {"action": ACTION},
        "POST",
        "/volumes/vol1/actions",
        None,
        {"type": "resize", "size_gigabytes": 20, "region": "nyc3"},
        "action",
    ),
    (
        "digitalocean.volumes.action_by_name",
        {"volume_name": "data", "region": "nyc3", "type": "attach", "droplet_id": 3},
        {"action": ACTION},
        "POST",
        "/volumes/actions",
        None,
        {"type": "attach", "volume_name": "data", "region": "nyc3", "droplet_id": 3},
        "action",
    ),
    (
        "digitalocean.volumes.list_actions",
        {"volume_id": "vol1"},
        {"actions": [ACTION]},
        "GET",
        "/volumes/vol1/actions",
        None,
        None,
        "actions",
    ),
    (
        "digitalocean.volumes.get_action",
        {"volume_id": "vol1", "action_id": 9},
        {"action": ACTION},
        "GET",
        "/volumes/vol1/actions/9",
        None,
        None,
        "action",
    ),
    (
        "digitalocean.load_balancers.create",
        {
            "name": "lb",
            "region": "nyc3",
            "forwarding_rules": [{"entry_port": 80}],
            "tag": "web",
        },
        {"load_balancer": {"id": "lb1", "name": "lb"}},
        "POST",
        "/load_balancers",
        None,
        {
            "name": "lb",
            "region": "nyc3",
            "forwarding_rules": [{"entry_port": 80}],
            "tag": "web",
        },
        "load_balancer",
    ),
    (
        "digitalocean.load_balancers.update",
        {"lb_id": "lb1", "name": "lb", "forwarding_rules": [{"entry_port": 443}]},
        {"load_balancer": {"id": "lb1"}},
        "PUT",
        "/load_balancers/lb1",
        None,
        {"name": "lb", "forwarding_rules": [{"entry_port": 443}]},
        "load_balancer",
    ),
    (
        "digitalocean.load_balancers.delete",
        {"lb_id": "lb1"},
        None,
        "DELETE",
        "/load_balancers/lb1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.load_balancers.purge_cache",
        {"lb_id": "lb1"},
        None,
        "DELETE",
        "/load_balancers/lb1/cache",
        None,
        None,
        "purged",
    ),
    (
        "digitalocean.load_balancers.add_droplets",
        {"lb_id": "lb1", "droplet_ids": [3]},
        None,
        "POST",
        "/load_balancers/lb1/droplets",
        None,
        {"droplet_ids": [3]},
        "updated",
    ),
    (
        "digitalocean.load_balancers.remove_droplets",
        {"lb_id": "lb1", "droplet_ids": [3]},
        None,
        "DELETE",
        "/load_balancers/lb1/droplets",
        None,
        {"droplet_ids": [3]},
        "updated",
    ),
    (
        "digitalocean.load_balancers.add_forwarding_rules",
        {"lb_id": "lb1", "forwarding_rules": [{"entry_port": 80}]},
        None,
        "POST",
        "/load_balancers/lb1/forwarding_rules",
        None,
        {"forwarding_rules": [{"entry_port": 80}]},
        "updated",
    ),
    (
        "digitalocean.load_balancers.remove_forwarding_rules",
        {"lb_id": "lb1", "forwarding_rules": [{"entry_port": 80}]},
        None,
        "DELETE",
        "/load_balancers/lb1/forwarding_rules",
        None,
        {"forwarding_rules": [{"entry_port": 80}]},
        "updated",
    ),
    (
        "digitalocean.certificates.list",
        {"name": "web"},
        {"certificates": [{"id": "c1"}]},
        "GET",
        "/certificates",
        {"name": "web"},
        None,
        "certificates",
    ),
    (
        "digitalocean.certificates.create",
        {"name": "le", "type": "lets_encrypt", "dns_names": ["example.com"]},
        {"certificate": {"id": "c1"}},
        "POST",
        "/certificates",
        None,
        {"name": "le", "type": "lets_encrypt", "dns_names": ["example.com"]},
        "certificate",
    ),
    (
        "digitalocean.certificates.get",
        {"certificate_id": "c1"},
        {"certificate": {"id": "c1"}},
        "GET",
        "/certificates/c1",
        None,
        None,
        "certificate",
    ),
    (
        "digitalocean.certificates.delete",
        {"certificate_id": "c1"},
        None,
        "DELETE",
        "/certificates/c1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.kubernetes.create_cluster",
        {
            "name": "k",
            "region": "nyc3",
            "version": "1.31",
            "node_pools": [{"size": "s", "name": "p", "count": 1}],
            "ha": True,
        },
        {"kubernetes_cluster": {"id": "k1", "name": "k"}},
        "POST",
        "/kubernetes/clusters",
        None,
        {
            "name": "k",
            "region": "nyc3",
            "version": "1.31",
            "node_pools": [{"size": "s", "name": "p", "count": 1}],
            "ha": True,
        },
        "kubernetes_cluster",
    ),
    (
        "digitalocean.kubernetes.update_cluster",
        {"cluster_id": "k1", "name": "k", "auto_upgrade": True},
        {"kubernetes_cluster": {"id": "k1"}},
        "PUT",
        "/kubernetes/clusters/k1",
        None,
        {"name": "k", "auto_upgrade": True},
        "kubernetes_cluster",
    ),
    (
        "digitalocean.kubernetes.list_associated_resources",
        {"cluster_id": "k1"},
        {"load_balancers": [{"id": "lb"}]},
        "GET",
        "/kubernetes/clusters/k1/destroy_with_associated_resources",
        None,
        None,
        "load_balancers",
    ),
    (
        "digitalocean.kubernetes.destroy_with_resources",
        {"cluster_id": "k1", "volumes": ["v"]},
        None,
        "DELETE",
        "/kubernetes/clusters/k1/destroy_with_associated_resources/selective",
        None,
        {"volumes": ["v"]},
        "deleted",
    ),
    (
        "digitalocean.kubernetes.destroy_with_all_resources",
        {"cluster_id": "k1"},
        None,
        "DELETE",
        "/kubernetes/clusters/k1/destroy_with_associated_resources/dangerous",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.kubernetes.list_upgrades",
        {"cluster_id": "k1"},
        {"available_upgrade_versions": [{"slug": "1.32"}]},
        "GET",
        "/kubernetes/clusters/k1/upgrades",
        None,
        None,
        "available_upgrade_versions",
    ),
    (
        "digitalocean.kubernetes.upgrade_cluster",
        {"cluster_id": "k1", "version": "1.32"},
        None,
        "POST",
        "/kubernetes/clusters/k1/upgrade",
        None,
        {"version": "1.32"},
        "accepted",
    ),
    (
        "digitalocean.kubernetes.list_node_pools",
        {"cluster_id": "k1"},
        {"node_pools": [{"id": "np"}]},
        "GET",
        "/kubernetes/clusters/k1/node_pools",
        None,
        None,
        "node_pools",
    ),
    (
        "digitalocean.kubernetes.create_node_pool",
        {"cluster_id": "k1", "size": "s", "name": "p", "count": 2, "auto_scale": True},
        {"node_pool": {"id": "np"}},
        "POST",
        "/kubernetes/clusters/k1/node_pools",
        None,
        {"size": "s", "name": "p", "count": 2, "auto_scale": True},
        "node_pool",
    ),
    (
        "digitalocean.kubernetes.get_node_pool",
        {"cluster_id": "k1", "node_pool_id": "np"},
        {"node_pool": {"id": "np"}},
        "GET",
        "/kubernetes/clusters/k1/node_pools/np",
        None,
        None,
        "node_pool",
    ),
    (
        "digitalocean.kubernetes.update_node_pool",
        {"cluster_id": "k1", "node_pool_id": "np", "name": "p", "count": 3},
        {"node_pool": {"id": "np"}},
        "PUT",
        "/kubernetes/clusters/k1/node_pools/np",
        None,
        {"name": "p", "count": 3},
        "node_pool",
    ),
    (
        "digitalocean.kubernetes.delete_node_pool",
        {"cluster_id": "k1", "node_pool_id": "np"},
        None,
        "DELETE",
        "/kubernetes/clusters/k1/node_pools/np",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.kubernetes.delete_node",
        {"cluster_id": "k1", "node_pool_id": "np", "node_id": "n", "replace": True},
        None,
        "DELETE",
        "/kubernetes/clusters/k1/node_pools/np/nodes/n",
        {"replace": 1},
        None,
        "accepted",
    ),
    (
        "digitalocean.kubernetes.get_user",
        {"cluster_id": "k1"},
        {"kubernetes_cluster_user": {"username": "u"}},
        "GET",
        "/kubernetes/clusters/k1/user",
        None,
        None,
        "kubernetes_cluster_user",
    ),
    (
        "digitalocean.kubernetes.get_options",
        {},
        {"options": {"versions": []}},
        "GET",
        "/kubernetes/options",
        None,
        None,
        "options",
    ),
    (
        "digitalocean.kubernetes.run_clusterlint",
        {"cluster_id": "k1", "include_groups": ["basic"]},
        {"run_id": "r1"},
        "POST",
        "/kubernetes/clusters/k1/clusterlint",
        None,
        {"include_groups": ["basic"]},
        "run_id",
    ),
    (
        "digitalocean.kubernetes.get_clusterlint",
        {"cluster_id": "k1", "run_id": "r1"},
        {"run_id": "r1", "diagnostics": [{"check_name": "c"}]},
        "GET",
        "/kubernetes/clusters/k1/clusterlint",
        {"run_id": "r1"},
        None,
        "diagnostics",
    ),
    (
        "digitalocean.kubernetes.add_registry",
        {"cluster_uuids": ["k1"]},
        None,
        "POST",
        "/kubernetes/registry",
        None,
        {"cluster_uuids": ["k1"]},
        "updated",
    ),
    (
        "digitalocean.kubernetes.remove_registry",
        {"cluster_uuids": ["k1"], "registries": ["r"]},
        None,
        "DELETE",
        "/kubernetes/registries",
        None,
        {"cluster_uuids": ["k1"], "registries": ["r"]},
        "updated",
    ),
    (
        "digitalocean.kubernetes.list_status_messages",
        {"cluster_id": "k1", "since": "2026-01-01T00:00:00Z"},
        {"messages": [{"message": "m"}]},
        "GET",
        "/kubernetes/clusters/k1/status_messages",
        {"since": "2026-01-01T00:00:00Z"},
        None,
        "messages",
    ),
    (
        "digitalocean.projects.create",
        {"name": "p", "purpose": "Web Application", "environment": "Production"},
        {"project": {"id": "p1"}},
        "POST",
        "/projects",
        None,
        {"name": "p", "purpose": "Web Application", "environment": "Production"},
        "project",
    ),
    (
        "digitalocean.projects.get",
        {"project_id": "p1"},
        {"project": {"id": "p1"}},
        "GET",
        "/projects/p1",
        None,
        None,
        "project",
    ),
    (
        "digitalocean.projects.update",
        {"project_id": "p1", "is_default": True},
        {"project": {"id": "p1"}},
        "PATCH",
        "/projects/p1",
        None,
        {"is_default": True},
        "project",
    ),
    (
        "digitalocean.projects.delete",
        {"project_id": "p1"},
        None,
        "DELETE",
        "/projects/p1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.projects.get_default",
        {},
        {"project": {"id": "p0"}},
        "GET",
        "/projects/default",
        None,
        None,
        "project",
    ),
    (
        "digitalocean.projects.update_default",
        {"description": "d"},
        {"project": {"id": "p0"}},
        "PATCH",
        "/projects/default",
        None,
        {"description": "d"},
        "project",
    ),
    (
        "digitalocean.projects.list_resources",
        {"project_id": "p1"},
        {"resources": [{"urn": "do:droplet:1"}]},
        "GET",
        "/projects/p1/resources",
        None,
        None,
        "resources",
    ),
    (
        "digitalocean.projects.assign_resources",
        {"project_id": "p1", "resources": ["do:droplet:1"]},
        {"resources": [{"urn": "do:droplet:1"}]},
        "POST",
        "/projects/p1/resources",
        None,
        {"resources": ["do:droplet:1"]},
        "resources",
    ),
    (
        "digitalocean.projects.list_default_resources",
        {},
        {"resources": [{"urn": "do:droplet:1"}]},
        "GET",
        "/projects/default/resources",
        None,
        None,
        "resources",
    ),
    (
        "digitalocean.projects.assign_default_resources",
        {"resources": ["do:droplet:1"]},
        {"resources": [{"urn": "do:droplet:1"}]},
        "POST",
        "/projects/default/resources",
        None,
        {"resources": ["do:droplet:1"]},
        "resources",
    ),
    (
        "digitalocean.databases.get_options",
        {},
        {"options": {"id": "x1"}},
        "GET",
        "/databases/options",
        None,
        None,
        "options",
    ),
    (
        "digitalocean.databases.create",
        {
            "name": "v1",
            "engine": "pg",
            "version": "v1",
            "num_nodes": 3,
            "size": "v1",
            "region": "v1",
            "private_network_uuid": "v1",
            "tags": ["v1"],
            "project_id": "v1",
            "rules": ["v1"],
            "storage_size_mib": 3,
            "autoscale": {"k": "v"},
            "do_settings": {"k": "v"},
            "backup_restore": {"k": "v"},
        },
        {"database": {"id": "x1"}},
        "POST",
        "/databases",
        None,
        {
            "name": "v1",
            "engine": "pg",
            "version": "v1",
            "num_nodes": 3,
            "size": "v1",
            "region": "v1",
            "private_network_uuid": "v1",
            "tags": ["v1"],
            "project_id": "v1",
            "rules": ["v1"],
            "storage_size_mib": 3,
            "autoscale": {"k": "v"},
            "do_settings": {"k": "v"},
            "backup_restore": {"k": "v"},
        },
        "database",
    ),
    (
        "digitalocean.databases.delete",
        {"database_id": "v1"},
        None,
        "DELETE",
        "/databases/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.get_config",
        {"database_id": "v1"},
        {"config": {"id": "x1"}},
        "GET",
        "/databases/v1/config",
        None,
        None,
        "config",
    ),
    (
        "digitalocean.databases.update_config",
        {"database_id": "v1", "config": {"k": "v"}},
        None,
        "PATCH",
        "/databases/v1/config",
        None,
        {"config": {"k": "v"}},
        "updated",
    ),
    (
        "digitalocean.databases.get_ca",
        {"database_id": "v1"},
        {"ca": {"id": "x1"}},
        "GET",
        "/databases/v1/ca",
        None,
        None,
        "ca",
    ),
    (
        "digitalocean.databases.get_online_migration",
        {"database_id": "v1"},
        {"id": {"id": "x1"}},
        "GET",
        "/databases/v1/online-migration",
        None,
        None,
        "id",
    ),
    (
        "digitalocean.databases.start_online_migration",
        {
            "database_id": "v1",
            "source": {"k": "v"},
            "disable_ssl": True,
            "ignore_dbs": ["v1"],
        },
        {"id": "x1"},
        "PUT",
        "/databases/v1/online-migration",
        None,
        {"source": {"k": "v"}, "disable_ssl": True, "ignore_dbs": ["v1"]},
        "id",
    ),
    (
        "digitalocean.databases.stop_online_migration",
        {"database_id": "v1", "migration_id": "v1"},
        None,
        "DELETE",
        "/databases/v1/online-migration/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.migrate",
        {"database_id": "v1", "region": "v1"},
        None,
        "PUT",
        "/databases/v1/migrate",
        None,
        {"region": "v1"},
        "updated",
    ),
    (
        "digitalocean.databases.resize",
        {"database_id": "v1", "size": "v1", "num_nodes": 3, "storage_size_mib": 3},
        None,
        "PUT",
        "/databases/v1/resize",
        None,
        {"size": "v1", "num_nodes": 3, "storage_size_mib": 3},
        "updated",
    ),
    (
        "digitalocean.databases.update_firewall_rules",
        {"database_id": "v1", "rules": ["v1"]},
        None,
        "PUT",
        "/databases/v1/firewall",
        None,
        {"rules": ["v1"]},
        "updated",
    ),
    (
        "digitalocean.databases.get_do_settings",
        {"database_id": "v1"},
        {"do_settings": {"id": "x1"}},
        "GET",
        "/databases/v1/do_settings",
        None,
        None,
        "do_settings",
    ),
    (
        "digitalocean.databases.update_do_settings",
        {"database_id": "v1", "do_settings": {"k": "v"}},
        None,
        "PUT",
        "/databases/v1/do_settings",
        None,
        {"do_settings": {"k": "v"}},
        "updated",
    ),
    (
        "digitalocean.databases.update_maintenance_window",
        {"database_id": "v1", "day": "v1", "hour": "v1"},
        None,
        "PUT",
        "/databases/v1/maintenance",
        None,
        {"day": "v1", "hour": "v1"},
        "updated",
    ),
    (
        "digitalocean.databases.install_update",
        {"database_id": "v1"},
        None,
        "PUT",
        "/databases/v1/install_update",
        None,
        None,
        "updated",
    ),
    (
        "digitalocean.databases.list_replicas",
        {"database_id": "v1"},
        {"replicas": {"id": "x1"}},
        "GET",
        "/databases/v1/replicas",
        None,
        None,
        "replicas",
    ),
    (
        "digitalocean.databases.create_replica",
        {
            "database_id": "v1",
            "name": "v1",
            "size": "v1",
            "region": "v1",
            "tags": ["v1"],
            "private_network_uuid": "v1",
            "storage_size_mib": 3,
            "do_settings": {"k": "v"},
        },
        {"replica": {"id": "x1"}},
        "POST",
        "/databases/v1/replicas",
        None,
        {
            "name": "v1",
            "size": "v1",
            "region": "v1",
            "tags": ["v1"],
            "private_network_uuid": "v1",
            "storage_size_mib": 3,
            "do_settings": {"k": "v"},
        },
        "replica",
    ),
    (
        "digitalocean.databases.list_events",
        {"database_id": "v1"},
        {"events": {"id": "x1"}},
        "GET",
        "/databases/v1/events",
        None,
        None,
        "events",
    ),
    (
        "digitalocean.databases.get_replica",
        {"database_id": "v1", "replica_name": "v1"},
        {"replica": {"id": "x1"}},
        "GET",
        "/databases/v1/replicas/v1",
        None,
        None,
        "replica",
    ),
    (
        "digitalocean.databases.delete_replica",
        {"database_id": "v1", "replica_name": "v1"},
        None,
        "DELETE",
        "/databases/v1/replicas/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.promote_replica",
        {"database_id": "v1", "replica_name": "v1"},
        None,
        "PUT",
        "/databases/v1/replicas/v1/promote",
        None,
        None,
        "updated",
    ),
    (
        "digitalocean.databases.list_users",
        {"database_id": "v1"},
        {"users": {"id": "x1"}},
        "GET",
        "/databases/v1/users",
        None,
        None,
        "users",
    ),
    (
        "digitalocean.databases.create_user",
        {
            "database_id": "v1",
            "name": "v1",
            "mysql_settings": {"k": "v"},
            "settings": {"k": "v"},
            "readonly": True,
        },
        {"user": {"id": "x1"}},
        "POST",
        "/databases/v1/users",
        None,
        {
            "name": "v1",
            "mysql_settings": {"k": "v"},
            "settings": {"k": "v"},
            "readonly": True,
        },
        "user",
    ),
    (
        "digitalocean.databases.get_user",
        {"database_id": "v1", "username": "v1"},
        {"user": {"id": "x1"}},
        "GET",
        "/databases/v1/users/v1",
        None,
        None,
        "user",
    ),
    (
        "digitalocean.databases.delete_user",
        {"database_id": "v1", "username": "v1"},
        None,
        "DELETE",
        "/databases/v1/users/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.update_user",
        {"database_id": "v1", "username": "v1", "settings": {"k": "v"}},
        {"user": {"id": "x1"}},
        "PUT",
        "/databases/v1/users/v1",
        None,
        {"settings": {"k": "v"}},
        "user",
    ),
    (
        "digitalocean.databases.reset_user_auth",
        {"database_id": "v1", "username": "v1", "mysql_settings": {"k": "v"}},
        {"user": {"id": "x1"}},
        "POST",
        "/databases/v1/users/v1/reset_auth",
        None,
        {"mysql_settings": {"k": "v"}},
        "user",
    ),
    (
        "digitalocean.databases.list_dbs",
        {"database_id": "v1"},
        {"dbs": {"id": "x1"}},
        "GET",
        "/databases/v1/dbs",
        None,
        None,
        "dbs",
    ),
    (
        "digitalocean.databases.create_db",
        {"database_id": "v1", "name": "v1"},
        {"db": {"id": "x1"}},
        "POST",
        "/databases/v1/dbs",
        None,
        {"name": "v1"},
        "db",
    ),
    (
        "digitalocean.databases.get_db",
        {"database_id": "v1", "database_name": "v1"},
        {"db": {"id": "x1"}},
        "GET",
        "/databases/v1/dbs/v1",
        None,
        None,
        "db",
    ),
    (
        "digitalocean.databases.delete_db",
        {"database_id": "v1", "database_name": "v1"},
        None,
        "DELETE",
        "/databases/v1/dbs/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.list_pools",
        {"database_id": "v1"},
        {"pools": {"id": "x1"}},
        "GET",
        "/databases/v1/pools",
        None,
        None,
        "pools",
    ),
    (
        "digitalocean.databases.create_pool",
        {
            "database_id": "v1",
            "name": "v1",
            "mode": "session",
            "size": 3,
            "db": "v1",
            "user": "v1",
        },
        {"pool": {"id": "x1"}},
        "POST",
        "/databases/v1/pools",
        None,
        {"name": "v1", "mode": "session", "size": 3, "db": "v1", "user": "v1"},
        "pool",
    ),
    (
        "digitalocean.databases.get_pool",
        {"database_id": "v1", "pool_name": "v1"},
        {"pool": {"id": "x1"}},
        "GET",
        "/databases/v1/pools/v1",
        None,
        None,
        "pool",
    ),
    (
        "digitalocean.databases.update_pool",
        {
            "database_id": "v1",
            "pool_name": "v1",
            "mode": "session",
            "size": 3,
            "db": "v1",
            "user": "v1",
        },
        None,
        "PUT",
        "/databases/v1/pools/v1",
        None,
        {"mode": "session", "size": 3, "db": "v1", "user": "v1"},
        "updated",
    ),
    (
        "digitalocean.databases.delete_pool",
        {"database_id": "v1", "pool_name": "v1"},
        None,
        "DELETE",
        "/databases/v1/pools/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.get_eviction_policy",
        {"database_id": "v1"},
        {"eviction_policy": {"id": "x1"}},
        "GET",
        "/databases/v1/eviction_policy",
        None,
        None,
        "eviction_policy",
    ),
    (
        "digitalocean.databases.update_eviction_policy",
        {"database_id": "v1", "eviction_policy": "noeviction"},
        None,
        "PUT",
        "/databases/v1/eviction_policy",
        None,
        {"eviction_policy": "noeviction"},
        "updated",
    ),
    (
        "digitalocean.databases.get_sql_mode",
        {"database_id": "v1"},
        {"sql_mode": {"id": "x1"}},
        "GET",
        "/databases/v1/sql_mode",
        None,
        None,
        "sql_mode",
    ),
    (
        "digitalocean.databases.update_sql_mode",
        {"database_id": "v1", "sql_mode": "v1"},
        None,
        "PUT",
        "/databases/v1/sql_mode",
        None,
        {"sql_mode": "v1"},
        "updated",
    ),
    (
        "digitalocean.databases.upgrade_major_version",
        {"database_id": "v1", "version": "v1"},
        None,
        "PUT",
        "/databases/v1/upgrade",
        None,
        {"version": "v1"},
        "updated",
    ),
    (
        "digitalocean.databases.get_autoscale",
        {"database_id": "v1"},
        {"autoscale": {"id": "x1"}},
        "GET",
        "/databases/v1/autoscale",
        None,
        None,
        "autoscale",
    ),
    (
        "digitalocean.databases.update_autoscale",
        {"database_id": "v1", "storage": {"k": "v"}},
        None,
        "PUT",
        "/databases/v1/autoscale",
        None,
        {"storage": {"k": "v"}},
        "updated",
    ),
    (
        "digitalocean.databases.list_kafka_topics",
        {"database_id": "v1"},
        {"topics": {"id": "x1"}},
        "GET",
        "/databases/v1/topics",
        None,
        None,
        "topics",
    ),
    (
        "digitalocean.databases.create_kafka_topic",
        {
            "database_id": "v1",
            "name": "v1",
            "replication_factor": 3,
            "partition_count": 3,
            "config": {"k": "v"},
        },
        {"topic": {"id": "x1"}},
        "POST",
        "/databases/v1/topics",
        None,
        {
            "name": "v1",
            "replication_factor": 3,
            "partition_count": 3,
            "config": {"k": "v"},
        },
        "topic",
    ),
    (
        "digitalocean.databases.get_kafka_topic",
        {"database_id": "v1", "topic_name": "v1"},
        {"topic": {"id": "x1"}},
        "GET",
        "/databases/v1/topics/v1",
        None,
        None,
        "topic",
    ),
    (
        "digitalocean.databases.update_kafka_topic",
        {
            "database_id": "v1",
            "topic_name": "v1",
            "replication_factor": 3,
            "partition_count": 3,
            "config": {"k": "v"},
        },
        {"topic": {"id": "x1"}},
        "PUT",
        "/databases/v1/topics/v1",
        None,
        {"replication_factor": 3, "partition_count": 3, "config": {"k": "v"}},
        "topic",
    ),
    (
        "digitalocean.databases.delete_kafka_topic",
        {"database_id": "v1", "topic_name": "v1"},
        None,
        "DELETE",
        "/databases/v1/topics/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.list_logsinks",
        {"database_id": "v1"},
        {"sinks": {"id": "x1"}},
        "GET",
        "/databases/v1/logsink",
        None,
        None,
        "sinks",
    ),
    (
        "digitalocean.databases.create_logsink",
        {
            "database_id": "v1",
            "sink_name": "v1",
            "sink_type": "rsyslog",
            "config": {"k": "v"},
        },
        {"sink": {"id": "x1"}},
        "POST",
        "/databases/v1/logsink",
        None,
        {"sink_name": "v1", "sink_type": "rsyslog", "config": {"k": "v"}},
        "sink",
    ),
    (
        "digitalocean.databases.get_logsink",
        {"database_id": "v1", "logsink_id": "v1"},
        {"sink_id": {"id": "x1"}},
        "GET",
        "/databases/v1/logsink/v1",
        None,
        None,
        "sink_id",
    ),
    (
        "digitalocean.databases.update_logsink",
        {"database_id": "v1", "logsink_id": "v1", "config": {"k": "v"}},
        None,
        "PUT",
        "/databases/v1/logsink/v1",
        None,
        {"config": {"k": "v"}},
        "updated",
    ),
    (
        "digitalocean.databases.delete_logsink",
        {"database_id": "v1", "logsink_id": "v1"},
        None,
        "DELETE",
        "/databases/v1/logsink/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.list_kafka_schemas",
        {"database_id": "v1"},
        {"subjects": {"id": "x1"}},
        "GET",
        "/databases/v1/schema-registry",
        None,
        None,
        "subjects",
    ),
    (
        "digitalocean.databases.create_kafka_schema",
        {
            "database_id": "v1",
            "subject_name": "v1",
            "schema_type": "AVRO",
            "schema": "v1",
        },
        {"schema_id": "x1"},
        "POST",
        "/databases/v1/schema-registry",
        None,
        {"subject_name": "v1", "schema_type": "AVRO", "schema": "v1"},
        "schema_id",
    ),
    (
        "digitalocean.databases.get_kafka_schema",
        {"database_id": "v1", "subject_name": "v1"},
        {"schema_id": {"id": "x1"}},
        "GET",
        "/databases/v1/schema-registry/v1",
        None,
        None,
        "schema_id",
    ),
    (
        "digitalocean.databases.delete_kafka_schema",
        {"database_id": "v1", "subject_name": "v1"},
        None,
        "DELETE",
        "/databases/v1/schema-registry/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.databases.get_kafka_schema_version",
        {"database_id": "v1", "subject_name": "v1", "version": "v1"},
        {"schema_id": {"id": "x1"}},
        "GET",
        "/databases/v1/schema-registry/v1/versions/v1",
        None,
        None,
        "schema_id",
    ),
    (
        "digitalocean.databases.get_schema_registry_config",
        {"database_id": "v1"},
        {"compatibility_level": {"id": "x1"}},
        "GET",
        "/databases/v1/schema-registry/config",
        None,
        None,
        "compatibility_level",
    ),
    (
        "digitalocean.databases.update_schema_registry_config",
        {"database_id": "v1", "compatibility_level": "NONE"},
        {"compatibility_level": "x1"},
        "PUT",
        "/databases/v1/schema-registry/config",
        None,
        {"compatibility_level": "NONE"},
        "compatibility_level",
    ),
    (
        "digitalocean.databases.get_kafka_schema_subject_config",
        {"database_id": "v1", "subject_name": "v1"},
        {"compatibility_level": {"id": "x1"}},
        "GET",
        "/databases/v1/schema-registry/config/v1",
        None,
        None,
        "compatibility_level",
    ),
    (
        "digitalocean.databases.update_kafka_schema_subject_config",
        {"database_id": "v1", "subject_name": "v1", "compatibility_level": "NONE"},
        {"compatibility_level": "x1"},
        "PUT",
        "/databases/v1/schema-registry/config/v1",
        None,
        {"compatibility_level": "NONE"},
        "compatibility_level",
    ),
    (
        "digitalocean.databases.update_metrics_credentials",
        {"credentials": {"k": "v"}},
        None,
        "PUT",
        "/databases/metrics/credentials",
        None,
        {"credentials": {"k": "v"}},
        "updated",
    ),
    (
        "digitalocean.databases.list_opensearch_indexes",
        {"database_id": "v1"},
        {"indexes": {"id": "x1"}},
        "GET",
        "/databases/v1/indexes",
        None,
        None,
        "indexes",
    ),
    (
        "digitalocean.databases.delete_opensearch_index",
        {"database_id": "v1", "index_name": "v1"},
        None,
        "DELETE",
        "/databases/v1/indexes/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.apps.create",
        {"spec": {"k": "v"}, "project_id": "v1"},
        {"app": {"id": "x1"}},
        "POST",
        "/apps",
        None,
        {"spec": {"k": "v"}, "project_id": "v1"},
        "app",
    ),
    (
        "digitalocean.apps.update",
        {"app_id": "v1", "spec": {"k": "v"}, "update_all_source_versions": True},
        {"app": {"id": "x1"}},
        "PUT",
        "/apps/v1",
        None,
        {"spec": {"k": "v"}, "update_all_source_versions": True},
        "app",
    ),
    (
        "digitalocean.apps.delete",
        {"app_id": "v1"},
        {"id": {"id": "x1"}},
        "DELETE",
        "/apps/v1",
        None,
        None,
        "id",
    ),
    (
        "digitalocean.apps.restart",
        {"app_id": "v1", "components": ["v1"]},
        {"deployment": {"id": "x1"}},
        "POST",
        "/apps/v1/restart",
        None,
        {"components": ["v1"]},
        "deployment",
    ),
    (
        "digitalocean.apps.list_instances",
        {"app_id": "v1"},
        {"instances": {"id": "x1"}},
        "GET",
        "/apps/v1/instances",
        None,
        None,
        "instances",
    ),
    (
        "digitalocean.apps.cancel_deployment",
        {"app_id": "v1", "deployment_id": "v1"},
        {"deployment": {"id": "x1"}},
        "POST",
        "/apps/v1/deployments/v1/cancel",
        None,
        None,
        "deployment",
    ),
    (
        "digitalocean.apps.list_job_invocations",
        {"app_id": "v1", "job_names": ["v1"], "deployment_id": "v1", "page": 2},
        {"job_invocations": {"id": "x1"}},
        "GET",
        "/apps/v1/job-invocations",
        {"job_names": ["v1"], "deployment_id": "v1", "page": 2},
        None,
        "job_invocations",
    ),
    (
        "digitalocean.apps.get_job_invocation",
        {"app_id": "v1", "job_invocation_id": "v1", "job_name": "v1"},
        {"id": {"id": "x1"}},
        "GET",
        "/apps/v1/job-invocations/v1",
        {"job_name": "v1"},
        None,
        "id",
    ),
    (
        "digitalocean.apps.cancel_job_invocation",
        {"app_id": "v1", "job_invocation_id": "v1", "job_name": "v1"},
        {"id": "x1"},
        "POST",
        "/apps/v1/job-invocations/v1/cancel",
        {"job_name": "v1"},
        None,
        "id",
    ),
    (
        "digitalocean.apps.list_events",
        {"app_id": "v1", "event_types": ["v1"], "page": 2},
        {"events": {"id": "x1"}},
        "GET",
        "/apps/v1/events",
        {"event_types": ["v1"], "page": 2},
        None,
        "events",
    ),
    (
        "digitalocean.apps.get_event",
        {"app_id": "v1", "event_id": "v1"},
        {"event": {"id": "x1"}},
        "GET",
        "/apps/v1/events/v1",
        None,
        None,
        "event",
    ),
    (
        "digitalocean.apps.cancel_event",
        {"app_id": "v1", "event_id": "v1"},
        {"event": {"id": "x1"}},
        "POST",
        "/apps/v1/events/v1/cancel",
        None,
        None,
        "event",
    ),
    (
        "digitalocean.apps.list_instance_sizes",
        {},
        {"instance_sizes": {"id": "x1"}},
        "GET",
        "/apps/tiers/instance_sizes",
        None,
        None,
        "instance_sizes",
    ),
    (
        "digitalocean.apps.get_instance_size",
        {"slug": "v1"},
        {"instance_size": {"id": "x1"}},
        "GET",
        "/apps/tiers/instance_sizes/v1",
        None,
        None,
        "instance_size",
    ),
    (
        "digitalocean.apps.list_regions",
        {},
        {"regions": {"id": "x1"}},
        "GET",
        "/apps/regions",
        None,
        None,
        "regions",
    ),
    (
        "digitalocean.apps.propose",
        {"spec": {"k": "v"}, "app_id": "v1"},
        {"spec": "x1"},
        "POST",
        "/apps/propose",
        None,
        {"spec": {"k": "v"}, "app_id": "v1"},
        "spec",
    ),
    (
        "digitalocean.apps.list_alerts",
        {"app_id": "v1"},
        {"alerts": {"id": "x1"}},
        "GET",
        "/apps/v1/alerts",
        None,
        None,
        "alerts",
    ),
    (
        "digitalocean.apps.update_alert_destinations",
        {"app_id": "v1", "alert_id": "v1", "emails": ["v1"], "slack_webhooks": ["v1"]},
        {"alert": {"id": "x1"}},
        "POST",
        "/apps/v1/alerts/v1/destinations",
        None,
        {"emails": ["v1"], "slack_webhooks": ["v1"]},
        "alert",
    ),
    (
        "digitalocean.apps.rollback",
        {"app_id": "v1", "deployment_id": "v1", "skip_pin": True},
        {"deployment": {"id": "x1"}},
        "POST",
        "/apps/v1/rollback",
        None,
        {"deployment_id": "v1", "skip_pin": True},
        "deployment",
    ),
    (
        "digitalocean.apps.validate_rollback",
        {"app_id": "v1", "deployment_id": "v1", "skip_pin": True},
        {"valid": "x1"},
        "POST",
        "/apps/v1/rollback/validate",
        None,
        {"deployment_id": "v1", "skip_pin": True},
        "valid",
    ),
    (
        "digitalocean.apps.commit_rollback",
        {"app_id": "v1"},
        None,
        "POST",
        "/apps/v1/rollback/commit",
        None,
        None,
        "accepted",
    ),
    (
        "digitalocean.apps.revert_rollback",
        {"app_id": "v1"},
        {"deployment": {"id": "x1"}},
        "POST",
        "/apps/v1/rollback/revert",
        None,
        None,
        "deployment",
    ),
    (
        "digitalocean.apps.get_bandwidth_metrics",
        {"app_id": "v1", "date": "v1"},
        {"app_bandwidth_usage": {"id": "x1"}},
        "GET",
        "/apps/v1/metrics/bandwidth_daily",
        {"date": "v1"},
        None,
        "app_bandwidth_usage",
    ),
    (
        "digitalocean.apps.list_bandwidth_metrics",
        {"app_ids": ["v1"], "date": "v1"},
        {"app_bandwidth_usage": "x1"},
        "POST",
        "/apps/metrics/bandwidth_daily",
        None,
        {"app_ids": ["v1"], "date": "v1"},
        "app_bandwidth_usage",
    ),
    (
        "digitalocean.apps.get_health",
        {"app_id": "v1"},
        {"app_health": {"id": "x1"}},
        "GET",
        "/apps/v1/health",
        None,
        None,
        "app_health",
    ),
    (
        "digitalocean.registries.list",
        {},
        {"registries": {"id": "x1"}},
        "GET",
        "/registries",
        None,
        None,
        "registries",
    ),
    (
        "digitalocean.registries.create",
        {"name": "v1", "subscription_tier_slug": "starter", "region": "v1"},
        {"registry": {"id": "x1"}},
        "POST",
        "/registries",
        None,
        {"name": "v1", "subscription_tier_slug": "starter", "region": "v1"},
        "registry",
    ),
    (
        "digitalocean.registries.get",
        {"registry_name": "v1"},
        {"registry": {"id": "x1"}},
        "GET",
        "/registries/v1",
        None,
        None,
        "registry",
    ),
    (
        "digitalocean.registries.delete",
        {"registry_name": "v1"},
        None,
        "DELETE",
        "/registries/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.registries.get_subscription",
        {},
        {"subscription": {"id": "x1"}},
        "GET",
        "/registries/subscription",
        None,
        None,
        "subscription",
    ),
    (
        "digitalocean.registries.update_subscription",
        {"tier_slug": "starter"},
        {"subscription": {"id": "x1"}},
        "POST",
        "/registries/subscription",
        None,
        {"tier_slug": "starter"},
        "subscription",
    ),
    (
        "digitalocean.registries.get_options",
        {},
        {"options": {"id": "x1"}},
        "GET",
        "/registries/options",
        None,
        None,
        "options",
    ),
    (
        "digitalocean.registries.get_garbage_collection",
        {"registry_name": "v1"},
        {"garbage_collection": {"id": "x1"}},
        "GET",
        "/registries/v1/garbage-collection",
        None,
        None,
        "garbage_collection",
    ),
    (
        "digitalocean.registries.run_garbage_collection",
        {"registry_name": "v1"},
        {"garbage_collection": {"id": "x1"}},
        "POST",
        "/registries/v1/garbage-collection",
        None,
        None,
        "garbage_collection",
    ),
    (
        "digitalocean.registries.list_garbage_collections",
        {"registry_name": "v1", "page": 2},
        {"garbage_collections": {"id": "x1"}},
        "GET",
        "/registries/v1/garbage-collections",
        {"page": 2},
        None,
        "garbage_collections",
    ),
    (
        "digitalocean.registries.update_garbage_collection",
        {"registry_name": "v1", "garbage_collection_uuid": "v1", "cancel": True},
        {"garbage_collection": {"id": "x1"}},
        "PUT",
        "/registries/v1/garbage-collection/v1",
        None,
        {"cancel": True},
        "garbage_collection",
    ),
    (
        "digitalocean.registries.list_repositories",
        {"registry_name": "v1", "page_token": "v1", "page": 2},
        {"repositories": {"id": "x1"}},
        "GET",
        "/registries/v1/repositoriesV2",
        {"page_token": "v1", "page": 2},
        None,
        "repositories",
    ),
    (
        "digitalocean.registries.delete_repository",
        {"registry_name": "v1", "repository_name": "v1"},
        None,
        "DELETE",
        "/registries/v1/repositories/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.registries.list_repository_tags",
        {"registry_name": "v1", "repository_name": "v1", "page": 2},
        {"tags": {"id": "x1"}},
        "GET",
        "/registries/v1/repositories/v1/tags",
        {"page": 2},
        None,
        "tags",
    ),
    (
        "digitalocean.registries.delete_repository_tag",
        {"registry_name": "v1", "repository_name": "v1", "repository_tag": "v1"},
        None,
        "DELETE",
        "/registries/v1/repositories/v1/tags/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.registries.list_repository_manifests",
        {"registry_name": "v1", "repository_name": "v1", "page": 2},
        {"manifests": {"id": "x1"}},
        "GET",
        "/registries/v1/repositories/v1/digests",
        {"page": 2},
        None,
        "manifests",
    ),
    (
        "digitalocean.registries.delete_repository_manifest",
        {"registry_name": "v1", "repository_name": "v1", "manifest_digest": "v1"},
        None,
        "DELETE",
        "/registries/v1/repositories/v1/digests/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.registries.validate_name",
        {"name": "v1"},
        None,
        "POST",
        "/registries/validate-name",
        None,
        {"name": "v1"},
        "accepted",
    ),
    (
        "digitalocean.cdn.list_endpoints",
        {"page": 2},
        {"endpoints": {"id": "x1"}},
        "GET",
        "/cdn/endpoints",
        {"page": 2},
        None,
        "endpoints",
    ),
    (
        "digitalocean.cdn.create_endpoint",
        {"origin": "v1", "ttl": 60, "certificate_id": "v1", "custom_domain": "v1"},
        {"endpoint": {"id": "x1"}},
        "POST",
        "/cdn/endpoints",
        None,
        {"origin": "v1", "ttl": 60, "certificate_id": "v1", "custom_domain": "v1"},
        "endpoint",
    ),
    (
        "digitalocean.cdn.get_endpoint",
        {"cdn_id": "v1"},
        {"endpoint": {"id": "x1"}},
        "GET",
        "/cdn/endpoints/v1",
        None,
        None,
        "endpoint",
    ),
    (
        "digitalocean.cdn.update_endpoint",
        {"cdn_id": "v1", "ttl": 60, "certificate_id": "v1", "custom_domain": "v1"},
        {"endpoint": {"id": "x1"}},
        "PUT",
        "/cdn/endpoints/v1",
        None,
        {"ttl": 60, "certificate_id": "v1", "custom_domain": "v1"},
        "endpoint",
    ),
    (
        "digitalocean.cdn.delete_endpoint",
        {"cdn_id": "v1"},
        None,
        "DELETE",
        "/cdn/endpoints/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.cdn.purge_cache",
        {"cdn_id": "v1", "files": ["v1"]},
        None,
        "DELETE",
        "/cdn/endpoints/v1/cache",
        None,
        {"files": ["v1"]},
        "deleted",
    ),
    (
        "digitalocean.uptime.list_checks",
        {"page": 2},
        {"checks": {"id": "x1"}},
        "GET",
        "/uptime/checks",
        {"page": 2},
        None,
        "checks",
    ),
    (
        "digitalocean.uptime.create_check",
        {
            "name": "v1",
            "type": "ping",
            "target": "v1",
            "regions": ["v1"],
            "enabled": True,
        },
        {"check": {"id": "x1"}},
        "POST",
        "/uptime/checks",
        None,
        {
            "name": "v1",
            "type": "ping",
            "target": "v1",
            "regions": ["v1"],
            "enabled": True,
        },
        "check",
    ),
    (
        "digitalocean.uptime.get_check",
        {"check_id": "v1"},
        {"check": {"id": "x1"}},
        "GET",
        "/uptime/checks/v1",
        None,
        None,
        "check",
    ),
    (
        "digitalocean.uptime.update_check",
        {
            "check_id": "v1",
            "name": "v1",
            "type": "ping",
            "target": "v1",
            "regions": ["v1"],
            "enabled": True,
        },
        {"check": {"id": "x1"}},
        "PUT",
        "/uptime/checks/v1",
        None,
        {
            "name": "v1",
            "type": "ping",
            "target": "v1",
            "regions": ["v1"],
            "enabled": True,
        },
        "check",
    ),
    (
        "digitalocean.uptime.delete_check",
        {"check_id": "v1"},
        None,
        "DELETE",
        "/uptime/checks/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.uptime.get_check_state",
        {"check_id": "v1"},
        {"state": {"id": "x1"}},
        "GET",
        "/uptime/checks/v1/state",
        None,
        None,
        "state",
    ),
    (
        "digitalocean.uptime.list_alerts",
        {"check_id": "v1", "page": 2},
        {"alerts": {"id": "x1"}},
        "GET",
        "/uptime/checks/v1/alerts",
        {"page": 2},
        None,
        "alerts",
    ),
    (
        "digitalocean.uptime.create_alert",
        {
            "check_id": "v1",
            "name": "v1",
            "type": "latency",
            "threshold": 3,
            "comparison": "greater_than",
            "notifications": {"k": "v"},
            "period": "2m",
        },
        {"alert": {"id": "x1"}},
        "POST",
        "/uptime/checks/v1/alerts",
        None,
        {
            "name": "v1",
            "type": "latency",
            "threshold": 3,
            "comparison": "greater_than",
            "notifications": {"k": "v"},
            "period": "2m",
        },
        "alert",
    ),
    (
        "digitalocean.uptime.get_alert",
        {"check_id": "v1", "alert_id": "v1"},
        {"alert": {"id": "x1"}},
        "GET",
        "/uptime/checks/v1/alerts/v1",
        None,
        None,
        "alert",
    ),
    (
        "digitalocean.uptime.update_alert",
        {
            "check_id": "v1",
            "alert_id": "v1",
            "name": "v1",
            "type": "latency",
            "threshold": 3,
            "comparison": "greater_than",
            "notifications": {"k": "v"},
            "period": "2m",
        },
        {"alert": {"id": "x1"}},
        "PUT",
        "/uptime/checks/v1/alerts/v1",
        None,
        {
            "name": "v1",
            "type": "latency",
            "threshold": 3,
            "comparison": "greater_than",
            "notifications": {"k": "v"},
            "period": "2m",
        },
        "alert",
    ),
    (
        "digitalocean.uptime.delete_alert",
        {"check_id": "v1", "alert_id": "v1"},
        None,
        "DELETE",
        "/uptime/checks/v1/alerts/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.spaces_keys.list",
        {
            "name": "v1",
            "bucket": "v1",
            "permission": "read",
            "sort": "v1",
            "sort_direction": "asc",
            "page": 2,
        },
        {"keys": {"id": "x1"}},
        "GET",
        "/spaces/keys",
        {
            "name": "v1",
            "bucket": "v1",
            "permission": "read",
            "sort": "v1",
            "sort_direction": "asc",
            "page": 2,
        },
        None,
        "keys",
    ),
    (
        "digitalocean.spaces_keys.create",
        {"name": "v1", "grants": ["v1"]},
        {"key": {"id": "x1"}},
        "POST",
        "/spaces/keys",
        None,
        {"name": "v1", "grants": ["v1"]},
        "key",
    ),
    (
        "digitalocean.spaces_keys.get",
        {"access_key": "v1"},
        {"key": {"id": "x1"}},
        "GET",
        "/spaces/keys/v1",
        None,
        None,
        "key",
    ),
    (
        "digitalocean.spaces_keys.update",
        {"access_key": "v1", "name": "v1", "grants": ["v1"]},
        {"key": {"id": "x1"}},
        "PATCH",
        "/spaces/keys/v1",
        None,
        {"name": "v1", "grants": ["v1"]},
        "key",
    ),
    (
        "digitalocean.spaces_keys.delete",
        {"access_key": "v1"},
        None,
        "DELETE",
        "/spaces/keys/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.billing.get_balance",
        {},
        {"account_balance": {"id": "x1"}},
        "GET",
        "/customers/my/balance",
        None,
        None,
        "account_balance",
    ),
    (
        "digitalocean.billing.get_prepayment_config",
        {},
        {"config": {"id": "x1"}},
        "GET",
        "/customers/my/prepayment_config",
        None,
        None,
        "config",
    ),
    (
        "digitalocean.billing.get_prepayment_status",
        {},
        {"status": {"id": "x1"}},
        "GET",
        "/customers/my/prepayment_status",
        None,
        None,
        "status",
    ),
    (
        "digitalocean.billing.list_history",
        {"page": 2},
        {"billing_history": {"id": "x1"}},
        "GET",
        "/customers/my/billing_history",
        {"page": 2},
        None,
        "billing_history",
    ),
    (
        "digitalocean.billing.list_invoices",
        {"page": 2},
        {"invoices": {"id": "x1"}},
        "GET",
        "/customers/my/invoices",
        {"page": 2},
        None,
        "invoices",
    ),
    (
        "digitalocean.billing.get_invoice",
        {"invoice_uuid": "v1", "page": 2},
        {"invoice_items": {"id": "x1"}},
        "GET",
        "/customers/my/invoices/v1",
        {"page": 2},
        None,
        "invoice_items",
    ),
    (
        "digitalocean.billing.get_invoice_summary",
        {"invoice_uuid": "v1"},
        {"invoice_uuid": {"id": "x1"}},
        "GET",
        "/customers/my/invoices/v1/summary",
        None,
        None,
        "invoice_uuid",
    ),
    (
        "digitalocean.billing.list_insights",
        {"account_urn": "v1", "start_date": "v1", "end_date": "v1", "page": 2},
        {"data_points": {"id": "x1"}},
        "GET",
        "/billing/v1/insights/v1/v1",
        {"page": 2},
        None,
        "data_points",
    ),
    (
        "digitalocean.functions.list_namespaces",
        {},
        {"namespaces": {"id": "x1"}},
        "GET",
        "/functions/namespaces",
        None,
        None,
        "namespaces",
    ),
    (
        "digitalocean.functions.create_namespace",
        {"region": "v1", "label": "v1"},
        {"namespace": {"id": "x1"}},
        "POST",
        "/functions/namespaces",
        None,
        {"region": "v1", "label": "v1"},
        "namespace",
    ),
    (
        "digitalocean.functions.get_namespace",
        {"namespace_id": "v1"},
        {"namespace": {"id": "x1"}},
        "GET",
        "/functions/namespaces/v1",
        None,
        None,
        "namespace",
    ),
    (
        "digitalocean.functions.delete_namespace",
        {"namespace_id": "v1"},
        None,
        "DELETE",
        "/functions/namespaces/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.functions.list_triggers",
        {"namespace_id": "v1"},
        {"triggers": {"id": "x1"}},
        "GET",
        "/functions/namespaces/v1/triggers",
        None,
        None,
        "triggers",
    ),
    (
        "digitalocean.functions.create_trigger",
        {
            "namespace_id": "v1",
            "name": "v1",
            "function": "v1",
            "type": "SCHEDULED",
            "is_enabled": True,
            "scheduled_details": {"k": "v"},
        },
        {"trigger": {"id": "x1"}},
        "POST",
        "/functions/namespaces/v1/triggers",
        None,
        {
            "name": "v1",
            "function": "v1",
            "type": "SCHEDULED",
            "is_enabled": True,
            "scheduled_details": {"k": "v"},
        },
        "trigger",
    ),
    (
        "digitalocean.functions.get_trigger",
        {"namespace_id": "v1", "trigger_name": "v1"},
        {"trigger": {"id": "x1"}},
        "GET",
        "/functions/namespaces/v1/triggers/v1",
        None,
        None,
        "trigger",
    ),
    (
        "digitalocean.functions.update_trigger",
        {
            "namespace_id": "v1",
            "trigger_name": "v1",
            "is_enabled": True,
            "scheduled_details": {"k": "v"},
        },
        {"trigger": {"id": "x1"}},
        "PUT",
        "/functions/namespaces/v1/triggers/v1",
        None,
        {"is_enabled": True, "scheduled_details": {"k": "v"}},
        "trigger",
    ),
    (
        "digitalocean.functions.delete_trigger",
        {"namespace_id": "v1", "trigger_name": "v1"},
        None,
        "DELETE",
        "/functions/namespaces/v1/triggers/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.functions.list_keys",
        {"namespace_id": "v1"},
        {"access_keys": {"id": "x1"}},
        "GET",
        "/functions/namespaces/v1/keys",
        None,
        None,
        "access_keys",
    ),
    (
        "digitalocean.functions.create_key",
        {"namespace_id": "v1", "name": "v1", "expires_in": "v1"},
        {"access_key": {"id": "x1"}},
        "POST",
        "/functions/namespaces/v1/keys",
        None,
        {"name": "v1", "expires_in": "v1"},
        "access_key",
    ),
    (
        "digitalocean.functions.update_key",
        {"namespace_id": "v1", "key_id": "v1", "name": "v1"},
        {"access_key": {"id": "x1"}},
        "PUT",
        "/functions/namespaces/v1/keys/v1",
        None,
        {"name": "v1"},
        "access_key",
    ),
    (
        "digitalocean.functions.delete_key",
        {"namespace_id": "v1", "key_id": "v1"},
        None,
        "DELETE",
        "/functions/namespaces/v1/keys/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.nfs.list",
        {"region": "v1"},
        {"shares": {"id": "x1"}},
        "GET",
        "/nfs",
        {"region": "v1"},
        None,
        "shares",
    ),
    (
        "digitalocean.nfs.create",
        {
            "name": "v1",
            "size_gib": 3,
            "region": "v1",
            "vpc_ids": ["v1"],
            "performance_tier": "v1",
        },
        {"share": {"id": "x1"}},
        "POST",
        "/nfs",
        None,
        {
            "name": "v1",
            "size_gib": 3,
            "region": "v1",
            "vpc_ids": ["v1"],
            "performance_tier": "v1",
        },
        "share",
    ),
    (
        "digitalocean.nfs.get",
        {"nfs_id": "v1", "region": "v1"},
        {"share": {"id": "x1"}},
        "GET",
        "/nfs/v1",
        {"region": "v1"},
        None,
        "share",
    ),
    (
        "digitalocean.nfs.delete",
        {"nfs_id": "v1", "region": "v1"},
        None,
        "DELETE",
        "/nfs/v1",
        {"region": "v1"},
        None,
        "deleted",
    ),
    (
        "digitalocean.nfs.action",
        {"nfs_id": "v1", "type": "resize", "region": "v1", "params": {"k": "v"}},
        {"action": {"id": "x1"}},
        "POST",
        "/nfs/v1/actions",
        None,
        {"type": "resize", "region": "v1", "params": {"k": "v"}},
        "action",
    ),
    (
        "digitalocean.nfs.list_snapshots",
        {"region": "v1", "share_id": "v1"},
        {"snapshots": {"id": "x1"}},
        "GET",
        "/nfs/snapshots",
        {"region": "v1", "share_id": "v1"},
        None,
        "snapshots",
    ),
    (
        "digitalocean.nfs.get_snapshot",
        {"nfs_snapshot_id": "v1", "region": "v1"},
        {"snapshot": {"id": "x1"}},
        "GET",
        "/nfs/snapshots/v1",
        {"region": "v1"},
        None,
        "snapshot",
    ),
    (
        "digitalocean.nfs.delete_snapshot",
        {"nfs_snapshot_id": "v1", "region": "v1"},
        None,
        "DELETE",
        "/nfs/snapshots/v1",
        {"region": "v1"},
        None,
        "deleted",
    ),
    (
        "digitalocean.nfs.create_access_point",
        {
            "share_id": "v1",
            "name": "v1",
            "path": "v1",
            "access_policy": {"k": "v"},
            "vpc_id": "v1",
        },
        {"access_point": {"id": "x1"}},
        "POST",
        "/nfs/shares/v1/access_points",
        None,
        {"name": "v1", "path": "v1", "access_policy": {"k": "v"}, "vpc_id": "v1"},
        "access_point",
    ),
    (
        "digitalocean.nfs.list_access_points",
        {"share_id": "v1", "status": "ACCESS_POINT_CREATING"},
        {"access_points": {"id": "x1"}},
        "GET",
        "/nfs/shares/v1/access_points",
        {"status": "ACCESS_POINT_CREATING"},
        None,
        "access_points",
    ),
    (
        "digitalocean.nfs.get_access_point",
        {"access_point_id": "v1"},
        {"access_point": {"id": "x1"}},
        "GET",
        "/nfs/access_points/v1",
        None,
        None,
        "access_point",
    ),
    (
        "digitalocean.nfs.delete_access_point",
        {"access_point_id": "v1"},
        {"access_point": {"id": "x1"}},
        "DELETE",
        "/nfs/access_points/v1",
        None,
        None,
        "access_point",
    ),
    (
        "digitalocean.byoip_prefixes.list",
        {"page": 2},
        {"byoip_prefixes": {"id": "x1"}},
        "GET",
        "/byoip_prefixes",
        {"page": 2},
        None,
        "byoip_prefixes",
    ),
    (
        "digitalocean.byoip_prefixes.create",
        {"prefix": "v1", "region": "v1", "signature": "v1"},
        {"uuid": "x1"},
        "POST",
        "/byoip_prefixes",
        None,
        {"prefix": "v1", "region": "v1", "signature": "v1"},
        "uuid",
    ),
    (
        "digitalocean.byoip_prefixes.get",
        {"byoip_prefix_uuid": "v1"},
        {"byoip_prefix": {"id": "x1"}},
        "GET",
        "/byoip_prefixes/v1",
        None,
        None,
        "byoip_prefix",
    ),
    (
        "digitalocean.byoip_prefixes.update",
        {"byoip_prefix_uuid": "v1", "advertise": True},
        {"byoip_prefix": {"id": "x1"}},
        "PATCH",
        "/byoip_prefixes/v1",
        None,
        {"advertise": True},
        "byoip_prefix",
    ),
    (
        "digitalocean.byoip_prefixes.delete",
        {"byoip_prefix_uuid": "v1"},
        None,
        "DELETE",
        "/byoip_prefixes/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.byoip_prefixes.list_ips",
        {"byoip_prefix_uuid": "v1", "page": 2},
        {"ips": {"id": "x1"}},
        "GET",
        "/byoip_prefixes/v1/ips",
        {"page": 2},
        None,
        "ips",
    ),
    (
        "digitalocean.partner_attachments.list",
        {"page": 2},
        {"partner_attachments": {"id": "x1"}},
        "GET",
        "/partner_network_connect/attachments",
        {"page": 2},
        None,
        "partner_attachments",
    ),
    (
        "digitalocean.partner_attachments.create",
        {
            "name": "v1",
            "connection_bandwidth_in_mbps": 1000,
            "region": "nyc",
            "naas_provider": "v1",
            "vpc_ids": ["v1"],
            "parent_uuid": "v1",
            "bgp": {"k": "v"},
            "redundancy_zone": "MEGAPORT_BLUE",
        },
        {"partner_attachment": {"id": "x1"}},
        "POST",
        "/partner_network_connect/attachments",
        None,
        {
            "name": "v1",
            "connection_bandwidth_in_mbps": 1000,
            "region": "nyc",
            "naas_provider": "v1",
            "vpc_ids": ["v1"],
            "parent_uuid": "v1",
            "bgp": {"k": "v"},
            "redundancy_zone": "MEGAPORT_BLUE",
        },
        "partner_attachment",
    ),
    (
        "digitalocean.partner_attachments.get",
        {"pa_id": "v1"},
        {"partner_attachment": {"id": "x1"}},
        "GET",
        "/partner_network_connect/attachments/v1",
        None,
        None,
        "partner_attachment",
    ),
    (
        "digitalocean.partner_attachments.update",
        {"pa_id": "v1", "name": "v1", "vpc_ids": ["v1"], "bgp": {"k": "v"}},
        {"partner_attachment": {"id": "x1"}},
        "PATCH",
        "/partner_network_connect/attachments/v1",
        None,
        {"name": "v1", "vpc_ids": ["v1"], "bgp": {"k": "v"}},
        "partner_attachment",
    ),
    (
        "digitalocean.partner_attachments.delete",
        {"pa_id": "v1"},
        {"partner_attachment": {"id": "x1"}},
        "DELETE",
        "/partner_network_connect/attachments/v1",
        None,
        None,
        "partner_attachment",
    ),
    (
        "digitalocean.partner_attachments.list_remote_routes",
        {"pa_id": "v1", "page": 2},
        {"remote_routes": {"id": "x1"}},
        "GET",
        "/partner_network_connect/attachments/v1/remote_routes",
        {"page": 2},
        None,
        "remote_routes",
    ),
    (
        "digitalocean.partner_attachments.regenerate_service_key",
        {"pa_id": "v1"},
        None,
        "POST",
        "/partner_network_connect/attachments/v1/service_key",
        None,
        None,
        "accepted",
    ),
    (
        "digitalocean.addons.list_apps",
        {},
        {"apps": {"id": "x1"}},
        "GET",
        "/add-ons/apps",
        None,
        None,
        "apps",
    ),
    (
        "digitalocean.addons.get_app_metadata",
        {"app_slug": "v1"},
        {"metadata": {"id": "x1"}},
        "GET",
        "/add-ons/apps/v1/metadata",
        None,
        None,
        "metadata",
    ),
    (
        "digitalocean.addons.list",
        {},
        {"resources": {"id": "x1"}},
        "GET",
        "/add-ons/saas",
        None,
        None,
        "resources",
    ),
    (
        "digitalocean.addons.create",
        {
            "app_slug": "v1",
            "plan_slug": "v1",
            "name": "v1",
            "metadata": ["v1"],
            "linked_droplet_id": 3,
            "fleet_uuid": "v1",
        },
        {"resource": {"id": "x1"}},
        "POST",
        "/add-ons/saas",
        None,
        {
            "app_slug": "v1",
            "plan_slug": "v1",
            "name": "v1",
            "metadata": ["v1"],
            "linked_droplet_id": 3,
            "fleet_uuid": "v1",
        },
        "resource",
    ),
    (
        "digitalocean.addons.get",
        {"resource_uuid": "v1"},
        {"resource": {"id": "x1"}},
        "GET",
        "/add-ons/saas/v1",
        None,
        None,
        "resource",
    ),
    (
        "digitalocean.addons.delete",
        {"resource_uuid": "v1"},
        None,
        "DELETE",
        "/add-ons/saas/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.addons.update",
        {"resource_uuid": "v1", "name": "v1"},
        {"resource": {"id": "x1"}},
        "PATCH",
        "/add-ons/saas/v1",
        None,
        {"name": "v1"},
        "resource",
    ),
    (
        "digitalocean.addons.update_plan",
        {"resource_uuid": "v1", "plan_slug": "v1"},
        {"resource": {"id": "x1"}},
        "PATCH",
        "/add-ons/saas/v1/plan",
        None,
        {"plan_slug": "v1"},
        "resource",
    ),
    (
        "digitalocean.security.list_scans",
        {"page": 2},
        {"scans": {"id": "x1"}},
        "GET",
        "/security/scans",
        {"page": 2},
        None,
        "scans",
    ),
    (
        "digitalocean.security.create_scan",
        {},
        {"scan": {"id": "x1"}},
        "POST",
        "/security/scans",
        None,
        None,
        "scan",
    ),
    (
        "digitalocean.security.get_scan",
        {"scan_id": "v1", "severity": "LOW", "type": "v1", "page": 2},
        {"scan": {"id": "x1"}},
        "GET",
        "/security/scans/v1",
        {"severity": "LOW", "type": "v1", "page": 2},
        None,
        "scan",
    ),
    (
        "digitalocean.security.get_latest_scan",
        {"severity": "LOW", "type": "v1", "page": 2},
        {"scan": {"id": "x1"}},
        "GET",
        "/security/scans/latest",
        {"severity": "LOW", "type": "v1", "page": 2},
        None,
        "scan",
    ),
    (
        "digitalocean.security.create_scan_rule",
        {"resource": "v1"},
        None,
        "POST",
        "/security/scans/rules",
        None,
        {"resource": "v1"},
        "accepted",
    ),
    (
        "digitalocean.security.list_affected_resources",
        {"scan_id": "v1", "finding_uuid": "v1", "page": 2},
        {"affected_resources": {"id": "x1"}},
        "GET",
        "/security/scans/v1/findings/v1/affected_resources",
        {"page": 2},
        None,
        "affected_resources",
    ),
    (
        "digitalocean.security.get_settings",
        {"page": 2},
        {"settings": {"id": "x1"}},
        "GET",
        "/security/settings",
        {"page": 2},
        None,
        "settings",
    ),
    (
        "digitalocean.security.update_plan",
        {"tier_coverage": {"k": "v"}},
        {"tier_coverage": {"id": "x1"}},
        "PUT",
        "/security/settings/plan",
        None,
        {"tier_coverage": {"k": "v"}},
        "tier_coverage",
    ),
    (
        "digitalocean.security.create_suppression",
        {"rule_uuid": "v1", "resources": ["v1"]},
        {"resources": {"id": "x1"}},
        "POST",
        "/security/settings/suppressions",
        None,
        {"rule_uuid": "v1", "resources": ["v1"]},
        "resources",
    ),
    (
        "digitalocean.security.delete_suppression",
        {"suppression_uuid": "v1"},
        None,
        "DELETE",
        "/security/settings/suppressions/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.organizations.list_teams",
        {},
        {"teams": {"id": "x1"}},
        "GET",
        "/organizations/teams",
        None,
        None,
        "teams",
    ),
    (
        "digitalocean.organizations.create_team",
        {"name": "v1", "invitations": ["v1"]},
        {"team": {"id": "x1"}},
        "POST",
        "/organizations/team",
        None,
        {"name": "v1", "invitations": ["v1"]},
        "team",
    ),
    (
        "digitalocean.vpcs.list_subnets",
        {"vpc_uuid": "v1", "page": 2},
        {"vpc_subnet": {"id": "x1"}},
        "GET",
        "/vpcs/v1/subnets",
        {"page": 2},
        None,
        "vpc_subnet",
    ),
    (
        "digitalocean.vpcs.create_subnet",
        {"vpc_uuid": "v1", "name": "v1", "ip_range": "v1"},
        {"vpc_subnet": {"id": "x1"}},
        "POST",
        "/vpcs/v1/subnets",
        None,
        {"name": "v1", "ip_range": "v1"},
        "vpc_subnet",
    ),
    (
        "digitalocean.vpcs.get_subnet",
        {"vpc_uuid": "v1", "subnet_uuid": "v1"},
        {"vpc_subnet": {"id": "x1"}},
        "GET",
        "/vpcs/v1/subnets/v1",
        None,
        None,
        "vpc_subnet",
    ),
    (
        "digitalocean.vpcs.update_subnet",
        {"vpc_uuid": "v1", "subnet_uuid": "v1", "name": "v1"},
        {"vpc_subnet": {"id": "x1"}},
        "PATCH",
        "/vpcs/v1/subnets/v1",
        None,
        {"name": "v1"},
        "vpc_subnet",
    ),
    (
        "digitalocean.vpcs.delete_subnet",
        {"vpc_uuid": "v1", "subnet_uuid": "v1"},
        None,
        "DELETE",
        "/vpcs/v1/subnets/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.vpcs.list_subnet_members",
        {"vpc_uuid": "v1", "subnet_uuid": "v1", "resource_type": "droplet", "page": 2},
        {"members": {"id": "x1"}},
        "GET",
        "/vpcs/v1/subnets/v1/members",
        {"resource_type": "droplet", "page": 2},
        None,
        "members",
    ),
    (
        "digitalocean.vpcs.list_routes",
        {"vpc_uuid": "v1", "page": 2},
        {"routes": {"id": "x1"}},
        "GET",
        "/vpcs/v1/routes",
        {"page": 2},
        None,
        "routes",
    ),
    (
        "digitalocean.vpcs.list_subnet_routes",
        {"vpc_uuid": "v1", "subnet_uuid": "v1", "page": 2},
        {"routes": {"id": "x1"}},
        "GET",
        "/vpcs/v1/subnets/v1/routes",
        {"page": 2},
        None,
        "routes",
    ),
    (
        "digitalocean.vpcs.create_subnet_route",
        {
            "vpc_uuid": "v1",
            "subnet_uuid": "v1",
            "destination_cidr": "v1",
            "target_urns": ["v1"],
        },
        {"route": {"id": "x1"}},
        "POST",
        "/vpcs/v1/subnets/v1/routes",
        None,
        {"destination_cidr": "v1", "target_urns": ["v1"]},
        "route",
    ),
    (
        "digitalocean.vpcs.update_subnet_route",
        {
            "vpc_uuid": "v1",
            "subnet_uuid": "v1",
            "route_uuid": "v1",
            "target_urns": ["v1"],
        },
        {"route": {"id": "x1"}},
        "PATCH",
        "/vpcs/v1/subnets/v1/routes/v1",
        None,
        {"target_urns": ["v1"]},
        "route",
    ),
    (
        "digitalocean.vpcs.delete_subnet_route",
        {"vpc_uuid": "v1", "subnet_uuid": "v1", "route_uuid": "v1"},
        None,
        "DELETE",
        "/vpcs/v1/subnets/v1/routes/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.vector_databases.list",
        {"page": 2},
        {"vector_dbs": {"id": "x1"}},
        "GET",
        "/vector-databases",
        {"page": 2},
        None,
        "vector_dbs",
    ),
    (
        "digitalocean.vector_databases.create",
        {
            "name": "v1",
            "project_id": "v1",
            "region": "v1",
            "size": "small",
            "tags": ["v1"],
        },
        {"vector_db": {"id": "x1"}},
        "POST",
        "/vector-databases",
        None,
        {
            "name": "v1",
            "project_id": "v1",
            "region": "v1",
            "size": "small",
            "tags": ["v1"],
        },
        "vector_db",
    ),
    (
        "digitalocean.vector_databases.get",
        {"id": "v1"},
        {"vector_db": {"id": "x1"}},
        "GET",
        "/vector-databases/v1",
        None,
        None,
        "vector_db",
    ),
    (
        "digitalocean.vector_databases.update",
        {"id": "v1", "config": {"k": "v"}, "project_id": "v1"},
        {"vector_db": {"id": "x1"}},
        "PUT",
        "/vector-databases/v1",
        None,
        {"config": {"k": "v"}, "project_id": "v1"},
        "vector_db",
    ),
    (
        "digitalocean.vector_databases.delete",
        {"id": "v1"},
        None,
        "DELETE",
        "/vector-databases/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.vector_databases.list_backups",
        {"id": "v1"},
        {"backups": {"id": "x1"}},
        "GET",
        "/vector-databases/v1/backups",
        None,
        None,
        "backups",
    ),
    (
        "digitalocean.vector_databases.get_restore_status",
        {"id": "v1", "backup_id": "v1"},
        {"status": {"id": "x1"}},
        "GET",
        "/vector-databases/v1/backups/v1/restore",
        None,
        None,
        "status",
    ),
    (
        "digitalocean.vector_databases.restore_backup",
        {"id": "v1", "backup_id": "v1"},
        {"status": "x1"},
        "POST",
        "/vector-databases/v1/backups/v1/restore",
        None,
        None,
        "status",
    ),
    (
        "digitalocean.vector_databases.resize",
        {"id": "v1", "size": "small"},
        {"vector_db": {"id": "x1"}},
        "POST",
        "/vector-databases/v1/resize",
        None,
        {"size": "small"},
        "vector_db",
    ),
    (
        "digitalocean.vector_databases.update_tags",
        {"id": "v1", "tags": ["v1"]},
        {"vector_db": {"id": "x1"}},
        "PUT",
        "/vector-databases/v1/tags",
        None,
        {"tags": ["v1"]},
        "vector_db",
    ),
    (
        "digitalocean.images.start_transfer",
        {"image_id": 3, "recipient_email": "v1", "recipient_uuid": "v1"},
        {"transfer_id": "x1"},
        "POST",
        "/images/3/account_transfer",
        None,
        {"recipient_email": "v1", "recipient_uuid": "v1"},
        "transfer_id",
    ),
    (
        "digitalocean.images.accept_transfer",
        {"image_id": 3, "transfer_id": 3, "recipient_uuid": "v1"},
        None,
        "POST",
        "/images/3/account_transfer/accept",
        None,
        {"transfer_id": 3, "recipient_uuid": "v1"},
        "accepted",
    ),
    (
        "digitalocean.images.cancel_transfer",
        {"image_id": 3, "transfer_id": 3},
        None,
        "POST",
        "/images/3/account_transfer/cancel",
        None,
        {"transfer_id": 3},
        "accepted",
    ),
    (
        "digitalocean.images.decline_transfer",
        {"image_id": 3, "transfer_id": 3},
        None,
        "POST",
        "/images/3/account_transfer/decline",
        None,
        {"transfer_id": 3},
        "accepted",
    ),
    (
        "digitalocean.monitoring.list_alert_policies",
        {"page": 2},
        {"policies": {"id": "x1"}},
        "GET",
        "/monitoring/alerts",
        {"page": 2},
        None,
        "policies",
    ),
    (
        "digitalocean.monitoring.create_alert_policy",
        {
            "type": "v1",
            "description": "v1",
            "compare": "GreaterThan",
            "value": 1.5,
            "window": "5m",
            "entities": ["v1"],
            "tags": ["v1"],
            "alerts": {"k": "v"},
            "enabled": True,
        },
        {"policy": {"id": "x1"}},
        "POST",
        "/monitoring/alerts",
        None,
        {
            "type": "v1",
            "description": "v1",
            "compare": "GreaterThan",
            "value": 1.5,
            "window": "5m",
            "entities": ["v1"],
            "tags": ["v1"],
            "alerts": {"k": "v"},
            "enabled": True,
        },
        "policy",
    ),
    (
        "digitalocean.monitoring.get_alert_policy",
        {"alert_uuid": "v1"},
        {"policy": {"id": "x1"}},
        "GET",
        "/monitoring/alerts/v1",
        None,
        None,
        "policy",
    ),
    (
        "digitalocean.monitoring.update_alert_policy",
        {
            "alert_uuid": "v1",
            "type": "v1",
            "description": "v1",
            "compare": "GreaterThan",
            "value": 1.5,
            "window": "5m",
            "entities": ["v1"],
            "tags": ["v1"],
            "alerts": {"k": "v"},
            "enabled": True,
        },
        {"policy": {"id": "x1"}},
        "PUT",
        "/monitoring/alerts/v1",
        None,
        {
            "type": "v1",
            "description": "v1",
            "compare": "GreaterThan",
            "value": 1.5,
            "window": "5m",
            "entities": ["v1"],
            "tags": ["v1"],
            "alerts": {"k": "v"},
            "enabled": True,
        },
        "policy",
    ),
    (
        "digitalocean.monitoring.delete_alert_policy",
        {"alert_uuid": "v1"},
        None,
        "DELETE",
        "/monitoring/alerts/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.monitoring.get_droplet_metrics",
        {
            "metric": "bandwidth",
            "droplet_id": 3,
            "start": "v1",
            "end": "v1",
            "interface": "private",
            "direction": "inbound",
        },
        {"data": {"id": "x1"}},
        "GET",
        "/monitoring/metrics/droplet/bandwidth",
        {
            "host_id": 3,
            "start": "v1",
            "end": "v1",
            "interface": "private",
            "direction": "inbound",
        },
        None,
        "data",
    ),
    (
        "digitalocean.monitoring.get_app_metrics",
        {
            "metric": "memory_percentage",
            "app_id": "v1",
            "app_component": "v1",
            "start": "v1",
            "end": "v1",
        },
        {"data": {"id": "x1"}},
        "GET",
        "/monitoring/metrics/apps/memory_percentage",
        {"app_id": "v1", "app_component": "v1", "start": "v1", "end": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.monitoring.get_load_balancer_metrics",
        {
            "metric": "frontend_connections_current",
            "lb_id": "v1",
            "start": "v1",
            "end": "v1",
        },
        {"data": {"id": "x1"}},
        "GET",
        "/monitoring/metrics/load_balancer/frontend_connections_current",
        {"lb_id": "v1", "start": "v1", "end": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.monitoring.get_autoscale_pool_metrics",
        {
            "metric": "current_instances",
            "autoscale_pool_id": "v1",
            "start": "v1",
            "end": "v1",
        },
        {"data": {"id": "x1"}},
        "GET",
        "/monitoring/metrics/droplet_autoscale/current_instances",
        {"autoscale_pool_id": "v1", "start": "v1", "end": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.monitoring.get_mysql_metrics",
        {
            "metric": "cpu_usage",
            "database_id": "v1",
            "start": "v1",
            "end": "v1",
            "aggregate": "avg",
            "variant": "load1",
            "schema": "v1",
        },
        {"data": {"id": "x1"}},
        "GET",
        "/monitoring/metrics/database/mysql/cpu_usage",
        {
            "db_id": "v1",
            "start": "v1",
            "end": "v1",
            "aggregate": "avg",
            "metric": "load1",
            "schema": "v1",
        },
        None,
        "data",
    ),
    (
        "digitalocean.monitoring.list_destinations",
        {},
        {"destinations": {"id": "x1"}},
        "GET",
        "/monitoring/sinks/destinations",
        None,
        None,
        "destinations",
    ),
    (
        "digitalocean.monitoring.create_destination",
        {"name": "v1", "type": "opensearch_dbaas", "config": {"k": "v"}},
        {"destination": {"id": "x1"}},
        "POST",
        "/monitoring/sinks/destinations",
        None,
        {"name": "v1", "type": "opensearch_dbaas", "config": {"k": "v"}},
        "destination",
    ),
    (
        "digitalocean.monitoring.get_destination",
        {"destination_uuid": "v1"},
        {"destination": {"id": "x1"}},
        "GET",
        "/monitoring/sinks/destinations/v1",
        None,
        None,
        "destination",
    ),
    (
        "digitalocean.monitoring.update_destination",
        {
            "destination_uuid": "v1",
            "name": "v1",
            "type": "opensearch_dbaas",
            "config": {"k": "v"},
        },
        None,
        "POST",
        "/monitoring/sinks/destinations/v1",
        None,
        {"name": "v1", "type": "opensearch_dbaas", "config": {"k": "v"}},
        "accepted",
    ),
    (
        "digitalocean.monitoring.delete_destination",
        {"destination_uuid": "v1"},
        None,
        "DELETE",
        "/monitoring/sinks/destinations/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.monitoring.list_sinks",
        {"resource_id": "v1"},
        {"sinks": {"id": "x1"}},
        "GET",
        "/monitoring/sinks",
        {"resource_id": "v1"},
        None,
        "sinks",
    ),
    (
        "digitalocean.monitoring.create_sink",
        {"destination_uuid": "v1", "resources": ["v1"]},
        None,
        "POST",
        "/monitoring/sinks",
        None,
        {"destination_uuid": "v1", "resources": ["v1"]},
        "accepted",
    ),
    (
        "digitalocean.monitoring.get_sink",
        {"sink_uuid": "v1"},
        {"sink": {"id": "x1"}},
        "GET",
        "/monitoring/sinks/v1",
        None,
        None,
        "sink",
    ),
    (
        "digitalocean.monitoring.delete_sink",
        {"sink_uuid": "v1"},
        None,
        "DELETE",
        "/monitoring/sinks/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.insights.list_alert_instances",
        {"status": "active", "rule_id": "v1", "resource_urn": "v1", "page": 2},
        {"alert_instances": {"id": "x1"}},
        "GET",
        "/insights/alert-instances",
        {"status": "active", "rule_id": "v1", "resource_urn": "v1", "page": 2},
        None,
        "alert_instances",
    ),
    (
        "digitalocean.insights.get_alert_instance",
        {"id": "v1"},
        {"alert_instance": {"id": "x1"}},
        "GET",
        "/insights/alert-instances/v1",
        None,
        None,
        "alert_instance",
    ),
    (
        "digitalocean.insights.list_alert_rules",
        {"resource_urn": "v1", "page": 2},
        {"alert_rules": {"id": "x1"}},
        "GET",
        "/insights/alert-rules",
        {"resource_urn": "v1", "page": 2},
        None,
        "alert_rules",
    ),
    (
        "digitalocean.insights.create_alert_rule",
        {"spec": {"k": "v"}, "status": "ALERT_RULE_STATUS_ACTIVE"},
        {"alert_rule": {"id": "x1"}},
        "POST",
        "/insights/alert-rules",
        None,
        {"spec": {"k": "v"}, "status": "ALERT_RULE_STATUS_ACTIVE"},
        "alert_rule",
    ),
    (
        "digitalocean.insights.get_alert_rule",
        {"id": "v1"},
        {"alert_rule": {"id": "x1"}},
        "GET",
        "/insights/alert-rules/v1",
        None,
        None,
        "alert_rule",
    ),
    (
        "digitalocean.insights.update_alert_rule",
        {"id": "v1", "spec": {"k": "v"}, "status": "ALERT_RULE_STATUS_ACTIVE"},
        {"alert_rule": {"id": "x1"}},
        "PUT",
        "/insights/alert-rules/v1",
        None,
        {"spec": {"k": "v"}, "status": "ALERT_RULE_STATUS_ACTIVE"},
        "alert_rule",
    ),
    (
        "digitalocean.insights.delete_alert_rule",
        {"id": "v1"},
        None,
        "DELETE",
        "/insights/alert-rules/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.insights.list_notification_channels",
        {"page": 2},
        {"notification_channels": {"id": "x1"}},
        "GET",
        "/insights/notification-channels",
        {"page": 2},
        None,
        "notification_channels",
    ),
    (
        "digitalocean.insights.create_notification_channel",
        {"name": "v1", "email": {"k": "v"}, "slack": {"k": "v"}, "webhook": {"k": "v"}},
        {"notification_channel": {"id": "x1"}},
        "POST",
        "/insights/notification-channels",
        None,
        {"name": "v1", "email": {"k": "v"}, "slack": {"k": "v"}, "webhook": {"k": "v"}},
        "notification_channel",
    ),
    (
        "digitalocean.insights.get_notification_channel",
        {"id": "v1"},
        {"notification_channel": {"id": "x1"}},
        "GET",
        "/insights/notification-channels/v1",
        None,
        None,
        "notification_channel",
    ),
    (
        "digitalocean.insights.update_notification_channel",
        {
            "id": "v1",
            "name": "v1",
            "email": {"k": "v"},
            "slack": {"k": "v"},
            "webhook": {"k": "v"},
        },
        {"notification_channel": {"id": "x1"}},
        "PUT",
        "/insights/notification-channels/v1",
        None,
        {"name": "v1", "email": {"k": "v"}, "slack": {"k": "v"}, "webhook": {"k": "v"}},
        "notification_channel",
    ),
    (
        "digitalocean.insights.delete_notification_channel",
        {"id": "v1"},
        None,
        "DELETE",
        "/insights/notification-channels/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.insights.query",
        {"region": "v1", "query": "v1", "time": "v1", "timeout": "v1"},
        {"data": {"id": "x1"}},
        "GET",
        "/insights/query/v1/prom/api/v1/query",
        {"query": "v1", "time": "v1", "timeout": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.insights.query_range",
        {
            "region": "v1",
            "query": "v1",
            "start": "v1",
            "end": "v1",
            "step": "v1",
            "timeout": "v1",
        },
        {"data": {"id": "x1"}},
        "GET",
        "/insights/query/v1/prom/api/v1/query_range",
        {"query": "v1", "start": "v1", "end": "v1", "step": "v1", "timeout": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.insights.list_labels",
        {"region": "v1", "start": "v1", "end": "v1", "match": ["v1"]},
        {"data": {"id": "x1"}},
        "GET",
        "/insights/query/v1/prom/api/v1/labels",
        {"start": "v1", "end": "v1", "match[]": ["v1"]},
        None,
        "data",
    ),
    (
        "digitalocean.insights.list_label_values",
        {"region": "v1", "name": "v1", "start": "v1", "end": "v1", "match": ["v1"]},
        {"data": {"id": "x1"}},
        "GET",
        "/insights/query/v1/prom/api/v1/label/v1/values",
        {"start": "v1", "end": "v1", "match[]": ["v1"]},
        None,
        "data",
    ),
    (
        "digitalocean.insights.list_series",
        {"region": "v1", "match": ["v1"], "start": "v1", "end": "v1"},
        {"data": {"id": "x1"}},
        "GET",
        "/insights/query/v1/prom/api/v1/series",
        {"match[]": ["v1"], "start": "v1", "end": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.insights.search_logs",
        {
            "region": "v1",
            "time_range": {"k": "v"},
            "filter": {"k": "v"},
            "order_by": ["v1"],
            "pagination": {"k": "v"},
        },
        {"data": "x1"},
        "POST",
        "/insights/query/v1/logs/search",
        None,
        {
            "time_range": {"k": "v"},
            "filter": {"k": "v"},
            "order_by": ["v1"],
            "pagination": {"k": "v"},
        },
        "data",
    ),
    (
        "digitalocean.insights.search_traces",
        {
            "region": "v1",
            "time_range": {"k": "v"},
            "filter": {"k": "v"},
            "order_by": ["v1"],
            "pagination": {"k": "v"},
        },
        {"data": "x1"},
        "POST",
        "/insights/query/v1/traces/search",
        None,
        {
            "time_range": {"k": "v"},
            "filter": {"k": "v"},
            "order_by": ["v1"],
            "pagination": {"k": "v"},
        },
        "data",
    ),
    (
        "digitalocean.insights.get_trace",
        {"region": "v1", "trace_id": "v1", "from": "v1", "to": "v1"},
        {"spans": {"id": "x1"}},
        "GET",
        "/insights/query/v1/traces/v1",
        {"from": "v1", "to": "v1"},
        None,
        "spans",
    ),
    (
        "digitalocean.insights.search_spans",
        {
            "region": "v1",
            "time_range": {"k": "v"},
            "filter": {"k": "v"},
            "order_by": ["v1"],
            "pagination": {"k": "v"},
        },
        {"data": "x1"},
        "POST",
        "/insights/query/v1/spans/search",
        None,
        {
            "time_range": {"k": "v"},
            "filter": {"k": "v"},
            "order_by": ["v1"],
            "pagination": {"k": "v"},
        },
        "data",
    ),
    (
        "digitalocean.insights.list_resources",
        {
            "product_types": ["v1"],
            "regions": ["v1"],
            "page": 3,
            "per_page": 3,
            "sort": "resource_urn",
            "sort_direction": "asc",
        },
        {"resources": {"id": "x1"}},
        "GET",
        "/insights/resources",
        {
            "filter.product_types": ["v1"],
            "filter.regions": ["v1"],
            "pagination.page": 3,
            "pagination.per_page": 3,
            "pagination.sort": "resource_urn",
            "pagination.sort_direction": "asc",
        },
        None,
        "resources",
    ),
    (
        "digitalocean.insights.get_resource",
        {"resource_urn": "v1"},
        {"resource": {"id": "x1"}},
        "GET",
        "/insights/resources/v1",
        None,
        None,
        "resource",
    ),
    (
        "digitalocean.insights.update_resource_signals",
        {
            "resource_urn": "v1",
            "region": "v1",
            "metrics": True,
            "logs": True,
            "traces": True,
        },
        {"resource": {"id": "x1"}},
        "PUT",
        "/insights/resources/v1/signals",
        None,
        {"region": "v1", "metrics": True, "logs": True, "traces": True},
        "resource",
    ),
    (
        "digitalocean.dedicated_inference.list",
        {"region": "nyc2", "page": 2},
        {"dedicated_inferences": {"id": "x1"}},
        "GET",
        "/dedicated-inferences",
        {"region": "nyc2", "page": 2},
        None,
        "dedicated_inferences",
    ),
    (
        "digitalocean.dedicated_inference.create",
        {"spec": {"k": "v"}, "access_tokens": {"k": "v"}},
        {"dedicated_inference": "x1"},
        "POST",
        "/dedicated-inferences",
        None,
        {"spec": {"k": "v"}, "access_tokens": {"k": "v"}},
        "dedicated_inference",
    ),
    (
        "digitalocean.dedicated_inference.get",
        {"dedicated_inference_id": "v1"},
        {"dedicated_inference": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/v1",
        None,
        None,
        "dedicated_inference",
    ),
    (
        "digitalocean.dedicated_inference.update",
        {
            "dedicated_inference_id": "v1",
            "spec": {"k": "v"},
            "access_tokens": {"k": "v"},
        },
        {"dedicated_inference": {"id": "x1"}},
        "PATCH",
        "/dedicated-inferences/v1",
        None,
        {"spec": {"k": "v"}, "access_tokens": {"k": "v"}},
        "dedicated_inference",
    ),
    (
        "digitalocean.dedicated_inference.delete",
        {"dedicated_inference_id": "v1"},
        None,
        "DELETE",
        "/dedicated-inferences/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.dedicated_inference.list_accelerators",
        {"dedicated_inference_id": "v1", "slug": "v1", "page": 2},
        {"accelerators": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/v1/accelerators",
        {"slug": "v1", "page": 2},
        None,
        "accelerators",
    ),
    (
        "digitalocean.dedicated_inference.get_accelerator",
        {"dedicated_inference_id": "v1", "accelerator_id": "v1"},
        {"id": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/v1/accelerators/v1",
        None,
        None,
        "id",
    ),
    (
        "digitalocean.dedicated_inference.get_ca",
        {"dedicated_inference_id": "v1"},
        {"cert": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/v1/ca",
        None,
        None,
        "cert",
    ),
    (
        "digitalocean.dedicated_inference.list_tokens",
        {"dedicated_inference_id": "v1", "page": 2},
        {"tokens": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/v1/tokens",
        {"page": 2},
        None,
        "tokens",
    ),
    (
        "digitalocean.dedicated_inference.create_token",
        {"dedicated_inference_id": "v1", "name": "v1"},
        {"token": {"id": "x1"}},
        "POST",
        "/dedicated-inferences/v1/tokens",
        None,
        {"name": "v1"},
        "token",
    ),
    (
        "digitalocean.dedicated_inference.delete_token",
        {"dedicated_inference_id": "v1", "token_id": "v1"},
        None,
        "DELETE",
        "/dedicated-inferences/v1/tokens/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.dedicated_inference.list_sizes",
        {},
        {"sizes": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/sizes",
        None,
        None,
        "sizes",
    ),
    (
        "digitalocean.dedicated_inference.get_gpu_model_config",
        {},
        {"gpu_model_configs": {"id": "x1"}},
        "GET",
        "/dedicated-inferences/gpu-model-config",
        None,
        None,
        "gpu_model_configs",
    ),
    (
        "digitalocean.microvms.list",
        {"region": "v1", "name": "v1", "tag_name": "v1", "page": 2},
        {"microvms": {"id": "x1"}},
        "GET",
        "/microvms",
        {"region": "v1", "name": "v1", "tag_name": "v1", "page": 2},
        None,
        "microvms",
    ),
    (
        "digitalocean.microvms.create",
        {
            "name": "v1",
            "source": {"k": "v"},
            "region": "v1",
            "size": {"k": "v"},
            "networking": "public",
            "vpc_uuid": "v1",
            "auto_pause": {"k": "v"},
            "auto_resume": True,
            "http_port": 3,
            "http_protocol": "http",
            "ports": ["v1"],
            "environment": {"k": "v"},
            "tags": ["v1"],
        },
        {"microvm": {"id": "x1"}},
        "POST",
        "/microvms",
        None,
        {
            "name": "v1",
            "source": {"k": "v"},
            "region": "v1",
            "size": {"k": "v"},
            "networking": "public",
            "vpc_uuid": "v1",
            "auto_pause": {"k": "v"},
            "auto_resume": True,
            "http_port": 3,
            "http_protocol": "http",
            "ports": ["v1"],
            "environment": {"k": "v"},
            "tags": ["v1"],
        },
        "microvm",
    ),
    (
        "digitalocean.microvms.get_options",
        {},
        {"sizes": {"id": "x1"}},
        "GET",
        "/microvms/options",
        None,
        None,
        "sizes",
    ),
    (
        "digitalocean.microvms.list_checkpoints",
        {"microvm_id": "v1", "page": 2},
        {"checkpoints": {"id": "x1"}},
        "GET",
        "/microvms/checkpoints",
        {"microvm_id": "v1", "page": 2},
        None,
        "checkpoints",
    ),
    (
        "digitalocean.microvms.get_checkpoint",
        {"checkpoint_id": "v1"},
        {"checkpoint": {"id": "x1"}},
        "GET",
        "/microvms/checkpoints/v1",
        None,
        None,
        "checkpoint",
    ),
    (
        "digitalocean.microvms.delete_checkpoint",
        {"checkpoint_id": "v1"},
        None,
        "DELETE",
        "/microvms/checkpoints/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.microvms.get",
        {"microvm_id": "v1"},
        {"microvm": {"id": "x1"}},
        "GET",
        "/microvms/v1",
        None,
        None,
        "microvm",
    ),
    (
        "digitalocean.microvms.delete",
        {"microvm_id": "v1"},
        None,
        "DELETE",
        "/microvms/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.microvms.pause",
        {"microvm_id": "v1"},
        {"microvm": {"id": "x1"}},
        "POST",
        "/microvms/v1/pause",
        None,
        None,
        "microvm",
    ),
    (
        "digitalocean.microvms.resume",
        {"microvm_id": "v1"},
        {"microvm": {"id": "x1"}},
        "POST",
        "/microvms/v1/resume",
        None,
        None,
        "microvm",
    ),
    (
        "digitalocean.microvms.run_command",
        {"microvm_id": "v1", "argv": ["v1"], "cwd": "v1"},
        {"stdout": "x1"},
        "POST",
        "/microvms/v1/exec",
        None,
        {"argv": ["v1"], "cwd": "v1"},
        "stdout",
    ),
    (
        "digitalocean.microvms.create_checkpoint",
        {"microvm_id": "v1", "name": "v1"},
        {"checkpoint": {"id": "x1"}},
        "POST",
        "/microvms/v1/checkpoints",
        None,
        {"name": "v1"},
        "checkpoint",
    ),
    (
        "digitalocean.harness.list_configs",
        {"page_size": 3, "page_token": "v1", "search": "v1"},
        {"configs": {"id": "x1"}},
        "GET",
        "/agents/configs",
        {"page_size": 3, "page_token": "v1", "search": "v1"},
        None,
        "configs",
    ),
    (
        "digitalocean.harness.create_config",
        {"name": "v1", "manifest_yaml": "v1", "insights": {"k": "v"}},
        {"config": {"id": "x1"}},
        "POST",
        "/agents/configs",
        None,
        {"name": "v1", "manifest_yaml": "v1", "insights": {"k": "v"}},
        "config",
    ),
    (
        "digitalocean.harness.get_config",
        {"config_id": "v1"},
        {"config": {"id": "x1"}},
        "GET",
        "/agents/configs/v1",
        None,
        None,
        "config",
    ),
    (
        "digitalocean.harness.delete_config",
        {"config_id": "v1"},
        None,
        "DELETE",
        "/agents/configs/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.harness.clone_config",
        {
            "config_id": "v1",
            "name": "v1",
            "secrets": {"k": "v"},
            "oauth_assignments": {"k": "v"},
        },
        {"config": {"id": "x1"}},
        "POST",
        "/agents/configs/v1/clone",
        None,
        {"name": "v1", "secrets": {"k": "v"}, "oauth_assignments": {"k": "v"}},
        "config",
    ),
    (
        "digitalocean.harness.list_config_sessions",
        {
            "config_id": "v1",
            "page_size": 3,
            "page_token": "v1",
            "status": "SESSION_STATUS_PROVISIONING",
        },
        {"sessions": {"id": "x1"}},
        "GET",
        "/agents/configs/v1/sessions",
        {"page_size": 3, "page_token": "v1", "status": "SESSION_STATUS_PROVISIONING"},
        None,
        "sessions",
    ),
    (
        "digitalocean.harness.list_sessions",
        {
            "page_size": 3,
            "page_token": "v1",
            "status": "SESSION_STATUS_PROVISIONING",
            "name": "v1",
            "search": "v1",
        },
        {"sessions": {"id": "x1"}},
        "GET",
        "/agents/sessions",
        {
            "page_size": 3,
            "page_token": "v1",
            "status": "SESSION_STATUS_PROVISIONING",
            "name": "v1",
            "search": "v1",
        },
        None,
        "sessions",
    ),
    (
        "digitalocean.harness.create_session",
        {
            "name": "v1",
            "config_id": "v1",
            "resume_on_topoff": True,
            "openai_session_id": "v1",
        },
        {"session": {"id": "x1"}},
        "POST",
        "/agents/sessions",
        {"openai_session_id": "v1"},
        {"name": "v1", "config_id": "v1", "resume_on_topoff": True},
        "session",
    ),
    (
        "digitalocean.harness.list_sandbox_sizes",
        {},
        {"sizes": {"id": "x1"}},
        "GET",
        "/agents/sessions/sandbox/sizes",
        None,
        None,
        "sizes",
    ),
    (
        "digitalocean.harness.delete_session",
        {"session_id": "v1"},
        None,
        "DELETE",
        "/agents/sessions/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.harness.get_session",
        {"session_id": "v1"},
        {"session": {"id": "x1"}},
        "GET",
        "/agents/sessions/v1",
        None,
        None,
        "session",
    ),
    (
        "digitalocean.harness.update_session",
        {"session_id": "v1", "resume_on_topoff": True},
        {"session": {"id": "x1"}},
        "PATCH",
        "/agents/sessions/v1",
        None,
        {"resume_on_topoff": True},
        "session",
    ),
    (
        "digitalocean.harness.list_session_checkpoints",
        {"session_id": "v1", "page_size": 3, "page_token": "v1"},
        {"checkpoints": {"id": "x1"}},
        "GET",
        "/agents/sessions/v1/checkpoints",
        {"page_size": 3, "page_token": "v1"},
        None,
        "checkpoints",
    ),
    (
        "digitalocean.harness.create_session_checkpoint",
        {"session_id": "v1", "label": "v1"},
        {"checkpoint": {"id": "x1"}},
        "POST",
        "/agents/sessions/v1/checkpoints",
        None,
        {"label": "v1"},
        "checkpoint",
    ),
    (
        "digitalocean.harness.get_session_checkpoint",
        {"session_id": "v1", "checkpoint_id": "v1"},
        {"checkpoint": {"id": "x1"}},
        "GET",
        "/agents/sessions/v1/checkpoints/v1",
        None,
        None,
        "checkpoint",
    ),
    (
        "digitalocean.harness.delete_session_checkpoint",
        {"session_id": "v1", "checkpoint_id": "v1"},
        {"deleted": "x1"},
        "DELETE",
        "/agents/sessions/v1/checkpoints/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.harness.rollback_session",
        {"session_id": "v1", "checkpoint_id": "v1"},
        {"session": {"id": "x1"}},
        "POST",
        "/agents/sessions/v1/checkpoints/v1/rollback",
        None,
        None,
        "session",
    ),
    (
        "digitalocean.harness.fork_session",
        {"session_id": "v1", "from_checkpoint_id": "v1", "count": 3},
        {"sessions": {"id": "x1"}},
        "POST",
        "/agents/sessions/v1/fork",
        None,
        {"from_checkpoint_id": "v1", "count": 3},
        "sessions",
    ),
    (
        "digitalocean.harness.resolve_hitl",
        {
            "session_id": "v1",
            "request_id": "v1",
            "outcome": "HITL_OUTCOME_APPROVE",
            "reason": "v1",
        },
        None,
        "POST",
        "/agents/sessions/v1/hitl/v1",
        None,
        {"outcome": "HITL_OUTCOME_APPROVE", "reason": "v1"},
        "accepted",
    ),
    (
        "digitalocean.harness.send_input",
        {"session_id": "v1", "text": "v1"},
        {"run_id": "x1"},
        "POST",
        "/agents/sessions/v1/input",
        None,
        {"text": "v1"},
        "run_id",
    ),
    (
        "digitalocean.harness.pause_session",
        {"session_id": "v1"},
        None,
        "POST",
        "/agents/sessions/v1/pause",
        None,
        None,
        "accepted",
    ),
    (
        "digitalocean.harness.resume_session",
        {"session_id": "v1"},
        None,
        "POST",
        "/agents/sessions/v1/resume",
        None,
        None,
        "accepted",
    ),
    (
        "digitalocean.harness.exec_in_sandbox",
        {
            "session_id": "v1",
            "argv": ["v1"],
            "workdir": "v1",
            "stdin": "v1",
            "timeout_seconds": 3,
        },
        {"stdout": "x1"},
        "POST",
        "/agents/sessions/v1/sandbox/exec",
        None,
        {"argv": ["v1"], "workdir": "v1", "stdin": "v1", "timeout_seconds": 3},
        "stdout",
    ),
    (
        "digitalocean.harness.get_session_ingress",
        {"session_id": "v1"},
        {"ingress_url": {"id": "x1"}},
        "GET",
        "/agents/sessions/v1/ingress",
        None,
        None,
        "ingress_url",
    ),
    (
        "digitalocean.harness.list_templates",
        {"page_size": 3, "page_token": "v1"},
        {"templates": {"id": "x1"}},
        "GET",
        "/agents/templates",
        {"page_size": 3, "page_token": "v1"},
        None,
        "templates",
    ),
    (
        "digitalocean.harness.create_template",
        {"name": "v1", "base_template": "v1", "source_oci_ref": "v1"},
        {"template": {"id": "x1"}},
        "POST",
        "/agents/templates",
        None,
        {"name": "v1", "base_template": "v1", "source_oci_ref": "v1"},
        "template",
    ),
    (
        "digitalocean.harness.get_template",
        {"template_id": "v1"},
        {"template": {"id": "x1"}},
        "GET",
        "/agents/templates/v1",
        None,
        None,
        "template",
    ),
    (
        "digitalocean.harness.update_template",
        {"template_id": "v1", "source_oci_ref": "v1", "base_template": "v1"},
        {"template": {"id": "x1"}},
        "PUT",
        "/agents/templates/v1",
        None,
        {"source_oci_ref": "v1", "base_template": "v1"},
        "template",
    ),
    (
        "digitalocean.harness.delete_template",
        {"template_id": "v1"},
        {"deleted": "x1"},
        "DELETE",
        "/agents/templates/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.harness.list_template_builds",
        {"template_id": "v1", "page_size": 3, "page_token": "v1"},
        {"builds": {"id": "x1"}},
        "GET",
        "/agents/templates/v1/builds",
        {"page_size": 3, "page_token": "v1"},
        None,
        "builds",
    ),
    (
        "digitalocean.harness.get_template_build",
        {"template_id": "v1", "build_id": "v1"},
        {"build": {"id": "x1"}},
        "GET",
        "/agents/templates/v1/builds/v1",
        None,
        None,
        "build",
    ),
    (
        "digitalocean.harness.list_triggers",
        {"page_size": 3, "page_token": "v1", "kind": "webhook", "status": "active"},
        {"triggers": {"id": "x1"}},
        "GET",
        "/agents/triggers",
        {"page_size": 3, "page_token": "v1", "kind": "webhook", "status": "active"},
        None,
        "triggers",
    ),
    (
        "digitalocean.harness.create_trigger",
        {
            "kind": "webhook",
            "name": "v1",
            "session_mode": "fresh",
            "prompt_template": "v1",
            "output": {"k": "v"},
            "session_template": "v1",
            "bound_session_id": "v1",
            "webhook": {"k": "v"},
            "cron": {"k": "v"},
        },
        {"trigger": {"id": "x1"}},
        "POST",
        "/agents/triggers",
        None,
        {
            "kind": "webhook",
            "name": "v1",
            "session_mode": "fresh",
            "prompt_template": "v1",
            "output": {"k": "v"},
            "session_template": "v1",
            "bound_session_id": "v1",
            "webhook": {"k": "v"},
            "cron": {"k": "v"},
        },
        "trigger",
    ),
    (
        "digitalocean.harness.get_trigger_by_session",
        {"session_id": "v1"},
        {"trigger": {"id": "x1"}},
        "GET",
        "/agents/triggers/by-session/v1",
        None,
        None,
        "trigger",
    ),
    (
        "digitalocean.harness.list_reusable_sessions",
        {"page_size": 3, "page_token": "v1"},
        {"sessions": {"id": "x1"}},
        "GET",
        "/agents/triggers/reusable-sessions",
        {"page_size": 3, "page_token": "v1"},
        None,
        "sessions",
    ),
    (
        "digitalocean.harness.get_trigger",
        {"trigger_id": "v1"},
        {"trigger": {"id": "x1"}},
        "GET",
        "/agents/triggers/v1",
        None,
        None,
        "trigger",
    ),
    (
        "digitalocean.harness.update_trigger",
        {
            "trigger_id": "v1",
            "name": "v1",
            "status": "active",
            "prompt_template": "v1",
            "output": {"k": "v"},
            "session_template": "v1",
            "bound_session_id": "v1",
            "cron": {"k": "v"},
        },
        {"trigger": {"id": "x1"}},
        "PATCH",
        "/agents/triggers/v1",
        None,
        {
            "name": "v1",
            "status": "active",
            "prompt_template": "v1",
            "output": {"k": "v"},
            "session_template": "v1",
            "bound_session_id": "v1",
            "cron": {"k": "v"},
        },
        "trigger",
    ),
    (
        "digitalocean.harness.delete_trigger",
        {"trigger_id": "v1"},
        None,
        "DELETE",
        "/agents/triggers/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.harness.list_trigger_executions",
        {"trigger_id": "v1", "page_size": 3, "page_token": "v1", "status": "pending"},
        {"executions": {"id": "x1"}},
        "GET",
        "/agents/triggers/v1/executions",
        {"page_size": 3, "page_token": "v1", "status": "pending"},
        None,
        "executions",
    ),
    (
        "digitalocean.harness.get_trigger_execution",
        {"trigger_id": "v1", "execution_id": "v1"},
        {"execution": {"id": "x1"}},
        "GET",
        "/agents/triggers/v1/executions/v1",
        None,
        None,
        "execution",
    ),
    (
        "digitalocean.harness.cancel_trigger_execution",
        {"trigger_id": "v1", "execution_id": "v1", "force": True},
        {"execution": {"id": "x1"}},
        "POST",
        "/agents/triggers/v1/executions/v1/cancel",
        {"force": True},
        None,
        "execution",
    ),
    (
        "digitalocean.harness.rotate_trigger_secret",
        {"trigger_id": "v1", "grace_period_seconds": 3},
        {"previous_secret_expires_at": "x1"},
        "POST",
        "/agents/triggers/v1/rotate-secret",
        {"grace_period_seconds": 3},
        None,
        "previous_secret_expires_at",
    ),
    (
        "digitalocean.harness.list_webhook_providers",
        {},
        {"providers": {"id": "x1"}},
        "GET",
        "/agents/webhook-providers",
        None,
        None,
        "providers",
    ),
    (
        "digitalocean.action_gateway.get_actor_limits",
        {"actor_id": "v1"},
        {"effective_limits": {"id": "x1"}},
        "GET",
        "/action-gateway/actors/v1/limits",
        None,
        None,
        "effective_limits",
    ),
    (
        "digitalocean.action_gateway.clear_actor_limits",
        {"actor_id": "v1", "categories": ["v1"]},
        None,
        "POST",
        "/action-gateway/actors/v1/limits:clear",
        None,
        {"categories": ["v1"]},
        "accepted",
    ),
    (
        "digitalocean.action_gateway.set_actor_limits",
        {"actor_id": "v1", "overrides": ["v1"]},
        None,
        "POST",
        "/action-gateway/actors/v1/limits:set",
        None,
        {"overrides": ["v1"]},
        "accepted",
    ),
    (
        "digitalocean.action_gateway.create_connection",
        {
            "provider": "v1",
            "user_id": "v1",
            "scopes": ["v1"],
            "connection_parameters": {"k": "v"},
            "credential": {"k": "v"},
            "network": {"k": "v"},
        },
        {"connection": "x1"},
        "POST",
        "/action-gateway/connections",
        None,
        {
            "provider": "v1",
            "user_id": "v1",
            "scopes": ["v1"],
            "connection_parameters": {"k": "v"},
            "credential": {"k": "v"},
            "network": {"k": "v"},
        },
        "connection",
    ),
    (
        "digitalocean.action_gateway.list_connections",
        {
            "provider": "v1",
            "user_id": "v1",
            "status": "pending",
            "sort": "created_at",
            "sort_direction": "asc",
            "page": 2,
        },
        {"connections": {"id": "x1"}},
        "GET",
        "/action-gateway/connections",
        {
            "provider": "v1",
            "user_id": "v1",
            "status": "pending",
            "sort": "created_at",
            "sort_direction": "asc",
            "page": 2,
        },
        None,
        "connections",
    ),
    (
        "digitalocean.action_gateway.get_connection",
        {"id": "v1"},
        {"connection": {"id": "x1"}},
        "GET",
        "/action-gateway/connections/v1",
        None,
        None,
        "connection",
    ),
    (
        "digitalocean.action_gateway.delete_connection",
        {"id": "v1"},
        {"connection": "x1"},
        "DELETE",
        "/action-gateway/connections/v1",
        None,
        None,
        "connection",
    ),
    (
        "digitalocean.action_gateway.create_mcp_server",
        {
            "serverRef": "v1",
            "endpoint": "v1",
            "transport": "streamable_http",
            "credentialRefSource": "none",
            "description": "v1",
            "credentialRef": "v1",
            "api_key": "v1",
            "oauth_client_id": "v1",
            "oauth_client_secret": "v1",
            "oauth_authorize_url": "v1",
            "oauth_token_url": "v1",
            "oauth_scopes": ["v1"],
            "oauth_authorization_ttl_seconds": "v1",
        },
        {"mcpServer": {"id": "x1"}},
        "POST",
        "/action-gateway/mcp-servers",
        None,
        {
            "serverRef": "v1",
            "endpoint": "v1",
            "transport": "streamable_http",
            "credentialRefSource": "none",
            "description": "v1",
            "credentialRef": "v1",
            "api_key": "v1",
            "oauth_client_id": "v1",
            "oauth_client_secret": "v1",
            "oauth_authorize_url": "v1",
            "oauth_token_url": "v1",
            "oauth_scopes": ["v1"],
            "oauth_authorization_ttl_seconds": "v1",
        },
        "mcpServer",
    ),
    (
        "digitalocean.action_gateway.list_mcp_servers",
        {},
        {"mcpServers": {"id": "x1"}},
        "GET",
        "/action-gateway/mcp-servers",
        None,
        None,
        "mcpServers",
    ),
    (
        "digitalocean.action_gateway.get_mcp_server",
        {"server_ref": "v1"},
        {"mcpServer": {"id": "x1"}},
        "GET",
        "/action-gateway/mcp-servers/v1",
        None,
        None,
        "mcpServer",
    ),
    (
        "digitalocean.action_gateway.update_mcp_server",
        {"server_ref": "v1", "description": "v1"},
        {"mcpServer": {"id": "x1"}},
        "PATCH",
        "/action-gateway/mcp-servers/v1",
        None,
        {"description": "v1"},
        "mcpServer",
    ),
    (
        "digitalocean.action_gateway.delete_mcp_server",
        {"server_ref": "v1"},
        {"mcpServer": {"id": "x1"}},
        "DELETE",
        "/action-gateway/mcp-servers/v1",
        None,
        None,
        "mcpServer",
    ),
    (
        "digitalocean.action_gateway.resync_mcp_server",
        {"server_ref": "v1", "user_id": "v1"},
        {"mcpServer": "x1"},
        "POST",
        "/action-gateway/mcp-servers/v1/resync",
        None,
        {"user_id": "v1"},
        "mcpServer",
    ),
    (
        "digitalocean.action_gateway.list_mcp_server_tools",
        {"server_ref": "v1"},
        {"tools": {"id": "x1"}},
        "GET",
        "/action-gateway/mcp-servers/v1/tools",
        None,
        None,
        "tools",
    ),
    (
        "digitalocean.action_gateway.set_mcp_server_tools",
        {"server_ref": "v1", "enabledToolSlugs": ["v1"], "user_id": "v1"},
        {"tools": {"id": "x1"}},
        "PUT",
        "/action-gateway/mcp-servers/v1/tools",
        None,
        {"enabledToolSlugs": ["v1"], "user_id": "v1"},
        "tools",
    ),
    (
        "digitalocean.action_gateway.create_output_view",
        {
            "tool": "v1",
            "tool_id": "v1",
            "name": "v1",
            "description": "v1",
            "fields": ["v1"],
        },
        {"view": {"id": "x1"}},
        "POST",
        "/action-gateway/output-views",
        None,
        {
            "tool": "v1",
            "tool_id": "v1",
            "name": "v1",
            "description": "v1",
            "fields": ["v1"],
        },
        "view",
    ),
    (
        "digitalocean.action_gateway.list_output_views",
        {"tool": "v1", "tool_id": "v1", "page_size": 3, "page_token": "v1"},
        {"views": {"id": "x1"}},
        "GET",
        "/action-gateway/output-views",
        {"tool": "v1", "tool_id": "v1", "page_size": 3, "page_token": "v1"},
        None,
        "views",
    ),
    (
        "digitalocean.action_gateway.preview_output_view",
        {
            "tool": "v1",
            "tool_id": "v1",
            "name": "v1",
            "description": "v1",
            "fields": ["v1"],
        },
        {"view": {"id": "x1"}},
        "POST",
        "/action-gateway/output-views/preview",
        None,
        {
            "tool": "v1",
            "tool_id": "v1",
            "name": "v1",
            "description": "v1",
            "fields": ["v1"],
        },
        "view",
    ),
    (
        "digitalocean.action_gateway.get_output_view",
        {"view_id": "v1"},
        {"view": {"id": "x1"}},
        "GET",
        "/action-gateway/output-views/v1",
        None,
        None,
        "view",
    ),
    (
        "digitalocean.action_gateway.delete_output_view",
        {"view_id": "v1"},
        {"view": {"id": "x1"}},
        "DELETE",
        "/action-gateway/output-views/v1",
        None,
        None,
        "view",
    ),
    (
        "digitalocean.action_gateway.create_session",
        {
            "name": "v1",
            "actorId": "v1",
            "policy": {"k": "v"},
            "tools": ["v1"],
            "config": {"k": "v"},
            "network": {"k": "v"},
            "insights": {"k": "v"},
        },
        {"session": "x1"},
        "POST",
        "/action-gateway/sessions",
        None,
        {
            "name": "v1",
            "actorId": "v1",
            "policy": {"k": "v"},
            "tools": ["v1"],
            "config": {"k": "v"},
            "network": {"k": "v"},
            "insights": {"k": "v"},
        },
        "session",
    ),
    (
        "digitalocean.action_gateway.list_sessions",
        {"end_user_id": "v1", "page": 2},
        {"sessions": {"id": "x1"}},
        "GET",
        "/action-gateway/sessions",
        {"end_user_id": "v1", "page": 2},
        None,
        "sessions",
    ),
    (
        "digitalocean.action_gateway.search_sessions",
        {"query": "v1", "end_user_id": "v1", "page_size": 3, "page_token": "v1"},
        {"sessions": {"id": "x1"}},
        "GET",
        "/action-gateway/sessions/search",
        {"query": "v1", "end_user_id": "v1", "page_size": 3, "page_token": "v1"},
        None,
        "sessions",
    ),
    (
        "digitalocean.action_gateway.delete_session",
        {"session_urn": "v1"},
        None,
        "DELETE",
        "/action-gateway/sessions/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.action_gateway.create_toolbelt",
        {
            "name": "v1",
            "version": "v1",
            "display_name": "v1",
            "description": "v1",
            "tools": ["v1"],
        },
        {"toolbelt": {"id": "x1"}},
        "POST",
        "/action-gateway/toolbelts",
        None,
        {
            "name": "v1",
            "version": "v1",
            "display_name": "v1",
            "description": "v1",
            "tools": ["v1"],
        },
        "toolbelt",
    ),
    (
        "digitalocean.action_gateway.list_toolbelts",
        {"status": "active", "page": 2},
        {"toolbelts": {"id": "x1"}},
        "GET",
        "/action-gateway/toolbelts",
        {"status": "active", "page": 2},
        None,
        "toolbelts",
    ),
    (
        "digitalocean.action_gateway.search_toolbelts",
        {"query": "v1", "status": "active", "page_size": 3, "page_token": "v1"},
        {"toolbelts": {"id": "x1"}},
        "GET",
        "/action-gateway/toolbelts/search",
        {"query": "v1", "status": "active", "page_size": 3, "page_token": "v1"},
        None,
        "toolbelts",
    ),
    (
        "digitalocean.action_gateway.get_toolbelt",
        {
            "name": "v1",
            "version": "v1",
            "page_size": 3,
            "page_token": "v1",
            "search": "v1",
        },
        {"toolbelt": {"id": "x1"}},
        "GET",
        "/action-gateway/toolbelts/v1",
        {"version": "v1", "page_size": 3, "page_token": "v1", "search": "v1"},
        None,
        "toolbelt",
    ),
    (
        "digitalocean.action_gateway.delete_toolbelt",
        {"name": "v1"},
        {"toolbelt": {"id": "x1"}},
        "DELETE",
        "/action-gateway/toolbelts/v1",
        None,
        None,
        "toolbelt",
    ),
    (
        "digitalocean.action_gateway.list_toolbelt_providers",
        {"name": "v1", "version": "v1", "search": "v1", "page": 2},
        {"providers": {"id": "x1"}},
        "GET",
        "/action-gateway/toolbelts/v1/providers",
        {"version": "v1", "search": "v1", "page": 2},
        None,
        "providers",
    ),
    (
        "digitalocean.action_gateway.list_toolbelt_provider_tools",
        {"name": "v1", "provider": "v1", "version": "v1", "search": "v1", "page": 2},
        {"tools": {"id": "x1"}},
        "GET",
        "/action-gateway/toolbelts/v1/providers/v1/tools",
        {"version": "v1", "search": "v1", "page": 2},
        None,
        "tools",
    ),
    (
        "digitalocean.action_gateway.add_toolbelt_tools",
        {"name": "v1", "tools": ["v1"]},
        {"toolbelt": {"id": "x1"}},
        "POST",
        "/action-gateway/toolbelts/v1/tools/add",
        None,
        {"tools": ["v1"]},
        "toolbelt",
    ),
    (
        "digitalocean.action_gateway.remove_toolbelt_tools",
        {"name": "v1", "tools": ["v1"]},
        {"toolbelt": {"id": "x1"}},
        "POST",
        "/action-gateway/toolbelts/v1/tools/remove",
        None,
        {"tools": ["v1"]},
        "toolbelt",
    ),
    (
        "digitalocean.action_gateway.list_tools",
        {"toolkit_id": "v1", "page": 2},
        {"tools": {"id": "x1"}},
        "GET",
        "/action-gateway/tools",
        {"toolkit_id": "v1", "page": 2},
        None,
        "tools",
    ),
    (
        "digitalocean.action_gateway.list_tool_health",
        {"provider": "v1", "window": "HEALTH_WINDOW_ONE_HOUR", "page": 2},
        {"tools": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/health",
        {"provider": "v1", "window": "HEALTH_WINDOW_ONE_HOUR", "page": 2},
        None,
        "tools",
    ),
    (
        "digitalocean.action_gateway.list_provider_health",
        {"provider": "v1", "window": "HEALTH_WINDOW_ONE_HOUR", "page": 2},
        {"providers": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/health/providers",
        {"provider": "v1", "window": "HEALTH_WINDOW_ONE_HOUR", "page": 2},
        None,
        "providers",
    ),
    (
        "digitalocean.action_gateway.get_tool_health",
        {
            "tool_slug": "v1",
            "window": "HEALTH_WINDOW_ONE_HOUR",
            "include_history": True,
        },
        {"tool": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/health/tools/v1",
        {"window": "HEALTH_WINDOW_ONE_HOUR", "include_history": True},
        None,
        "tool",
    ),
    (
        "digitalocean.action_gateway.list_providers",
        {},
        {"providers": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/providers",
        None,
        None,
        "providers",
    ),
    (
        "digitalocean.action_gateway.search_providers",
        {"query": "v1", "page_size": 3, "page_token": "v1"},
        {"providers": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/providers/search",
        {"query": "v1", "page_size": 3, "page_token": "v1"},
        None,
        "providers",
    ),
    (
        "digitalocean.action_gateway.search_tools",
        {
            "query": "v1",
            "provider": ["v1"],
            "toolbelt": "v1",
            "page_size": 3,
            "page_token": "v1",
        },
        {"tools": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/search",
        {
            "query": "v1",
            "provider": ["v1"],
            "toolbelt": "v1",
            "page_size": 3,
            "page_token": "v1",
        },
        None,
        "tools",
    ),
    (
        "digitalocean.action_gateway.list_toolkits",
        {},
        {"toolkits": {"id": "x1"}},
        "GET",
        "/action-gateway/tools/toolkits",
        None,
        None,
        "toolkits",
    ),
    (
        "digitalocean.action_gateway.list_users",
        {"user_id": "v1", "sort": "created_at", "sort_direction": "asc", "page": 2},
        {"user_ids": {"id": "x1"}},
        "GET",
        "/action-gateway/users",
        {"user_id": "v1", "sort": "created_at", "sort_direction": "asc", "page": 2},
        None,
        "user_ids",
    ),
    (
        "digitalocean.action_gateway.get_user",
        {"user_id": "v1"},
        {"user": {"id": "x1"}},
        "GET",
        "/action-gateway/users/v1",
        None,
        None,
        "user",
    ),
    (
        "digitalocean.genai.list_agents",
        {"only_deployed": True, "page": 2},
        {"agents": {"id": "x1"}},
        "GET",
        "/gen-ai/agents",
        {"only_deployed": True, "page": 2},
        None,
        "agents",
    ),
    (
        "digitalocean.genai.create_agent",
        {
            "knowledge_base_uuid": ["v1"],
            "region": "v1",
            "name": "v1",
            "description": "v1",
            "instruction": "v1",
            "model_uuid": "v1",
            "model_router_uuid": "v1",
            "router_preset_slug": "v1",
            "anthropic_key_uuid": "v1",
            "open_ai_key_uuid": "v1",
            "model_provider_key_uuid": "v1",
            "project_id": "v1",
            "workspace_uuid": "v1",
            "mcp_servers": ["v1"],
            "reasoning_effort": "v1",
            "thinking_token_budget": 3,
            "web_fetch_enabled": True,
            "web_search_enabled": True,
            "tags": ["v1"],
        },
        {"agent": {"id": "x1"}},
        "POST",
        "/gen-ai/agents",
        None,
        {
            "knowledge_base_uuid": ["v1"],
            "region": "v1",
            "name": "v1",
            "description": "v1",
            "instruction": "v1",
            "model_uuid": "v1",
            "model_router_uuid": "v1",
            "router_preset_slug": "v1",
            "anthropic_key_uuid": "v1",
            "open_ai_key_uuid": "v1",
            "model_provider_key_uuid": "v1",
            "project_id": "v1",
            "workspace_uuid": "v1",
            "mcp_servers": ["v1"],
            "reasoning_effort": "v1",
            "thinking_token_budget": 3,
            "web_fetch_enabled": True,
            "web_search_enabled": True,
            "tags": ["v1"],
        },
        "agent",
    ),
    (
        "digitalocean.genai.list_agent_api_keys",
        {"agent_uuid": "v1", "page": 2},
        {"api_key_infos": {"id": "x1"}},
        "GET",
        "/gen-ai/agents/v1/api_keys",
        {"page": 2},
        None,
        "api_key_infos",
    ),
    (
        "digitalocean.genai.create_agent_api_key",
        {"agent_uuid": "v1", "name": "v1"},
        {"api_key_info": {"id": "x1"}},
        "POST",
        "/gen-ai/agents/v1/api_keys",
        None,
        {"name": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.update_agent_api_key",
        {"agent_uuid": "v1", "api_key_uuid": "v1", "name": "v1"},
        {"api_key_info": {"id": "x1"}},
        "PUT",
        "/gen-ai/agents/v1/api_keys/v1",
        None,
        {"name": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.delete_agent_api_key",
        {"agent_uuid": "v1", "api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "DELETE",
        "/gen-ai/agents/v1/api_keys/v1",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.regenerate_agent_api_key",
        {"agent_uuid": "v1", "api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "PUT",
        "/gen-ai/agents/v1/api_keys/v1/regenerate",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.attach_agent_function",
        {
            "agent_uuid": "v1",
            "description": "v1",
            "faas_name": "v1",
            "faas_namespace": "v1",
            "function_name": "v1",
            "input_schema": {"k": "v"},
            "output_schema": {"k": "v"},
        },
        {"agent": {"id": "x1"}},
        "POST",
        "/gen-ai/agents/v1/functions",
        None,
        {
            "description": "v1",
            "faas_name": "v1",
            "faas_namespace": "v1",
            "function_name": "v1",
            "input_schema": {"k": "v"},
            "output_schema": {"k": "v"},
        },
        "agent",
    ),
    (
        "digitalocean.genai.update_agent_function",
        {
            "agent_uuid": "v1",
            "function_uuid": "v1",
            "description": "v1",
            "faas_name": "v1",
            "faas_namespace": "v1",
            "function_name": "v1",
            "input_schema": {"k": "v"},
            "output_schema": {"k": "v"},
        },
        {"agent": {"id": "x1"}},
        "PUT",
        "/gen-ai/agents/v1/functions/v1",
        None,
        {
            "description": "v1",
            "faas_name": "v1",
            "faas_namespace": "v1",
            "function_name": "v1",
            "input_schema": {"k": "v"},
            "output_schema": {"k": "v"},
        },
        "agent",
    ),
    (
        "digitalocean.genai.detach_agent_function",
        {"agent_uuid": "v1", "function_uuid": "v1"},
        {"agent": {"id": "x1"}},
        "DELETE",
        "/gen-ai/agents/v1/functions/v1",
        None,
        None,
        "agent",
    ),
    (
        "digitalocean.genai.attach_agent_guardrails",
        {"agent_uuid": "v1", "guardrails": ["v1"]},
        {"agent": {"id": "x1"}},
        "POST",
        "/gen-ai/agents/v1/guardrails",
        None,
        {"guardrails": ["v1"]},
        "agent",
    ),
    (
        "digitalocean.genai.detach_agent_guardrail",
        {"agent_uuid": "v1", "guardrail_uuid": "v1"},
        {"agent": {"id": "x1"}},
        "DELETE",
        "/gen-ai/agents/v1/guardrails/v1",
        None,
        None,
        "agent",
    ),
    (
        "digitalocean.genai.attach_knowledge_base",
        {"agent_uuid": "v1", "knowledge_base_uuid": "v1"},
        {"agent": {"id": "x1"}},
        "POST",
        "/gen-ai/agents/v1/knowledge_bases/v1",
        None,
        None,
        "agent",
    ),
    (
        "digitalocean.genai.detach_knowledge_base",
        {"agent_uuid": "v1", "knowledge_base_uuid": "v1"},
        {"agent": {"id": "x1"}},
        "DELETE",
        "/gen-ai/agents/v1/knowledge_bases/v1",
        None,
        None,
        "agent",
    ),
    (
        "digitalocean.genai.attach_child_agent",
        {
            "parent_agent_uuid": "v1",
            "child_agent_uuid": "v1",
            "if_case": "v1",
            "route_name": "v1",
        },
        {"child_agent_uuid": "x1"},
        "POST",
        "/gen-ai/agents/v1/child_agents/v1",
        None,
        {"if_case": "v1", "route_name": "v1"},
        "child_agent_uuid",
    ),
    (
        "digitalocean.genai.update_child_agent",
        {
            "parent_agent_uuid": "v1",
            "child_agent_uuid": "v1",
            "if_case": "v1",
            "route_name": "v1",
            "uuid": "v1",
        },
        {"child_agent_uuid": "x1"},
        "PUT",
        "/gen-ai/agents/v1/child_agents/v1",
        None,
        {"if_case": "v1", "route_name": "v1", "uuid": "v1"},
        "child_agent_uuid",
    ),
    (
        "digitalocean.genai.detach_child_agent",
        {"parent_agent_uuid": "v1", "child_agent_uuid": "v1"},
        {"child_agent_uuid": "x1"},
        "DELETE",
        "/gen-ai/agents/v1/child_agents/v1",
        None,
        None,
        "child_agent_uuid",
    ),
    (
        "digitalocean.genai.get_agent",
        {"uuid": "v1"},
        {"agent": {"id": "x1"}},
        "GET",
        "/gen-ai/agents/v1",
        None,
        None,
        "agent",
    ),
    (
        "digitalocean.genai.update_agent",
        {
            "uuid": "v1",
            "agent_log_insights_enabled": True,
            "allowed_domains": ["v1"],
            "clear_mcp_servers": True,
            "conversation_logs_enabled": True,
            "k": 3,
            "max_tokens": 3,
            "provide_citations": True,
            "retrieval_method": "RETRIEVAL_METHOD_REWRITE",
            "temperature": 1.5,
            "top_p": 1.5,
            "name": "v1",
            "description": "v1",
            "instruction": "v1",
            "model_uuid": "v1",
            "model_router_uuid": "v1",
            "router_preset_slug": "v1",
            "anthropic_key_uuid": "v1",
            "open_ai_key_uuid": "v1",
            "model_provider_key_uuid": "v1",
            "project_id": "v1",
            "mcp_servers": ["v1"],
            "reasoning_effort": "v1",
            "thinking_token_budget": 3,
            "web_fetch_enabled": True,
            "web_search_enabled": True,
            "tags": ["v1"],
        },
        {"agent": {"id": "x1"}},
        "PUT",
        "/gen-ai/agents/v1",
        None,
        {
            "agent_log_insights_enabled": True,
            "allowed_domains": ["v1"],
            "clear_mcp_servers": True,
            "conversation_logs_enabled": True,
            "k": 3,
            "max_tokens": 3,
            "provide_citations": True,
            "retrieval_method": "RETRIEVAL_METHOD_REWRITE",
            "temperature": 1.5,
            "top_p": 1.5,
            "name": "v1",
            "description": "v1",
            "instruction": "v1",
            "model_uuid": "v1",
            "model_router_uuid": "v1",
            "router_preset_slug": "v1",
            "anthropic_key_uuid": "v1",
            "open_ai_key_uuid": "v1",
            "model_provider_key_uuid": "v1",
            "project_id": "v1",
            "mcp_servers": ["v1"],
            "reasoning_effort": "v1",
            "thinking_token_budget": 3,
            "web_fetch_enabled": True,
            "web_search_enabled": True,
            "tags": ["v1"],
        },
        "agent",
    ),
    (
        "digitalocean.genai.delete_agent",
        {"uuid": "v1"},
        {"agent": {"id": "x1"}},
        "DELETE",
        "/gen-ai/agents/v1",
        None,
        None,
        "agent",
    ),
    (
        "digitalocean.genai.list_child_agents",
        {"uuid": "v1"},
        {"children": {"id": "x1"}},
        "GET",
        "/gen-ai/agents/v1/child_agents",
        None,
        None,
        "children",
    ),
    (
        "digitalocean.genai.update_agent_visibility",
        {"uuid": "v1", "visibility": "VISIBILITY_DISABLED"},
        {"agent": {"id": "x1"}},
        "PUT",
        "/gen-ai/agents/v1/deployment_visibility",
        None,
        {"visibility": "VISIBILITY_DISABLED"},
        "agent",
    ),
    (
        "digitalocean.genai.get_agent_usage",
        {"uuid": "v1", "start": "v1", "stop": "v1"},
        {"usage": {"id": "x1"}},
        "GET",
        "/gen-ai/agents/v1/usage",
        {"start": "v1", "stop": "v1"},
        None,
        "usage",
    ),
    (
        "digitalocean.genai.list_agent_versions",
        {"uuid": "v1", "page": 2},
        {"agent_versions": {"id": "x1"}},
        "GET",
        "/gen-ai/agents/v1/versions",
        {"page": 2},
        None,
        "agent_versions",
    ),
    (
        "digitalocean.genai.rollback_agent_version",
        {"uuid": "v1", "version_hash": "v1"},
        {"version_hash": "x1"},
        "PUT",
        "/gen-ai/agents/v1/versions",
        None,
        {"version_hash": "v1"},
        "version_hash",
    ),
    (
        "digitalocean.genai.list_anthropic_api_keys",
        {"page": 2},
        {"api_key_infos": {"id": "x1"}},
        "GET",
        "/gen-ai/anthropic/keys",
        {"page": 2},
        None,
        "api_key_infos",
    ),
    (
        "digitalocean.genai.create_anthropic_api_key",
        {"name": "v1", "api_key": "v1"},
        {"api_key_info": {"id": "x1"}},
        "POST",
        "/gen-ai/anthropic/keys",
        None,
        {"name": "v1", "api_key": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.get_anthropic_api_key",
        {"api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "GET",
        "/gen-ai/anthropic/keys/v1",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.update_anthropic_api_key",
        {"api_key_uuid": "v1", "name": "v1", "api_key": "v1"},
        {"api_key_info": {"id": "x1"}},
        "PUT",
        "/gen-ai/anthropic/keys/v1",
        None,
        {"name": "v1", "api_key": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.delete_anthropic_api_key",
        {"api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "DELETE",
        "/gen-ai/anthropic/keys/v1",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.list_agents_by_anthropic_key",
        {"uuid": "v1", "page": 2},
        {"agents": {"id": "x1"}},
        "GET",
        "/gen-ai/anthropic/keys/v1/agents",
        {"page": 2},
        None,
        "agents",
    ),
    (
        "digitalocean.genai.list_openai_api_keys",
        {"page": 2},
        {"api_key_infos": {"id": "x1"}},
        "GET",
        "/gen-ai/openai/keys",
        {"page": 2},
        None,
        "api_key_infos",
    ),
    (
        "digitalocean.genai.create_openai_api_key",
        {"name": "v1", "api_key": "v1"},
        {"api_key_info": {"id": "x1"}},
        "POST",
        "/gen-ai/openai/keys",
        None,
        {"name": "v1", "api_key": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.get_openai_api_key",
        {"api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "GET",
        "/gen-ai/openai/keys/v1",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.update_openai_api_key",
        {"api_key_uuid": "v1", "name": "v1", "api_key": "v1"},
        {"api_key_info": {"id": "x1"}},
        "PUT",
        "/gen-ai/openai/keys/v1",
        None,
        {"name": "v1", "api_key": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.delete_openai_api_key",
        {"api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "DELETE",
        "/gen-ai/openai/keys/v1",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.list_agents_by_openai_key",
        {"uuid": "v1", "page": 2},
        {"agents": {"id": "x1"}},
        "GET",
        "/gen-ai/openai/keys/v1/agents",
        {"page": 2},
        None,
        "agents",
    ),
    (
        "digitalocean.genai.list_custom_models",
        {"status": "STATUS_IMPORTING", "page": 2},
        {"models": {"id": "x1"}},
        "GET",
        "/gen-ai/custom_models",
        {"status": "STATUS_IMPORTING", "page": 2},
        None,
        "models",
    ),
    (
        "digitalocean.genai.import_custom_model",
        {
            "name": "v1",
            "description": "v1",
            "source_type": "SOURCE_TYPE_HUGGINGFACE",
            "source_ref": {"k": "v"},
            "preferred_gpu_region": "v1",
            "accept_hf_token_storage": True,
            "accept_terms_and_conditions": True,
            "tags": {"k": "v"},
        },
        {"model": "x1"},
        "POST",
        "/gen-ai/custom_models/import",
        None,
        {
            "name": "v1",
            "description": "v1",
            "source_type": "SOURCE_TYPE_HUGGINGFACE",
            "source_ref": {"k": "v"},
            "preferred_gpu_region": "v1",
            "accept_hf_token_storage": True,
            "accept_terms_and_conditions": True,
            "tags": {"k": "v"},
        },
        "model",
    ),
    (
        "digitalocean.genai.get_custom_model",
        {"uuid": "v1"},
        {"model": {"id": "x1"}},
        "GET",
        "/gen-ai/custom_models/v1",
        None,
        None,
        "model",
    ),
    (
        "digitalocean.genai.delete_custom_model",
        {"uuid": "v1"},
        {"status": "x1"},
        "DELETE",
        "/gen-ai/custom_models/v1",
        None,
        None,
        "status",
    ),
    (
        "digitalocean.genai.update_custom_model",
        {
            "uuid": "v1",
            "name": "v1",
            "description": "v1",
            "license": "v1",
            "parameters": "v1",
            "input_modalities": ["v1"],
            "output_modalities": ["v1"],
            "tags": {"k": "v"},
        },
        {"model": {"id": "x1"}},
        "PATCH",
        "/gen-ai/custom_models/v1/metadata",
        None,
        {
            "name": "v1",
            "description": "v1",
            "license": "v1",
            "parameters": "v1",
            "input_modalities": ["v1"],
            "output_modalities": ["v1"],
            "tags": {"k": "v"},
        },
        "model",
    ),
    (
        "digitalocean.genai.list_evaluation_datasets",
        {
            "dataset_type": "EVALUATION_DATASET_TYPE_UNKNOWN",
            "dataset_paradigm": "EVALUATION_DATASET_PARADIGM_SINGLE_TURN",
            "has_ground_truth": True,
        },
        {"evaluation_datasets": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_datasets",
        {
            "dataset_type": "EVALUATION_DATASET_TYPE_UNKNOWN",
            "dataset_paradigm": "EVALUATION_DATASET_PARADIGM_SINGLE_TURN",
            "has_ground_truth": True,
        },
        None,
        "evaluation_datasets",
    ),
    (
        "digitalocean.genai.create_evaluation_dataset",
        {
            "name": "v1",
            "dataset_type": "EVALUATION_DATASET_TYPE_UNKNOWN",
            "dataset_paradigm": "EVALUATION_DATASET_PARADIGM_SINGLE_TURN",
            "file_upload_dataset": {"k": "v"},
        },
        {"evaluation_dataset_uuid": "x1"},
        "POST",
        "/gen-ai/evaluation_datasets",
        None,
        {
            "name": "v1",
            "dataset_type": "EVALUATION_DATASET_TYPE_UNKNOWN",
            "dataset_paradigm": "EVALUATION_DATASET_PARADIGM_SINGLE_TURN",
            "file_upload_dataset": {"k": "v"},
        },
        "evaluation_dataset_uuid",
    ),
    (
        "digitalocean.genai.delete_evaluation_dataset",
        {"dataset_uuid": "v1"},
        None,
        "DELETE",
        "/gen-ai/evaluation_datasets/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.genai.list_evaluation_metrics",
        {},
        {"metrics": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_metrics",
        None,
        None,
        "metrics",
    ),
    (
        "digitalocean.genai.create_custom_evaluation_metric",
        {"metric_name": "v1", "description": "v1", "config": {"k": "v"}},
        {"metric": {"id": "x1"}},
        "POST",
        "/gen-ai/custom_evaluation_metrics",
        None,
        {"metric_name": "v1", "description": "v1", "config": {"k": "v"}},
        "metric",
    ),
    (
        "digitalocean.genai.update_custom_evaluation_metric",
        {
            "metric_uuid": "v1",
            "metric_name": "v1",
            "description": "v1",
            "config": {"k": "v"},
        },
        {"metric": {"id": "x1"}},
        "PUT",
        "/gen-ai/custom_evaluation_metrics/v1",
        None,
        {"metric_name": "v1", "description": "v1", "config": {"k": "v"}},
        "metric",
    ),
    (
        "digitalocean.genai.delete_custom_evaluation_metric",
        {"metric_uuid": "v1"},
        None,
        "DELETE",
        "/gen-ai/custom_evaluation_metrics/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.genai.run_evaluation_test_case",
        {
            "test_case_uuid": "v1",
            "agent_uuids": ["v1"],
            "agent_deployment_names": ["v1"],
            "run_name": "v1",
        },
        {"evaluation_run_uuids": "x1"},
        "POST",
        "/gen-ai/evaluation_runs",
        None,
        {
            "test_case_uuid": "v1",
            "agent_uuids": ["v1"],
            "agent_deployment_names": ["v1"],
            "run_name": "v1",
        },
        "evaluation_run_uuids",
    ),
    (
        "digitalocean.genai.get_evaluation_run",
        {"evaluation_run_uuid": "v1"},
        {"evaluation_run": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_runs/v1",
        None,
        None,
        "evaluation_run",
    ),
    (
        "digitalocean.genai.get_evaluation_run_results",
        {"evaluation_run_uuid": "v1", "page": 2},
        {"prompts": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_runs/v1/results",
        {"page": 2},
        None,
        "prompts",
    ),
    (
        "digitalocean.genai.get_evaluation_run_prompt_results",
        {"evaluation_run_uuid": "v1", "prompt_id": 3},
        {"prompt": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_runs/v1/results/3",
        None,
        None,
        "prompt",
    ),
    (
        "digitalocean.genai.list_evaluation_test_cases",
        {},
        {"evaluation_test_cases": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_test_cases",
        None,
        None,
        "evaluation_test_cases",
    ),
    (
        "digitalocean.genai.create_evaluation_test_case",
        {
            "name": "v1",
            "description": "v1",
            "dataset_uuid": "v1",
            "star_metric": {"k": "v"},
            "metrics": ["v1"],
            "workspace_uuid": "v1",
            "agent_workspace_name": "v1",
        },
        {"test_case_uuid": "x1"},
        "POST",
        "/gen-ai/evaluation_test_cases",
        None,
        {
            "name": "v1",
            "description": "v1",
            "dataset_uuid": "v1",
            "star_metric": {"k": "v"},
            "metrics": ["v1"],
            "workspace_uuid": "v1",
            "agent_workspace_name": "v1",
        },
        "test_case_uuid",
    ),
    (
        "digitalocean.genai.list_evaluation_runs_by_test_case",
        {"evaluation_test_case_uuid": "v1", "evaluation_test_case_version": 3},
        {"evaluation_runs": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_test_cases/v1/evaluation_runs",
        {"evaluation_test_case_version": 3},
        None,
        "evaluation_runs",
    ),
    (
        "digitalocean.genai.get_evaluation_test_case",
        {"test_case_uuid": "v1", "evaluation_test_case_version": 3},
        {"evaluation_test_case": {"id": "x1"}},
        "GET",
        "/gen-ai/evaluation_test_cases/v1",
        {"evaluation_test_case_version": 3},
        None,
        "evaluation_test_case",
    ),
    (
        "digitalocean.genai.update_evaluation_test_case",
        {
            "test_case_uuid": "v1",
            "name": "v1",
            "description": "v1",
            "dataset_uuid": "v1",
            "star_metric": {"k": "v"},
            "metrics": {"k": "v"},
        },
        {"version": "x1"},
        "PUT",
        "/gen-ai/evaluation_test_cases/v1",
        None,
        {
            "name": "v1",
            "description": "v1",
            "dataset_uuid": "v1",
            "star_metric": {"k": "v"},
            "metrics": {"k": "v"},
        },
        "version",
    ),
    (
        "digitalocean.genai.list_indexing_jobs",
        {"page": 2},
        {"jobs": {"id": "x1"}},
        "GET",
        "/gen-ai/indexing_jobs",
        {"page": 2},
        None,
        "jobs",
    ),
    (
        "digitalocean.genai.create_indexing_job",
        {"knowledge_base_uuid": "v1", "data_source_uuids": ["v1"]},
        {"job": {"id": "x1"}},
        "POST",
        "/gen-ai/indexing_jobs",
        None,
        {"knowledge_base_uuid": "v1", "data_source_uuids": ["v1"]},
        "job",
    ),
    (
        "digitalocean.genai.list_indexing_job_data_sources",
        {"indexing_job_uuid": "v1"},
        {"indexed_data_sources": {"id": "x1"}},
        "GET",
        "/gen-ai/indexing_jobs/v1/data_sources",
        None,
        None,
        "indexed_data_sources",
    ),
    (
        "digitalocean.genai.get_indexing_job",
        {"uuid": "v1"},
        {"job": {"id": "x1"}},
        "GET",
        "/gen-ai/indexing_jobs/v1",
        None,
        None,
        "job",
    ),
    (
        "digitalocean.genai.cancel_indexing_job",
        {"uuid": "v1"},
        {"job": {"id": "x1"}},
        "PUT",
        "/gen-ai/indexing_jobs/v1/cancel",
        None,
        None,
        "job",
    ),
    (
        "digitalocean.genai.list_knowledge_bases",
        {"page": 2},
        {"knowledge_bases": {"id": "x1"}},
        "GET",
        "/gen-ai/knowledge_bases",
        {"page": 2},
        None,
        "knowledge_bases",
    ),
    (
        "digitalocean.genai.create_knowledge_base",
        {
            "name": "v1",
            "embedding_model_uuid": "v1",
            "project_id": "v1",
            "region": "v1",
            "database_id": "v1",
            "datasources": ["v1"],
            "reranking_config": {"k": "v"},
            "size": "OPEN_SEARCH_PLAN_SIZE_SMALL",
            "tags": ["v1"],
            "vpc_uuid": "v1",
        },
        {"knowledge_base": {"id": "x1"}},
        "POST",
        "/gen-ai/knowledge_bases",
        None,
        {
            "name": "v1",
            "embedding_model_uuid": "v1",
            "project_id": "v1",
            "region": "v1",
            "database_id": "v1",
            "datasources": ["v1"],
            "reranking_config": {"k": "v"},
            "size": "OPEN_SEARCH_PLAN_SIZE_SMALL",
            "tags": ["v1"],
            "vpc_uuid": "v1",
        },
        "knowledge_base",
    ),
    (
        "digitalocean.genai.list_knowledge_base_data_sources",
        {"knowledge_base_uuid": "v1", "page": 2},
        {"knowledge_base_data_sources": {"id": "x1"}},
        "GET",
        "/gen-ai/knowledge_bases/v1/data_sources",
        {"page": 2},
        None,
        "knowledge_base_data_sources",
    ),
    (
        "digitalocean.genai.create_knowledge_base_data_source",
        {
            "knowledge_base_uuid": "v1",
            "spaces_data_source": {"k": "v"},
            "aws_data_source": {"k": "v"},
            "web_crawler_data_source": {"k": "v"},
            "chunking_algorithm": "CHUNKING_ALGORITHM_SECTION_BASED",
            "chunking_options": {"k": "v"},
        },
        {"knowledge_base_data_source": {"id": "x1"}},
        "POST",
        "/gen-ai/knowledge_bases/v1/data_sources",
        None,
        {
            "spaces_data_source": {"k": "v"},
            "aws_data_source": {"k": "v"},
            "web_crawler_data_source": {"k": "v"},
            "chunking_algorithm": "CHUNKING_ALGORITHM_SECTION_BASED",
            "chunking_options": {"k": "v"},
        },
        "knowledge_base_data_source",
    ),
    (
        "digitalocean.genai.update_knowledge_base_data_source",
        {
            "knowledge_base_uuid": "v1",
            "data_source_uuid": "v1",
            "chunking_algorithm": "CHUNKING_ALGORITHM_SECTION_BASED",
            "chunking_options": {"k": "v"},
        },
        {"knowledge_base_data_source": {"id": "x1"}},
        "PUT",
        "/gen-ai/knowledge_bases/v1/data_sources/v1",
        None,
        {
            "chunking_algorithm": "CHUNKING_ALGORITHM_SECTION_BASED",
            "chunking_options": {"k": "v"},
        },
        "knowledge_base_data_source",
    ),
    (
        "digitalocean.genai.delete_knowledge_base_data_source",
        {"knowledge_base_uuid": "v1", "data_source_uuid": "v1"},
        {"data_source_uuid": "x1"},
        "DELETE",
        "/gen-ai/knowledge_bases/v1/data_sources/v1",
        None,
        None,
        "data_source_uuid",
    ),
    (
        "digitalocean.genai.list_knowledge_base_indexing_jobs",
        {"knowledge_base_uuid": "v1"},
        {"jobs": {"id": "x1"}},
        "GET",
        "/gen-ai/knowledge_bases/v1/indexing_jobs",
        None,
        None,
        "jobs",
    ),
    (
        "digitalocean.genai.get_knowledge_base",
        {"uuid": "v1"},
        {"knowledge_base": {"id": "x1"}},
        "GET",
        "/gen-ai/knowledge_bases/v1",
        None,
        None,
        "knowledge_base",
    ),
    (
        "digitalocean.genai.update_knowledge_base",
        {
            "uuid": "v1",
            "name": "v1",
            "database_id": "v1",
            "project_id": "v1",
            "reranking_config": {"k": "v"},
            "tags": ["v1"],
        },
        {"knowledge_base": {"id": "x1"}},
        "PUT",
        "/gen-ai/knowledge_bases/v1",
        None,
        {
            "name": "v1",
            "database_id": "v1",
            "project_id": "v1",
            "reranking_config": {"k": "v"},
            "tags": ["v1"],
        },
        "knowledge_base",
    ),
    (
        "digitalocean.genai.delete_knowledge_base",
        {"uuid": "v1"},
        {"uuid": "x1"},
        "DELETE",
        "/gen-ai/knowledge_bases/v1",
        None,
        None,
        "uuid",
    ),
    (
        "digitalocean.genai.list_model_evaluation_metrics",
        {},
        {"metrics": {"id": "x1"}},
        "GET",
        "/gen-ai/model_evaluation_metrics",
        None,
        None,
        "metrics",
    ),
    (
        "digitalocean.genai.list_model_evaluation_presets",
        {},
        {"presets": {"id": "x1"}},
        "GET",
        "/gen-ai/model_evaluation_presets",
        None,
        None,
        "presets",
    ),
    (
        "digitalocean.genai.get_model_evaluation_preset",
        {"eval_preset_uuid": "v1"},
        {"preset": {"id": "x1"}},
        "GET",
        "/gen-ai/model_evaluation_presets/v1",
        None,
        None,
        "preset",
    ),
    (
        "digitalocean.genai.delete_model_evaluation_preset",
        {"eval_preset_uuid": "v1"},
        None,
        "DELETE",
        "/gen-ai/model_evaluation_presets/v1",
        None,
        None,
        "deleted",
    ),
    (
        "digitalocean.genai.list_model_evaluation_runs",
        {
            "eval_preset_uuid": "v1",
            "status": "MODEL_EVALUATION_RUN_QUEUED",
            "statuses": ["v1"],
            "candidate_types": ["v1"],
            "search": "v1",
            "sort_by": "MODEL_EVALUATION_RUN_SORT_FIELD_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"runs": {"id": "x1"}},
        "GET",
        "/gen-ai/model_evaluation_runs",
        {
            "eval_preset_uuid": "v1",
            "status": "MODEL_EVALUATION_RUN_QUEUED",
            "statuses": ["v1"],
            "candidate_types": ["v1"],
            "search": "v1",
            "sort_by": "MODEL_EVALUATION_RUN_SORT_FIELD_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "runs",
    ),
    (
        "digitalocean.genai.create_model_evaluation_run",
        {
            "name": "v1",
            "dataset_uuid": "v1",
            "candidate_model_uuid": "v1",
            "candidate_model_name": "v1",
            "candidate_model_source": "CANDIDATE_MODEL_SOURCE_SERVERLESS",
            "candidate_inference_config": {"k": "v"},
            "judge_model_uuid": "v1",
            "metric_uuids": ["v1"],
            "star_metric": {"k": "v"},
            "epochs": 3,
            "eval_preset_uuid": "v1",
            "preset_name": "v1",
            "preset_save_sections": ["v1"],
            "source": "v1",
        },
        {"eval_run_uuid": "x1"},
        "POST",
        "/gen-ai/model_evaluation_runs",
        None,
        {
            "name": "v1",
            "dataset_uuid": "v1",
            "candidate_model_uuid": "v1",
            "candidate_model_name": "v1",
            "candidate_model_source": "CANDIDATE_MODEL_SOURCE_SERVERLESS",
            "candidate_inference_config": {"k": "v"},
            "judge_model_uuid": "v1",
            "metric_uuids": ["v1"],
            "star_metric": {"k": "v"},
            "epochs": 3,
            "eval_preset_uuid": "v1",
            "preset_name": "v1",
            "preset_save_sections": ["v1"],
            "source": "v1",
        },
        "eval_run_uuid",
    ),
    (
        "digitalocean.genai.get_model_evaluation_run",
        {"eval_run_uuid": "v1", "page": 2},
        {"run": {"id": "x1"}},
        "GET",
        "/gen-ai/model_evaluation_runs/v1",
        {"page": 2},
        None,
        "run",
    ),
    (
        "digitalocean.genai.delete_model_evaluation_run",
        {"eval_run_uuid": "v1"},
        {"status": "x1"},
        "DELETE",
        "/gen-ai/model_evaluation_runs/v1",
        None,
        None,
        "status",
    ),
    (
        "digitalocean.genai.update_model_evaluation_run",
        {"eval_run_uuid": "v1", "name": "v1"},
        {"run": {"id": "x1"}},
        "PATCH",
        "/gen-ai/model_evaluation_runs/v1",
        None,
        {"name": "v1"},
        "run",
    ),
    (
        "digitalocean.genai.cancel_model_evaluation_run",
        {"eval_run_uuid": "v1"},
        {"run": {"id": "x1"}},
        "PUT",
        "/gen-ai/model_evaluation_runs/v1/cancel",
        None,
        None,
        "run",
    ),
    (
        "digitalocean.genai.list_models",
        {"usecases": ["v1"], "public_only": True, "page": 2},
        {"models": {"id": "x1"}},
        "GET",
        "/gen-ai/models",
        {"usecases": ["v1"], "public_only": True, "page": 2},
        None,
        "models",
    ),
    (
        "digitalocean.genai.list_model_api_keys",
        {"page": 2},
        {"api_key_infos": {"id": "x1"}},
        "GET",
        "/gen-ai/models/api_keys",
        {"page": 2},
        None,
        "api_key_infos",
    ),
    (
        "digitalocean.genai.update_model_api_key",
        {"api_key_uuid": "v1", "name": "v1"},
        {"api_key_info": {"id": "x1"}},
        "PUT",
        "/gen-ai/models/api_keys/v1",
        None,
        {"name": "v1"},
        "api_key_info",
    ),
    (
        "digitalocean.genai.delete_model_api_key",
        {"api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "DELETE",
        "/gen-ai/models/api_keys/v1",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.regenerate_model_api_key",
        {"api_key_uuid": "v1"},
        {"api_key_info": {"id": "x1"}},
        "PUT",
        "/gen-ai/models/api_keys/v1/regenerate",
        None,
        None,
        "api_key_info",
    ),
    (
        "digitalocean.genai.list_model_catalog",
        {
            "search": "v1",
            "model_type": ["v1"],
            "provider": ["v1"],
            "availability": ["v1"],
            "badges": ["v1"],
            "sort_by": "MODEL_CATALOG_SORT_BY_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "use_case": "MODEL_CATALOG_USE_CASE_CODING",
            "page": 2,
        },
        {"data": {"id": "x1"}},
        "GET",
        "/gen-ai/models/catalog",
        {
            "search": "v1",
            "model_type": ["v1"],
            "provider": ["v1"],
            "availability": ["v1"],
            "badges": ["v1"],
            "sort_by": "MODEL_CATALOG_SORT_BY_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "use_case": "MODEL_CATALOG_USE_CASE_CODING",
            "page": 2,
        },
        None,
        "data",
    ),
    (
        "digitalocean.genai.get_model_catalog_card",
        {"id": "v1", "model_id": "v1"},
        {"data": {"id": "x1"}},
        "GET",
        "/gen-ai/models/catalog/v1",
        {"model_id": "v1"},
        None,
        "data",
    ),
    (
        "digitalocean.genai.list_model_routers",
        {"page": 2},
        {"model_routers": {"id": "x1"}},
        "GET",
        "/gen-ai/models/routers",
        {"page": 2},
        None,
        "model_routers",
    ),
    (
        "digitalocean.genai.create_model_router",
        {
            "name": "v1",
            "description": "v1",
            "fallback_models": ["v1"],
            "policies": ["v1"],
        },
        {"model_router": {"id": "x1"}},
        "POST",
        "/gen-ai/models/routers",
        None,
        {
            "name": "v1",
            "description": "v1",
            "fallback_models": ["v1"],
            "policies": ["v1"],
        },
        "model_router",
    ),
    (
        "digitalocean.genai.list_model_router_presets",
        {"page": 2},
        {"presets": {"id": "x1"}},
        "GET",
        "/gen-ai/models/routers/presets",
        {"page": 2},
        None,
        "presets",
    ),
    (
        "digitalocean.genai.list_model_router_task_presets",
        {"page": 2},
        {"tasks": {"id": "x1"}},
        "GET",
        "/gen-ai/models/routers/tasks/presets",
        {"page": 2},
        None,
        "tasks",
    ),
    (
        "digitalocean.genai.get_model_router",
        {"uuid": "v1"},
        {"model_router": {"id": "x1"}},
        "GET",
        "/gen-ai/models/routers/v1",
        None,
        None,
        "model_router",
    ),
    (
        "digitalocean.genai.update_model_router",
        {
            "uuid": "v1",
            "name": "v1",
            "description": "v1",
            "fallback_models": ["v1"],
            "policies": ["v1"],
        },
        {"model_router": {"id": "x1"}},
        "PUT",
        "/gen-ai/models/routers/v1",
        None,
        {
            "name": "v1",
            "description": "v1",
            "fallback_models": ["v1"],
            "policies": ["v1"],
        },
        "model_router",
    ),
    (
        "digitalocean.genai.delete_model_router",
        {"uuid": "v1"},
        {"uuid": "x1"},
        "DELETE",
        "/gen-ai/models/routers/v1",
        None,
        None,
        "uuid",
    ),
    (
        "digitalocean.genai.get_oauth2_url",
        {"type": "google", "redirect_url": "v1"},
        {"url": {"id": "x1"}},
        "GET",
        "/gen-ai/oauth2/url",
        {"type": "google", "redirect_url": "v1"},
        None,
        "url",
    ),
    (
        "digitalocean.genai.list_regions",
        {"serves_inference": True, "serves_batch": True},
        {"regions": {"id": "x1"}},
        "GET",
        "/gen-ai/regions",
        {"serves_inference": True, "serves_batch": True},
        None,
        "regions",
    ),
    (
        "digitalocean.genai.list_scenario_library",
        {
            "category": "v1",
            "search": "v1",
            "sort_by": "SCENARIO_LIBRARY_SORT_FIELD_NAME",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"scenarios": {"id": "x1"}},
        "GET",
        "/gen-ai/scenario_library",
        {
            "category": "v1",
            "search": "v1",
            "sort_by": "SCENARIO_LIBRARY_SORT_FIELD_NAME",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "scenarios",
    ),
    (
        "digitalocean.genai.create_scenario_set_from_library",
        {"library_scenario_uuid": "v1", "name": "v1"},
        {"scenario_set": {"id": "x1"}},
        "POST",
        "/gen-ai/scenario_library/v1/create_scenario_set",
        None,
        {"name": "v1"},
        "scenario_set",
    ),
    (
        "digitalocean.genai.list_scenario_library_scenarios",
        {
            "library_scenario_uuid": "v1",
            "search": "v1",
            "sort_by": "SCENARIO_SORT_FIELD_FILE_ORDER",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"scenarios": {"id": "x1"}},
        "GET",
        "/gen-ai/scenario_library/v1/scenarios",
        {
            "search": "v1",
            "sort_by": "SCENARIO_SORT_FIELD_FILE_ORDER",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "scenarios",
    ),
    (
        "digitalocean.genai.list_scenario_sets",
        {
            "statuses": ["v1"],
            "source_kinds": ["v1"],
            "search": "v1",
            "sort_by": "SCENARIO_SET_SORT_FIELD_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"scenario_sets": {"id": "x1"}},
        "GET",
        "/gen-ai/scenario_sets",
        {
            "statuses": ["v1"],
            "source_kinds": ["v1"],
            "search": "v1",
            "sort_by": "SCENARIO_SET_SORT_FIELD_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "scenario_sets",
    ),
    (
        "digitalocean.genai.create_scenario_set",
        {"name": "v1", "scenarios": ["v1"], "file_upload_scenario_set": {"k": "v"}},
        {"scenario_set": {"id": "x1"}},
        "POST",
        "/gen-ai/scenario_sets",
        None,
        {"name": "v1", "scenarios": ["v1"], "file_upload_scenario_set": {"k": "v"}},
        "scenario_set",
    ),
    (
        "digitalocean.genai.generate_scenario_set",
        {
            "name": "v1",
            "goal_description": "v1",
            "num_scenarios": 3,
            "generator_model_uuid": "v1",
        },
        {"scenario_set": {"id": "x1"}},
        "POST",
        "/gen-ai/scenario_sets/generate",
        None,
        {
            "name": "v1",
            "goal_description": "v1",
            "num_scenarios": 3,
            "generator_model_uuid": "v1",
        },
        "scenario_set",
    ),
    (
        "digitalocean.genai.get_scenario_set",
        {"scenario_set_uuid": "v1"},
        {"scenario_set": {"id": "x1"}},
        "GET",
        "/gen-ai/scenario_sets/v1",
        None,
        None,
        "scenario_set",
    ),
    (
        "digitalocean.genai.update_scenario_set",
        {"scenario_set_uuid": "v1", "name": "v1", "scenarios": ["v1"]},
        {"scenario_set": {"id": "x1"}},
        "PUT",
        "/gen-ai/scenario_sets/v1",
        None,
        {"name": "v1", "scenarios": ["v1"]},
        "scenario_set",
    ),
    (
        "digitalocean.genai.delete_scenario_set",
        {"scenario_set_uuid": "v1"},
        {"scenario_set_uuid": "x1"},
        "DELETE",
        "/gen-ai/scenario_sets/v1",
        None,
        None,
        "scenario_set_uuid",
    ),
    (
        "digitalocean.genai.duplicate_scenario_set",
        {"scenario_set_uuid": "v1"},
        {"scenario_set": {"id": "x1"}},
        "POST",
        "/gen-ai/scenario_sets/v1/duplicate",
        None,
        None,
        "scenario_set",
    ),
    (
        "digitalocean.genai.list_scenarios",
        {
            "scenario_set_uuid": "v1",
            "search": "v1",
            "sort_by": "SCENARIO_SORT_FIELD_FILE_ORDER",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"scenarios": {"id": "x1"}},
        "GET",
        "/gen-ai/scenario_sets/v1/scenarios",
        {
            "search": "v1",
            "sort_by": "SCENARIO_SORT_FIELD_FILE_ORDER",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "scenarios",
    ),
    (
        "digitalocean.genai.create_scheduled_indexing",
        {"knowledge_base_uuid": "v1", "days": ["v1"], "time": "v1"},
        {"indexing_info": {"id": "x1"}},
        "POST",
        "/gen-ai/scheduled-indexing",
        None,
        {"knowledge_base_uuid": "v1", "days": ["v1"], "time": "v1"},
        "indexing_info",
    ),
    (
        "digitalocean.genai.get_scheduled_indexing",
        {"knowledge_base_uuid": "v1"},
        {"indexing_info": {"id": "x1"}},
        "GET",
        "/gen-ai/scheduled-indexing/knowledge-base/v1",
        None,
        None,
        "indexing_info",
    ),
    (
        "digitalocean.genai.delete_scheduled_indexing",
        {"uuid": "v1"},
        {"indexing_info": {"id": "x1"}},
        "DELETE",
        "/gen-ai/scheduled-indexing/v1",
        None,
        None,
        "indexing_info",
    ),
    (
        "digitalocean.genai.list_simulation_runs",
        {
            "scenario_set_uuid": "v1",
            "statuses": ["v1"],
            "search": "v1",
            "sort_by": "SIMULATION_RUN_SORT_FIELD_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"simulation_runs": {"id": "x1"}},
        "GET",
        "/gen-ai/simulation_runs",
        {
            "scenario_set_uuid": "v1",
            "statuses": ["v1"],
            "search": "v1",
            "sort_by": "SIMULATION_RUN_SORT_FIELD_CREATED_AT",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "simulation_runs",
    ),
    (
        "digitalocean.genai.create_simulation_run",
        {
            "scenario_set_uuid": "v1",
            "agent_config": {"k": "v"},
            "name": "v1",
            "evaluation_config": {"k": "v"},
            "exploration_budget": 3,
            "max_turns": 3,
            "judge_model_uuid": "v1",
            "user_simulator_model_uuid": "v1",
            "user_simulator_config": {"k": "v"},
        },
        {"simulation_run": {"id": "x1"}},
        "POST",
        "/gen-ai/simulation_runs",
        None,
        {
            "scenario_set_uuid": "v1",
            "agent_config": {"k": "v"},
            "name": "v1",
            "evaluation_config": {"k": "v"},
            "exploration_budget": 3,
            "max_turns": 3,
            "judge_model_uuid": "v1",
            "user_simulator_model_uuid": "v1",
            "user_simulator_config": {"k": "v"},
        },
        "simulation_run",
    ),
    (
        "digitalocean.genai.get_simulation_run",
        {"run_uuid": "v1"},
        {"simulation_run": {"id": "x1"}},
        "GET",
        "/gen-ai/simulation_runs/v1",
        None,
        None,
        "simulation_run",
    ),
    (
        "digitalocean.genai.update_simulation_run",
        {"run_uuid": "v1", "name": "v1"},
        {"simulation_run": {"id": "x1"}},
        "PUT",
        "/gen-ai/simulation_runs/v1",
        None,
        {"name": "v1"},
        "simulation_run",
    ),
    (
        "digitalocean.genai.delete_simulation_run",
        {"run_uuid": "v1"},
        {"run_uuid": "x1"},
        "DELETE",
        "/gen-ai/simulation_runs/v1",
        None,
        None,
        "run_uuid",
    ),
    (
        "digitalocean.genai.cancel_simulation_run",
        {"run_uuid": "v1"},
        {"simulation_run": {"id": "x1"}},
        "PATCH",
        "/gen-ai/simulation_runs/v1/cancel",
        None,
        None,
        "simulation_run",
    ),
    (
        "digitalocean.genai.list_simulation_episodes",
        {
            "run_uuid": "v1",
            "scenario_uuid": "v1",
            "statuses": ["v1"],
            "verdicts": ["v1"],
            "search": "v1",
            "sort_by": "SIMULATION_EPISODE_SORT_FIELD_SCENARIO",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        {"episodes": {"id": "x1"}},
        "GET",
        "/gen-ai/simulation_runs/v1/episodes",
        {
            "scenario_uuid": "v1",
            "statuses": ["v1"],
            "verdicts": ["v1"],
            "search": "v1",
            "sort_by": "SIMULATION_EPISODE_SORT_FIELD_SCENARIO",
            "sort_direction": "SORT_DIRECTION_ASC",
            "page": 2,
        },
        None,
        "episodes",
    ),
    (
        "digitalocean.genai.get_simulation_episode",
        {"run_uuid": "v1", "episode_uuid": "v1"},
        {"episode": {"id": "x1"}},
        "GET",
        "/gen-ai/simulation_runs/v1/episodes/v1",
        None,
        None,
        "episode",
    ),
    (
        "digitalocean.genai.get_simulation_episode_trajectory",
        {"run_uuid": "v1", "episode_uuid": "v1"},
        {"trajectory": {"id": "x1"}},
        "GET",
        "/gen-ai/simulation_runs/v1/episodes/v1/trajectory",
        None,
        None,
        "trajectory",
    ),
    (
        "digitalocean.genai.list_workspaces",
        {},
        {"workspaces": {"id": "x1"}},
        "GET",
        "/gen-ai/workspaces",
        None,
        None,
        "workspaces",
    ),
    (
        "digitalocean.genai.create_workspace",
        {"name": "v1", "description": "v1", "agent_uuids": ["v1"]},
        {"workspace": {"id": "x1"}},
        "POST",
        "/gen-ai/workspaces",
        None,
        {"name": "v1", "description": "v1", "agent_uuids": ["v1"]},
        "workspace",
    ),
    (
        "digitalocean.genai.get_workspace",
        {"workspace_uuid": "v1"},
        {"workspace": {"id": "x1"}},
        "GET",
        "/gen-ai/workspaces/v1",
        None,
        None,
        "workspace",
    ),
    (
        "digitalocean.genai.update_workspace",
        {"workspace_uuid": "v1", "name": "v1", "description": "v1"},
        {"workspace": {"id": "x1"}},
        "PUT",
        "/gen-ai/workspaces/v1",
        None,
        {"name": "v1", "description": "v1"},
        "workspace",
    ),
    (
        "digitalocean.genai.delete_workspace",
        {"workspace_uuid": "v1"},
        {"workspace_uuid": "x1"},
        "DELETE",
        "/gen-ai/workspaces/v1",
        None,
        None,
        "workspace_uuid",
    ),
    (
        "digitalocean.genai.list_workspace_agents",
        {"workspace_uuid": "v1", "only_deployed": True, "page": 2},
        {"agents": {"id": "x1"}},
        "GET",
        "/gen-ai/workspaces/v1/agents",
        {"only_deployed": True, "page": 2},
        None,
        "agents",
    ),
    (
        "digitalocean.genai.move_agents_to_workspace",
        {"workspace_uuid": "v1", "agent_uuids": ["v1"]},
        {"workspace": {"id": "x1"}},
        "PUT",
        "/gen-ai/workspaces/v1/agents",
        None,
        {"agent_uuids": ["v1"]},
        "workspace",
    ),
    (
        "digitalocean.genai.list_workspace_evaluation_test_cases",
        {"workspace_uuid": "v1"},
        {"evaluation_test_cases": {"id": "x1"}},
        "GET",
        "/gen-ai/workspaces/v1/evaluation_test_cases",
        None,
        None,
        "evaluation_test_cases",
    ),
]


@pytest.mark.parametrize(
    "capability,params,response,method,path,query,body,result_key",
    API_CASES,
    ids=[c[0] for c in API_CASES],
)
@patch("adapter.requests.Session.request")
def test_api_coverage(
    mock_request, capability, params, response, method, path, query, body, result_key
):
    mock_request.return_value = (
        MockResponse(200, response) if response else MockResponse(204)
    )

    result = _make_adapter().execute(capability, params, CREDS)

    args, kwargs = mock_request.call_args
    assert args[0] == method
    assert args[1] == "https://api.digitalocean.com/v2" + path
    assert kwargs["headers"]["Authorization"] == "Bearer test-bearer-token"
    assert (kwargs.get("params") or {}) == (query or {})
    assert kwargs.get("json") == body
    assert result_key in result
    assert result[result_key] not in (None, {}, [])


@patch("adapter.requests.Session.request")
def test_every_capability_has_a_handler_and_scope_option(mock_request):
    from capabilities import CAPABILITIES

    mock_request.return_value = MockResponse(200, {})
    adapter = _make_adapter()
    options = [o for c in CAPABILITIES for o in c.get("scope_options", [])]
    covered = {cid for o in options for cid in o["capabilities"]}
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        assert cid in covered
        if cap["required_scopes"] == ["write"] and cid.split(".")[-1] not in (
            "create",
            "delete",
            "action",
            "update",
            "create_deployment",
        ):
            assert "destructive" in cap, cid
        try:
            adapter.execute(cid, {}, CREDS)
        except ExecutionError as exc:
            assert "unknown capability" not in exc.message


class TestExpandedCoverageEdges:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_dangerous_droplet_destroy_sends_ack_header(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "digitalocean.droplets.destroy_with_all_resources", {"droplet_id": 3}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith(
            "/droplets/3/destroy_with_associated_resources/dangerous"
        )
        assert kwargs["headers"]["X-Dangerous"] == "true"
        assert result == {"accepted": True}

    @patch("adapter.requests.Session.request")
    def test_dangerous_autoscale_delete_sends_ack_header(self, mock_request):
        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "digitalocean.autoscale_pools.delete_with_droplets",
            {"autoscale_pool_id": "p1"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/droplets/autoscale/p1/dangerous")
        assert kwargs["headers"]["X-Dangerous"] == "true"

    @pytest.mark.parametrize("bad", ["..", ".", "a/b", "../account"])
    def test_path_segments_cannot_escape(self, bad):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.firewalls.get", {"firewall_id": bad}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_path_segment_is_percent_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"tag": {"name": "a b?c"}})
        self.adapter.execute("digitalocean.tags.get", {"tag_name": "a b?c"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/tags/a%20b%3Fc")

    @patch("adapter.requests.Session.request")
    def test_custom_certificate_requires_key_material(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.certificates.create", {"name": "c"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_custom_certificate_response_drops_private_key(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"certificate": {"id": "c1", "private_key": "PEM"}}
        )
        result = self.adapter.execute(
            "digitalocean.certificates.create",
            {"name": "c", "private_key": "PEM", "leaf_certificate": "LEAF"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["type"] == "custom"
        assert kwargs["json"]["private_key"] == "PEM"
        assert "private_key" not in result["certificate"]

    def test_reserved_ip_assign_requires_droplet(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.reserved_ips.action",
                {"reserved_ip": "1.2.3.4", "type": "assign"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_reserved_ip_create_requires_droplet_or_region(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.reserved_ips.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_volume_create_requires_region_or_snapshot(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.volumes.create",
                {"name": "d", "size_gigabytes": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_volume_resize_by_name_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.volumes.action_by_name",
                {
                    "volume_name": "d",
                    "region": "nyc3",
                    "type": "resize",
                    "size_gigabytes": 5,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_firewall_rules_require_a_rule_list(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.firewalls.add_rules", {"firewall_id": "f1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_project_update_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "digitalocean.projects.update", {"project_id": "p1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_droplet_action_resize_passes_size(self, mock_request):
        mock_request.return_value = MockResponse(201, {"action": ACTION})
        self.adapter.execute(
            "digitalocean.droplets.action",
            {"droplet_id": 3, "type": "resize", "size": "s-2vcpu-4gb", "disk": True},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"type": "resize", "size": "s-2vcpu-4gb", "disk": True}

    @patch("adapter.requests.Session.request")
    def test_droplet_create_passes_new_options(self, mock_request):
        mock_request.return_value = MockResponse(202, {"droplet": make_droplet()})
        self.adapter.execute(
            "digitalocean.droplets.create",
            {
                "name": "w",
                "region": "nyc3",
                "size": "s",
                "image": "ubuntu",
                "monitoring": True,
                "volumes": ["vol1"],
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["monitoring"] is True
        assert kwargs["json"]["volumes"] == ["vol1"]

    @patch("adapter.requests.Session.request")
    def test_not_found_maps_to_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404, {"message": "not found"})
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.vpcs.get", {"vpc_id": "v1"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_unprocessable_maps_to_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(422, {"message": "name taken"})
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("digitalocean.tags.create", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "name taken" in exc.value.message


@patch("adapter.requests.Session.request")
def test_database_user_drops_password_and_client_key(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "user": {
                "name": "app",
                "role": "normal",
                "password": "pw",
                "access_cert": "CERT",
                "access_key": "KEY",
            }
        },
    )
    result = _make_adapter().execute(
        "digitalocean.databases.get_user",
        {"database_id": "db1", "username": "app"},
        CREDS,
    )
    args, _ = mock_request.call_args
    assert args[1].endswith("/databases/db1/users/app")
    assert result == {"user": {"name": "app", "role": "normal"}}


@patch("adapter.requests.Session.request")
def test_database_create_drops_nested_connection_secrets(mock_request):
    mock_request.return_value = MockResponse(
        201,
        {
            "database": {
                "id": "db1",
                "connection": {
                    "host": "h",
                    "uri": "postgres://u:pw@h",
                    "password": "pw",
                },
                "users": [{"name": "doadmin", "password": "pw"}],
            }
        },
    )
    result = _make_adapter().execute(
        "digitalocean.databases.create",
        {"name": "d", "engine": "pg", "num_nodes": 1, "size": "s", "region": "nyc3"},
        CREDS,
    )
    assert result["database"]["connection"] == {"host": "h"}
    assert result["database"]["users"] == [{"name": "doadmin"}]


@patch("adapter.requests.Session.request")
def test_database_create_requires_engine_before_calling(mock_request):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "digitalocean.databases.create",
            {"name": "d", "num_nodes": 1, "size": "s", "region": "nyc3"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST
    assert "engine" in exc.value.message
    mock_request.assert_not_called()


@patch("adapter.requests.Session.request")
def test_logsink_drops_datadog_key(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "sink_id": "s1",
            "sink_type": "datadog",
            "config": {"site": "us1", "datadog_api_key": "dd"},
        },
    )
    result = _make_adapter().execute(
        "digitalocean.databases.get_logsink",
        {"database_id": "db1", "logsink_id": "s1"},
        CREDS,
    )
    assert result["config"] == {"site": "us1"}


def test_route_path_segments_cannot_escape():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "digitalocean.databases.get_db",
            {"database_id": "db1", "database_name": "../users"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


@patch("adapter.requests.Session.request")
def test_app_alerts_drop_slack_webhook_urls(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "alerts": [
                {
                    "id": "a1",
                    "slack_webhooks": [{"url": "https://hooks", "channel": "c"}],
                }
            ]
        },
    )
    result = _make_adapter().execute(
        "digitalocean.apps.list_alerts", {"app_id": "app1"}, CREDS
    )
    assert result["alerts"][0]["slack_webhooks"] == [{"channel": "c"}]


@patch("adapter.requests.Session.request")
def test_job_invocation_cancel_sends_job_name_as_query(mock_request):
    mock_request.return_value = MockResponse(200, {"id": "j1", "phase": "CANCELED"})
    result = _make_adapter().execute(
        "digitalocean.apps.cancel_job_invocation",
        {"app_id": "app1", "job_invocation_id": "j1", "job_name": "nightly"},
        CREDS,
    )
    args, kwargs = mock_request.call_args
    assert args[0] == "POST"
    assert args[1].endswith("/apps/app1/job-invocations/j1/cancel")
    assert kwargs["params"] == {"job_name": "nightly"}
    assert "json" not in kwargs or kwargs["json"] is None
    assert result == {"id": "j1", "phase": "CANCELED"}


@patch("adapter.requests.Session.request")
def test_registry_repository_name_with_slash_is_encoded(mock_request):
    mock_request.return_value = MockResponse(200, {"tags": [{"tag": "latest"}]})
    _make_adapter().execute(
        "digitalocean.registries.list_repository_tags",
        {"registry_name": "reg", "repository_name": "team/api"},
        CREDS,
    )
    args, _ = mock_request.call_args
    assert args[1].endswith("/registries/reg/repositories/team%2Fapi/tags")


@pytest.mark.parametrize("bad", ["team/../x", "/api", "api/", "..", "a\\b"])
def test_registry_repository_name_rejects_traversal(bad):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "digitalocean.registries.delete_repository",
            {"registry_name": "reg", "repository_name": bad},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


@patch("adapter.requests.Session.request")
def test_spaces_key_create_drops_secret(mock_request):
    mock_request.return_value = MockResponse(
        201, {"key": {"name": "ci", "access_key": "DO00", "secret_key": "s3cr3t"}}
    )
    result = _make_adapter().execute(
        "digitalocean.spaces_keys.create",
        {"name": "ci", "grants": [{"bucket": "b", "permission": "read"}]},
        CREDS,
    )
    _, kwargs = mock_request.call_args
    assert kwargs["json"]["grants"] == [{"bucket": "b", "permission": "read"}]
    assert result == {"key": {"name": "ci", "access_key": "DO00"}}


@patch("adapter.requests.Session.request")
def test_invoice_csv_returns_text(mock_request):
    resp = MockResponse(200)
    resp.content = b"product,amount\nDroplets,5.00\n"
    resp.text = "product,amount\nDroplets,5.00\n"
    mock_request.return_value = resp
    result = _make_adapter().execute(
        "digitalocean.billing.get_invoice_csv", {"invoice_uuid": "inv1"}, CREDS
    )
    args, kwargs = mock_request.call_args
    assert args[0] == "GET"
    assert args[1].endswith("/customers/my/invoices/inv1/csv")
    assert kwargs["headers"]["Accept"] == "text/csv"
    assert result == {"csv": "product,amount\nDroplets,5.00\n"}


@patch("adapter.requests.Session.request")
def test_billing_insights_encodes_account_urn(mock_request):
    mock_request.return_value = MockResponse(200, {"data_points": [{"usd": "1"}]})
    _make_adapter().execute(
        "digitalocean.billing.list_insights",
        {
            "account_urn": "do:team:t1",
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
        },
        CREDS,
    )
    args, _ = mock_request.call_args
    assert args[1].endswith("/billing/do%3Ateam%3At1/insights/2026-01-01/2026-01-31")


@patch("adapter.requests.Session.request")
def test_functions_namespace_and_key_drop_secrets(mock_request):
    mock_request.return_value = MockResponse(
        200, {"namespaces": [{"namespace": "fn-1", "uuid": "u", "key": "k"}]}
    )
    result = _make_adapter().execute(
        "digitalocean.functions.list_namespaces", {}, CREDS
    )
    assert result == {"namespaces": [{"namespace": "fn-1", "uuid": "u"}]}

    mock_request.return_value = MockResponse(
        201, {"access_key": {"id": "dof_1", "name": "ci", "secret": "s"}}
    )
    result = _make_adapter().execute(
        "digitalocean.functions.create_key",
        {"namespace_id": "fn-1", "name": "ci"},
        CREDS,
    )
    assert result == {"access_key": {"id": "dof_1", "name": "ci"}}


@patch("adapter.requests.Session.request")
def test_partner_attachment_drops_bgp_auth_key(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "partner_attachment": {
                "id": "pa1",
                "bgp": {"peer_asn": 1, "auth_key": "md5"},
            }
        },
    )
    result = _make_adapter().execute(
        "digitalocean.partner_attachments.get", {"pa_id": "pa1"}, CREDS
    )
    assert result["partner_attachment"]["bgp"] == {"peer_asn": 1}


@patch("adapter.requests.Session.request")
def test_droplet_metric_maps_droplet_id_to_host_id(mock_request):
    mock_request.return_value = MockResponse(
        200, {"status": "success", "data": {"r": 1}}
    )
    result = _make_adapter().execute(
        "digitalocean.monitoring.get_droplet_metrics",
        {
            "metric": "bandwidth",
            "droplet_id": 7,
            "start": "1",
            "end": "2",
            "interface": "public",
            "direction": "inbound",
        },
        CREDS,
    )
    args, kwargs = mock_request.call_args
    assert args[1].endswith("/monitoring/metrics/droplet/bandwidth")
    assert kwargs["params"] == {
        "host_id": 7,
        "start": "1",
        "end": "2",
        "interface": "public",
        "direction": "inbound",
    }
    assert result["data"] == {"r": 1}


@patch("adapter.requests.Session.request")
def test_mysql_metric_maps_variant_to_metric_query(mock_request):
    mock_request.return_value = MockResponse(
        200, {"status": "success", "data": {"r": 1}}
    )
    _make_adapter().execute(
        "digitalocean.monitoring.get_mysql_metrics",
        {
            "metric": "load",
            "database_id": "db1",
            "start": "1",
            "end": "2",
            "variant": "load5",
            "aggregate": "max",
        },
        CREDS,
    )
    _, kwargs = mock_request.call_args
    assert kwargs["params"] == {
        "db_id": "db1",
        "start": "1",
        "end": "2",
        "aggregate": "max",
        "metric": "load5",
    }


@pytest.mark.parametrize(
    "params, message",
    [
        ({"metric": "load", "variant": "load5"}, "aggregate is required"),
        (
            {"metric": "load", "variant": "load5", "aggregate": "min"},
            "aggregate for load must be one of: avg, max",
        ),
        (
            {"metric": "op_rates", "variant": "fetch"},
            "variant for op_rates must be one of: select, insert, update, delete",
        ),
        ({"metric": "schema_latency", "variant": "fetch"}, "schema is required"),
        ({"metric": "cpu_usage"}, "aggregate is required"),
    ],
)
@patch("adapter.requests.Session.request")
def test_mysql_metric_rejects_missing_or_wrong_params(mock_request, params, message):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "digitalocean.monitoring.get_mysql_metrics",
            {"database_id": "db1", "start": "1", "end": "2", **params},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST
    assert exc.value.message == message
    mock_request.assert_not_called()


@patch("adapter.requests.Session.request")
def test_droplet_bandwidth_metric_requires_interface_and_direction(mock_request):
    base = {"metric": "bandwidth", "droplet_id": 3, "start": "1", "end": "2"}
    adapter = _make_adapter()
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("digitalocean.monitoring.get_droplet_metrics", base, CREDS)
    assert exc.value.message == "interface is required"
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "digitalocean.monitoring.get_droplet_metrics",
            {**base, "interface": "public", "direction": "up"},
            CREDS,
        )
    assert (
        exc.value.message == "direction for bandwidth must be one of: inbound, outbound"
    )
    mock_request.assert_not_called()

    mock_request.return_value = MockResponse(200, {"status": "success", "data": {}})
    adapter.execute(
        "digitalocean.monitoring.get_droplet_metrics",
        {**base, "interface": "public", "direction": "inbound"},
        CREDS,
    )
    _, kwargs = mock_request.call_args
    assert kwargs["params"] == {
        "host_id": 3,
        "start": "1",
        "end": "2",
        "interface": "public",
        "direction": "inbound",
    }


@patch("adapter.requests.Session.request")
def test_monitoring_destination_drops_credentials(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "destination": {
                "id": "d1",
                "config": {"endpoint": "e", "credentials": {"p": 1}},
            }
        },
    )
    result = _make_adapter().execute(
        "digitalocean.monitoring.get_destination", {"destination_uuid": "d1"}, CREDS
    )
    assert result["destination"]["config"] == {"endpoint": "e"}


@patch("adapter.requests.Session.request")
def test_insights_labels_send_match_brackets(mock_request):
    mock_request.return_value = MockResponse(
        200, {"status": "success", "data": ["job"]}
    )
    result = _make_adapter().execute(
        "digitalocean.insights.list_labels",
        {"region": "nyc3", "match": ['up{job="api"}']},
        CREDS,
    )
    args, kwargs = mock_request.call_args
    assert args[1].endswith("/insights/query/nyc3/prom/api/v1/labels")
    assert kwargs["params"] == {"match[]": ['up{job="api"}']}
    assert result["data"] == ["job"]


@patch("adapter.requests.Session.request")
def test_insights_resources_map_filter_and_pagination(mock_request):
    mock_request.return_value = MockResponse(
        200, {"resources": [{"urn": "do:droplet:1"}]}
    )
    _make_adapter().execute(
        "digitalocean.insights.list_resources",
        {"product_types": ["droplet"], "page": 2, "sort": "effective_at"},
        CREDS,
    )
    _, kwargs = mock_request.call_args
    assert kwargs["params"] == {
        "filter.product_types": ["droplet"],
        "pagination.page": 2,
        "pagination.sort": "effective_at",
    }


@patch("adapter.requests.Session.request")
def test_notification_channel_drops_webhook_headers(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "notification_channel": {
                "id": "c1",
                "webhook": {"url": "https://x", "headers": {"X-Token": "t"}},
            }
        },
    )
    result = _make_adapter().execute(
        "digitalocean.insights.get_notification_channel", {"id": "c1"}, CREDS
    )
    assert result["notification_channel"]["webhook"] == {"url": "https://x"}


@patch("adapter.requests.Session.request")
def test_dedicated_inference_tokens_drop_token_values(mock_request):
    mock_request.return_value = MockResponse(
        202,
        {
            "dedicated_inference": {"id": "di1", "status": "PROVISIONING"},
            "token": {"id": "t1", "name": "default", "value": "sk-live"},
        },
    )
    result = _make_adapter().execute(
        "digitalocean.dedicated_inference.create",
        {"spec": {"name": "llm", "region": "tor1"}},
        CREDS,
    )
    _, kwargs = mock_request.call_args
    assert kwargs["json"] == {"spec": {"name": "llm", "region": "tor1"}}
    assert result["token"] == {"id": "t1", "name": "default"}
    assert result["dedicated_inference"]["id"] == "di1"

    mock_request.return_value = MockResponse(
        200, {"tokens": [{"id": "t1", "value": "sk-live"}], "meta": {"total": 1}}
    )
    result = _make_adapter().execute(
        "digitalocean.dedicated_inference.list_tokens",
        {"dedicated_inference_id": "di1"},
        CREDS,
    )
    assert result == {"tokens": [{"id": "t1"}], "meta": {"total": 1}}


@patch("adapter.requests.Session.request")
def test_microvm_run_command_returns_output(mock_request):
    mock_request.return_value = MockResponse(
        200, {"stdout": "hi\n", "stderr": "", "exit_code": 0, "truncated": False}
    )
    result = _make_adapter().execute(
        "digitalocean.microvms.run_command",
        {"microvm_id": "mv1", "argv": ["echo", "hi"], "cwd": "/srv"},
        CREDS,
    )
    args, kwargs = mock_request.call_args
    assert args[1].endswith("/microvms/mv1/exec")
    assert kwargs["json"] == {"argv": ["echo", "hi"], "cwd": "/srv"}
    assert result["exit_code"] == 0
    assert result["stdout"] == "hi\n"


def test_microvm_run_command_requires_argv():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "digitalocean.microvms.run_command", {"microvm_id": "mv1"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST


@patch("adapter.requests.Session.request")
def test_harness_validate_policy_sends_yaml(mock_request):
    mock_request.return_value = MockResponse(200, {"ok": True, "verdicts": []})
    manifest = "kind: Agent\nspec:\n  permissions: {}\n"
    result = _make_adapter().execute(
        "digitalocean.harness.validate_policy", {"manifest_yaml": manifest}, CREDS
    )
    args, kwargs = mock_request.call_args
    assert args[0] == "POST"
    assert args[1].endswith("/agents/sessions/policy/validate")
    assert kwargs["headers"]["Content-Type"] == "application/x-yaml"
    assert kwargs["data"] == manifest.encode()
    assert "json" not in kwargs
    assert result["ok"] is True


@patch("adapter.requests.Session.request")
def test_harness_validate_policy_requires_manifest(mock_request):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute("digitalocean.harness.validate_policy", {}, CREDS)
    assert exc.value.code == BAD_REQUEST
    mock_request.assert_not_called()


@patch("adapter.requests.Session.request")
def test_harness_trigger_drops_webhook_secret(mock_request):
    mock_request.return_value = MockResponse(
        201, {"trigger": {"id": "tr1", "kind": "webhook"}, "webhook_secret": "whsec"}
    )
    result = _make_adapter().execute(
        "digitalocean.harness.create_trigger",
        {
            "kind": "webhook",
            "name": "on-push",
            "session_mode": "fresh",
            "prompt_template": "Review {{payload}}",
            "output": {"mode": "email"},
        },
        CREDS,
    )
    assert result == {"trigger": {"id": "tr1", "kind": "webhook"}}

    mock_request.return_value = MockResponse(
        200,
        {
            "webhook_secret": "whsec2",
            "previous_secret_expires_at": "2026-10-29T00:05:00Z",
            "previous_secret_revoked": False,
        },
    )
    result = _make_adapter().execute(
        "digitalocean.harness.rotate_trigger_secret",
        {"trigger_id": "tr1", "grace_period_seconds": 0},
        CREDS,
    )
    _, kwargs = mock_request.call_args
    assert kwargs["params"] == {"grace_period_seconds": 0}
    assert "webhook_secret" not in result
    assert result["previous_secret_revoked"] is False


@patch("adapter.requests.Session.request")
def test_action_gateway_session_urn_is_encoded(mock_request):
    mock_request.return_value = MockResponse(200)
    result = _make_adapter().execute(
        "digitalocean.action_gateway.delete_session",
        {"session_urn": "do:managed_agent_session:abc"},
        CREDS,
    )
    args, _ = mock_request.call_args
    assert args[0] == "DELETE"
    assert args[1].endswith("/action-gateway/sessions/do%3Amanaged_agent_session%3Aabc")
    assert result == {"deleted": True}


@patch("adapter.requests.Session.request")
def test_action_gateway_actor_limits_clear_path(mock_request):
    mock_request.return_value = MockResponse(200)
    _make_adapter().execute(
        "digitalocean.action_gateway.clear_actor_limits",
        {"actor_id": "user.1", "categories": ["calls"]},
        CREDS,
    )
    args, kwargs = mock_request.call_args
    assert args[1].endswith("/action-gateway/actors/user.1/limits:clear")
    assert kwargs["json"] == {"categories": ["calls"]}


@patch("adapter.requests.Session.request")
def test_genai_agent_drops_keys_and_mcp_auth(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "agent": {
                "uuid": "a1",
                "api_keys": [{"api_key": "agent-key"}],
                "api_key_infos": [{"uuid": "k1", "name": "ci", "secret_key": "s"}],
                "functions": [{"uuid": "f1", "api_key": "fn-key"}],
                "mcp_servers": [
                    {
                        "server_url": "https://mcp.example.com",
                        "authorization": "Bearer t",
                        "headers": {"X-Key": "k"},
                    }
                ],
            }
        },
    )
    result = _make_adapter().execute(
        "digitalocean.genai.get_agent", {"uuid": "a1"}, CREDS
    )
    agent = result["agent"]
    assert agent["api_keys"] == [{}]
    assert agent["api_key_infos"] == [{"uuid": "k1", "name": "ci"}]
    assert agent["functions"] == [{"uuid": "f1"}]
    assert agent["mcp_servers"] == [{"server_url": "https://mcp.example.com"}]


@patch("adapter.requests.Session.request")
def test_genai_provider_key_create_sends_key_and_hides_it(mock_request):
    mock_request.return_value = MockResponse(
        200, {"api_key_info": {"uuid": "k1", "name": "prod", "api_key": "sk-ant"}}
    )
    result = _make_adapter().execute(
        "digitalocean.genai.create_anthropic_api_key",
        {"name": "prod", "api_key": "sk-ant"},
        CREDS,
    )
    args, kwargs = mock_request.call_args
    assert args[1].endswith("/gen-ai/anthropic/keys")
    assert kwargs["json"] == {"name": "prod", "api_key": "sk-ant"}
    assert result == {"api_key_info": {"uuid": "k1", "name": "prod"}}


@patch("adapter.requests.Session.request")
def test_genai_regenerated_agent_key_drops_secret(mock_request):
    mock_request.return_value = MockResponse(
        200, {"api_key_info": {"uuid": "k1", "secret_key": "new-secret"}}
    )
    result = _make_adapter().execute(
        "digitalocean.genai.regenerate_agent_api_key",
        {"agent_uuid": "a1", "api_key_uuid": "k1"},
        CREDS,
    )
    args, _ = mock_request.call_args
    assert args[0] == "PUT"
    assert args[1].endswith("/gen-ai/agents/a1/api_keys/k1/regenerate")
    assert result == {"api_key_info": {"uuid": "k1"}}


_LEAKY_SPEC = {
    "name": "web",
    "services": [
        {
            "name": "api",
            "log_destinations": [
                {"name": "dd", "datadog": {"endpoint": "e", "api_key": "dd-secret"}},
                {"name": "lt", "logtail": {"token": "lt-secret"}},
                {
                    "name": "os",
                    "open_search": {
                        "basic_auth": {"user": "u", "password": "os-secret"}
                    },
                },
            ],
        }
    ],
}


@pytest.mark.parametrize(
    "capability, params, response, key",
    [
        (
            "digitalocean.apps.restart",
            {"app_id": "a1"},
            {"deployment": {"id": "d1", "spec": _LEAKY_SPEC}},
            "deployment",
        ),
        (
            "digitalocean.apps.cancel_deployment",
            {"app_id": "a1", "deployment_id": "d1"},
            {"deployment": {"id": "d1", "spec": _LEAKY_SPEC}},
            "deployment",
        ),
        (
            "digitalocean.apps.rollback",
            {"app_id": "a1", "deployment_id": "d1"},
            {"deployment": {"id": "d1", "spec": _LEAKY_SPEC}},
            "deployment",
        ),
        (
            "digitalocean.apps.revert_rollback",
            {"app_id": "a1"},
            {"deployment": {"id": "d1", "spec": _LEAKY_SPEC}},
            "deployment",
        ),
        (
            "digitalocean.apps.list_events",
            {"app_id": "a1"},
            {"events": [{"id": "e1", "deployment": {"spec": _LEAKY_SPEC}}]},
            "events",
        ),
        (
            "digitalocean.apps.get_event",
            {"app_id": "a1", "event_id": "e1"},
            {"event": {"id": "e1", "deployment": {"spec": _LEAKY_SPEC}}},
            "event",
        ),
        (
            "digitalocean.apps.cancel_event",
            {"app_id": "a1", "event_id": "e1"},
            {"event": {"id": "e1", "deployment": {"spec": _LEAKY_SPEC}}},
            "event",
        ),
    ],
)
@patch("adapter.requests.Session.request")
def test_app_deployment_routes_drop_log_destination_secrets(
    mock_request, capability, params, response, key
):
    mock_request.return_value = MockResponse(200, response)
    result = _make_adapter().execute(capability, params, CREDS)
    text = _json.dumps(result)
    for secret in ("dd-secret", "lt-secret", "os-secret"):
        assert secret not in text
    assert key in result
    assert '"endpoint": "e"' in text


_LEAKY_WORKSPACE = {
    "uuid": "w1",
    "agents": [
        {
            "uuid": "ag1",
            "api_key_infos": [{"uuid": "k1", "secret_key": "sk-agent"}],
            "api_keys": [{"api_key": "ak-agent"}],
            "functions": [{"name": "f", "api_key": "fn-key"}],
            "mcp_servers": [
                {
                    "server_url": "https://mcp",
                    "authorization": "Bearer mcp-token",
                    "headers": {"X-Key": "mcp-header"},
                }
            ],
        }
    ],
}


@pytest.mark.parametrize(
    "capability, params, response",
    [
        ("digitalocean.genai.list_workspaces", {}, {"workspaces": [_LEAKY_WORKSPACE]}),
        (
            "digitalocean.genai.create_workspace",
            {"name": "w"},
            {"workspace": _LEAKY_WORKSPACE},
        ),
        (
            "digitalocean.genai.get_workspace",
            {"workspace_uuid": "w1"},
            {"workspace": _LEAKY_WORKSPACE},
        ),
        (
            "digitalocean.genai.update_workspace",
            {"workspace_uuid": "w1", "name": "w"},
            {"workspace": _LEAKY_WORKSPACE},
        ),
        (
            "digitalocean.genai.move_agents_to_workspace",
            {"workspace_uuid": "w1", "agent_uuids": ["ag1"]},
            {"workspace": _LEAKY_WORKSPACE},
        ),
    ],
)
@patch("adapter.requests.Session.request")
def test_workspace_routes_drop_agent_secrets(
    mock_request, capability, params, response
):
    mock_request.return_value = MockResponse(200, response)
    result = _make_adapter().execute(capability, params, CREDS)
    text = _json.dumps(result)
    for secret in ("sk-agent", "ak-agent", "fn-key", "mcp-token", "mcp-header"):
        assert secret not in text
    assert "https://mcp" in text


@patch("adapter.requests.Session.request")
def test_paged_route_returns_meta_and_links(mock_request):
    mock_request.return_value = MockResponse(
        200,
        {
            "keys": [{"name": "k"}],
            "links": {"pages": {"next": "https://api.digitalocean.com/v2/x?page=2"}},
            "meta": {"total": 30},
        },
    )
    result = _make_adapter().execute("digitalocean.spaces_keys.list", {}, CREDS)
    assert result["meta"] == {"total": 30}
    assert result["links"]["pages"]["next"].endswith("page=2")
    assert result["keys"] == [{"name": "k"}]


class TestPathSegmentEscaping:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("digitalocean.droplets.delete", {"droplet_id": "1/../../volumes/9"}),
            (
                "digitalocean.domains.records.delete",
                {"domain_name": "a.com/../../evil.com", "record_id": "1"},
            ),
            ("digitalocean.kubernetes.delete_cluster", {"cluster_id": ".."}),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_traversal_value_is_rejected(self, mock_request, capability, params):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()
