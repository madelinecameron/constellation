"""Tests for the Statuspage adapter. Uses unittest.mock to mock requests."""

import pytest
from unittest.mock import patch

from adapter import StatuspageAdapter
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)


CREDS = {"api_key": "test-key"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.text = text
        self.headers = headers or {}
        self.content = b"x" if json_data is not None else b""

    def json(self):
        return self._json


def _make_adapter() -> StatuspageAdapter:
    a = StatuspageAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# ------------------------------------------------------------------- Pages --


class TestListPages:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_pages(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "p1",
                    "name": "Acme Status",
                    "subdomain": "acme",
                    "url": "https://status.acme.com",
                    "time_zone": "UTC",
                }
            ],
        )
        result = self.adapter.execute("statuspage.list_pages", {}, CREDS)
        assert result["pages"][0]["id"] == "p1"
        assert result["pages"][0]["subdomain"] == "acme"

        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Authorization"] == "OAuth test-key"


class TestGetPage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_page(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "p1", "name": "Acme"})
        result = self.adapter.execute("statuspage.get_page", {"page_id": "p1"}, CREDS)
        assert result["page"]["id"] == "p1"

    def test_missing_page_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.get_page", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# -------------------------------------------------------------- Components --


class TestListComponents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_components_with_defaults(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "c1",
                    "name": "API",
                    "status": "operational",
                    "group_id": None,
                    "position": 1,
                    "showcase": True,
                }
            ],
        )
        result = self.adapter.execute(
            "statuspage.list_components", {"page_id": "p1"}, CREDS
        )
        assert result["components"][0]["name"] == "API"

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["per_page"] == 100
        assert kwargs["params"]["page"] == 1

    @patch("adapter.requests.Session.request")
    def test_caps_per_page(self, mock_request):
        mock_request.return_value = MockResponse(200, [])
        self.adapter.execute(
            "statuspage.list_components",
            {"page_id": "p1", "per_page": 500},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["per_page"] == 100


class TestGetComponent:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_component(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "c1", "status": "operational"}
        )
        result = self.adapter.execute(
            "statuspage.get_component",
            {"page_id": "p1", "component_id": "c1"},
            CREDS,
        )
        assert result["component"]["id"] == "c1"

    def test_missing_component_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.get_component", {"page_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateComponent:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_updates_status(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "c1", "status": "major_outage"}
        )
        result = self.adapter.execute(
            "statuspage.update_component",
            {"page_id": "p1", "component_id": "c1", "status": "major_outage"},
            CREDS,
        )
        assert result["component"]["status"] == "major_outage"

        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"component": {"status": "major_outage"}}

    def test_no_fields_to_update(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.update_component",
                {"page_id": "p1", "component_id": "c1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --------------------------------------------------------------- Incidents --


class TestListIncidents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_incidents(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "i1",
                    "name": "API outage",
                    "status": "investigating",
                    "impact": "major",
                    "created_at": "2026-05-29T00:00:00Z",
                    "incident_updates": [{"id": "u1", "body": "Looking into it"}],
                    "components": [
                        {"id": "c1", "name": "API", "status": "major_outage"}
                    ],
                }
            ],
        )
        result = self.adapter.execute(
            "statuspage.list_incidents", {"page_id": "p1", "q": "outage"}, CREDS
        )
        assert result["incidents"][0]["name"] == "API outage"
        assert result["incidents"][0]["components"][0]["id"] == "c1"

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["q"] == "outage"
        assert kwargs["params"]["limit"] == 25


class TestListUnresolvedIncidents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_hits_unresolved_endpoint(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1", "name": "Boom"}])
        result = self.adapter.execute(
            "statuspage.list_unresolved_incidents", {"page_id": "p1"}, CREDS
        )
        assert result["incidents"][0]["id"] == "i1"

        args, kwargs = mock_request.call_args
        # The HTTPClient is called with positional args (method, url, ...).
        # Verify the URL targets /unresolved.
        assert "/incidents/unresolved" in args[1]


class TestGetIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_incident(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1", "name": "Boom"})
        result = self.adapter.execute(
            "statuspage.get_incident",
            {"page_id": "p1", "incident_id": "i1"},
            CREDS,
        )
        assert result["incident"]["id"] == "i1"


class TestCreateIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_wraps_in_incident_key(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "i1", "name": "Outage", "status": "investigating"}
        )
        result = self.adapter.execute(
            "statuspage.create_incident",
            {
                "page_id": "p1",
                "name": "Outage",
                "status": "investigating",
                "body": "Investigating",
                "impact_override": "major",
                "component_ids": ["c1"],
                "components": {"c1": "major_outage"},
                "deliver_notifications": False,
            },
            CREDS,
        )
        assert result["incident"]["id"] == "i1"

        _, kwargs = mock_request.call_args
        body = kwargs["json"]["incident"]
        assert body["name"] == "Outage"
        assert body["status"] == "investigating"
        assert body["body"] == "Investigating"
        assert body["impact_override"] == "major"
        assert body["component_ids"] == ["c1"]
        assert body["components"] == {"c1": "major_outage"}
        assert body["deliver_notifications"] is False

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.create_incident",
                {"page_id": "p1", "name": "Outage"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_posts_update(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "i1", "status": "monitoring"}
        )
        self.adapter.execute(
            "statuspage.update_incident",
            {
                "page_id": "p1",
                "incident_id": "i1",
                "status": "monitoring",
                "body": "Fix deployed",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "incident": {"status": "monitoring", "body": "Fix deployed"}
        }

    def test_no_fields_to_update(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.update_incident",
                {"page_id": "p1", "incident_id": "i1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "statuspage.delete_incident",
            {"page_id": "p1", "incident_id": "i1"},
            CREDS,
        )
        assert result == {"deleted": True, "incident_id": "i1"}


# ----------------------------------------------- Scheduled maintenances ----


class TestScheduledMaintenance:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "m1",
                    "name": "DB migration",
                    "scheduled_for": "2026-06-01T00:00:00Z",
                    "scheduled_until": "2026-06-01T01:00:00Z",
                }
            ],
        )
        result = self.adapter.execute(
            "statuspage.list_scheduled_maintenances", {"page_id": "p1"}, CREDS
        )
        assert result["scheduled_maintenances"][0]["name"] == "DB migration"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "m1", "name": "DB migration"}
        )
        result = self.adapter.execute(
            "statuspage.create_scheduled_maintenance",
            {
                "page_id": "p1",
                "name": "DB migration",
                "scheduled_for": "2026-06-01T00:00:00Z",
                "scheduled_until": "2026-06-01T01:00:00Z",
                "scheduled_auto_in_progress": True,
                "component_ids": ["c1"],
            },
            CREDS,
        )
        assert result["scheduled_maintenance"]["id"] == "m1"

        _, kwargs = mock_request.call_args
        body = kwargs["json"]["incident"]
        assert body["scheduled_for"] == "2026-06-01T00:00:00Z"
        assert body["scheduled_until"] == "2026-06-01T01:00:00Z"
        assert body["scheduled_auto_in_progress"] is True
        assert body["component_ids"] == ["c1"]

    def test_create_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.create_scheduled_maintenance",
                {"page_id": "p1", "name": "DB migration"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------------- Subscribers --


class TestListSubscribers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_projected_subscribers(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "s1",
                    "mode": "email",
                    "email": "ops@example.com",
                    "created_at": "2026-05-01T00:00:00Z",
                    # internal-only fields that shouldn't end up in projection
                    "obfuscated_channel_name": "xxx",
                    "purchase_count": 0,
                }
            ],
        )
        result = self.adapter.execute(
            "statuspage.list_subscribers", {"page_id": "p1"}, CREDS
        )
        sub = result["subscribers"][0]
        assert sub["id"] == "s1"
        assert sub["email"] == "ops@example.com"
        assert "obfuscated_channel_name" not in sub
        assert "purchase_count" not in sub

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["state"] == "active"
        assert kwargs["params"]["limit"] == 100

    @patch("adapter.requests.Session.request")
    def test_filters_by_type(self, mock_request):
        mock_request.return_value = MockResponse(200, [])
        self.adapter.execute(
            "statuspage.list_subscribers",
            {"page_id": "p1", "type": "webhook"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["type"] == "webhook"


# -------------------------------------------------------- Component groups --


class TestListComponentGroups:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_groups(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "g1",
                    "name": "Frontend",
                    "description": "User-facing",
                    "position": 1,
                    "components": ["c1", "c2"],
                }
            ],
        )
        result = self.adapter.execute(
            "statuspage.list_component_groups", {"page_id": "p1"}, CREDS
        )
        assert result["component_groups"][0]["components"] == ["c1", "c2"]


