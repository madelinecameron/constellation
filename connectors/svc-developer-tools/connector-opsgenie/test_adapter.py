"""Tests for the OpsGenie adapter. Uses unittest.mock to mock the requests library."""

import pytest
from unittest.mock import patch
from adapter import OpsGenieAdapter
from clawband_connector import (
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    BAD_REQUEST,
    NOT_FOUND,
)


CREDS = {"api_key": "test-genie-key"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.text = text
        self.content = b"content" if json_data else b""
        self.headers = headers or {}

    def json(self):
        return self._json


def _make_adapter() -> OpsGenieAdapter:
    a = OpsGenieAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


def og_response(data):
    """Build a standard OpsGenie API response."""
    return {"data": data, "took": 0.01, "requestId": "req-123"}


def og_async_response():
    """Build a standard OpsGenie async (202) response."""
    return {"result": "Request will be processed", "took": 0.01, "requestId": "req-456"}


# --- Identity / Verify ---


class TestGetAccount:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_account(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {"name": "acme", "plan": {"name": "essentials"}, "userCount": 12}
            ),
        )

        result = self.adapter.execute("opsgenie.get_account", {}, CREDS)

        assert result["account"]["name"] == "acme"
        assert result["account"]["user_count"] == 12
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/account")
        assert kwargs["headers"]["Authorization"] == "GenieKey test-genie-key"

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.get_account", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_runs_get_account_once(self, mock_request):
        mock_request.return_value = MockResponse(200, og_response({"name": "acme"}))

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "opsgenie.get_account"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.opsgenie.com/v2/account"

    @patch("adapter.requests.Session.request")
    def test_verify_401_does_not_fall_back(self, mock_request):
        mock_request.return_value = MockResponse(401)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "opsgenie.get_account"
        )
        assert not cap.get("destructive")


# --- Alerts ---


class TestListAlerts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_alerts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "id": "alert-1",
                        "tinyId": "1",
                        "message": "CPU high",
                        "status": "open",
                        "priority": "P1",
                        "acknowledged": False,
                        "createdAt": "2026-01-01T00:00:00Z",
                        "updatedAt": "2026-01-01T01:00:00Z",
                        "source": "monitoring",
                        "tags": ["infra"],
                    },
                ]
            ),
        )

        result = self.adapter.execute("opsgenie.alerts.list", {}, CREDS)

        assert len(result["alerts"]) == 1
        assert result["alerts"][0]["message"] == "CPU high"
        assert result["alerts"][0]["priority"] == "P1"
        assert result["alerts"][0]["tags"] == ["infra"]

    @patch("adapter.requests.Session.request")
    def test_passes_query_params(self, mock_request):
        mock_request.return_value = MockResponse(200, og_response([]))

        self.adapter.execute(
            "opsgenie.alerts.list",
            {
                "query": "status=open",
                "limit": 50,
                "sort": "createdAt",
                "order": "asc",
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["query"] == "status=open"
        assert kwargs["params"]["limit"] == 50


class TestGetAlert:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_alert_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "id": "alert-1",
                    "tinyId": "1",
                    "message": "CPU high",
                    "description": "CPU usage above 90%",
                    "status": "open",
                    "priority": "P1",
                    "acknowledged": False,
                    "createdAt": "2026-01-01T00:00:00Z",
                    "updatedAt": "2026-01-01T01:00:00Z",
                    "source": "monitoring",
                    "tags": ["infra"],
                    "responders": [],
                    "actions": [],
                }
            ),
        )

        result = self.adapter.execute(
            "opsgenie.alerts.get", {"alert_id": "alert-1"}, CREDS
        )

        assert result["alert"]["id"] == "alert-1"
        assert result["alert"]["description"] == "CPU usage above 90%"

    def test_missing_alert_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.alerts.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateAlert:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_alert(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.alerts.create",
            {
                "message": "Disk space low",
                "priority": "P2",
                "tags": ["disk", "infra"],
            },
            CREDS,
        )

        assert "requestId" in result

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["message"] == "Disk space low"
        assert body["priority"] == "P2"
        assert body["tags"] == ["disk", "infra"]

    def test_missing_message(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.alerts.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAcknowledgeAlert:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_acknowledges_alert(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.alerts.acknowledge",
            {
                "alert_id": "alert-1",
                "note": "Looking into it",
            },
            CREDS,
        )

        assert "requestId" in result

    def test_missing_alert_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.alerts.acknowledge", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCloseAlert:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_closes_alert(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.alerts.close",
            {
                "alert_id": "alert-1",
                "note": "Resolved",
            },
            CREDS,
        )

        assert "requestId" in result

    def test_missing_alert_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.alerts.close", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAddNoteToAlert:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_adds_note(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.alerts.add_note",
            {
                "alert_id": "alert-1",
                "note": "Escalating to team lead",
            },
            CREDS,
        )

        assert "requestId" in result

    def test_missing_note(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.alerts.add_note", {"alert_id": "alert-1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Incidents ---


class TestListIncidents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_incidents(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "id": "inc-1",
                        "tinyId": "1",
                        "message": "Service outage",
                        "status": "open",
                        "priority": "P1",
                        "createdAt": "2026-01-01T00:00:00Z",
                        "updatedAt": "2026-01-01T01:00:00Z",
                        "tags": ["outage"],
                    },
                ]
            ),
        )

        result = self.adapter.execute("opsgenie.incidents.list", {}, CREDS)

        assert len(result["incidents"]) == 1
        assert result["incidents"][0]["message"] == "Service outage"


class TestGetIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_incident_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "id": "inc-1",
                    "tinyId": "1",
                    "message": "Service outage",
                    "description": "Full outage of prod",
                    "status": "open",
                    "priority": "P1",
                    "createdAt": "2026-01-01T00:00:00Z",
                    "updatedAt": "2026-01-01T01:00:00Z",
                    "tags": ["outage"],
                    "responders": [],
                    "impactedServices": [],
                }
            ),
        )

        result = self.adapter.execute(
            "opsgenie.incidents.get", {"incident_id": "inc-1"}, CREDS
        )

        assert result["incident"]["id"] == "inc-1"

    def test_missing_incident_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.incidents.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_incident(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.incidents.create",
            {
                "message": "Database down",
                "service_id": "svc-123",
                "priority": "P1",
            },
            CREDS,
        )

        assert "requestId" in result

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["message"] == "Database down"
        assert body["serviceId"] == "svc-123"

    def test_missing_message(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.incidents.create", {"service_id": "svc-1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_service_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.incidents.create", {"message": "Down"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCloseIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_closes_incident(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.incidents.close",
            {
                "incident_id": "inc-1",
                "note": "Resolved",
            },
            CREDS,
        )

        assert "requestId" in result

    def test_missing_incident_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.incidents.close", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Schedules ---


class TestListSchedules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_schedules(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "id": "sched-1",
                        "name": "Primary On-Call",
                        "description": "Primary rotation",
                        "enabled": True,
                        "ownerTeam": {"name": "Platform"},
                    },
                ]
            ),
        )

        result = self.adapter.execute("opsgenie.schedules.list", {}, CREDS)

        assert len(result["schedules"]) == 1
        assert result["schedules"][0]["name"] == "Primary On-Call"
        assert result["schedules"][0]["owner_team"] == "Platform"


class TestGetOnCall:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_on_call(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "parent": {"id": "sched-1", "name": "Primary On-Call"},
                    "onCallRecipients": ["user@example.com"],
                }
            ),
        )

        result = self.adapter.execute(
            "opsgenie.schedules.get_on_call",
            {
                "schedule_id": "sched-1",
            },
            CREDS,
        )

        assert result["on_call"]["on_call_recipients"] == ["user@example.com"]

    def test_missing_schedule_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.get_on_call", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Heartbeats ---


class TestListHeartbeats:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_heartbeats(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": {
                    "heartbeats": [
                        {
                            "name": "cron-job-1",
                            "description": "Nightly backup",
                            "interval": 10,
                            "intervalUnit": "minutes",
                            "enabled": True,
                            "expired": False,
                        },
                    ]
                }
            },
        )

        result = self.adapter.execute("opsgenie.heartbeats.list", {}, CREDS)

        assert len(result["heartbeats"]) == 1
        assert result["heartbeats"][0]["name"] == "cron-job-1"
        assert result["heartbeats"][0]["interval"] == 10