# ----------------------------------------------------------- Error mapping --


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.list_pages", {}, {})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.list_pages", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.get_page", {"page_id": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.list_pages", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.list_pages", {}, CREDS)
        assert exc.value.retryable is True


# ---------------------------------------------------------------------------
# Phase-2 net-new capabilities
# ---------------------------------------------------------------------------


class TestListMetrics:
    def setup_method(self):
        self.adapter = StatuspageAdapter()
        self.adapter.http.backoff_base = 0
        self.adapter.http.backoff_max = 0

    @patch("adapter.requests.Session.request")
    def test_returns_metrics(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "m-1",
                    "name": "API latency",
                    "metric_identifier": "datadog:avg.latency",
                    "transform": "average",
                    "suffix": "ms",
                    "display": True,
                }
            ],
        )

        result = self.adapter.execute(
            "statuspage.list_metrics", {"page_id": "p1"}, CREDS
        )

        assert len(result["metrics"]) == 1
        assert result["metrics"][0]["name"] == "API latency"

    def test_missing_page_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.list_metrics", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListMetricsProviders:
    def setup_method(self):
        self.adapter = StatuspageAdapter()
        self.adapter.http.backoff_base = 0
        self.adapter.http.backoff_max = 0

    @patch("adapter.requests.Session.request")
    def test_returns_providers(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "p-1",
                    "type": "Datadog",
                    "disabled": False,
                    "metric_base_uri": "https://api.datadoghq.com",
                }
            ],
        )

        result = self.adapter.execute(
            "statuspage.list_metrics_providers", {"page_id": "p1"}, CREDS
        )

        assert len(result["metrics_providers"]) == 1
        assert result["metrics_providers"][0]["type"] == "Datadog"


class TestListIncidentTemplates:
    def setup_method(self):
        self.adapter = StatuspageAdapter()
        self.adapter.http.backoff_base = 0
        self.adapter.http.backoff_max = 0

    @patch("adapter.requests.Session.request")
    def test_returns_templates(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "t-1",
                    "name": "Database outage",
                    "title": "DB Issue",
                    "body": "We're investigating a database issue.",
                    "update_status": "investigating",
                    "components": [],
                }
            ],
        )

        result = self.adapter.execute(
            "statuspage.list_incident_templates", {"page_id": "p1"}, CREDS
        )

        assert len(result["templates"]) == 1
        assert result["templates"][0]["update_status"] == "investigating"


class TestListUsers:
    def setup_method(self):
        self.adapter = StatuspageAdapter()
        self.adapter.http.backoff_base = 0
        self.adapter.http.backoff_max = 0

    @patch("adapter.requests.Session.request")
    def test_returns_users(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "u-1",
                    "organization_id": "org1",
                    "email": "alice@example.com",
                    "first_name": "Alice",
                    "last_name": "Doe",
                }
            ],
        )

        result = self.adapter.execute(
            "statuspage.list_users", {"organization_id": "org1"}, CREDS
        )

        assert result["users"][0]["email"] == "alice@example.com"
        args, _ = mock_request.call_args
        assert args[1].endswith("/organizations/org1/users")

    def test_missing_org_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("statuspage.list_users", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListPageAccessUsers:
    def setup_method(self):
        self.adapter = StatuspageAdapter()
        self.adapter.http.backoff_base = 0
        self.adapter.http.backoff_max = 0

    @patch("adapter.requests.Session.request")
    def test_returns_users(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "pau-1",
                    "email": "vip@example.com",
                    "page_access_group_ids": ["g-1"],
                    "subscribe_to_components": True,
                }
            ],
        )

        result = self.adapter.execute(
            "statuspage.list_page_access_users",
            {"page_id": "p1", "email": "vip@example.com"},
            CREDS,
        )

        assert result["page_access_users"][0]["email"] == "vip@example.com"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["email"] == "vip@example.com"


class TestListPostmortems:
    def setup_method(self):
        self.adapter = StatuspageAdapter()
        self.adapter.http.backoff_base = 0
        self.adapter.http.backoff_max = 0

    @patch("adapter.requests.Session.request")
    def test_returns_postmortem(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "pm-1",
                "body": "What happened ...",
                "preview_code": "abc",
            },
        )

        result = self.adapter.execute(
            "statuspage.list_postmortems",
            {"page_id": "p1", "incident_id": "i1"},
            CREDS,
        )

        assert result["postmortem"]["id"] == "pm-1"

    @patch("adapter.requests.Session.request")
    def test_empty_postmortem(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "statuspage.list_postmortems",
            {"page_id": "p1", "incident_id": "i1"},
            CREDS,
        )

        assert result == {"postmortem": None}

    def test_missing_incident_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.list_postmortems", {"page_id": "p1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------ Extended coverage --

BASE = "https://api.statuspage.io/v1"
P = f"{BASE}/pages/p1"

# (capability, params, mock response, method, url, json body, query params, result check)
ROUTES = [
    (
        "statuspage.update_page",
        {"page_id": "p1", "name": "Acme", "allow_sms_subscribers": False},
        {"id": "p1", "name": "Acme"},
        "PATCH",
        P,
        {"page": {"name": "Acme", "allow_sms_subscribers": False}},
        None,
        lambda r: r["page"]["name"] == "Acme",
    ),
    (
        "statuspage.get_status_embed_config",
        {"page_id": "p1"},
        {"page_id": "p1", "position": "bottom-left"},
        "GET",
        f"{P}/status_embed_config",
        None,
        None,
        lambda r: r["status_embed_config"]["position"] == "bottom-left",
    ),
    (
        "statuspage.update_status_embed_config",
        {"page_id": "p1", "position": "top-right"},
        {"position": "top-right"},
        "PATCH",
        f"{P}/status_embed_config",
        {"status_embed_config": {"position": "top-right"}},
        None,
        lambda r: r["status_embed_config"]["position"] == "top-right",
    ),
    (
        "statuspage.create_component",
        {"page_id": "p1", "name": "API", "status": "operational", "group_id": "g1"},
        {"id": "c9", "name": "API"},
        "POST",
        f"{P}/components",
        {"component": {"name": "API", "status": "operational", "group_id": "g1"}},
        None,
        lambda r: r["component"]["id"] == "c9",
    ),
    (
        "statuspage.delete_component",
        {"page_id": "p1", "component_id": "c1"},
        None,
        "DELETE",
        f"{P}/components/c1",
        None,
        None,
        lambda r: r == {"deleted": True, "component_id": "c1"},
    ),
    (
        "statuspage.get_component_uptime",
        {
            "page_id": "p1",
            "component_id": "c1",
            "start": "2026-01-01",
            "skip_related_events": True,
        },
        {"uptime_percentage": 99.9},
        "GET",
        f"{P}/components/c1/uptime",
        None,
        {"start": "2026-01-01", "skip_related_events": "true"},
        lambda r: r["uptime"]["uptime_percentage"] == 99.9,
    ),
    (
        "statuspage.add_component_page_access_users",
        {"page_id": "p1", "component_id": "c1", "page_access_user_ids": ["pau1"]},
        {"id": "c1", "automation_email": "component+secret@statuspage.io"},
        "POST",
        f"{P}/components/c1/page_access_users",
        {"page_access_user_ids": ["pau1"]},
        None,
        lambda r: r["component"] == {"id": "c1"},
    ),
    (
        "statuspage.get_component_group",
        {"page_id": "p1", "component_group_id": "g1"},
        {"id": "g1", "name": "Core"},
        "GET",
        f"{P}/component-groups/g1",
        None,
        None,
        lambda r: r["component_group"]["name"] == "Core",
    ),
    (
        "statuspage.create_component_group",
        {"page_id": "p1", "name": "Core", "components": ["c1"], "description": "d"},
        {"id": "g1"},
        "POST",
        f"{P}/component-groups",
        {"component_group": {"name": "Core", "components": ["c1"]}, "description": "d"},
        None,
        lambda r: r["component_group"]["id"] == "g1",
    ),
    (
        "statuspage.update_component_group",
        {
            "page_id": "p1",
            "component_group_id": "g1",
            "name": "Core",
            "components": ["c1", "c2"],
        },
        {"id": "g1"},
        "PATCH",
        f"{P}/component-groups/g1",
        {"component_group": {"name": "Core", "components": ["c1", "c2"]}},
        None,
        lambda r: r["component_group"]["id"] == "g1",
    ),
    (
        "statuspage.delete_component_group",
        {"page_id": "p1", "component_group_id": "g1"},
        {"id": "g1"},
        "DELETE",
        f"{P}/component-groups/g1",
        None,
        None,
        lambda r: r == {"deleted": True, "component_group_id": "g1"},
    ),
    (
        "statuspage.get_component_group_uptime",
        {"page_id": "p1", "component_group_id": "g1", "end": "2026-02-01"},
        {"uptime_percentage": 98.0},
        "GET",
        f"{P}/component-groups/g1/uptime",
        None,
        {"end": "2026-02-01"},
        lambda r: r["uptime"]["uptime_percentage"] == 98.0,
    ),
    (
        "statuspage.list_upcoming_maintenances",
        {"page_id": "p1", "per_page": 10},
        [{"id": "m1", "name": "DB upgrade", "status": "scheduled"}],
        "GET",
        f"{P}/incidents/upcoming",
        None,
        {"per_page": 10},
        lambda r: r["scheduled_maintenances"][0]["id"] == "m1",
    ),
    (
        "statuspage.list_active_maintenances",
        {"page_id": "p1"},
        [{"id": "m2", "status": "in_progress"}],
        "GET",
        f"{P}/incidents/active_maintenance",
        None,
        {},
        lambda r: r["scheduled_maintenances"][0]["status"] == "in_progress",
    ),
    (
        "statuspage.update_incident_update",
        {
            "page_id": "p1",
            "incident_id": "i1",
            "incident_update_id": "u1",
            "body": "Fixed typo",
        },
        {"id": "u1", "body": "Fixed typo"},
        "PATCH",
        f"{P}/incidents/i1/incident_updates/u1",
        {"incident_update": {"body": "Fixed typo"}},
        None,
        lambda r: r["incident_update"]["body"] == "Fixed typo",
    ),
    (
        "statuspage.list_incident_subscribers",
        {"page_id": "p1", "incident_id": "i1", "page": 2},
        [{"id": "s1", "mode": "email", "email": "a@example.com"}],
        "GET",
        f"{P}/incidents/i1/subscribers",
        None,
        {"page": 2},
        lambda r: r["subscribers"][0]["email"] == "a@example.com",
    ),
    (
        "statuspage.get_incident_subscriber",
        {"page_id": "p1", "incident_id": "i1", "subscriber_id": "s1"},
        {"id": "s1", "mode": "sms"},
        "GET",
        f"{P}/incidents/i1/subscribers/s1",
        None,
        None,
        lambda r: r["subscriber"]["mode"] == "sms",
    ),
    (
        "statuspage.create_incident_subscriber",
        {"page_id": "p1", "incident_id": "i1", "email": "a@example.com"},
        {"id": "s2", "email": "a@example.com"},
        "POST",
        f"{P}/incidents/i1/subscribers",
        {"subscriber": {"email": "a@example.com"}},
        None,
        lambda r: r["subscriber"]["id"] == "s2",
    ),
    (
        "statuspage.delete_incident_subscriber",
        {"page_id": "p1", "incident_id": "i1", "subscriber_id": "s1"},
        {"id": "s1"},
        "DELETE",
        f"{P}/incidents/i1/subscribers/s1",
        None,
        None,
        lambda r: r == {"unsubscribed": True, "subscriber_id": "s1"},
    ),
    (
        "statuspage.resend_incident_subscriber_confirmation",
        {"page_id": "p1", "incident_id": "i1", "subscriber_id": "s1"},
        None,
        "POST",
        f"{P}/incidents/i1/subscribers/s1/resend_confirmation",
        None,
        None,
        lambda r: r == {"sent": True, "subscriber_id": "s1"},
    ),
    (
        "statuspage.create_postmortem",
        {"page_id": "p1", "incident_id": "i1", "body_draft": "Root cause"},
        {"body_draft": "Root cause"},
        "PUT",
        f"{P}/incidents/i1/postmortem",
        {"postmortem": {"body_draft": "Root cause"}},
        None,
        lambda r: r["postmortem"]["body_draft"] == "Root cause",
    ),
    (
        "statuspage.publish_postmortem",
        {"page_id": "p1", "incident_id": "i1", "notify_subscribers": True},
        {"published_at": "2026-05-01T00:00:00Z"},
        "PUT",
        f"{P}/incidents/i1/postmortem/publish",
        {"postmortem": {"notify_subscribers": True}},
        None,
        lambda r: r["postmortem"]["published_at"],
    ),
    (
        "statuspage.revert_postmortem",
        {"page_id": "p1", "incident_id": "i1"},
        {"published_at": None},
        "PUT",
        f"{P}/incidents/i1/postmortem/revert",
        None,
        None,
        lambda r: r["postmortem"]["published_at"] is None,
    ),
    (
        "statuspage.delete_postmortem",
        {"page_id": "p1", "incident_id": "i1"},
        None,
        "DELETE",
        f"{P}/incidents/i1/postmortem",
        None,
        None,
        lambda r: r == {"deleted": True, "incident_id": "i1"},
    ),
    (
        "statuspage.get_subscriber",
        {"page_id": "p1", "subscriber_id": "s1"},
        {"id": "s1", "mode": "webhook", "endpoint": "https://hooks.example.com"},
        "GET",
        f"{P}/subscribers/s1",
        None,
        None,
        lambda r: r["subscriber"]["endpoint"] == "https://hooks.example.com",
    ),
    (
        "statuspage.create_subscriber",
        {
            "page_id": "p1",
            "endpoint": "https://hooks.example.com",
            "email": "ops@example.com",
            "component_ids": ["c1"],
        },
        {"id": "s3", "mode": "webhook"},
        "POST",
        f"{P}/subscribers",
        {
            "subscriber": {
                "email": "ops@example.com",
                "endpoint": "https://hooks.example.com",
                "component_ids": ["c1"],
            }
        },
        None,
        lambda r: r["subscriber"]["id"] == "s3",
    ),
    (
        "statuspage.update_subscriber",
        {"page_id": "p1", "subscriber_id": "s1", "component_ids": ["c1", "c2"]},
        {"id": "s1", "components": ["c1", "c2"]},
        "PATCH",
        f"{P}/subscribers/s1",
        {"component_ids": ["c1", "c2"]},
        None,
        lambda r: r["subscriber"]["components"] == ["c1", "c2"],
    ),
    (
        "statuspage.delete_subscriber",
        {
            "page_id": "p1",
            "subscriber_id": "s1",
            "skip_unsubscription_notification": True,
        },
        {"id": "s1"},
        "DELETE",
        f"{P}/subscribers/s1",
        None,
        {"skip_unsubscription_notification": "true"},
        lambda r: r == {"unsubscribed": True, "subscriber_id": "s1"},
    ),
    (
        "statuspage.resend_subscriber_confirmation",
        {"page_id": "p1", "subscriber_id": "s1"},
        None,
        "POST",
        f"{P}/subscribers/s1/resend_confirmation",
        None,
        None,
        lambda r: r == {"sent": True, "subscriber_id": "s1"},
    ),
    (
        "statuspage.list_unsubscribed_subscribers",
        {"page_id": "p1"},
        [{"id": "s4", "mode": "email"}],
        "GET",
        f"{P}/subscribers/unsubscribed",
        None,
        {},
        lambda r: r["subscribers"][0]["id"] == "s4",
    ),
    (
        "statuspage.count_subscribers",
        {"page_id": "p1", "type": "email", "state": "all"},
        {"email": 12},
        "GET",
        f"{P}/subscribers/count",
        None,
        {"type": "email", "state": "all"},
        lambda r: r["counts"]["email"] == 12,
    ),
    (
        "statuspage.get_subscriber_histogram",
        {"page_id": "p1"},
        {"email": {"active": 3, "total": 3}},
        "GET",
        f"{P}/subscribers/histogram_by_state",
        None,
        None,
        lambda r: r["histogram"]["email"]["active"] == 3,
    ),
    (
        "statuspage.reactivate_subscribers",
        {"page_id": "p1", "subscribers": "all", "type": "email"},
        None,
        "POST",
        f"{P}/subscribers/reactivate",
        {"subscribers": "all", "type": "email"},
        None,
        lambda r: r["accepted"] is True,
    ),
    (
        "statuspage.unsubscribe_subscribers",
        {"page_id": "p1", "subscribers": ["s1", "s2"], "state": "quarantined"},
        None,
        "POST",
        f"{P}/subscribers/unsubscribe",
        {"subscribers": ["s1", "s2"], "state": "quarantined"},
        None,
        lambda r: r["accepted"] is True,
    ),
    (
        "statuspage.resend_subscriber_confirmations",
        {"page_id": "p1", "subscribers": ["s1"]},
        None,
        "POST",
        f"{P}/subscribers/resend_confirmation",
        {"subscribers": ["s1"]},
        None,
        lambda r: r["accepted"] is True,
    ),
    (
        "statuspage.create_incident_template",
        {
            "page_id": "p1",
            "name": "DB",
            "title": "Database issue",
            "body": "Investigating",
            "update_status": "investigating",
        },
        {"id": "t1"},
        "POST",
        f"{P}/incident_templates",
        {
            "template": {
                "name": "DB",
                "title": "Database issue",
                "body": "Investigating",
                "update_status": "investigating",
            }
        },
        None,
        lambda r: r["template"]["id"] == "t1",
    ),
    (
        "statuspage.get_metric",
        {"page_id": "p1", "metric_id": "m1"},
        {"id": "m1", "name": "Latency"},
        "GET",
        f"{P}/metrics/m1",
        None,
        None,
        lambda r: r["metric"]["name"] == "Latency",
    ),
    (
        "statuspage.update_metric",
        {"page_id": "p1", "metric_id": "m1", "name": "p95 latency"},
        {"id": "m1", "name": "p95 latency"},
        "PATCH",
        f"{P}/metrics/m1",
        {"metric": {"name": "p95 latency"}},
        None,
        lambda r: r["metric"]["name"] == "p95 latency",
    ),
    (
        "statuspage.delete_metric",
        {"page_id": "p1", "metric_id": "m1"},
        {"id": "m1"},
        "DELETE",
        f"{P}/metrics/m1",
        None,
        None,
        lambda r: r == {"deleted": True, "metric_id": "m1"},
    ),
    (
        "statuspage.add_metric_data",
        {"page_id": "p1", "metric_id": "m1", "timestamp": 1700000000, "value": 1.5},
        {"timestamp": 1700000000, "value": 1.5},
        "POST",
        f"{P}/metrics/m1/data",
        {"data": {"timestamp": 1700000000, "value": 1.5}},
        None,
        lambda r: r["result"]["value"] == 1.5,
    ),
    (
        "statuspage.add_metrics_data",
        {"page_id": "p1", "data": {"m1": [{"timestamp": 1, "value": 2}]}},
        {"m1": [{"timestamp": 1, "value": 2}]},
        "POST",
        f"{P}/metrics/data",
        {"data": {"m1": [{"timestamp": 1, "value": 2}]}},
        None,
        lambda r: r["result"]["m1"][0]["value"] == 2,
    ),
    (
        "statuspage.reset_metric_data",
        {"page_id": "p1", "metric_id": "m1"},
        {"id": "m1"},
        "DELETE",
        f"{P}/metrics/m1/data",
        None,
        None,
        lambda r: r == {"reset": True, "metric_id": "m1"},
    ),
    (
        "statuspage.get_metrics_provider",
        {"page_id": "p1", "metrics_provider_id": "mp1"},
        {"id": "mp1", "type": "Datadog"},
        "GET",
        f"{P}/metrics_providers/mp1",
        None,
        None,
        lambda r: r["metrics_provider"]["type"] == "Datadog",
    ),
    (
        "statuspage.update_metrics_provider",
        {"page_id": "p1", "metrics_provider_id": "mp1", "metric_base_uri": "https://x"},
        {"id": "mp1", "metric_base_uri": "https://x"},
        "PATCH",
        f"{P}/metrics_providers/mp1",
        {"metrics_provider": {"metric_base_uri": "https://x"}},
        None,
        lambda r: r["metrics_provider"]["metric_base_uri"] == "https://x",
    ),
    (
        "statuspage.delete_metrics_provider",
        {"page_id": "p1", "metrics_provider_id": "mp1"},
        {"id": "mp1"},
        "DELETE",
        f"{P}/metrics_providers/mp1",
        None,
        None,
        lambda r: r == {"deleted": True, "metrics_provider_id": "mp1"},
    ),
    (
        "statuspage.list_provider_metrics",
        {"page_id": "p1", "metrics_provider_id": "mp1"},
        [{"id": "m1"}],
        "GET",
        f"{P}/metrics_providers/mp1/metrics",
        None,
        {},
        lambda r: r["metrics"][0]["id"] == "m1",
    ),
    (
        "statuspage.create_provider_metric",
        {
            "page_id": "p1",
            "metrics_provider_id": "mp1",
            "name": "Latency",
            "metric_identifier": "app.latency",
            "transform": "average",
        },
        {"id": "m5"},
        "POST",
        f"{P}/metrics_providers/mp1/metrics",
        {
            "metric": {
                "name": "Latency",
                "metric_identifier": "app.latency",
                "transform": "average",
            }
        },
        None,
        lambda r: r["metric"]["id"] == "m5",
    ),
    (
        "statuspage.get_page_access_user",
        {"page_id": "p1", "page_access_user_id": "pau1"},
        {"id": "pau1", "email": "vip@example.com"},
        "GET",
        f"{P}/page_access_users/pau1",
        None,
        None,
        lambda r: r["page_access_user"]["email"] == "vip@example.com",
    ),
    (
        "statuspage.create_page_access_user",
        {"page_id": "p1", "email": "vip@example.com", "page_access_group_ids": ["g1"]},
        {"id": "pau2"},
        "POST",
        f"{P}/page_access_users",
        {
            "page_access_user": {
                "email": "vip@example.com",
                "page_access_group_ids": ["g1"],
            }
        },
        None,
        lambda r: r["page_access_user"]["id"] == "pau2",
    ),
    (
        "statuspage.update_page_access_user",
        {"page_id": "p1", "page_access_user_id": "pau1", "external_login": "uid-7"},
        {"id": "pau1", "external_login": "uid-7"},
        "PATCH",
        f"{P}/page_access_users/pau1",
        {"page_access_user": {"external_login": "uid-7"}},
        None,
        lambda r: r["page_access_user"]["external_login"] == "uid-7",
    ),
    (
        "statuspage.delete_page_access_user",
        {"page_id": "p1", "page_access_user_id": "pau1"},
        None,
        "DELETE",
        f"{P}/page_access_users/pau1",
        None,
        None,
        lambda r: r == {"deleted": True, "page_access_user_id": "pau1"},
    ),
    (
        "statuspage.list_page_access_user_components",
        {"page_id": "p1", "page_access_user_id": "pau1"},
        [{"id": "c1", "name": "API"}],
        "GET",
        f"{P}/page_access_users/pau1/components",
        None,
        {},
        lambda r: r["components"][0]["id"] == "c1",
    ),
    (
        "statuspage.add_page_access_user_components",
        {"page_id": "p1", "page_access_user_id": "pau1", "component_ids": ["c1"]},
        {"id": "pau1"},
        "PATCH",
        f"{P}/page_access_users/pau1/components",
        {"component_ids": ["c1"]},
        None,
        lambda r: r["page_access_user"]["id"] == "pau1",
    ),
    (
        "statuspage.replace_page_access_user_components",
        {"page_id": "p1", "page_access_user_id": "pau1", "component_ids": ["c2"]},
        {"id": "pau1"},
        "POST",
        f"{P}/page_access_users/pau1/components",
        {"component_ids": ["c2"]},
        None,
        lambda r: r["page_access_user"]["id"] == "pau1",
    ),
    (
        "statuspage.remove_page_access_user_component",
        {"page_id": "p1", "page_access_user_id": "pau1", "component_id": "c1"},
        {"id": "pau1"},
        "DELETE",
        f"{P}/page_access_users/pau1/components/c1",
        None,
        None,
        lambda r: r["page_access_user"]["id"] == "pau1",
    ),
    (
        "statuspage.list_page_access_user_metrics",
        {"page_id": "p1", "page_access_user_id": "pau1"},
        [{"id": "m1"}],
        "GET",
        f"{P}/page_access_users/pau1/metrics",
        None,
        {},
        lambda r: r["metrics"][0]["id"] == "m1",
    ),
    (
        "statuspage.add_page_access_user_metrics",
        {"page_id": "p1", "page_access_user_id": "pau1", "metric_ids": ["m1"]},
        {"id": "pau1"},
        "PATCH",
        f"{P}/page_access_users/pau1/metrics",
        {"metric_ids": ["m1"]},
        None,
        lambda r: r["page_access_user"]["id"] == "pau1",
    ),
    (
        "statuspage.replace_page_access_user_metrics",
        {"page_id": "p1", "page_access_user_id": "pau1", "metric_ids": ["m2"]},
        {"id": "pau1"},
        "POST",
        f"{P}/page_access_users/pau1/metrics",
        {"metric_ids": ["m2"]},
        None,
        lambda r: r["page_access_user"]["id"] == "pau1",
    ),
    (
        "statuspage.remove_page_access_user_metric",
        {"page_id": "p1", "page_access_user_id": "pau1", "metric_id": "m1"},
        {"id": "pau1"},
        "DELETE",
        f"{P}/page_access_users/pau1/metrics/m1",
        None,
        None,
        lambda r: r["page_access_user"]["id"] == "pau1",
    ),
    (
        "statuspage.list_page_access_groups",
        {"page_id": "p1", "page": 1, "per_page": 50},
        [{"id": "g1", "name": "VIP", "component_ids": ["c1"]}],
        "GET",
        f"{P}/page_access_groups",
        None,
        {"page": 1, "per_page": 50},
        lambda r: r["page_access_groups"][0]["component_ids"] == ["c1"],
    ),
    (
        "statuspage.get_page_access_group",
        {"page_id": "p1", "page_access_group_id": "g1"},
        {"id": "g1", "name": "VIP"},
        "GET",
        f"{P}/page_access_groups/g1",
        None,
        None,
        lambda r: r["page_access_group"]["name"] == "VIP",
    ),
    (
        "statuspage.create_page_access_group",
        {"page_id": "p1", "name": "VIP", "component_ids": ["c1"]},
        {"id": "g2"},
        "POST",
        f"{P}/page_access_groups",
        {"page_access_group": {"name": "VIP", "component_ids": ["c1"]}},
        None,
        lambda r: r["page_access_group"]["id"] == "g2",
    ),
    (
        "statuspage.update_page_access_group",
        {"page_id": "p1", "page_access_group_id": "g1", "metric_ids": ["m1"]},
        {"id": "g1"},
        "PATCH",
        f"{P}/page_access_groups/g1",
        {"page_access_group": {"metric_ids": ["m1"]}},
        None,
        lambda r: r["page_access_group"]["id"] == "g1",
    ),
    (
        "statuspage.delete_page_access_group",
        {"page_id": "p1", "page_access_group_id": "g1"},
        {"id": "g1"},
        "DELETE",
        f"{P}/page_access_groups/g1",
        None,
        None,
        lambda r: r == {"deleted": True, "page_access_group_id": "g1"},
    ),
    (
        "statuspage.list_page_access_group_components",
        {"page_id": "p1", "page_access_group_id": "g1"},
        [{"id": "c1"}],
        "GET",
        f"{P}/page_access_groups/g1/components",
        None,
        {},
        lambda r: r["components"][0]["id"] == "c1",
    ),
    (
        "statuspage.add_page_access_group_components",
        {"page_id": "p1", "page_access_group_id": "g1", "component_ids": ["c1"]},
        {"id": "g1"},
        "PATCH",
        f"{P}/page_access_groups/g1/components",
        {"component_ids": ["c1"]},
        None,
        lambda r: r["page_access_group"]["id"] == "g1",
    ),
    (
        "statuspage.replace_page_access_group_components",
        {"page_id": "p1", "page_access_group_id": "g1", "component_ids": ["c3"]},
        {"id": "g1"},
        "POST",
        f"{P}/page_access_groups/g1/components",
        {"component_ids": ["c3"]},
        None,
        lambda r: r["page_access_group"]["id"] == "g1",
    ),
    (
        "statuspage.remove_page_access_group_component",
        {"page_id": "p1", "page_access_group_id": "g1", "component_id": "c1"},
        {"id": "g1"},
        "DELETE",
        f"{P}/page_access_groups/g1/components/c1",
        None,
        None,
        lambda r: r["page_access_group"]["id"] == "g1",
    ),
    (
        "statuspage.delete_user",
        {"organization_id": "org1", "user_id": "u1"},
        {"id": "u1"},
        "DELETE",
        f"{BASE}/organizations/org1/users/u1",
        None,
        None,
        lambda r: r == {"deleted": True, "user_id": "u1"},
    ),
    (
        "statuspage.get_user_permissions",
        {"organization_id": "org1", "user_id": "u1"},
        {"data": {"user_id": "u1", "pages": []}},
        "GET",
        f"{BASE}/organizations/org1/permissions/u1",
        None,
        None,
        lambda r: r["permissions"]["data"]["user_id"] == "u1",
    ),
    (
        "statuspage.update_user_permissions",
        {
            "organization_id": "org1",
            "user_id": "u1",
            "pages": {"p1": {"incident_manager": True}},
        },
        {"data": {"user_id": "u1"}},
        "PUT",
        f"{BASE}/organizations/org1/permissions/u1",
        {"pages": {"p1": {"incident_manager": True}}},
        None,
        lambda r: r["permissions"]["data"]["user_id"] == "u1",
    ),
]