class TestGetHeartbeat:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_heartbeat(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "name": "cron-job-1",
                    "description": "Nightly backup",
                    "interval": 10,
                    "intervalUnit": "minutes",
                    "enabled": True,
                    "expired": False,
                }
            ),
        )

        result = self.adapter.execute(
            "opsgenie.heartbeats.get",
            {
                "heartbeat_name": "cron-job-1",
            },
            CREDS,
        )

        assert result["heartbeat"]["name"] == "cron-job-1"

    def test_missing_heartbeat_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.heartbeats.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateHeartbeat:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_heartbeat(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "name": "my-cron",
                    "description": "Test",
                    "interval": 5,
                    "intervalUnit": "minutes",
                    "enabled": True,
                }
            ),
        )

        result = self.adapter.execute(
            "opsgenie.heartbeats.create",
            {
                "name": "my-cron",
                "interval": 5,
                "interval_unit": "minutes",
            },
            CREDS,
        )

        assert result["heartbeat"]["name"] == "my-cron"

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["name"] == "my-cron"
        assert body["interval"] == 5
        assert body["intervalUnit"] == "minutes"

    def test_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.heartbeats.create",
                {
                    "interval": 5,
                    "interval_unit": "minutes",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_interval(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.heartbeats.create",
                {
                    "name": "test",
                    "interval_unit": "minutes",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestPingHeartbeat:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_pings_heartbeat(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.heartbeats.ping",
            {
                "heartbeat_name": "cron-job-1",
            },
            CREDS,
        )

        assert result["pinged"] is True
        assert result["heartbeat_name"] == "cron-job-1"

    def test_missing_heartbeat_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.heartbeats.ping", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Error Handling ---


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.list", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_422_raises_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(422, {"message": "Validation failed"})

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.schedules.list", {}, CREDS)
        assert exc.value.retryable is True


# --- Teams ---


class TestTeams:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_teams(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {"id": "T1", "name": "Platform", "description": "core infra"},
                ]
            ),
        )
        result = self.adapter.execute("opsgenie.teams.list", {}, CREDS)
        assert result["teams"][0]["name"] == "Platform"

    @patch("adapter.requests.Session.request")
    def test_get_team(self, mock_request):
        mock_request.return_value = MockResponse(
            200, og_response({"id": "T1", "name": "Platform", "members": []})
        )
        result = self.adapter.execute("opsgenie.teams.get", {"team_id": "T1"}, CREDS)
        assert result["team"]["id"] == "T1"

    def test_get_team_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.teams.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_team_members(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "id": "T1",
                    "name": "Platform",
                    "members": [
                        {
                            "user": {"id": "U1", "username": "alice@x"},
                            "role": "admin",
                        }
                    ],
                }
            ),
        )
        result = self.adapter.execute(
            "opsgenie.teams.list_members", {"team_id": "T1"}, CREDS
        )
        assert result["members"][0]["username"] == "alice@x"
        assert result["members"][0]["role"] == "admin"


# --- Users ---


class TestUsersOG:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_users(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "id": "U1",
                        "username": "alice@x",
                        "fullName": "Alice",
                        "role": {"name": "admin"},
                        "timeZone": "UTC",
                        "verified": True,
                    }
                ]
            ),
        )
        result = self.adapter.execute("opsgenie.users.list", {"query": "ali"}, CREDS)
        assert result["users"][0]["username"] == "alice@x"
        assert result["users"][0]["role"] == "admin"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["query"] == "ali"

    @patch("adapter.requests.Session.request")
    def test_get_user(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "id": "U1",
                    "username": "alice@x",
                    "fullName": "Alice",
                    "role": {"name": "user"},
                }
            ),
        )
        result = self.adapter.execute("opsgenie.users.get", {"user_id": "U1"}, CREDS)
        assert result["user"]["id"] == "U1"

    def test_get_user_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.users.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Escalations ---


class TestEscalations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_escalations(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "id": "E1",
                        "name": "Primary",
                        "description": "default",
                        "ownerTeam": {"name": "Platform"},
                        "rules": [{"condition": "if-not-acked"}],
                    }
                ]
            ),
        )
        result = self.adapter.execute("opsgenie.escalations.list", {}, CREDS)
        assert result["escalations"][0]["owner_team"] == "Platform"
        assert result["escalations"][0]["rule_count"] == 1

    @patch("adapter.requests.Session.request")
    def test_get_escalation(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                {
                    "id": "E1",
                    "name": "Primary",
                    "ownerTeam": {"name": "Platform"},
                    "rules": [],
                }
            ),
        )
        result = self.adapter.execute(
            "opsgenie.escalations.get", {"escalation_id": "E1"}, CREDS
        )
        assert result["escalation"]["id"] == "E1"


# --- Alerts extras ---


class TestAlertsExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_snooze_alert(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())
        result = self.adapter.execute(
            "opsgenie.alerts.snooze",
            {
                "alert_id": "A1",
                "end_time": "2026-01-01T01:00:00Z",
            },
            CREDS,
        )
        assert result["requestId"] == "req-456"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/alerts/A1/snooze")
        assert kwargs["json"]["endTime"] == "2026-01-01T01:00:00Z"

    def test_snooze_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.alerts.snooze",
                {"alert_id": "A1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_assign_alert_by_username(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())
        self.adapter.execute(
            "opsgenie.alerts.assign",
            {"alert_id": "A1", "owner": "alice@x"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["owner"] == {"username": "alice@x"}

    @patch("adapter.requests.Session.request")
    def test_assign_alert_by_uuid(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())
        uuid_val = "11111111-2222-3333-4444-555555555555"
        self.adapter.execute(
            "opsgenie.alerts.assign",
            {"alert_id": "A1", "owner": uuid_val},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["owner"] == {"id": uuid_val}

    @patch("adapter.requests.Session.request")
    def test_add_responder(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())
        responder = {"type": "team", "name": "Platform"}
        self.adapter.execute(
            "opsgenie.alerts.add_responder",
            {"alert_id": "A1", "responder": responder},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/alerts/A1/responders")
        assert kwargs["json"]["responder"] == responder

    def test_add_responder_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "opsgenie.alerts.add_responder",
                {"alert_id": "A1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_logs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "log": "Acknowledged",
                        "type": "ack",
                        "owner": "alice",
                        "createdAt": "2026-01-01T00:00:00Z",
                        "offset": "abc",
                    }
                ]
            ),
        )
        result = self.adapter.execute(
            "opsgenie.alerts.list_logs", {"alert_id": "A1"}, CREDS
        )
        assert result["logs"][0]["type"] == "ack"

    @patch("adapter.requests.Session.request")
    def test_list_notes(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            og_response(
                [
                    {
                        "note": "looking",
                        "owner": "alice",
                        "createdAt": "2026-01-01T00:00:00Z",
                        "offset": "abc",
                    }
                ]
            ),
        )
        result = self.adapter.execute(
            "opsgenie.alerts.list_notes", {"alert_id": "A1"}, CREDS
        )
        assert result["notes"][0]["note"] == "looking"


# --- Declarative operations ---

ROUTES = [
    ("opsgenie.alerts.delete", {"alert_id": "alert1"}, "DELETE", "/v2/alerts/alert1"),
    (
        "opsgenie.alerts.get_request_status",
        {"request_id": "request1"},
        "GET",
        "/v2/alerts/requests/request1",
    ),
    (
        "opsgenie.alerts.unacknowledge",
        {"alert_id": "alert1"},
        "POST",
        "/v2/alerts/alert1/unacknowledge",
    ),
    (
        "opsgenie.alerts.escalate",
        {"alert_id": "alert1", "escalation_id": "escalation1"},
        "POST",
        "/v2/alerts/alert1/escalate",
    ),
    (
        "opsgenie.alerts.add_team",
        {"alert_id": "alert1", "team_id": "team1"},
        "POST",
        "/v2/alerts/alert1/teams",
    ),
    (
        "opsgenie.alerts.add_tags",
        {"alert_id": "alert1", "tags": ["a"]},
        "POST",
        "/v2/alerts/alert1/tags",
    ),
    (
        "opsgenie.alerts.remove_tags",
        {"alert_id": "alert1", "tags": ["a"]},
        "DELETE",
        "/v2/alerts/alert1/tags",
    ),
    (
        "opsgenie.alerts.add_details",
        {"alert_id": "alert1", "details": {"k": "v"}},
        "POST",
        "/v2/alerts/alert1/details",
    ),
    (
        "opsgenie.alerts.remove_details",
        {"alert_id": "alert1", "keys": ["a"]},
        "DELETE",
        "/v2/alerts/alert1/details",
    ),
    (
        "opsgenie.alerts.update_priority",
        {"alert_id": "alert1", "priority": "P1"},
        "PUT",
        "/v2/alerts/alert1/priority",
    ),
    (
        "opsgenie.alerts.update_message",
        {"alert_id": "alert1", "message": "v"},
        "PUT",
        "/v2/alerts/alert1/message",
    ),
    (
        "opsgenie.alerts.update_description",
        {"alert_id": "alert1", "description": "v"},
        "PUT",
        "/v2/alerts/alert1/description",
    ),
    (
        "opsgenie.alerts.execute_action",
        {"alert_id": "alert1", "action": "action1"},
        "POST",
        "/v2/alerts/alert1/actions/action1",
    ),
    (
        "opsgenie.alerts.list_recipients",
        {"alert_id": "alert1"},
        "GET",
        "/v2/alerts/alert1/recipients",
    ),
    (
        "opsgenie.alerts.list_attachments",
        {"alert_id": "alert1"},
        "GET",
        "/v2/alerts/alert1/attachments",
    ),
    (
        "opsgenie.alerts.get_attachment",
        {"alert_id": "alert1", "attachment_id": "attachment1"},
        "GET",
        "/v2/alerts/alert1/attachments/attachment1",
    ),
    (
        "opsgenie.alerts.delete_attachment",
        {"alert_id": "alert1", "attachment_id": "attachment1"},
        "DELETE",
        "/v2/alerts/alert1/attachments/attachment1",
    ),
    ("opsgenie.alerts.list_saved_searches", {}, "GET", "/v2/alerts/saved-searches"),
    (
        "opsgenie.alerts.get_saved_search",
        {"search_id": "search1"},
        "GET",
        "/v2/alerts/saved-searches/search1",
    ),
    (
        "opsgenie.alerts.create_saved_search",
        {"name": "v", "query": "v", "owner": "v"},
        "POST",
        "/v2/alerts/saved-searches",
    ),
    (
        "opsgenie.alerts.update_saved_search",
        {"search_id": "search1"},
        "PATCH",
        "/v2/alerts/saved-searches/search1",
    ),
    (
        "opsgenie.alerts.delete_saved_search",
        {"search_id": "search1"},
        "DELETE",
        "/v2/alerts/saved-searches/search1",
    ),
    (
        "opsgenie.incidents.delete",
        {"incident_id": "incident1"},
        "DELETE",
        "/v1/incidents/incident1",
    ),
    (
        "opsgenie.incidents.get_request_status",
        {"request_id": "request1"},
        "GET",
        "/v1/incidents/requests/request1",
    ),
    (
        "opsgenie.incidents.list_associated_alerts",
        {"incident_id": "incident1"},
        "GET",
        "/v1/incidents/incident1/associated-alert-ids",
    ),
    (
        "opsgenie.incidents.list_responder_alerts",
        {"incident_id": "incident1"},
        "GET",
        "/v1/incidents/incident1/responder-alert-ids",
    ),
    (
        "opsgenie.incidents.resolve",
        {"incident_id": "incident1"},
        "POST",
        "/v1/incidents/incident1/resolve",
    ),
    (
        "opsgenie.incidents.reopen",
        {"incident_id": "incident1"},
        "POST",
        "/v1/incidents/incident1/reopen",
    ),
    (
        "opsgenie.incidents.add_note",
        {"incident_id": "incident1", "note": "v"},
        "POST",
        "/v1/incidents/incident1/notes",
    ),
    (
        "opsgenie.incidents.list_notes",
        {"incident_id": "incident1"},
        "GET",
        "/v1/incidents/incident1/notes",
    ),
    (
        "opsgenie.incidents.list_logs",
        {"incident_id": "incident1"},
        "GET",
        "/v1/incidents/incident1/logs",
    ),
    (
        "opsgenie.incidents.add_responder",
        {"incident_id": "incident1", "responders": ["a"]},
        "POST",
        "/v1/incidents/incident1/responders",
    ),
    (
        "opsgenie.incidents.add_tags",
        {"incident_id": "incident1", "tags": ["a"]},
        "POST",
        "/v1/incidents/incident1/tags",
    ),
    (
        "opsgenie.incidents.remove_tags",
        {"incident_id": "incident1", "tags": ["a"]},
        "DELETE",
        "/v1/incidents/incident1/tags",
    ),
    (
        "opsgenie.incidents.add_details",
        {"incident_id": "incident1", "details": {"k": "v"}},
        "POST",
        "/v1/incidents/incident1/details",
    ),
    (
        "opsgenie.incidents.remove_details",
        {"incident_id": "incident1", "keys": ["a"]},
        "DELETE",
        "/v1/incidents/incident1/details",
    ),
    (
        "opsgenie.incidents.update_priority",
        {"incident_id": "incident1", "priority": "P1"},
        "PUT",
        "/v1/incidents/incident1/priority",
    ),
    (
        "opsgenie.incidents.update_message",
        {"incident_id": "incident1", "message": "v"},
        "POST",
        "/v1/incidents/incident1/message",
    ),
    (
        "opsgenie.incidents.update_description",
        {"incident_id": "incident1", "description": "v"},
        "PUT",
        "/v1/incidents/incident1/description",
    ),
    (
        "opsgenie.heartbeats.update",
        {"heartbeat_name": "heartbeatname1"},
        "PATCH",
        "/v2/heartbeats/heartbeatname1",
    ),
    (
        "opsgenie.heartbeats.delete",
        {"heartbeat_name": "heartbeatname1"},
        "DELETE",
        "/v2/heartbeats/heartbeatname1",
    ),
    (
        "opsgenie.heartbeats.enable",
        {"heartbeat_name": "heartbeatname1"},
        "POST",
        "/v2/heartbeats/heartbeatname1/enable",
    ),
    (
        "opsgenie.heartbeats.disable",
        {"heartbeat_name": "heartbeatname1"},
        "POST",
        "/v2/heartbeats/heartbeatname1/disable",
    ),
    ("opsgenie.teams.create", {"name": "v"}, "POST", "/v2/teams"),
    ("opsgenie.teams.update", {"team_id": "team1"}, "PATCH", "/v2/teams/team1"),
    ("opsgenie.teams.delete", {"team_id": "team1"}, "DELETE", "/v2/teams/team1"),
    ("opsgenie.teams.list_logs", {"team_id": "team1"}, "GET", "/v2/teams/team1/logs"),
    (
        "opsgenie.teams.add_member",
        {"team_id": "team1", "user_id": "user1"},
        "POST",
        "/v2/teams/team1/members",
    ),
    (
        "opsgenie.teams.remove_member",
        {"team_id": "team1", "member_id": "member1"},
        "DELETE",
        "/v2/teams/team1/members/member1",
    ),
    ("opsgenie.teams.list_roles", {"team_id": "team1"}, "GET", "/v2/teams/team1/roles"),
    (
        "opsgenie.teams.get_role",
        {"team_id": "team1", "role_id": "role1"},
        "GET",
        "/v2/teams/team1/roles/role1",
    ),
    (
        "opsgenie.teams.create_role",
        {"team_id": "team1", "name": "v", "rights": ["a"]},
        "POST",
        "/v2/teams/team1/roles",
    ),
    (
        "opsgenie.teams.update_role",
        {"team_id": "team1", "role_id": "role1"},
        "PATCH",
        "/v2/teams/team1/roles/role1",
    ),
    (
        "opsgenie.teams.delete_role",
        {"team_id": "team1", "role_id": "role1"},
        "DELETE",
        "/v2/teams/team1/roles/role1",
    ),
    (
        "opsgenie.teams.list_routing_rules",
        {"team_id": "team1"},
        "GET",
        "/v2/teams/team1/routing-rules",
    ),
    (
        "opsgenie.teams.get_routing_rule",
        {"team_id": "team1", "rule_id": "rule1"},
        "GET",
        "/v2/teams/team1/routing-rules/rule1",
    ),
    (
        "opsgenie.teams.create_routing_rule",
        {"team_id": "team1", "notify": {"k": "v"}},
        "POST",
        "/v2/teams/team1/routing-rules",
    ),
    (
        "opsgenie.teams.update_routing_rule",
        {"team_id": "team1", "rule_id": "rule1"},
        "PATCH",
        "/v2/teams/team1/routing-rules/rule1",
    ),
    (
        "opsgenie.teams.delete_routing_rule",
        {"team_id": "team1", "rule_id": "rule1"},
        "DELETE",
        "/v2/teams/team1/routing-rules/rule1",
    ),
    (
        "opsgenie.teams.change_routing_rule_order",
        {"team_id": "team1", "rule_id": "rule1", "order": 2},
        "POST",
        "/v2/teams/team1/routing-rules/rule1/change-order",
    ),
    (
        "opsgenie.users.create",
        {"username": "v", "full_name": "v", "role": "v"},
        "POST",
        "/v2/users",
    ),
    ("opsgenie.users.update", {"user_id": "user1"}, "PATCH", "/v2/users/user1"),
    ("opsgenie.users.delete", {"user_id": "user1"}, "DELETE", "/v2/users/user1"),
    (
        "opsgenie.users.list_escalations",
        {"user_id": "user1"},
        "GET",
        "/v2/users/user1/escalations",
    ),
    ("opsgenie.users.list_teams", {"user_id": "user1"}, "GET", "/v2/users/user1/teams"),
    (
        "opsgenie.users.list_forwarding_rules",
        {"user_id": "user1"},
        "GET",
        "/v2/users/user1/forwarding-rules",
    ),
    (
        "opsgenie.users.list_schedules",
        {"user_id": "user1"},
        "GET",
        "/v2/users/user1/schedules",
    ),
    (
        "opsgenie.users.list_contacts",
        {"user_id": "user1"},
        "GET",
        "/v2/users/user1/contacts",
    ),
    (
        "opsgenie.users.get_contact",
        {"user_id": "user1", "contact_id": "contact1"},
        "GET",
        "/v2/users/user1/contacts/contact1",
    ),
    (
        "opsgenie.users.create_contact",
        {"user_id": "user1", "method": "email", "to": "v"},
        "POST",
        "/v2/users/user1/contacts",
    ),
    (
        "opsgenie.users.update_contact",
        {"user_id": "user1", "contact_id": "contact1", "to": "v"},
        "PATCH",
        "/v2/users/user1/contacts/contact1",
    ),
    (
        "opsgenie.users.delete_contact",
        {"user_id": "user1", "contact_id": "contact1"},
        "DELETE",
        "/v2/users/user1/contacts/contact1",
    ),
    (
        "opsgenie.users.enable_contact",
        {"user_id": "user1", "contact_id": "contact1"},
        "POST",
        "/v2/users/user1/contacts/contact1/enable",
    ),
    (
        "opsgenie.users.disable_contact",
        {"user_id": "user1", "contact_id": "contact1"},
        "POST",
        "/v2/users/user1/contacts/contact1/disable",
    ),
    (
        "opsgenie.users.list_notification_rules",
        {"user_id": "user1"},
        "GET",
        "/v2/users/user1/notification-rules",
    ),
    (
        "opsgenie.users.get_notification_rule",
        {"user_id": "user1", "rule_id": "rule1"},
        "GET",
        "/v2/users/user1/notification-rules/rule1",
    ),
    (
        "opsgenie.users.create_notification_rule",
        {
            "user_id": "user1",
            "name": "v",
            "action_type": "create-alert",
            "enabled": True,
        },
        "POST",
        "/v2/users/user1/notification-rules",
    ),
    (
        "opsgenie.users.update_notification_rule",
        {"user_id": "user1", "rule_id": "rule1"},
        "PATCH",
        "/v2/users/user1/notification-rules/rule1",
    ),
    (
        "opsgenie.users.delete_notification_rule",
        {"user_id": "user1", "rule_id": "rule1"},
        "DELETE",
        "/v2/users/user1/notification-rules/rule1",
    ),
    (
        "opsgenie.users.enable_notification_rule",
        {"user_id": "user1", "rule_id": "rule1"},
        "POST",
        "/v2/users/user1/notification-rules/rule1/enable",
    ),
    (
        "opsgenie.users.disable_notification_rule",
        {"user_id": "user1", "rule_id": "rule1"},
        "POST",
        "/v2/users/user1/notification-rules/rule1/disable",
    ),
    (
        "opsgenie.users.change_notification_rule_order",
        {"user_id": "user1", "rule_id": "rule1", "order": 2},
        "PATCH",
        "/v2/users/user1/notification-rules/rule1",
    ),
    ("opsgenie.roles.list", {}, "GET", "/v2/roles"),
    ("opsgenie.roles.get", {"role_id": "role1"}, "GET", "/v2/roles/role1"),
    ("opsgenie.roles.create", {"name": "v"}, "POST", "/v2/roles"),
    ("opsgenie.roles.update", {"role_id": "role1"}, "PUT", "/v2/roles/role1"),
    ("opsgenie.roles.delete", {"role_id": "role1"}, "DELETE", "/v2/roles/role1"),
    (
        "opsgenie.schedules.get",
        {"schedule_id": "schedule1"},
        "GET",
        "/v2/schedules/schedule1",
    ),
    ("opsgenie.schedules.create", {"name": "v"}, "POST", "/v2/schedules"),
    (
        "opsgenie.schedules.update",
        {"schedule_id": "schedule1"},
        "PATCH",
        "/v2/schedules/schedule1",
    ),
    (
        "opsgenie.schedules.delete",
        {"schedule_id": "schedule1"},
        "DELETE",
        "/v2/schedules/schedule1",
    ),
    (
        "opsgenie.schedules.get_timeline",
        {"schedule_id": "schedule1"},
        "GET",
        "/v2/schedules/schedule1/timeline",
    ),
    ("opsgenie.schedules.list_on_calls", {}, "GET", "/v2/schedules/on-calls"),
    (
        "opsgenie.schedules.get_next_on_calls",
        {"schedule_id": "schedule1"},
        "GET",
        "/v2/schedules/schedule1/next-on-calls",
    ),
    (
        "opsgenie.schedules.list_rotations",
        {"schedule_id": "schedule1"},
        "GET",
        "/v2/schedules/schedule1/rotations",
    ),
    (
        "opsgenie.schedules.get_rotation",
        {"schedule_id": "schedule1", "rotation_id": "rotation1"},
        "GET",
        "/v2/schedules/schedule1/rotations/rotation1",
    ),
    (
        "opsgenie.schedules.create_rotation",
        {
            "schedule_id": "schedule1",
            "start_date": "v",
            "type": "daily",
            "participants": ["a"],
        },
        "POST",
        "/v2/schedules/schedule1/rotations",
    ),
    (
        "opsgenie.schedules.update_rotation",
        {"schedule_id": "schedule1", "rotation_id": "rotation1"},
        "PATCH",
        "/v2/schedules/schedule1/rotations/rotation1",
    ),
    (
        "opsgenie.schedules.delete_rotation",
        {"schedule_id": "schedule1", "rotation_id": "rotation1"},
        "DELETE",
        "/v2/schedules/schedule1/rotations/rotation1",
    ),
    (
        "opsgenie.schedules.list_overrides",
        {"schedule_id": "schedule1"},
        "GET",
        "/v2/schedules/schedule1/overrides",
    ),
    (
        "opsgenie.schedules.get_override",
        {"schedule_id": "schedule1", "alias": "alias1"},
        "GET",
        "/v2/schedules/schedule1/overrides/alias1",
    ),
    (
        "opsgenie.schedules.create_override",
        {
            "schedule_id": "schedule1",
            "user": {"k": "v"},
            "start_date": "v",
            "end_date": "v",
        },
        "POST",
        "/v2/schedules/schedule1/overrides",
    ),
    (
        "opsgenie.schedules.update_override",
        {
            "schedule_id": "schedule1",
            "alias": "alias1",
            "user": {"k": "v"},
            "start_date": "v",
            "end_date": "v",
        },
        "PUT",
        "/v2/schedules/schedule1/overrides/alias1",
    ),
    (
        "opsgenie.schedules.delete_override",
        {"schedule_id": "schedule1", "alias": "alias1"},
        "DELETE",
        "/v2/schedules/schedule1/overrides/alias1",
    ),
    (
        "opsgenie.escalations.create",
        {"name": "v", "rules": ["a"]},
        "POST",
        "/v2/escalations",
    ),
    (
        "opsgenie.escalations.update",
        {"escalation_id": "escalation1"},
        "PATCH",
        "/v2/escalations/escalation1",
    ),
    (
        "opsgenie.escalations.delete",
        {"escalation_id": "escalation1"},
        "DELETE",
        "/v2/escalations/escalation1",
    ),
    ("opsgenie.forwarding_rules.list", {}, "GET", "/v2/forwarding-rules"),
    (
        "opsgenie.forwarding_rules.get",
        {"rule_id": "rule1"},
        "GET",
        "/v2/forwarding-rules/rule1",
    ),
    (
        "opsgenie.forwarding_rules.create",
        {"from_user": "v", "to_user": "v", "start_date": "v", "end_date": "v"},
        "POST",
        "/v2/forwarding-rules",
    ),
    (
        "opsgenie.forwarding_rules.update",
        {
            "rule_id": "rule1",
            "from_user": "v",
            "to_user": "v",
            "start_date": "v",
            "end_date": "v",
        },
        "PUT",
        "/v2/forwarding-rules/rule1",
    ),
    (
        "opsgenie.forwarding_rules.delete",
        {"rule_id": "rule1"},
        "DELETE",
        "/v2/forwarding-rules/rule1",
    ),
    ("opsgenie.integrations.list", {}, "GET", "/v2/integrations"),
    (
        "opsgenie.integrations.get",
        {"integration_id": "integration1"},
        "GET",
        "/v2/integrations/integration1",
    ),
    (
        "opsgenie.integrations.create",
        {"type": "v", "name": "v"},
        "POST",
        "/v2/integrations",
    ),
    (
        "opsgenie.integrations.update",
        {"integration_id": "integration1", "type": "v", "name": "v"},
        "PUT",
        "/v2/integrations/integration1",
    ),
    (
        "opsgenie.integrations.delete",
        {"integration_id": "integration1"},
        "DELETE",
        "/v2/integrations/integration1",
    ),
    (
        "opsgenie.integrations.enable",
        {"integration_id": "integration1"},
        "POST",
        "/v2/integrations/integration1/enable",
    ),
    (
        "opsgenie.integrations.disable",
        {"integration_id": "integration1"},
        "POST",
        "/v2/integrations/integration1/disable",
    ),
    (
        "opsgenie.integrations.get_actions",
        {"integration_id": "integration1"},
        "GET",
        "/v2/integrations/integration1/actions",
    ),
    (
        "opsgenie.integrations.create_action",
        {"integration_id": "integration1", "type": "create", "name": "v", "alias": "v"},
        "POST",
        "/v2/integrations/integration1/actions",
    ),
    (
        "opsgenie.integrations.update_actions",
        {"integration_id": "integration1"},
        "PUT",
        "/v2/integrations/integration1/actions",
    ),
    ("opsgenie.policies.list_alert_policies", {}, "GET", "/v2/policies/alert"),
    (
        "opsgenie.policies.list_notification_policies",
        {"team_id": "team1"},
        "GET",
        "/v2/policies/notification",
    ),
    ("opsgenie.policies.get", {"policy_id": "policy1"}, "GET", "/v2/policies/policy1"),
    (
        "opsgenie.policies.create",
        {"type": "alert", "name": "v"},
        "POST",
        "/v2/policies",
    ),
    (
        "opsgenie.policies.update",
        {"policy_id": "policy1", "type": "alert", "name": "v"},
        "PUT",
        "/v2/policies/policy1",
    ),
    (
        "opsgenie.policies.delete",
        {"policy_id": "policy1"},
        "DELETE",
        "/v2/policies/policy1",
    ),
    (
        "opsgenie.policies.enable",
        {"policy_id": "policy1"},
        "POST",
        "/v2/policies/policy1/enable",
    ),
    (
        "opsgenie.policies.disable",
        {"policy_id": "policy1"},
        "POST",
        "/v2/policies/policy1/disable",
    ),
    (
        "opsgenie.policies.change_order",
        {"policy_id": "policy1", "target_index": 2},
        "POST",
        "/v2/policies/policy1/change-order",
    ),
    ("opsgenie.maintenance.list", {}, "GET", "/v1/maintenance"),
    (
        "opsgenie.maintenance.get",
        {"maintenance_id": "maintenance1"},
        "GET",
        "/v1/maintenance/maintenance1",
    ),
    (
        "opsgenie.maintenance.create",
        {"time_type": "for-5-minutes", "rules": ["a"]},
        "POST",
        "/v1/maintenance",
    ),
    (
        "opsgenie.maintenance.update",
        {
            "maintenance_id": "maintenance1",
            "time_type": "for-5-minutes",
            "rules": ["a"],
        },
        "PUT",
        "/v1/maintenance/maintenance1",
    ),
    (
        "opsgenie.maintenance.delete",
        {"maintenance_id": "maintenance1"},
        "DELETE",
        "/v1/maintenance/maintenance1",
    ),
    (
        "opsgenie.maintenance.cancel",
        {"maintenance_id": "maintenance1"},
        "POST",
        "/v1/maintenance/maintenance1/cancel",
    ),
    ("opsgenie.services.list", {}, "GET", "/v1/services"),
    (
        "opsgenie.services.get",
        {"service_id": "service1"},
        "GET",
        "/v1/services/service1",
    ),
    (
        "opsgenie.services.create",
        {"team_id": "team1", "name": "v"},
        "POST",
        "/v1/services",
    ),
    (
        "opsgenie.services.update",
        {"service_id": "service1", "name": "v"},
        "PATCH",
        "/v1/services/service1",
    ),
    (
        "opsgenie.services.delete",
        {"service_id": "service1"},
        "DELETE",
        "/v1/services/service1",
    ),
    (
        "opsgenie.services.list_incident_rules",
        {"service_id": "service1"},
        "GET",
        "/v1/services/service1/incident-rules",
    ),
    (
        "opsgenie.services.create_incident_rule",
        {"service_id": "service1", "incident_properties": {"k": "v"}},
        "POST",
        "/v1/services/service1/incident-rules",
    ),
    (
        "opsgenie.services.update_incident_rule",
        {
            "service_id": "service1",
            "rule_id": "rule1",
            "incident_properties": {"k": "v"},
        },
        "PUT",
        "/v1/services/service1/incident-rules/rule1",
    ),
    (
        "opsgenie.services.delete_incident_rule",
        {"service_id": "service1", "rule_id": "rule1"},
        "DELETE",
        "/v1/services/service1/incident-rules/rule1",
    ),
    (
        "opsgenie.services.get_audience_template",
        {"service_id": "service1"},
        "GET",
        "/v1/services/service1/audience-templates",
    ),
    (
        "opsgenie.services.update_audience_template",
        {"service_id": "service1"},
        "PATCH",
        "/v1/services/service1/audience-templates",
    ),
    ("opsgenie.incident_templates.list", {}, "GET", "/v1/incident-templates"),
    (
        "opsgenie.incident_templates.create",
        {
            "name": "v",
            "message": "v",
            "priority": "P1",
            "stakeholder_properties": {"message": "v"},
        },
        "POST",
        "/v1/incident-templates",
    ),
    (
        "opsgenie.incident_templates.update",
        {
            "template_id": "template1",
            "name": "v",
            "message": "v",
            "priority": "P1",
            "stakeholder_properties": {"message": "v"},
        },
        "PUT",
        "/v1/incident-templates/template1",
    ),
    (
        "opsgenie.incident_templates.delete",
        {"template_id": "template1"},
        "DELETE",
        "/v1/incident-templates/template1",
    ),
    ("opsgenie.logs.list_files", {}, "GET", "/v2/logs/list"),
    (
        "opsgenie.logs.get_download_url",
        {"file_name": "filename1"},
        "GET",
        "/v2/logs/download/filename1",
    ),
    (
        "opsgenie.users.copy_notification_rules",
        {"user_id": "user1", "to_users": ["u2"], "rule_types": ["all"]},
        "POST",
        "/v2/users/user1/notification-rules/copy-to",
    ),
    (
        "opsgenie.users.list_notification_rule_steps",
        {"user_id": "user1", "rule_id": "rule1"},
        "GET",
        "/v2/users/user1/notification-rules/rule1/steps",
    ),
    (
        "opsgenie.users.get_notification_rule_step",
        {"user_id": "user1", "rule_id": "rule1", "step_id": "step1"},
        "GET",
        "/v2/users/user1/notification-rules/rule1/steps/step1",
    ),
    (
        "opsgenie.users.create_notification_rule_step",
        {
            "user_id": "user1",
            "rule_id": "rule1",
            "contact_method": "sms",
            "contact_to": "1-555",
            "enabled": True,
        },
        "POST",
        "/v2/users/user1/notification-rules/rule1/steps",
    ),
    (
        "opsgenie.users.update_notification_rule_step",
        {"user_id": "user1", "rule_id": "rule1", "step_id": "step1"},
        "PATCH",
        "/v2/users/user1/notification-rules/rule1/steps/step1",
    ),
    (
        "opsgenie.users.delete_notification_rule_step",
        {"user_id": "user1", "rule_id": "rule1", "step_id": "step1"},
        "DELETE",
        "/v2/users/user1/notification-rules/rule1/steps/step1",
    ),
    (
        "opsgenie.users.enable_notification_rule_step",
        {"user_id": "user1", "rule_id": "rule1", "step_id": "step1"},
        "POST",
        "/v2/users/user1/notification-rules/rule1/steps/step1/enable",
    ),
    (
        "opsgenie.users.disable_notification_rule_step",
        {"user_id": "user1", "rule_id": "rule1", "step_id": "step1"},
        "POST",
        "/v2/users/user1/notification-rules/rule1/steps/step1/disable",
    ),
    ("opsgenie.users.list_saved_searches", {}, "GET", "/v2/users/saved-searches"),
    (
        "opsgenie.users.get_saved_search",
        {"search_id": "search1"},
        "GET",
        "/v2/users/saved-searches/search1",
    ),
    (
        "opsgenie.users.delete_saved_search",
        {"search_id": "search1"},
        "DELETE",
        "/v2/users/saved-searches/search1",
    ),
    (
        "opsgenie.incidents.list_timeline_entries",
        {"incident_id": "inc1"},
        "GET",
        "/v2/incident-timelines/inc1/entries",
    ),
    (
        "opsgenie.incidents.get_timeline_entry",
        {"incident_id": "inc1", "entry_id": "entry1"},
        "GET",
        "/v2/incident-timelines/inc1/entries/entry1",
    ),
    (
        "opsgenie.incidents.add_timeline_entry",
        {"incident_id": "inc1", "content": "v"},
        "POST",
        "/v2/incident-timelines/inc1/entries",
    ),
    (
        "opsgenie.incidents.update_timeline_entry",
        {"incident_id": "inc1", "entry_id": "entry1"},
        "PUT",
        "/v2/incident-timelines/inc1/entries/entry1",
    ),
    (
        "opsgenie.incidents.delete_timeline_entry",
        {"incident_id": "inc1", "entry_id": "entry1"},
        "DELETE",
        "/v2/incident-timelines/inc1/entries/entry1",
    ),
    (
        "opsgenie.incidents.hide_timeline_entry",
        {"incident_id": "inc1", "entry_id": "entry1"},
        "PATCH",
        "/v2/incident-timelines/inc1/entries/entry1/hide",
    ),
    (
        "opsgenie.incidents.unhide_timeline_entry",
        {"incident_id": "inc1", "entry_id": "entry1"},
        "PATCH",
        "/v2/incident-timelines/inc1/entries/entry1/unhide",
    ),
    (
        "opsgenie.services.list_incident_templates",
        {"service_id": "service1"},
        "GET",
        "/v1/services/service1/incident-templates",
    ),
    (
        "opsgenie.services.create_incident_template",
        {"service_id": "service1", "name": "v", "incident_properties": {"a": 1}},
        "POST",
        "/v1/services/service1/incident-templates",
    ),
    (
        "opsgenie.services.update_incident_template",
        {
            "service_id": "service1",
            "template_id": "template1",
            "name": "v",
            "incident_properties": {"a": 1},
        },
        "PUT",
        "/v1/services/service1/incident-templates/template1",
    ),
    (
        "opsgenie.services.delete_incident_template",
        {"service_id": "service1", "template_id": "template1"},
        "DELETE",
        "/v1/services/service1/incident-templates/template1",
    ),
    (
        "opsgenie.deployments.create",
        {
            "state": "started",
            "environment_type": "Production",
            "environment_id": "prod",
            "started_at": "2026-01-01T00:00:00Z",
            "releases": [{"type": "bbc"}],
        },
        "POST",
        "/v2/deployments",
    ),
    (
        "opsgenie.deployments.get",
        {"deployment_id": "dep1"},
        "GET",
        "/v2/deployments/dep1",
    ),
    (
        "opsgenie.deployments.search",
        {"service_ids": ["service1"]},
        "GET",
        "/v2/deployments/search",
    ),
    (
        "opsgenie.deployments.get_request_status",
        {"request_id": "request1"},
        "GET",
        "/v2/deployments/requests/request1",
    ),
    (
        "opsgenie.deployments.update_state",
        {
            "deployment_id": "dep1",
            "state": "successful",
            "completed_at": "2026-01-01T00:05:00Z",
        },
        "PATCH",
        "/v2/deployments/dep1/updateState",
    ),
    (
        "opsgenie.deployments.update",
        {"deployment_id": "dep1"},
        "PATCH",
        "/v2/deployments/dep1/update",
    ),
]


class TestOperationRoutes:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability,params,method,path", ROUTES, ids=[r[0] for r in ROUTES]
    )
    @patch("adapter.requests.Session.request")
    def test_routes_to_endpoint(self, mock_request, capability, params, method, path):
        mock_request.return_value = MockResponse(200, og_response({"id": "x"}))

        result = self.adapter.execute(capability, params, CREDS)

        args, kwargs = mock_request.call_args
        assert args[0] == method
        assert args[1] == "https://api.opsgenie.com" + path
        assert kwargs["headers"]["Authorization"] == "GenieKey test-genie-key"
        if method in ("POST", "PUT", "PATCH"):
            assert isinstance(kwargs["json"], dict)
        else:
            assert "json" not in kwargs
        assert result

    @pytest.mark.parametrize(
        "capability,params", [(r[0], r[1]) for r in ROUTES if r[1]]
    )
    def test_missing_required_param_raises(self, capability, params):
        first = next(iter(params))
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                capability, {k: v for k, v in params.items() if k != first}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


TR = {"type": "weekday-and-time-of-day", "restrictions": []}
RULES = [{"condition": "if-not-acked", "delay": {"timeAmount": 5}}]
PARTICIPANTS = [{"type": "user", "username": "a@x.io"}]
RESPONDERS = [{"type": "team", "id": "T1"}]

WIRE = [
    (
        "opsgenie.incidents.add_responder",
        {"incident_id": "I1", "responders": RESPONDERS, "note": "n"},
        {"responder": RESPONDERS, "note": "n"},
        None,
    ),
    (
        "opsgenie.alerts.list_attachments",
        {"alert_id": "a1", "identifier_type": "alias"},
        None,
        {"alertIdentifierType": "alias"},
    ),
    (
        "opsgenie.alerts.get_attachment",
        {"alert_id": "a1", "identifier_type": "tiny", "attachment_id": "F1"},
        None,
        {"alertIdentifierType": "tiny"},
    ),
    (
        "opsgenie.alerts.delete_attachment",
        {
            "alert_id": "a1",
            "identifier_type": "alias",
            "attachment_id": "F1",
            "user": "bot",
        },
        None,
        {"alertIdentifierType": "alias", "user": "bot"},
    ),
    (
        "opsgenie.teams.update",
        {"team_id": "T1", "identifier_type": "name", "name": "ops"},
        {"name": "ops"},
        None,
    ),
    (
        "opsgenie.teams.add_member",
        {
            "team_id": "ops",
            "team_identifier_type": "name",
            "user_id": "U1",
            "role": "admin",
        },
        {"user": {"id": "U1"}, "role": "admin"},
        {"teamIdentifierType": "name"},
    ),
    (
        "opsgenie.users.update",
        {
            "user_id": "U1",
            "username": "a@x.io",
            "full_name": "A B",
            "role": "Admin",
            "skype_username": "ab",
            "time_zone": "Europe/Oslo",
            "locale": "en_US",
            "tags": ["t"],
            "details": {"k": ["v"]},
            "user_address": {"city": "Oslo"},
            "invitation_disabled": True,
        },
        {
            "username": "a@x.io",
            "fullName": "A B",
            "role": {"name": "Admin"},
            "skypeUsername": "ab",
            "timeZone": "Europe/Oslo",
            "locale": "en_US",
            "tags": ["t"],
            "details": {"k": ["v"]},
            "userAddress": {"city": "Oslo"},
            "invitationDisabled": True,
        },
        None,
    ),
    (
        "opsgenie.users.create_notification_rule",
        {
            "user_id": "U1",
            "name": "r",
            "action_type": "schedule-start",
            "notification_time": ["just-before"],
            "time_restriction": TR,
            "order": 1,
            "enabled": False,
        },
        {
            "name": "r",
            "actionType": "schedule-start",
            "notificationTime": ["just-before"],
            "timeRestriction": TR,
            "order": 1,
            "enabled": False,
        },
        None,
    ),
    (
        "opsgenie.users.change_notification_rule_order",
        {"user_id": "U1", "rule_id": "R1", "order": 0},
        {"order": 0},
        None,
    ),
    (
        "opsgenie.users.create_notification_rule_step",
        {
            "user_id": "U1",
            "rule_id": "R1",
            "contact_method": "sms",
            "contact_to": "1-555",
            "send_after_minutes": 5,
            "enabled": True,
        },
        {
            "contact": {"method": "sms", "to": "1-555"},
            "sendAfter": {"timeAmount": 5},
            "enabled": True,
        },
        None,
    ),
    (
        "opsgenie.roles.create",
        {
            "name": "r",
            "extended_role": "user",
            "granted_rights": ["a"],
            "disallowed_rights": ["b"],
        },
        {
            "name": "r",
            "extendedRole": "user",
            "grantedRights": ["a"],
            "disallowedRights": ["b"],
        },
        None,
    ),
    (
        "opsgenie.roles.update",
        {"role_id": "r", "identifier_type": "name", "granted_rights": ["a"]},
        {"grantedRights": ["a"]},
        {"identifierType": "name"},
    ),
    (
        "opsgenie.schedules.create",
        {
            "name": "s",
            "description": "d",
            "timezone": "UTC",
            "enabled": True,
            "owner_team_id": "T1",
            "rotations": [{"type": "daily"}],
        },
        {
            "name": "s",
            "description": "d",
            "timezone": "UTC",
            "enabled": True,
            "ownerTeam": {"id": "T1"},
            "rotations": [{"type": "daily"}],
        },
        None,
    ),
    (
        "opsgenie.schedules.update",
        {"schedule_id": "s", "identifier_type": "name", "owner_team_id": "T1"},
        {"ownerTeam": {"id": "T1"}},
        {"identifierType": "name"},
    ),
    (
        "opsgenie.schedules.create_rotation",
        {
            "schedule_id": "s",
            "schedule_identifier_type": "name",
            "name": "r",
            "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-02-01T00:00:00Z",
            "type": "weekly",
            "length": 2,
            "participants": PARTICIPANTS,
            "time_restriction": TR,
        },
        {
            "name": "r",
            "startDate": "2026-01-01T00:00:00Z",
            "endDate": "2026-02-01T00:00:00Z",
            "type": "weekly",
            "length": 2,
            "participants": PARTICIPANTS,
            "timeRestriction": TR,
        },
        {"scheduleIdentifierType": "name"},
    ),
    (
        "opsgenie.schedules.create_override",
        {
            "schedule_id": "S1",
            "alias": "o1",
            "user": {"type": "user", "username": "a@x.io"},
            "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-01-02T00:00:00Z",
            "rotations": [{"id": "R1"}],
        },
        {
            "alias": "o1",
            "user": {"type": "user", "username": "a@x.io"},
            "startDate": "2026-01-01T00:00:00Z",
            "endDate": "2026-01-02T00:00:00Z",
            "rotations": [{"id": "R1"}],
        },
        None,
    ),
    (
        "opsgenie.escalations.create",
        {
            "name": "e",
            "description": "d",
            "rules": RULES,
            "owner_team_id": "T1",
            "repeat": {"waitInterval": 5},
        },
        {
            "name": "e",
            "description": "d",
            "rules": RULES,
            "ownerTeam": {"id": "T1"},
            "repeat": {"waitInterval": 5},
        },
        None,
    ),
    (
        "opsgenie.escalations.update",
        {"escalation_id": "e", "identifier_type": "name", "rules": RULES},
        {"rules": RULES},
        {"identifierType": "name"},
    ),
    (
        "opsgenie.forwarding_rules.create",
        {
            "from_user": "a@x.io",
            "to_user": "b@x.io",
            "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-01-02T00:00:00Z",
            "alias": "f1",
        },
        {
            "fromUser": {"username": "a@x.io"},
            "toUser": {"username": "b@x.io"},
            "startDate": "2026-01-01T00:00:00Z",
            "endDate": "2026-01-02T00:00:00Z",
            "alias": "f1",
        },
        None,
    ),
    (
        "opsgenie.forwarding_rules.update",
        {
            "rule_id": "f1",
            "identifier_type": "alias",
            "from_user": "a@x.io",
            "to_user": "b@x.io",
            "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-01-02T00:00:00Z",
            "alias": "ignored",
        },
        {
            "fromUser": {"username": "a@x.io"},
            "toUser": {"username": "b@x.io"},
            "startDate": "2026-01-01T00:00:00Z",
            "endDate": "2026-01-02T00:00:00Z",
        },
        {"identifierType": "alias"},
    ),
    (
        "opsgenie.policies.create",
        {
            "team_id": "T1",
            "type": "alert",
            "name": "p",
            "policy_description": "d",
            "enabled": True,
            "continue_policy": False,
            "alert_description": "ad",
            "ignore_original_tags": True,
            "auto_close_action": False,
            "delay_action": {"delayOption": "for-duration"},
        },
        {
            "type": "alert",
            "name": "p",
            "policyDescription": "d",
            "enabled": True,
            "continue": False,
            "alertDescription": "ad",
            "ignoreOriginalTags": True,
            "autoCloseAction": False,
            "delayAction": {"delayOption": "for-duration"},
        },
        {"teamId": "T1"},
    ),
    (
        "opsgenie.policies.update",
        {
            "policy_id": "P1",
            "type": "notification",
            "name": "p",
            "auto_restart_action": {"duration": {"timeAmount": 1}},
            "deduplication_action": {"count": 2},
            "ignore_original_responders": True,
        },
        {
            "type": "notification",
            "name": "p",
            "autoRestartAction": {"duration": {"timeAmount": 1}},
            "deduplicationAction": {"count": 2},
            "ignoreOriginalResponders": True,
        },
        None,
    ),
    (
        "opsgenie.policies.change_order",
        {"policy_id": "P1", "team_id": "T1", "target_index": 3},
        {"targetIndex": 3},
        {"teamId": "T1"},
    ),
    (
        "opsgenie.integrations.create",
        {
            "type": "API",
            "name": "i",
            "enabled": True,
            "owner_team_id": "T1",
            "allow_write_access": False,
            "ignore_responders_from_payload": True,
            "suppress_notifications": False,
            "responders": RESPONDERS,
        },
        {
            "type": "API",
            "name": "i",
            "enabled": True,
            "ownerTeam": {"id": "T1"},
            "allowWriteAccess": False,
            "ignoreRespondersFromPayload": True,
            "suppressNotifications": False,
            "responders": RESPONDERS,
        },
        None,
    ),
    (
        "opsgenie.integrations.update",
        {"integration_id": "I1", "type": "API", "name": "i", "properties": {"a": 1}},
        {"type": "API", "name": "i", "properties": {"a": 1}},
        None,
    ),
    (
        "opsgenie.integrations.create_action",
        {
            "integration_id": "I1",
            "type": "create",
            "name": "a",
            "alias": "{{alias}}",
            "extra_properties": {"k": "v"},
            "custom_priority": "{{priority}}",
            "append_attachments": True,
            "ignore_extra_properties_from_payload": True,
            "ignore_tags_from_payload": False,
        },
        {
            "type": "create",
            "name": "a",
            "alias": "{{alias}}",
            "extraProperties": {"k": "v"},
            "customPriority": "{{priority}}",
            "appendAttachments": True,
            "ignoreExtraPropertiesFromPayload": True,
            "ignoreTagsFromPayload": False,
        },
        None,
    ),
    (
        "opsgenie.integrations.update_actions",
        {"integration_id": "I1", "create": [{"name": "c"}], "add_note": []},
        {"create": [{"name": "c"}]},
        None,
    ),
    (
        "opsgenie.services.create",
        {
            "team_id": "T1",
            "name": "svc",
            "description": "d",
            "visibility": "TEAM_MEMBERS",
            "tags": ["t"],
        },
        {
            "teamId": "T1",
            "name": "svc",
            "description": "d",
            "visibility": "TEAM_MEMBERS",
            "tags": ["t"],
        },
        None,
    ),
    (
        "opsgenie.services.update",
        {"service_id": "S1", "name": "svc", "team_id": "ignored", "tags": ["t"]},
        {"name": "svc", "tags": ["t"]},
        None,
    ),
    (
        "opsgenie.services.create_incident_rule",
        {
            "service_id": "S1",
            "condition_match_type": "match-all",
            "conditions": [{"field": "message"}],
            "incident_properties": {"message": "m"},
        },
        {
            "conditionMatchType": "match-all",
            "conditions": [{"field": "message"}],
            "incidentProperties": {"message": "m"},
        },
        None,
    ),
    (
        "opsgenie.services.create_incident_template",
        {"service_id": "S1", "name": "t", "incident_properties": {"message": "m"}},
        {"incidentTemplate": {"name": "t", "incidentProperties": {"message": "m"}}},
        None,
    ),
    (
        "opsgenie.incident_templates.create",
        {
            "name": "t",
            "message": "m",
            "priority": "P2",
            "impacted_services": ["S1"],
            "stakeholder_properties": {"message": "sm"},
        },
        {
            "name": "t",
            "message": "m",
            "priority": "P2",
            "impactedServices": ["S1"],
            "stakeholderProperties": {"message": "sm"},
        },
        None,
    ),
    (
        "opsgenie.incident_templates.update",
        {
            "template_id": "X1",
            "name": "t",
            "message": "m",
            "priority": "P2",
            "stakeholder_properties": {"message": "sm"},
        },
        {
            "name": "t",
            "message": "m",
            "priority": "P2",
            "stakeholderProperties": {"message": "sm"},
        },
        None,
    ),
    (
        "opsgenie.teams.create_routing_rule",
        {
            "team_id": "T1",
            "name": "r",
            "time_restriction": TR,
            "notify": {"type": "none"},
        },
        {"name": "r", "timeRestriction": TR, "notify": {"type": "none"}},
        None,
    ),
    (
        "opsgenie.maintenance.create",
        {
            "description": "d",
            "time_type": "schedule",
            "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-01-02T00:00:00Z",
            "rules": [{"state": "disabled"}],
        },
        {
            "description": "d",
            "time": {
                "type": "schedule",
                "startDate": "2026-01-01T00:00:00Z",
                "endDate": "2026-01-02T00:00:00Z",
            },
            "rules": [{"state": "disabled"}],
        },
        None,
    ),
    (
        "opsgenie.heartbeats.update",
        {
            "heartbeat_name": "hb",
            "interval_unit": "minutes",
            "owner_team_id": "T1",
            "alert_message": "m",
            "alert_tags": ["t"],
            "alert_priority": "P1",
        },
        {
            "intervalUnit": "minutes",
            "ownerTeam": {"id": "T1"},
            "alertMessage": "m",
            "alertTags": ["t"],
            "alertPriority": "P1",
        },
        None,
    ),
    (
        "opsgenie.incidents.add_timeline_entry",
        {
            "incident_id": "I1",
            "content": "c",
            "content_type": "markdown",
            "time": "2026-01-01T00:00:00Z",
        },
        {
            "description": {"content": "c", "type": "markdown"},
            "time": "2026-01-01T00:00:00Z",
        },
        None,
    ),
    (
        "opsgenie.deployments.create",
        {
            "state": "started",
            "environment_type": "Production",
            "environment_id": "prod",
            "environment_name": "Prod",
            "releases": [{"releaseId": "r1"}],
            "started_at": "2026-01-01T00:00:00Z",
            "external_id": "e1",
            "external_link": "https://ci.example/1",
        },
        {
            "state": "started",
            "environment": {"type": "Production", "id": "prod", "displayName": "Prod"},
            "releases": [{"releaseId": "r1"}],
            "startedAt": "2026-01-01T00:00:00Z",
            "externalId": "e1",
            "externalLink": "https://ci.example/1",
        },
        None,
    ),
    (
        "opsgenie.deployments.update",
        {
            "deployment_id": "D1",
            "identifier_type": "pipelines",
            "message": "m",
            "external_link": "https://ci.example/1",
        },
        {"message": "m", "externalLink": "https://ci.example/1"},
        {"type": "pipelines"},
    ),
]


class TestWireFormat:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability,params,body,query", WIRE, ids=[w[0] for w in WIRE]
    )
    @patch("adapter.requests.Session.request")
    def test_sends_documented_wire_names(
        self, mock_request, capability, params, body, query
    ):
        mock_request.return_value = MockResponse(200, og_response({"id": "x"}))

        self.adapter.execute(capability, params, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs.get("json") == body
        assert kwargs.get("params") == query

    @pytest.mark.parametrize(
        "capability",
        [
            "opsgenie.alerts.get_request_status",
            "opsgenie.incidents.get_request_status",
            "opsgenie.deployments.get_request_status",
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_request_status_uses_request_key(self, mock_request, capability):
        mock_request.return_value = MockResponse(
            200, og_response({"success": True, "action": "Create"})
        )

        result = self.adapter.execute(capability, {"request_id": "R1"}, CREDS)

        assert result["request"] == {"success": True, "action": "Create"}


class TestOperationShaping:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_path_segments_are_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, og_response([]))

        self.adapter.execute(
            "opsgenie.users.list_contacts", {"user_id": "a/b?c@x.io"}, CREDS
        )

        args, _ = mock_request.call_args
        assert args[1].endswith("/v2/users/a%2Fb%3Fc%40x.io/contacts")

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.teams.delete", {"team_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_async_write_returns_request_id(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.alerts.escalate",
            {
                "alert_id": "A1",
                "identifier_type": "alias",
                "escalation_id": "E1",
                "note": "paging",
            },
            CREDS,
        )

        assert result == {"requestId": "req-456"}
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"identifierType": "alias"}
        assert kwargs["json"] == {"escalation": {"id": "E1"}, "note": "paging"}

    @patch("adapter.requests.Session.request")
    def test_delete_query_lists_are_comma_joined(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        self.adapter.execute(
            "opsgenie.alerts.remove_tags",
            {"alert_id": "A1", "tags": ["db", "prod"], "user": "bot"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "DELETE"
        assert kwargs["params"] == {"tags": "db,prod", "user": "bot"}
        assert "json" not in kwargs

    @patch("adapter.requests.Session.request")
    def test_incident_writes_use_v1(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        self.adapter.execute(
            "opsgenie.incidents.add_details",
            {"incident_id": "I1", "details": {"region": "eu"}, "note": "n"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.opsgenie.com/v1/incidents/I1/details"
        assert kwargs["json"] == {"details": {"region": "eu"}, "note": "n"}

    @patch("adapter.requests.Session.request")
    def test_list_returns_data_and_paging(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"id": "S1", "name": "checkout"}],
                "paging": {"next": "https://api.opsgenie.com/v1/services?offset=20"},
                "totalCount": 21,
                "took": 0.1,
                "requestId": "r1",
            },
        )

        result = self.adapter.execute(
            "opsgenie.services.list", {"query": "name:checkout", "limit": 20}, CREDS
        )

        assert result["services"] == [{"id": "S1", "name": "checkout"}]
        assert result["paging"]["next"].endswith("offset=20")
        assert result["total_count"] == 21
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"query": "name:checkout", "limit": 20}

    @patch("adapter.requests.Session.request")
    def test_nested_body_fields(self, mock_request):
        mock_request.return_value = MockResponse(
            201, og_response({"id": "U1", "username": "a@x.io"})
        )

        result = self.adapter.execute(
            "opsgenie.users.create",
            {
                "username": "a@x.io",
                "full_name": "Ada",
                "role": "Admin",
                "time_zone": "Europe/London",
                "invitation_disabled": False,
            },
            CREDS,
        )

        assert result["user"]["id"] == "U1"
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "username": "a@x.io",
            "fullName": "Ada",
            "role": {"name": "Admin"},
            "timeZone": "Europe/London",
            "invitationDisabled": False,
        }

    @patch("adapter.requests.Session.request")
    def test_query_booleans_are_wire_strings(self, mock_request):
        mock_request.return_value = MockResponse(200, og_response({}))

        self.adapter.execute(
            "opsgenie.schedules.get_next_on_calls",
            {"schedule_id": "ops", "schedule_identifier_type": "name", "flat": True},
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"scheduleIdentifierType": "name", "flat": "true"}

    @patch("adapter.requests.Session.request")
    def test_delete_without_data_returns_result(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"result": "Deleted", "took": 0.1, "requestId": "r9"}
        )

        result = self.adapter.execute(
            "opsgenie.schedules.delete", {"schedule_id": "S1"}, CREDS
        )

        assert result == {"result": "Deleted", "requestId": "r9"}

    @patch("adapter.requests.Session.request")
    def test_integration_api_key_is_scrubbed(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            og_response(
                {"id": "I1", "name": "api", "apiKey": "secret-key", "type": "API"}
            ),
        )

        result = self.adapter.execute(
            "opsgenie.integrations.create",
            {"type": "API", "name": "api", "owner_team_id": "T1"},
            CREDS,
        )

        assert result["integration"] == {"id": "I1", "name": "api", "type": "API"}
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "type": "API",
            "name": "api",
            "ownerTeam": {"id": "T1"},
        }

    @patch("adapter.requests.Session.request")
    def test_integration_list_scrubs_each_item(self, mock_request):
        mock_request.return_value = MockResponse(
            200, og_response([{"id": "I1", "apiKey": "k1"}, {"id": "I2"}])
        )

        result = self.adapter.execute(
            "opsgenie.integrations.list", {"team_name": "ops"}, CREDS
        )

        assert result["integrations"] == [{"id": "I1"}, {"id": "I2"}]
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"teamName": "ops"}

    @patch("adapter.requests.Session.request")
    def test_log_download_url_is_plain_text(self, mock_request):
        resp = MockResponse(200, text="https://logs.example/file.json\n")
        resp.content = b"https://logs.example/file.json\n"
        mock_request.return_value = resp

        result = self.adapter.execute(
            "opsgenie.logs.get_download_url",
            {"file_name": "2026-10-28-10-00-00.json"},
            CREDS,
        )

        assert result == {"download_url": "https://logs.example/file.json"}

    @patch("adapter.requests.Session.request")
    def test_maintenance_time_is_nested(self, mock_request):
        mock_request.return_value = MockResponse(201, og_response({"id": "M1"}))

        self.adapter.execute(
            "opsgenie.maintenance.create",
            {
                "description": "db upgrade",
                "time_type": "schedule",
                "start_date": "2026-11-01T00:00:00Z",
                "end_date": "2026-11-01T02:00:00Z",
                "rules": [{"state": "disabled", "entity": {"id": "I1"}}],
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.opsgenie.com/v1/maintenance"
        assert kwargs["json"]["time"] == {
            "type": "schedule",
            "startDate": "2026-11-01T00:00:00Z",
            "endDate": "2026-11-01T02:00:00Z",
        }

    @patch("adapter.requests.Session.request")
    def test_404_maps_to_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404, {"message": "missing"})

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.roles.get", {"role_id": "R1"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_422_maps_to_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(422, {"message": "name taken"})

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("opsgenie.teams.create", {"name": "ops"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "name taken" in str(exc.value)


class TestPassTwoShaping:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_rule_step_body_is_nested(self, mock_request):
        mock_request.return_value = MockResponse(
            201, og_response({"id": "S1", "enabled": True})
        )

        result = self.adapter.execute(
            "opsgenie.users.create_notification_rule_step",
            {
                "user_id": "a@x.io",
                "rule_id": "R1",
                "contact_method": "email",
                "contact_to": "a@x.io",
                "send_after_minutes": 5,
                "enabled": True,
            },
            CREDS,
        )

        assert result["step"]["id"] == "S1"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/users/a%40x.io/notification-rules/R1/steps")
        assert kwargs["json"] == {
            "contact": {"method": "email", "to": "a@x.io"},
            "sendAfter": {"timeAmount": 5},
            "enabled": True,
        }

    @patch("adapter.requests.Session.request")
    def test_copy_rules_body(self, mock_request):
        mock_request.return_value = MockResponse(200, {"result": "Copied"})

        result = self.adapter.execute(
            "opsgenie.users.copy_notification_rules",
            {"user_id": "U1", "to_users": ["U2", "U3"], "rule_types": ["new-alert"]},
            CREDS,
        )

        assert result == {"result": "Copied"}
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"toUsers": ["U2", "U3"], "ruleTypes": ["new-alert"]}

    @patch("adapter.requests.Session.request")
    def test_timeline_list_query_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, og_response({"entries": [{"id": "E1"}], "nextOffset": "abc"})
        )

        result = self.adapter.execute(
            "opsgenie.incidents.list_timeline_entries",
            {
                "incident_id": "I1",
                "group": ["custom", "incident"],
                "discard_hidden": True,
                "limit": 10,
            },
            CREDS,
        )

        assert result["timeline"]["entries"][0]["id"] == "E1"
        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.opsgenie.com/v2/incident-timelines/I1/entries"
        assert kwargs["params"] == {
            "group": "custom,incident",
            "discardHidden": "true",
            "limit": 10,
        }

    @patch("adapter.requests.Session.request")
    def test_timeline_add_entry_body(self, mock_request):
        mock_request.return_value = MockResponse(201, og_response({"id": "E1"}))

        result = self.adapter.execute(
            "opsgenie.incidents.add_timeline_entry",
            {
                "incident_id": "I1",
                "content": "Rolled back",
                "content_type": "plain_text",
                "time": "2026-01-01T00:00:00Z",
            },
            CREDS,
        )

        assert result["entry"]["id"] == "E1"
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "description": {"content": "Rolled back", "type": "plain_text"},
            "time": "2026-01-01T00:00:00Z",
        }

    @patch("adapter.requests.Session.request")
    def test_service_template_create_wraps_body(self, mock_request):
        mock_request.return_value = MockResponse(201, og_response({"id": "T1"}))

        self.adapter.execute(
            "opsgenie.services.create_incident_template",
            {
                "service_id": "S1",
                "name": "DB down",
                "incident_properties": {"message": "DB down", "priority": "P1"},
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.opsgenie.com/v1/services/S1/incident-templates"
        assert kwargs["json"] == {
            "incidentTemplate": {
                "name": "DB down",
                "incidentProperties": {"message": "DB down", "priority": "P1"},
            }
        }

    @patch("adapter.requests.Session.request")
    def test_deployment_create_is_async(self, mock_request):
        mock_request.return_value = MockResponse(202, og_async_response())

        result = self.adapter.execute(
            "opsgenie.deployments.create",
            {
                "state": "started",
                "environment_type": "Production",
                "environment_id": "prod",
                "environment_name": "Prod",
                "started_at": "2026-01-01T00:00:00Z",
                "external_id": "build-42",
                "releases": [{"type": "bbc", "commit": {"sha": "abc"}}],
            },
            CREDS,
        )

        assert result == {"requestId": og_async_response()["requestId"]}
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "state": "started",
            "environment": {"type": "Production", "id": "prod", "displayName": "Prod"},
            "releases": [{"type": "bbc", "commit": {"sha": "abc"}}],
            "externalId": "build-42",
            "startedAt": "2026-01-01T00:00:00Z",
        }

    @patch("adapter.requests.Session.request")
    def test_deployment_identifier_type_and_search(self, mock_request):
        mock_request.return_value = MockResponse(200, og_response([{"id": "D1"}]))

        self.adapter.execute(
            "opsgenie.deployments.update_state",
            {
                "deployment_id": "build-42",
                "identifier_type": "api",
                "state": "failed",
                "completed_at": "2026-01-01T00:05:00Z",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"type": "api"}
        assert kwargs["json"] == {
            "state": "failed",
            "completedAt": "2026-01-01T00:05:00Z",
        }

        result = self.adapter.execute(
            "opsgenie.deployments.search",
            {"service_ids": ["S1", "S2"], "limit": 5},
            CREDS,
        )
        assert result["deployments"] == [{"id": "D1"}]
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"serviceIds": "S1,S2", "limit": 5}


class TestCountAlerts:
    @patch("adapter.requests.Session.request")
    def test_returns_count(self, mock_request):
        adapter = _make_adapter()
        mock_request.return_value = MockResponse(200, og_response({"count": 7}))

        result = adapter.execute(
            "opsgenie.alerts.count",
            {"query": "status=open", "search_identifier_type": "name"},
            CREDS,
        )

        assert result == {"count": 7}
        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.opsgenie.com/v2/alerts/count"
        assert kwargs["params"] == {
            "query": "status=open",
            "searchIdentifierType": "name",
        }


class TestExistingIncidentsUseV1:
    @patch("adapter.requests.Session.request")
    def test_list_and_create_hit_v1(self, mock_request):
        adapter = _make_adapter()
        mock_request.return_value = MockResponse(200, og_response([]))
        adapter.execute("opsgenie.incidents.list", {}, CREDS)
        assert mock_request.call_args[0][1] == "https://api.opsgenie.com/v1/incidents"

        mock_request.return_value = MockResponse(202, og_async_response())
        adapter.execute(
            "opsgenie.incidents.create", {"message": "m", "service_id": "S1"}, CREDS
        )
        assert (
            mock_request.call_args[0][1]
            == "https://api.opsgenie.com/v1/incidents/create"
        )


class TestCapabilityDeclarations:
    def test_every_capability_is_routed_and_scoped(self):
        from capabilities import CAPABILITIES

        adapter = _make_adapter()
        scoped = set()
        for cap in CAPABILITIES:
            for option in cap.get("scope_options", []):
                scoped.update(option["capabilities"])
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in scoped, cid
            if cap["required_scopes"] != ["read"]:
                assert cap.get("destructive") is True, cid
        with pytest.raises(ExecutionError):
            adapter.execute("opsgenie.nope", {}, CREDS)