class TestExtendedRoutes:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability,params,payload,method,url,body,query,check",
        ROUTES,
        ids=[r[0] for r in ROUTES],
    )
    @patch("adapter.requests.Session.request")
    def test_route(
        self, mock_request, capability, params, payload, method, url, body, query, check
    ):
        mock_request.return_value = (
            MockResponse(200, payload) if payload is not None else MockResponse(204)
        )
        result = self.adapter.execute(capability, params, CREDS)

        args, kwargs = mock_request.call_args
        assert args[0] == method
        assert args[1] == url
        assert kwargs["headers"]["Authorization"] == "OAuth test-key"
        if body is not None:
            assert kwargs["json"] == body
        if query is not None:
            assert kwargs["params"] == query
        assert check(result)

    def test_every_capability_is_routed(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            with pytest.raises(ExecutionError) as exc:
                self.adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in exc.value.message


class TestPathSegments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_ids_are_percent_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "x"})
        self.adapter.execute(
            "statuspage.get_metric", {"page_id": "p1", "metric_id": "a/b?c"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == f"{P}/metrics/a%2Fb%3Fc"

    @patch("adapter.requests.Session.request")
    def test_absolute_url_cannot_change_host(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "x"})
        self.adapter.execute(
            "statuspage.get_page", {"page_id": "https://evil.example.com"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].startswith(f"{BASE}/pages/https%3A%2F%2Fevil")

    def test_dot_segments_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.get_subscriber",
                {"page_id": "p1", "subscriber_id": ".."},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestScrubbing:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_component_automation_email_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "c1", "automation_email": "component+secret@statuspage.io"}
        )
        for cap, params in (
            ("statuspage.get_component", {"page_id": "p1", "component_id": "c1"}),
            ("statuspage.create_component", {"page_id": "p1", "name": "API"}),
            (
                "statuspage.update_component",
                {"page_id": "p1", "component_id": "c1", "name": "API"},
            ),
        ):
            result = self.adapter.execute(cap, params, CREDS)
            assert "automation_email" not in result["component"]
            assert result["component"]["id"] == "c1"

    @patch("adapter.requests.Session.request")
    def test_postmortem_preview_key_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"body": "RCA", "preview_key": "pk-secret"}
        )
        for cap, params in (
            ("statuspage.list_postmortems", {"page_id": "p1", "incident_id": "i1"}),
            (
                "statuspage.create_postmortem",
                {"page_id": "p1", "incident_id": "i1", "body_draft": "RCA"},
            ),
        ):
            result = self.adapter.execute(cap, params, CREDS)
            assert "preview_key" not in result["postmortem"]

    @patch("adapter.requests.Session.request")
    def test_metrics_provider_secrets_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "mp1",
                "type": "Datadog",
                "api_key": "dd-key",
                "api_token": "dd-token",
                "application_key": "app",
                "password": "pw",
            },
        )
        result = self.adapter.execute(
            "statuspage.create_metrics_provider",
            {"page_id": "p1", "type": "Datadog", "api_key": "dd-key", "api_token": "t"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "metrics_provider": {
                "type": "Datadog",
                "api_key": "dd-key",
                "api_token": "t",
            }
        }
        assert result["metrics_provider"] == {"id": "mp1", "type": "Datadog"}

    @patch("adapter.requests.Session.request")
    def test_create_user_password_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "u9", "email": "new@example.com", "password": "pw"}
        )
        result = self.adapter.execute(
            "statuspage.create_user",
            {"organization_id": "org1", "email": "new@example.com", "password": "pw"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == f"{BASE}/organizations/org1/users"
        assert kwargs["json"] == {
            "user": {"email": "new@example.com", "password": "pw"}
        }
        assert result["user"] == {"id": "u9", "email": "new@example.com"}

    @patch("adapter.requests.Session.request")
    def test_embedded_component_automation_email_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "i1",
                "components": [
                    {"id": "c1", "automation_email": "component+secret@statuspage.io"}
                ],
            },
        )
        for cap, params, key in (
            (
                "statuspage.get_incident",
                {"page_id": "p1", "incident_id": "i1"},
                "incident",
            ),
            (
                "statuspage.create_incident",
                {"page_id": "p1", "name": "Outage", "status": "investigating"},
                "incident",
            ),
            (
                "statuspage.update_incident",
                {"page_id": "p1", "incident_id": "i1", "status": "monitoring"},
                "incident",
            ),
            (
                "statuspage.create_scheduled_maintenance",
                {
                    "page_id": "p1",
                    "name": "Upgrade",
                    "scheduled_for": "2026-06-01T00:00:00Z",
                    "scheduled_until": "2026-06-01T02:00:00Z",
                },
                "scheduled_maintenance",
            ),
            (
                "statuspage.create_incident_template",
                {"page_id": "p1", "name": "DB", "title": "DB down", "body": "x"},
                "template",
            ),
        ):
            result = self.adapter.execute(cap, params, CREDS)
            assert result[key]["components"] == [{"id": "c1"}], cap
            assert result[key]["id"] == "i1"

    @patch("adapter.requests.Session.request")
    def test_template_list_component_automation_email_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "t1",
                    "components": [
                        {"id": "c1", "automation_email": "component+x@statuspage.io"}
                    ],
                }
            ],
        )
        result = self.adapter.execute(
            "statuspage.list_incident_templates", {"page_id": "p1"}, CREDS
        )
        assert result["templates"][0]["components"] == [{"id": "c1"}]


class TestExtendedValidation:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("statuspage.update_page", {"page_id": "p1"}),
            ("statuspage.update_status_embed_config", {"page_id": "p1"}),
            (
                "statuspage.update_incident_update",
                {"page_id": "p1", "incident_id": "i1", "incident_update_id": "u1"},
            ),
            ("statuspage.update_metric", {"page_id": "p1", "metric_id": "m1"}),
            (
                "statuspage.update_metrics_provider",
                {"page_id": "p1", "metrics_provider_id": "mp1"},
            ),
            (
                "statuspage.update_page_access_user",
                {"page_id": "p1", "page_access_user_id": "pau1"},
            ),
            (
                "statuspage.update_page_access_group",
                {"page_id": "p1", "page_access_group_id": "g1"},
            ),
            ("statuspage.create_subscriber", {"page_id": "p1"}),
            (
                "statuspage.create_incident_subscriber",
                {"page_id": "p1", "incident_id": "i1"},
            ),
            ("statuspage.update_subscriber", {"page_id": "p1", "subscriber_id": "s1"}),
            ("statuspage.reactivate_subscribers", {"page_id": "p1", "subscribers": []}),
            (
                "statuspage.unsubscribe_subscribers",
                {"page_id": "p1", "subscribers": "some"},
            ),
            ("statuspage.add_metrics_data", {"page_id": "p1", "data": {}}),
            (
                "statuspage.add_component_page_access_users",
                {"page_id": "p1", "component_id": "c1", "page_access_user_ids": []},
            ),
            (
                "statuspage.add_page_access_user_components",
                {"page_id": "p1", "page_access_user_id": "pau1", "component_ids": []},
            ),
            (
                "statuspage.replace_page_access_group_components",
                {"page_id": "p1", "page_access_group_id": "g1"},
            ),
            (
                "statuspage.update_user_permissions",
                {"organization_id": "org1", "user_id": "u1", "pages": {}},
            ),
            ("statuspage.create_component_group", {"page_id": "p1", "name": "Core"}),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_rejects_without_calling_api(self, mock_request, capability, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_upstream_not_found_maps(self, mock_request):
        mock_request.return_value = MockResponse(
            404, {"error": "not found"}, text="not found"
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "statuspage.get_page_access_group",
                {"page_id": "p1", "page_access_group_id": "missing"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


class TestExistingAdditiveParams:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_subscribers_search_and_sort(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "s1", "email": "a@example.com", "purge_at": None}]
        )
        result = self.adapter.execute(
            "statuspage.list_subscribers",
            {
                "page_id": "p1",
                "q": "example.com",
                "page": 0,
                "sort_field": "created_at",
                "sort_direction": "desc",
                "state": "all",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {
            "limit": 100,
            "state": "all",
            "q": "example.com",
            "sort_field": "created_at",
            "sort_direction": "desc",
            "page": 0,
        }
        assert result["subscribers"][0]["id"] == "s1"

    @patch("adapter.requests.Session.request")
    def test_unresolved_incidents_paging_only_when_given(self, mock_request):
        mock_request.return_value = MockResponse(200, [])
        self.adapter.execute(
            "statuspage.list_unresolved_incidents", {"page_id": "p1"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {}
        self.adapter.execute(
            "statuspage.list_unresolved_incidents",
            {"page_id": "p1", "page": 3, "per_page": 500},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"page": 3, "per_page": 100}

    @patch("adapter.requests.Session.request")
    def test_update_incident_new_fields(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        self.adapter.execute(
            "statuspage.update_incident",
            {
                "page_id": "p1",
                "incident_id": "i1",
                "name": "Renamed",
                "component_ids": ["c1"],
                "metadata": {"jira": {"key": "OPS-1"}},
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "incident": {
                "name": "Renamed",
                "component_ids": ["c1"],
                "metadata": {"jira": {"key": "OPS-1"}},
            }
        }

    @patch("adapter.requests.Session.request")
    def test_update_maintenance_to_in_progress(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "m1", "status": "in_progress"}
        )
        result = self.adapter.execute(
            "statuspage.update_incident",
            {
                "page_id": "p1",
                "incident_id": "m1",
                "status": "in_progress",
                "impact_override": "maintenance",
                "scheduled_until": "2026-06-01T03:00:00Z",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert args[1] == f"{P}/incidents/m1"
        assert kwargs["json"] == {
            "incident": {
                "status": "in_progress",
                "impact_override": "maintenance",
                "scheduled_until": "2026-06-01T03:00:00Z",
            }
        }
        assert result["incident"]["status"] == "in_progress"

    @patch("adapter.requests.Session.request")
    def test_list_scheduled_maintenances_paging(self, mock_request):
        mock_request.return_value = MockResponse(200, [])
        cases = (
            ({}, {}),
            ({"page": 2, "per_page": 50}, {"page": 2, "per_page": 50}),
            ({"limit": 10}, {"per_page": 10}),
            ({"limit": 10, "per_page": 30}, {"per_page": 30}),
        )
        for extra, expected in cases:
            self.adapter.execute(
                "statuspage.list_scheduled_maintenances",
                {"page_id": "p1", **extra},
                CREDS,
            )
            args, kwargs = mock_request.call_args
            assert args[1] == f"{P}/incidents/scheduled"
            assert kwargs["params"] == expected

    @patch("adapter.requests.Session.request")
    def test_create_maintenance_auto_transition(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "m1"})
        self.adapter.execute(
            "statuspage.create_scheduled_maintenance",
            {
                "page_id": "p1",
                "name": "Upgrade",
                "scheduled_for": "2026-06-01T00:00:00Z",
                "scheduled_until": "2026-06-01T02:00:00Z",
                "auto_transition_to_maintenance_state": True,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert (
            kwargs["json"]["incident"]["auto_transition_to_maintenance_state"] is True
        )

    @patch("adapter.requests.Session.request")
    def test_list_component_groups_and_metrics_paging(self, mock_request):
        mock_request.return_value = MockResponse(200, [])
        for cap in (
            "statuspage.list_component_groups",
            "statuspage.list_metrics",
            "statuspage.list_incident_templates",
        ):
            self.adapter.execute(cap, {"page_id": "p1", "page": 2}, CREDS)
            _, kwargs = mock_request.call_args
            assert kwargs["params"] == {"page": 2}


def test_write_capabilities_are_marked_destructive():
    from capabilities import CAPABILITIES

    write_verbs = (
        "create_",
        "update_",
        "delete_",
        "add_",
        "remove_",
        "replace_",
        "publish_",
        "revert_",
        "reset_",
        "resend_",
        "reactivate_",
        "unsubscribe_",
    )
    for cap in CAPABILITIES:
        verb = cap["capability_id"].split(".", 1)[1]
        assert (cap.get("destructive") is True) == verb.startswith(write_verbs), cap[
            "capability_id"
        ]


def _cap_schema(capability_id):
    from capabilities import CAPABILITIES

    return next(
        c["parameter_schema"]
        for c in CAPABILITIES
        if c["capability_id"] == capability_id
    )


def test_update_incident_accepts_maintenance_statuses():
    props = _cap_schema("statuspage.update_incident")["properties"]
    for status in ("scheduled", "in_progress", "verifying", "completed"):
        assert status in props["status"]["enum"]
    assert "maintenance" in props["impact_override"]["enum"]


@pytest.mark.parametrize(
    "capability_id,state",
    [
        ("statuspage.reactivate_subscribers", "quarantined"),
        ("statuspage.resend_subscriber_confirmations", "unconfirmed"),
    ],
)
def test_bulk_subscriber_picker_lists_matching_state(capability_id, state):
    ids = _cap_schema(capability_id)["properties"]["subscribers"]["oneOf"][0]
    assert ids["items"]["x-enum-from-args"]["state"] == state
    assert ids["items"]["x-enum-depends-on"] == ["page_id"]


def test_unsubscribe_subscribers_caps_ids_at_100():
    ids = _cap_schema("statuspage.unsubscribe_subscribers")["properties"][
        "subscribers"
    ]["oneOf"][0]
    assert ids["maxItems"] == 100


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_lists_pages_once(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "p1"}])
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "statuspage.list_pages"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[:2] == ("GET", "https://api.statuspage.io/v1/pages")

    @patch("adapter.requests.Session.request")
    def test_verify_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401)
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1


def test_verify_probe_is_declared_and_not_destructive():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    assert "statuspage.list_pages" in by_id
    assert not by_id["statuspage.list_pages"].get("destructive")
