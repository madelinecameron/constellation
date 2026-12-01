"""Tests for the PagerDuty adapter. Uses unittest.mock to mock the requests library."""

import json as _json
import re
from unittest.mock import patch

import pytest
from adapter import PagerDutyAdapter
from capabilities import CAPABILITIES
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    ExecutionError,
)
from operations import OPS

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


def _make_adapter() -> PagerDutyAdapter:
    a = PagerDutyAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


def pd_ref(id, name, type="service_reference"):
    """Build a PagerDuty reference object."""
    return {"id": id, "type": type, "summary": name}


# --- Incidents ---


class TestListIncidents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_incidents(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "incidents": [
                    {
                        "id": "P123ABC",
                        "incident_number": 42,
                        "title": "CPU high",
                        "status": "triggered",
                        "urgency": "high",
                        "created_at": "2026-01-01T00:00:00Z",
                        "updated_at": "2026-01-01T01:00:00Z",
                        "service": pd_ref("SVC1", "Web App"),
                        "assignments": [
                            {"assignee": pd_ref("USR1", "Alice", "user_reference")}
                        ],
                        "escalation_policy": pd_ref(
                            "POL1", "Default", "escalation_policy_reference"
                        ),
                    },
                ],
            },
        )

        result = self.adapter.execute("pagerduty.incidents.list", {}, CREDS)

        assert len(result["incidents"]) == 1
        assert result["incidents"][0]["title"] == "CPU high"
        assert result["incidents"][0]["status"] == "triggered"
        assert result["incidents"][0]["service"]["name"] == "Web App"
        assert result["incidents"][0]["assigned_to"][0]["name"] == "Alice"

    @patch("adapter.requests.Session.request")
    def test_passes_filter_params(self, mock_request):
        mock_request.return_value = MockResponse(200, {"incidents": []})

        self.adapter.execute(
            "pagerduty.incidents.list",
            {
                "statuses": ["triggered", "acknowledged"],
                "service_ids": ["SVC1"],
                "limit": 50,
                "sort_by": "created_at:desc",
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["statuses[]"] == ["triggered", "acknowledged"]
        assert kwargs["params"]["service_ids[]"] == ["SVC1"]
        assert kwargs["params"]["limit"] == 50


class TestGetIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_incident_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "incident": {
                    "id": "P123ABC",
                    "incident_number": 42,
                    "title": "CPU high",
                    "description": "CPU at 95%",
                    "status": "triggered",
                    "urgency": "high",
                    "created_at": "2026-01-01T00:00:00Z",
                    "updated_at": "2026-01-01T01:00:00Z",
                    "service": pd_ref("SVC1", "Web App"),
                    "assignments": [],
                    "escalation_policy": pd_ref(
                        "POL1", "Default", "escalation_policy_reference"
                    ),
                    "teams": [pd_ref("TEAM1", "Platform", "team_reference")],
                    "priority": pd_ref("PRI1", "P1", "priority_reference"),
                    "resolve_reason": None,
                    "alert_counts": {"triggered": 1, "resolved": 0},
                },
            },
        )

        result = self.adapter.execute(
            "pagerduty.incidents.get", {"incident_id": "P123ABC"}, CREDS
        )

        assert result["incident"]["id"] == "P123ABC"
        assert result["incident"]["description"] == "CPU at 95%"
        assert result["incident"]["teams"][0]["name"] == "Platform"

    def test_missing_incident_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.incidents.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_incident(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "incident": {
                    "id": "P456DEF",
                    "incident_number": 43,
                    "title": "Disk full",
                    "status": "triggered",
                },
            },
        )

        result = self.adapter.execute(
            "pagerduty.incidents.create",
            {
                "title": "Disk full",
                "service_id": "SVC1",
                "urgency": "high",
            },
            CREDS,
        )

        assert result["incident"]["id"] == "P456DEF"

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["incident"]["title"] == "Disk full"
        assert body["incident"]["service"]["id"] == "SVC1"
        assert body["incident"]["urgency"] == "high"

    def test_missing_title(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.create", {"service_id": "SVC1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_service_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.incidents.create", {"title": "Down"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateIncident:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_acknowledges_incident(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "incident": {
                    "id": "P123ABC",
                    "status": "acknowledged",
                    "title": "CPU high",
                    "urgency": "high",
                },
            },
        )

        result = self.adapter.execute(
            "pagerduty.incidents.update",
            {
                "incident_id": "P123ABC",
                "status": "acknowledged",
            },
            CREDS,
        )

        assert result["incident"]["status"] == "acknowledged"

    @patch("adapter.requests.Session.request")
    def test_reassigns_incident(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "incident": {
                    "id": "P123ABC",
                    "status": "triggered",
                    "title": "CPU high",
                    "urgency": "high",
                },
            },
        )

        self.adapter.execute(
            "pagerduty.incidents.update",
            {
                "incident_id": "P123ABC",
                "assignee_ids": ["USR1", "USR2"],
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert len(body["incident"]["assignments"]) == 2
        assert body["incident"]["assignments"][0]["assignee"]["id"] == "USR1"

    def test_missing_incident_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.update", {"status": "resolved"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAddNote:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_adds_note(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "note": {
                    "id": "NOTE1",
                    "content": "Looking into it",
                    "created_at": "2026-01-01T02:00:00Z",
                },
            },
        )

        result = self.adapter.execute(
            "pagerduty.incidents.add_note",
            {
                "incident_id": "P123ABC",
                "content": "Looking into it",
            },
            CREDS,
        )

        assert result["note"]["content"] == "Looking into it"

    def test_missing_incident_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.add_note", {"content": "note"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_content(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.add_note", {"incident_id": "P1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Services ---


class TestListServices:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_services(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "services": [
                    {
                        "id": "SVC1",
                        "name": "Web App",
                        "description": "Frontend",
                        "status": "active",
                        "created_at": "2026-01-01T00:00:00Z",
                        "escalation_policy": pd_ref(
                            "POL1", "Default", "escalation_policy_reference"
                        ),
                    },
                ],
            },
        )

        result = self.adapter.execute("pagerduty.services.list", {}, CREDS)

        assert len(result["services"]) == 1
        assert result["services"][0]["name"] == "Web App"
        assert result["services"][0]["escalation_policy"]["name"] == "Default"


class TestGetService:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_service_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "service": {
                    "id": "SVC1",
                    "name": "Web App",
                    "description": "Frontend",
                    "status": "active",
                    "created_at": "2026-01-01T00:00:00Z",
                    "updated_at": "2026-01-01T01:00:00Z",
                    "escalation_policy": pd_ref(
                        "POL1", "Default", "escalation_policy_reference"
                    ),
                    "teams": [pd_ref("TEAM1", "Platform", "team_reference")],
                    "alert_creation": "create_alerts_and_incidents",
                    "incident_urgency_rule": {"type": "constant", "urgency": "high"},
                },
            },
        )

        result = self.adapter.execute(
            "pagerduty.services.get", {"service_id": "SVC1"}, CREDS
        )

        assert result["service"]["id"] == "SVC1"
        assert result["service"]["teams"][0]["name"] == "Platform"

    def test_missing_service_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Escalation Policies ---


class TestListEscalationPolicies:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_policies(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "escalation_policies": [
                    {
                        "id": "POL1",
                        "name": "Default",
                        "description": "Default policy",
                        "num_loops": 2,
                        "teams": [pd_ref("TEAM1", "Platform", "team_reference")],
                    },
                ],
            },
        )

        result = self.adapter.execute("pagerduty.escalation_policies.list", {}, CREDS)

        assert len(result["escalation_policies"]) == 1
        assert result["escalation_policies"][0]["name"] == "Default"
        assert result["escalation_policies"][0]["num_loops"] == 2


class TestGetEscalationPolicy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_policy_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "escalation_policy": {
                    "id": "POL1",
                    "name": "Default",
                    "description": "Default policy",
                    "num_loops": 2,
                    "escalation_rules": [{"escalation_delay_in_minutes": 30}],
                    "teams": [],
                },
            },
        )

        result = self.adapter.execute(
            "pagerduty.escalation_policies.get", {"policy_id": "POL1"}, CREDS
        )

        assert result["escalation_policy"]["id"] == "POL1"
        assert len(result["escalation_policy"]["escalation_rules"]) == 1

    def test_missing_policy_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.escalation_policies.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Schedules / On-Call ---


class TestListSchedules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_schedules(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "schedules": [
                    {
                        "id": "SCHED1",
                        "name": "Primary On-Call",
                        "description": "Primary rotation",
                        "time_zone": "America/New_York",
                        "escalation_policies": [
                            pd_ref("POL1", "Default", "escalation_policy_reference")
                        ],
                    },
                ],
            },
        )

        result = self.adapter.execute("pagerduty.schedules.list", {}, CREDS)

        assert len(result["schedules"]) == 1
        assert result["schedules"][0]["name"] == "Primary On-Call"
        assert result["schedules"][0]["time_zone"] == "America/New_York"


class TestGetOnCall:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_oncalls(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "oncalls": [
                    {
                        "user": pd_ref("USR1", "Alice", "user_reference"),
                        "schedule": pd_ref(
                            "SCHED1", "Primary On-Call", "schedule_reference"
                        ),
                        "escalation_policy": pd_ref(
                            "POL1", "Default", "escalation_policy_reference"
                        ),
                        "escalation_level": 1,
                        "start": "2026-01-01T00:00:00Z",
                        "end": "2026-01-08T00:00:00Z",
                    },
                ],
            },
        )

        result = self.adapter.execute("pagerduty.schedules.get_on_call", {}, CREDS)

        assert len(result["oncalls"]) == 1
        assert result["oncalls"][0]["user"]["name"] == "Alice"
        assert result["oncalls"][0]["escalation_level"] == 1

    @patch("adapter.requests.Session.request")
    def test_passes_filter_params(self, mock_request):
        mock_request.return_value = MockResponse(200, {"oncalls": []})

        self.adapter.execute(
            "pagerduty.schedules.get_on_call",
            {
                "schedule_ids": ["SCHED1"],
                "escalation_policy_ids": ["POL1"],
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["schedule_ids[]"] == ["SCHED1"]
        assert kwargs["params"]["escalation_policy_ids[]"] == ["POL1"]


# --- Change Events ---


class TestCreateChangeEvent:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_change_event(self, mock_post):
        mock_post.return_value = MockResponse(
            202,
            {
                "status": "success",
                "message": "Event processed",
            },
        )

        result = self.adapter.execute(
            "pagerduty.change_events.create",
            {
                "summary": "Deployed v2.3.1",
                "routing_key": "R1234567890",
                "source": "deploy-bot",
            },
            CREDS,
        )

        assert result["status"] == "success"

        _, kwargs = mock_post.call_args
        body = kwargs["json"]
        assert body["routing_key"] == "R1234567890"
        assert body["payload"]["summary"] == "Deployed v2.3.1"
        assert body["payload"]["source"] == "deploy-bot"

    def test_missing_summary(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.change_events.create",
                {
                    "routing_key": "R123",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_routing_key(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.change_events.create",
                {
                    "summary": "Deploy",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Error Handling ---


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.list", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_400_raises_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(
            400, {"error": {"message": "Invalid input"}}
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.list", {}, CREDS)
        assert exc.value.retryable is True


# --- Identity / Verify ---


class TestGetCurrentUser:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_user(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "user": {
                    "id": "PUSR1",
                    "name": "Alice",
                    "email": "alice@example.com",
                    "role": "admin",
                    "time_zone": "UTC",
                    "html_url": "https://example.pagerduty.com/users/PUSR1",
                }
            },
        )

        result = self.adapter.execute("pagerduty.get_current_user", {}, CREDS)

        assert result["user"]["id"] == "PUSR1"
        assert result["user"]["email"] == "alice@example.com"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/users/me")

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.get_current_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_success_issues_one_request(self, mock_request):
        mock_request.return_value = MockResponse(200, {"user": {"id": "PUSR1"}})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "pagerduty.get_current_user"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.pagerduty.com/users/me"

    @patch("adapter.requests.Session.request")
    def test_verify_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401)
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "pagerduty.get_current_user"
        )
        assert not cap.get("destructive")


# --- From header on writes ---


class TestFromHeader:
    """Writes to /incidents must send ``From: <email>`` to identify the actor.

    Default source is ``credentials['from_email']``; if absent, the adapter
    falls back to ``GET /users/me``.
    """

    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_incident_uses_explicit_from_email(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "incident": {
                    "id": "P1",
                    "incident_number": 1,
                    "title": "x",
                    "status": "triggered",
                }
            },
        )

        creds = {**CREDS, "from_email": "ops@example.com"}
        self.adapter.execute(
            "pagerduty.incidents.create",
            {"title": "x", "service_id": "SVC1"},
            creds,
        )

        # Only one call (no /users/me fallback when explicit).
        assert mock_request.call_count == 1
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["From"] == "ops@example.com"

    @patch("adapter.requests.Session.request")
    def test_update_incident_uses_explicit_from_email(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "incident": {
                    "id": "P1",
                    "status": "acknowledged",
                    "title": "x",
                    "urgency": "high",
                }
            },
        )

        creds = {**CREDS, "from_email": "ops@example.com"}
        self.adapter.execute(
            "pagerduty.incidents.update",
            {"incident_id": "P1", "status": "acknowledged"},
            creds,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["From"] == "ops@example.com"

    @patch("adapter.requests.Session.request")
    def test_add_note_uses_explicit_from_email(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "note": {
                    "id": "N1",
                    "content": "hi",
                    "created_at": "2026-01-01T00:00:00Z",
                }
            },
        )

        creds = {**CREDS, "from_email": "ops@example.com"}
        self.adapter.execute(
            "pagerduty.incidents.add_note",
            {"incident_id": "P1", "content": "hi"},
            creds,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["From"] == "ops@example.com"

    @patch("adapter.requests.Session.request")
    def test_create_incident_falls_back_to_users_me(self, mock_request):
        # First call: /users/me lookup. Second call: actual create.
        mock_request.side_effect = [
            MockResponse(200, {"user": {"id": "PUSR1", "email": "alice@example.com"}}),
            MockResponse(
                201,
                {
                    "incident": {
                        "id": "P1",
                        "incident_number": 1,
                        "title": "x",
                        "status": "triggered",
                    }
                },
            ),
        ]

        self.adapter.execute(
            "pagerduty.incidents.create",
            {"title": "x", "service_id": "SVC1"},
            CREDS,
        )

        # Two calls: /users/me then POST /incidents.
        assert mock_request.call_count == 2
        first_args, _ = mock_request.call_args_list[0]
        assert first_args[1].endswith("/users/me")
        _, second_kwargs = mock_request.call_args_list[1]
        assert second_kwargs["headers"]["From"] == "alice@example.com"

    @patch("adapter.requests.Session.request")
    def test_read_does_not_send_from_header(self, mock_request):
        mock_request.return_value = MockResponse(200, {"services": []})

        self.adapter.execute("pagerduty.services.list", {}, CREDS)

        _, kwargs = mock_request.call_args
        assert "From" not in kwargs["headers"]


# --- Users / Teams ---


class TestUsersTeams:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_users(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"users": [{"id": "U1", "name": "Alice", "email": "a@x", "role": "user"}]},
        )
        result = self.adapter.execute("pagerduty.users.list", {"query": "ali"}, CREDS)
        assert result["users"][0]["email"] == "a@x"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["query"] == "ali"

    @patch("adapter.requests.Session.request")
    def test_get_user(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"user": {"id": "U1", "name": "Alice", "email": "a@x"}}
        )
        result = self.adapter.execute("pagerduty.users.get", {"user_id": "U1"}, CREDS)
        assert result["user"]["id"] == "U1"

    def test_get_user_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.users.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_teams(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"teams": [{"id": "T1", "name": "Platform", "description": "core"}]}
        )
        result = self.adapter.execute("pagerduty.teams.list", {}, CREDS)
        assert result["teams"][0]["name"] == "Platform"

    @patch("adapter.requests.Session.request")
    def test_get_team(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"team": {"id": "T1", "name": "Platform"}}
        )
        result = self.adapter.execute("pagerduty.teams.get", {"team_id": "T1"}, CREDS)
        assert result["team"]["id"] == "T1"


# --- On-Call ---


class TestOnCalls:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_oncalls(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "oncalls": [
                    {
                        "user": pd_ref("U1", "Alice", "user_reference"),
                        "schedule": pd_ref("S1", "Primary", "schedule_reference"),
                        "escalation_policy": pd_ref(
                            "P1", "Default", "escalation_policy_reference"
                        ),
                        "escalation_level": 1,
                        "start": "2026-01-01T00:00:00Z",
                        "end": "2026-01-02T00:00:00Z",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "pagerduty.oncalls.list",
            {"schedule_ids": ["S1"], "limit": 10},
            CREDS,
        )
        assert result["oncalls"][0]["user"]["name"] == "Alice"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["schedule_ids[]"] == ["S1"]


# --- Log entries / notifications / priorities ---


class TestLogEntries:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_log_entries(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "log_entries": [
                    {
                        "id": "L1",
                        "type": "trigger_log_entry",
                        "summary": "Triggered",
                        "created_at": "2026-01-01T00:00:00Z",
                        "incident": pd_ref("I1", "CPU high", "incident_reference"),
                        "agent": pd_ref("U1", "Alice", "user_reference"),
                        "channel": {"type": "api"},
                    }
                ]
            },
        )
        result = self.adapter.execute("pagerduty.log_entries.list", {}, CREDS)
        assert result["log_entries"][0]["channel"] == "api"

    @patch("adapter.requests.Session.request")
    def test_get_log_entry(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"log_entry": {"id": "L1", "type": "trigger_log_entry"}}
        )
        result = self.adapter.execute(
            "pagerduty.log_entries.get", {"log_entry_id": "L1"}, CREDS
        )
        assert result["log_entry"]["id"] == "L1"

    def test_get_log_entry_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.log_entries.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestNotificationsPriorities:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_notifications(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "notifications": [
                    {
                        "id": "N1",
                        "type": "sms_notification",
                        "started_at": "2026-01-01T00:00:00Z",
                        "address": "+15555",
                        "status": "delivered",
                        "user": pd_ref("U1", "Alice", "user_reference"),
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "pagerduty.notifications.list",
            {"since": "2026-01-01T00:00:00Z", "until": "2026-01-02T00:00:00Z"},
            CREDS,
        )
        assert result["notifications"][0]["status"] == "delivered"

    def test_notifications_missing_window(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.notifications.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_priorities(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "priorities": [
                    {"id": "PRI1", "name": "P1", "description": "highest", "order": 1}
                ]
            },
        )
        result = self.adapter.execute("pagerduty.priorities.list", {}, CREDS)
        assert result["priorities"][0]["name"] == "P1"


# --- Incident extras ---


class TestIncidentExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_snooze(self, mock_request):
        # First call: /users/me resolves From; second: snooze
        mock_request.side_effect = [
            MockResponse(200, {"user": {"email": "alice@x"}}),
            MockResponse(200, {"incident": {"id": "I1", "status": "acknowledged"}}),
        ]
        result = self.adapter.execute(
            "pagerduty.incidents.snooze",
            {"incident_id": "I1", "duration": 3600},
            CREDS,
        )
        assert result["incident"]["snooze_duration"] == 3600
        # Second call had From header and snooze path
        second_args, second_kwargs = mock_request.call_args_list[1]
        assert second_args[1].endswith("/incidents/I1/snooze")
        assert second_kwargs["headers"]["From"] == "alice@x"

    def test_snooze_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.snooze",
                {"incident_id": "I1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_incident_alerts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "alerts": [
                    {
                        "id": "A1",
                        "alert_key": "ak-1",
                        "status": "triggered",
                        "created_at": "2026-01-01T00:00:00Z",
                        "service": pd_ref("S1", "Web", "service_reference"),
                        "summary": "CPU high",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "pagerduty.incidents.list_alerts", {"incident_id": "I1"}, CREDS
        )
        assert result["alerts"][0]["alert_key"] == "ak-1"


# --- Maintenance Windows ---


class TestMaintenanceWindows:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "maintenance_windows": [
                    {
                        "id": "MW1",
                        "start_time": "2026-01-01T00:00:00Z",
                        "end_time": "2026-01-01T02:00:00Z",
                        "description": "deploy",
                        "services": [pd_ref("S1", "Web", "service_reference")],
                        "created_by": pd_ref("U1", "Alice", "user_reference"),
                    }
                ]
            },
        )
        result = self.adapter.execute("pagerduty.maintenance_windows.list", {}, CREDS)
        assert result["maintenance_windows"][0]["description"] == "deploy"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, {"user": {"email": "alice@x"}}),
            MockResponse(
                201,
                {
                    "maintenance_window": {
                        "id": "MW2",
                        "start_time": "2026-01-01T00:00:00Z",
                        "end_time": "2026-01-01T01:00:00Z",
                        "description": "rolling",
                    }
                },
            ),
        ]
        result = self.adapter.execute(
            "pagerduty.maintenance_windows.create",
            {
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-01-01T01:00:00Z",
                "services": ["S1"],
                "description": "rolling",
            },
            CREDS,
        )
        assert result["maintenance_window"]["id"] == "MW2"

    def test_create_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.maintenance_windows.create",
                {"start_time": "x", "end_time": "y"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Declarative routes ---

CAPS = {c["capability_id"]: c for c in CAPABILITIES}

ROUTES = {
    "pagerduty.incidents.merge": ("PUT", "/incidents/INCIDENT_ID/merge"),
    "pagerduty.incidents.get_alert": ("GET", "/incidents/INCIDENT_ID/alerts/ALERT_ID"),
    "pagerduty.incidents.update_alert": (
        "PUT",
        "/incidents/INCIDENT_ID/alerts/ALERT_ID",
    ),
    "pagerduty.incidents.list_business_service_impacts": (
        "GET",
        "/incidents/INCIDENT_ID/business_services/impacts",
    ),
    "pagerduty.incidents.set_business_service_impact": (
        "PUT",
        "/incidents/INCIDENT_ID/business_services/BUSINESS_SERVICE_ID/impacts",
    ),
    "pagerduty.incidents.get_custom_field_values": (
        "GET",
        "/incidents/INCIDENT_ID/custom_fields/values",
    ),
    "pagerduty.incidents.set_custom_field_values": (
        "PUT",
        "/incidents/INCIDENT_ID/custom_fields/values",
    ),
    "pagerduty.incidents.list_log_entries": (
        "GET",
        "/incidents/INCIDENT_ID/log_entries",
    ),
    "pagerduty.incidents.list_notes": ("GET", "/incidents/INCIDENT_ID/notes"),
    "pagerduty.incidents.update_note": ("PUT", "/incidents/INCIDENT_ID/notes/NOTE_ID"),
    "pagerduty.incidents.delete_note": (
        "DELETE",
        "/incidents/INCIDENT_ID/notes/NOTE_ID",
    ),
    "pagerduty.incidents.get_outlier": (
        "GET",
        "/incidents/INCIDENT_ID/outlier_incident",
    ),
    "pagerduty.incidents.list_past": ("GET", "/incidents/INCIDENT_ID/past_incidents"),
    "pagerduty.incidents.list_related": (
        "GET",
        "/incidents/INCIDENT_ID/related_incidents",
    ),
    "pagerduty.incidents.list_related_change_events": (
        "GET",
        "/incidents/INCIDENT_ID/related_change_events",
    ),
    "pagerduty.incidents.get_scribe_transcripts": (
        "GET",
        "/incidents/INCIDENT_ID/scribe_transcripts",
    ),
    "pagerduty.incidents.create_status_update": (
        "POST",
        "/incidents/INCIDENT_ID/status_updates",
    ),
    "pagerduty.incidents.list_status_update_subscribers": (
        "GET",
        "/incidents/INCIDENT_ID/status_updates/subscribers",
    ),
    "pagerduty.incidents.add_status_update_subscribers": (
        "POST",
        "/incidents/INCIDENT_ID/status_updates/subscribers",
    ),
    "pagerduty.incidents.remove_status_update_subscribers": (
        "POST",
        "/incidents/INCIDENT_ID/status_updates/unsubscribe",
    ),
    "pagerduty.incident_reviews.list": ("GET", "/incidents/reviews"),
    "pagerduty.incident_reviews.list_all_action_items": (
        "GET",
        "/incidents/reviews/action_items",
    ),
    "pagerduty.incident_reviews.get": ("GET", "/incidents/INCIDENT_ID/review"),
    "pagerduty.incident_reviews.create": ("POST", "/incidents/INCIDENT_ID/review"),
    "pagerduty.incident_reviews.update": ("PUT", "/incidents/INCIDENT_ID/review"),
    "pagerduty.incident_reviews.list_action_items": (
        "GET",
        "/incidents/INCIDENT_ID/review/action_items",
    ),
    "pagerduty.incident_reviews.add_marker": (
        "POST",
        "/incidents/INCIDENT_ID/review/markers",
    ),
    "pagerduty.incident_types.list": ("GET", "/incidents/types"),
    "pagerduty.incident_types.get": ("GET", "/incidents/types/TYPE_ID_OR_NAME"),
    "pagerduty.incident_types.create": ("POST", "/incidents/types"),
    "pagerduty.incident_types.update": ("PUT", "/incidents/types/TYPE_ID_OR_NAME"),
    "pagerduty.incident_types.list_custom_fields": (
        "GET",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields",
    ),
    "pagerduty.incident_types.get_custom_field": (
        "GET",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID",
    ),
    "pagerduty.incident_types.create_custom_field": (
        "POST",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields",
    ),
    "pagerduty.incident_types.update_custom_field": (
        "PUT",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID",
    ),
    "pagerduty.incident_types.delete_custom_field": (
        "DELETE",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID",
    ),
    "pagerduty.incident_types.list_field_options": (
        "GET",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID/field_options",
    ),
    "pagerduty.incident_types.get_field_option": (
        "GET",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID/field_options/FIELD_OPTION_ID",
    ),
    "pagerduty.incident_types.create_field_option": (
        "POST",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID/field_options",
    ),
    "pagerduty.incident_types.update_field_option": (
        "PUT",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID/field_options/FIELD_OPTION_ID",
    ),
    "pagerduty.incident_types.delete_field_option": (
        "DELETE",
        "/incidents/types/TYPE_ID_OR_NAME/custom_fields/FIELD_ID/field_options/FIELD_OPTION_ID",
    ),
    "pagerduty.services.create": ("POST", "/services"),
    "pagerduty.services.update": ("PUT", "/services/SERVICE_ID"),
    "pagerduty.services.delete": ("DELETE", "/services/SERVICE_ID"),
    "pagerduty.services.list_audit_records": (
        "GET",
        "/services/SERVICE_ID/audit/records",
    ),
    "pagerduty.services.list_change_events": (
        "GET",
        "/services/SERVICE_ID/change_events",
    ),
    "pagerduty.services.get_custom_field_values": (
        "GET",
        "/services/SERVICE_ID/custom_fields/values",
    ),
    "pagerduty.services.set_custom_field_values": (
        "PUT",
        "/services/SERVICE_ID/custom_fields/values",
    ),
    "pagerduty.services.list_enablements": ("GET", "/services/SERVICE_ID/enablements"),
    "pagerduty.services.update_enablement": (
        "PUT",
        "/services/SERVICE_ID/enablements/aiops",
    ),
    "pagerduty.services.create_integration": (
        "POST",
        "/services/SERVICE_ID/integrations",
    ),
    "pagerduty.services.get_integration": (
        "GET",
        "/services/SERVICE_ID/integrations/INTEGRATION_ID",
    ),
    "pagerduty.services.update_integration": (
        "PUT",
        "/services/SERVICE_ID/integrations/INTEGRATION_ID",
    ),
    "pagerduty.escalation_policies.create": ("POST", "/escalation_policies"),
    "pagerduty.escalation_policies.update": ("PUT", "/escalation_policies/POLICY_ID"),
    "pagerduty.escalation_policies.delete": (
        "DELETE",
        "/escalation_policies/POLICY_ID",
    ),
    "pagerduty.escalation_policies.list_audit_records": (
        "GET",
        "/escalation_policies/POLICY_ID/audit/records",
    ),
    "pagerduty.schedules.get": ("GET", "/schedules/SCHEDULE_ID"),
    "pagerduty.schedules.create": ("POST", "/schedules"),
    "pagerduty.schedules.update": ("PUT", "/schedules/SCHEDULE_ID"),
    "pagerduty.schedules.delete": ("DELETE", "/schedules/SCHEDULE_ID"),
    "pagerduty.schedules.preview": ("POST", "/schedules/preview"),
    "pagerduty.schedules.list_audit_records": (
        "GET",
        "/schedules/SCHEDULE_ID/audit/records",
    ),
    "pagerduty.schedules.list_overrides": ("GET", "/schedules/SCHEDULE_ID/overrides"),
    "pagerduty.schedules.create_overrides": (
        "POST",
        "/schedules/SCHEDULE_ID/overrides",
    ),
    "pagerduty.schedules.delete_override": (
        "DELETE",
        "/schedules/SCHEDULE_ID/overrides/OVERRIDE_ID",
    ),
    "pagerduty.schedules.list_users": ("GET", "/schedules/SCHEDULE_ID/users"),
    "pagerduty.users.create": ("POST", "/users"),
    "pagerduty.users.update": ("PUT", "/users/USER_ID"),
    "pagerduty.users.delete": ("DELETE", "/users/USER_ID"),
    "pagerduty.users.regenerate_private_url_key": (
        "POST",
        "/users/USER_ID/regenerate_private_url_key",
    ),
    "pagerduty.users.list_audit_records": ("GET", "/users/USER_ID/audit/records"),
    "pagerduty.users.get_license": ("GET", "/users/USER_ID/license"),
    "pagerduty.users.list_contact_methods": ("GET", "/users/USER_ID/contact_methods"),
    "pagerduty.users.get_contact_method": (
        "GET",
        "/users/USER_ID/contact_methods/CONTACT_METHOD_ID",
    ),
    "pagerduty.users.create_contact_method": ("POST", "/users/USER_ID/contact_methods"),
    "pagerduty.users.update_contact_method": (
        "PUT",
        "/users/USER_ID/contact_methods/CONTACT_METHOD_ID",
    ),
    "pagerduty.users.delete_contact_method": (
        "DELETE",
        "/users/USER_ID/contact_methods/CONTACT_METHOD_ID",
    ),
    "pagerduty.users.list_notification_rules": (
        "GET",
        "/users/USER_ID/notification_rules",
    ),
    "pagerduty.users.get_notification_rule": (
        "GET",
        "/users/USER_ID/notification_rules/NOTIFICATION_RULE_ID",
    ),
    "pagerduty.users.create_notification_rule": (
        "POST",
        "/users/USER_ID/notification_rules",
    ),
    "pagerduty.users.update_notification_rule": (
        "PUT",
        "/users/USER_ID/notification_rules/NOTIFICATION_RULE_ID",
    ),
    "pagerduty.users.delete_notification_rule": (
        "DELETE",
        "/users/USER_ID/notification_rules/NOTIFICATION_RULE_ID",
    ),
    "pagerduty.users.list_handoff_notification_rules": (
        "GET",
        "/users/USER_ID/oncall_handoff_notification_rules",
    ),
    "pagerduty.users.get_handoff_notification_rule": (
        "GET",
        "/users/USER_ID/oncall_handoff_notification_rules/RULE_ID",
    ),
    "pagerduty.users.create_handoff_notification_rule": (
        "POST",
        "/users/USER_ID/oncall_handoff_notification_rules",
    ),
    "pagerduty.users.update_handoff_notification_rule": (
        "PUT",
        "/users/USER_ID/oncall_handoff_notification_rules/RULE_ID",
    ),
    "pagerduty.users.delete_handoff_notification_rule": (
        "DELETE",
        "/users/USER_ID/oncall_handoff_notification_rules/RULE_ID",
    ),
    "pagerduty.users.list_status_update_notification_rules": (
        "GET",
        "/users/USER_ID/status_update_notification_rules",
    ),
    "pagerduty.users.get_status_update_notification_rule": (
        "GET",
        "/users/USER_ID/status_update_notification_rules/RULE_ID",
    ),
    "pagerduty.users.create_status_update_notification_rule": (
        "POST",
        "/users/USER_ID/status_update_notification_rules",
    ),
    "pagerduty.users.update_status_update_notification_rule": (
        "PUT",
        "/users/USER_ID/status_update_notification_rules/RULE_ID",
    ),
    "pagerduty.users.delete_status_update_notification_rule": (
        "DELETE",
        "/users/USER_ID/status_update_notification_rules/RULE_ID",
    ),
    "pagerduty.users.list_notification_subscriptions": (
        "GET",
        "/users/USER_ID/notification_subscriptions",
    ),
    "pagerduty.users.subscribe": ("POST", "/users/USER_ID/notification_subscriptions"),
    "pagerduty.users.unsubscribe": (
        "POST",
        "/users/USER_ID/notification_subscriptions/unsubscribe",
    ),
    "pagerduty.users.list_oauth_delegations": (
        "GET",
        "/users/USER_ID/oauth_delegations",
    ),
    "pagerduty.users.get_oauth_delegation": (
        "GET",
        "/users/USER_ID/oauth_delegations/DELEGATION_ID",
    ),
    "pagerduty.oauth_delegations.delete_all": ("DELETE", "/oauth_delegations"),
    "pagerduty.teams.create": ("POST", "/teams"),
    "pagerduty.teams.update": ("PUT", "/teams/TEAM_ID"),
    "pagerduty.teams.delete": ("DELETE", "/teams/TEAM_ID"),
    "pagerduty.teams.list_audit_records": ("GET", "/teams/TEAM_ID/audit/records"),
    "pagerduty.teams.list_members": ("GET", "/teams/TEAM_ID/members"),
    "pagerduty.teams.add_user": ("PUT", "/teams/TEAM_ID/users/USER_ID"),
    "pagerduty.teams.remove_user": ("DELETE", "/teams/TEAM_ID/users/USER_ID"),
    "pagerduty.teams.add_escalation_policy": (
        "PUT",
        "/teams/TEAM_ID/escalation_policies/POLICY_ID",
    ),
    "pagerduty.teams.remove_escalation_policy": (
        "DELETE",
        "/teams/TEAM_ID/escalation_policies/POLICY_ID",
    ),
    "pagerduty.teams.list_notification_subscriptions": (
        "GET",
        "/teams/TEAM_ID/notification_subscriptions",
    ),
    "pagerduty.teams.subscribe": ("POST", "/teams/TEAM_ID/notification_subscriptions"),
    "pagerduty.teams.unsubscribe": (
        "POST",
        "/teams/TEAM_ID/notification_subscriptions/unsubscribe",
    ),
    "pagerduty.log_entries.update_channel": (
        "PUT",
        "/log_entries/LOG_ENTRY_ID/channel",
    ),
    "pagerduty.maintenance_windows.get": (
        "GET",
        "/maintenance_windows/MAINTENANCE_WINDOW_ID",
    ),
    "pagerduty.maintenance_windows.update": (
        "PUT",
        "/maintenance_windows/MAINTENANCE_WINDOW_ID",
    ),
    "pagerduty.maintenance_windows.delete": (
        "DELETE",
        "/maintenance_windows/MAINTENANCE_WINDOW_ID",
    ),
    "pagerduty.change_events.list": ("GET", "/change_events"),
    "pagerduty.change_events.get": ("GET", "/change_events/CHANGE_EVENT_ID"),
    "pagerduty.change_events.update": ("PUT", "/change_events/CHANGE_EVENT_ID"),
    "pagerduty.business_services.list": ("GET", "/business_services"),
    "pagerduty.business_services.get": (
        "GET",
        "/business_services/BUSINESS_SERVICE_ID",
    ),
    "pagerduty.business_services.create": ("POST", "/business_services"),
    "pagerduty.business_services.update": (
        "PUT",
        "/business_services/BUSINESS_SERVICE_ID",
    ),
    "pagerduty.business_services.delete": (
        "DELETE",
        "/business_services/BUSINESS_SERVICE_ID",
    ),
    "pagerduty.business_services.subscribe_account": (
        "POST",
        "/business_services/BUSINESS_SERVICE_ID/account_subscription",
    ),
    "pagerduty.business_services.unsubscribe_account": (
        "DELETE",
        "/business_services/BUSINESS_SERVICE_ID/account_subscription",
    ),
    "pagerduty.business_services.list_subscribers": (
        "GET",
        "/business_services/BUSINESS_SERVICE_ID/subscribers",
    ),
    "pagerduty.business_services.add_subscribers": (
        "POST",
        "/business_services/BUSINESS_SERVICE_ID/subscribers",
    ),
    "pagerduty.business_services.remove_subscribers": (
        "POST",
        "/business_services/BUSINESS_SERVICE_ID/unsubscribe",
    ),
    "pagerduty.business_services.list_supporting_impacts": (
        "GET",
        "/business_services/BUSINESS_SERVICE_ID/supporting_services/impacts",
    ),
    "pagerduty.business_services.list_impactors": (
        "GET",
        "/business_services/impactors",
    ),
    "pagerduty.business_services.list_impacts": ("GET", "/business_services/impacts"),
    "pagerduty.business_services.get_priority_threshold": (
        "GET",
        "/business_services/priority_thresholds",
    ),
    "pagerduty.business_services.set_priority_threshold": (
        "PUT",
        "/business_services/priority_thresholds",
    ),
    "pagerduty.business_services.delete_priority_threshold": (
        "DELETE",
        "/business_services/priority_thresholds",
    ),
    "pagerduty.service_dependencies.get_for_business_service": (
        "GET",
        "/service_dependencies/business_services/BUSINESS_SERVICE_ID",
    ),
    "pagerduty.service_dependencies.get_for_technical_service": (
        "GET",
        "/service_dependencies/technical_services/SERVICE_ID",
    ),
    "pagerduty.tags.list": ("GET", "/tags"),
    "pagerduty.tags.get": ("GET", "/tags/TAG_ID"),
    "pagerduty.tags.create": ("POST", "/tags"),
    "pagerduty.tags.delete": ("DELETE", "/tags/TAG_ID"),
    "pagerduty.tags.list_entities": ("GET", "/tags/TAG_ID/users"),
    "pagerduty.tags.list_for_entity": ("GET", "/users/ENTITY_ID/tags"),
    "pagerduty.abilities.list": ("GET", "/abilities"),
    "pagerduty.abilities.test": ("GET", "/abilities/ABILITY"),
    "pagerduty.vendors.list": ("GET", "/vendors"),
    "pagerduty.vendors.get": ("GET", "/vendors/VENDOR_ID"),
    "pagerduty.licenses.list": ("GET", "/licenses"),
    "pagerduty.licenses.list_allocations": ("GET", "/license_allocations"),
    "pagerduty.extension_schemas.list": ("GET", "/extension_schemas"),
    "pagerduty.extension_schemas.get": (
        "GET",
        "/extension_schemas/EXTENSION_SCHEMA_ID",
    ),
    "pagerduty.extensions.list": ("GET", "/extensions"),
    "pagerduty.extensions.get": ("GET", "/extensions/EXTENSION_ID"),
    "pagerduty.extensions.create": ("POST", "/extensions"),
    "pagerduty.extensions.update": ("PUT", "/extensions/EXTENSION_ID"),
    "pagerduty.extensions.delete": ("DELETE", "/extensions/EXTENSION_ID"),
    "pagerduty.extensions.enable": ("POST", "/extensions/EXTENSION_ID/enable"),
    "pagerduty.addons.list": ("GET", "/addons"),
    "pagerduty.addons.get": ("GET", "/addons/ADDON_ID"),
    "pagerduty.addons.create": ("POST", "/addons"),
    "pagerduty.addons.update": ("PUT", "/addons/ADDON_ID"),
    "pagerduty.addons.delete": ("DELETE", "/addons/ADDON_ID"),
    "pagerduty.webhook_subscriptions.list": ("GET", "/webhook_subscriptions"),
    "pagerduty.webhook_subscriptions.get": (
        "GET",
        "/webhook_subscriptions/SUBSCRIPTION_ID",
    ),
    "pagerduty.webhook_subscriptions.update": (
        "PUT",
        "/webhook_subscriptions/SUBSCRIPTION_ID",
    ),
    "pagerduty.webhook_subscriptions.delete": (
        "DELETE",
        "/webhook_subscriptions/SUBSCRIPTION_ID",
    ),
    "pagerduty.webhook_subscriptions.enable": (
        "POST",
        "/webhook_subscriptions/SUBSCRIPTION_ID/enable",
    ),
    "pagerduty.webhook_subscriptions.ping": (
        "POST",
        "/webhook_subscriptions/SUBSCRIPTION_ID/ping",
    ),
    "pagerduty.webhook_subscriptions.list_oauth_clients": (
        "GET",
        "/webhook_subscriptions/oauth_clients",
    ),
    "pagerduty.webhook_subscriptions.get_oauth_client": (
        "GET",
        "/webhook_subscriptions/oauth_clients/OAUTH_CLIENT_ID",
    ),
    "pagerduty.webhook_subscriptions.create_oauth_client": (
        "POST",
        "/webhook_subscriptions/oauth_clients",
    ),
    "pagerduty.webhook_subscriptions.update_oauth_client": (
        "PUT",
        "/webhook_subscriptions/oauth_clients/OAUTH_CLIENT_ID",
    ),
    "pagerduty.webhook_subscriptions.delete_oauth_client": (
        "DELETE",
        "/webhook_subscriptions/oauth_clients/OAUTH_CLIENT_ID",
    ),
    "pagerduty.alert_grouping_settings.list": ("GET", "/alert_grouping_settings"),
    "pagerduty.alert_grouping_settings.get": (
        "GET",
        "/alert_grouping_settings/SETTING_ID",
    ),
    "pagerduty.alert_grouping_settings.create": ("POST", "/alert_grouping_settings"),
    "pagerduty.alert_grouping_settings.update": (
        "PUT",
        "/alert_grouping_settings/SETTING_ID",
    ),
    "pagerduty.alert_grouping_settings.delete": (
        "DELETE",
        "/alert_grouping_settings/SETTING_ID",
    ),
    "pagerduty.incident_workflows.list": ("GET", "/incident_workflows"),
    "pagerduty.incident_workflows.get": ("GET", "/incident_workflows/WORKFLOW_ID"),
    "pagerduty.incident_workflows.create": ("POST", "/incident_workflows"),
    "pagerduty.incident_workflows.update": ("PUT", "/incident_workflows/WORKFLOW_ID"),
    "pagerduty.incident_workflows.delete": (
        "DELETE",
        "/incident_workflows/WORKFLOW_ID",
    ),
    "pagerduty.incident_workflows.start": (
        "POST",
        "/incident_workflows/WORKFLOW_ID/instances",
    ),
    "pagerduty.incident_workflows.list_actions": ("GET", "/incident_workflows/actions"),
    "pagerduty.incident_workflows.get_action": (
        "GET",
        "/incident_workflows/actions/ACTION_ID",
    ),
    "pagerduty.incident_workflows.list_triggers": (
        "GET",
        "/incident_workflows/triggers",
    ),
    "pagerduty.incident_workflows.get_trigger": (
        "GET",
        "/incident_workflows/triggers/TRIGGER_ID",
    ),
    "pagerduty.incident_workflows.create_trigger": (
        "POST",
        "/incident_workflows/triggers",
    ),
    "pagerduty.incident_workflows.update_trigger": (
        "PUT",
        "/incident_workflows/triggers/TRIGGER_ID",
    ),
    "pagerduty.incident_workflows.delete_trigger": (
        "DELETE",
        "/incident_workflows/triggers/TRIGGER_ID",
    ),
    "pagerduty.incident_workflows.add_trigger_service": (
        "POST",
        "/incident_workflows/triggers/TRIGGER_ID/services",
    ),
    "pagerduty.incident_workflows.remove_trigger_service": (
        "DELETE",
        "/incident_workflows/triggers/TRIGGER_ID/services/SERVICE_ID",
    ),
    "pagerduty.status_dashboards.list": ("GET", "/status_dashboards"),
    "pagerduty.status_dashboards.get": ("GET", "/status_dashboards/DASHBOARD_ID"),
    "pagerduty.status_dashboards.get_by_slug": (
        "GET",
        "/status_dashboards/url_slugs/URL_SLUG",
    ),
    "pagerduty.status_dashboards.list_service_impacts": (
        "GET",
        "/status_dashboards/DASHBOARD_ID/service_impacts",
    ),
    "pagerduty.status_dashboards.list_service_impacts_by_slug": (
        "GET",
        "/status_dashboards/url_slugs/URL_SLUG/service_impacts",
    ),
    "pagerduty.templates.list": ("GET", "/templates"),
    "pagerduty.templates.get": ("GET", "/templates/TEMPLATE_ID"),
    "pagerduty.templates.create": ("POST", "/templates"),
    "pagerduty.templates.update": ("PUT", "/templates/TEMPLATE_ID"),
    "pagerduty.templates.delete": ("DELETE", "/templates/TEMPLATE_ID"),
    "pagerduty.templates.list_fields": ("GET", "/templates/fields"),
    "pagerduty.standards.list": ("GET", "/standards"),
    "pagerduty.standards.update": ("PUT", "/standards/STANDARD_ID"),
    "pagerduty.standards.list_scores": ("GET", "/standards/scores/technical_services"),
    "pagerduty.standards.get_scores": (
        "GET",
        "/standards/scores/technical_services/RESOURCE_ID",
    ),
    "pagerduty.audit_records.list": ("GET", "/audit/records"),
    "pagerduty.paused_incident_reports.get_alerts": (
        "GET",
        "/paused_incident_reports/alerts",
    ),
    "pagerduty.paused_incident_reports.get_counts": (
        "GET",
        "/paused_incident_reports/counts",
    ),
    "pagerduty.workflow_integrations.list": ("GET", "/workflows/integrations"),
    "pagerduty.workflow_integrations.get": (
        "GET",
        "/workflows/integrations/INTEGRATION_ID",
    ),
    "pagerduty.workflow_integrations.list_all_connections": (
        "GET",
        "/workflows/integrations/connections",
    ),
    "pagerduty.workflow_integrations.list_connections": (
        "GET",
        "/workflows/integrations/INTEGRATION_ID/connections",
    ),
    "pagerduty.workflow_integrations.get_connection": (
        "GET",
        "/workflows/integrations/INTEGRATION_ID/connections/CONNECTION_ID",
    ),
    "pagerduty.workflow_integrations.create_connection": (
        "POST",
        "/workflows/integrations/INTEGRATION_ID/connections",
    ),
    "pagerduty.workflow_integrations.update_connection": (
        "PATCH",
        "/workflows/integrations/INTEGRATION_ID/connections/CONNECTION_ID",
    ),
    "pagerduty.workflow_integrations.delete_connection": (
        "DELETE",
        "/workflows/integrations/INTEGRATION_ID/connections/CONNECTION_ID",
    ),
    "pagerduty.analytics.get_incident_metrics": (
        "POST",
        "/analytics/metrics/incidents/all",
    ),
    "pagerduty.analytics.get_escalation_policy_metrics": (
        "POST",
        "/analytics/metrics/incidents/escalation_policies",
    ),
    "pagerduty.analytics.get_all_escalation_policy_metrics": (
        "POST",
        "/analytics/metrics/incidents/escalation_policies/all",
    ),
    "pagerduty.analytics.get_service_metrics": (
        "POST",
        "/analytics/metrics/incidents/services",
    ),
    "pagerduty.analytics.get_all_service_metrics": (
        "POST",
        "/analytics/metrics/incidents/services/all",
    ),
    "pagerduty.analytics.get_team_metrics": (
        "POST",
        "/analytics/metrics/incidents/teams",
    ),
    "pagerduty.analytics.get_all_team_metrics": (
        "POST",
        "/analytics/metrics/incidents/teams/all",
    ),
    "pagerduty.analytics.get_pd_advance_usage": (
        "POST",
        "/analytics/metrics/pd_advance_usage/features",
    ),
    "pagerduty.analytics.get_responder_metrics": (
        "POST",
        "/analytics/metrics/responders/all",
    ),
    "pagerduty.analytics.get_responder_team_metrics": (
        "POST",
        "/analytics/metrics/responders/teams",
    ),
    "pagerduty.analytics.get_user_metrics": ("POST", "/analytics/metrics/users/all"),
    "pagerduty.analytics.list_raw_incidents": ("POST", "/analytics/raw/incidents"),
    "pagerduty.analytics.get_raw_incident": (
        "GET",
        "/analytics/raw/incidents/INCIDENT_ID",
    ),
    "pagerduty.analytics.list_raw_responder_incidents": (
        "POST",
        "/analytics/raw/responders/RESPONDER_ID/incidents",
    ),
    "pagerduty.analytics.list_raw_users": ("POST", "/analytics/raw/users"),
    "pagerduty.service_custom_fields.list": ("GET", "/services/custom_fields"),
    "pagerduty.service_custom_fields.get": ("GET", "/services/custom_fields/FIELD_ID"),
    "pagerduty.service_custom_fields.create": ("POST", "/services/custom_fields"),
    "pagerduty.service_custom_fields.update": (
        "PUT",
        "/services/custom_fields/FIELD_ID",
    ),
    "pagerduty.service_custom_fields.delete": (
        "DELETE",
        "/services/custom_fields/FIELD_ID",
    ),
    "pagerduty.service_custom_fields.list_field_options": (
        "GET",
        "/services/custom_fields/FIELD_ID/field_options",
    ),
    "pagerduty.service_custom_fields.get_field_option": (
        "GET",
        "/services/custom_fields/FIELD_ID/field_options/FIELD_OPTION_ID",
    ),
    "pagerduty.service_custom_fields.create_field_option": (
        "POST",
        "/services/custom_fields/FIELD_ID/field_options",
    ),
    "pagerduty.service_custom_fields.update_field_option": (
        "PUT",
        "/services/custom_fields/FIELD_ID/field_options/FIELD_OPTION_ID",
    ),
    "pagerduty.service_custom_fields.delete_field_option": (
        "DELETE",
        "/services/custom_fields/FIELD_ID/field_options/FIELD_OPTION_ID",
    ),
    "pagerduty.ip_allow_lists.list": ("GET", "/ip_allow_lists"),
    "pagerduty.ip_allow_lists.get": ("GET", "/ip_allow_lists/IP_ALLOW_LIST_ID"),
    "pagerduty.ip_allow_lists.create": ("POST", "/ip_allow_lists"),
    "pagerduty.ip_allow_lists.update": ("PUT", "/ip_allow_lists/IP_ALLOW_LIST_ID"),
    "pagerduty.ip_allow_lists.delete": ("DELETE", "/ip_allow_lists/IP_ALLOW_LIST_ID"),
    "pagerduty.ip_allow_lists.list_audit_records": (
        "GET",
        "/ip_allow_lists/IP_ALLOW_LIST_ID/audit/records",
    ),
    "pagerduty.session_configurations.get": ("GET", "/session_configurations"),
    "pagerduty.session_configurations.update": ("PUT", "/session_configurations"),
    "pagerduty.session_configurations.delete": ("DELETE", "/session_configurations"),
    "pagerduty.recommendations.list_rules": (
        "GET",
        "/recommendations/event_orchestrations/rules",
    ),
    "pagerduty.recommendations.accept_rule": (
        "POST",
        "/recommendations/event_orchestrations/services/SERVICE_ID/rules/RECOMMENDATION_ID/accept",
    ),
    "pagerduty.recommendations.dismiss_rule": (
        "POST",
        "/recommendations/event_orchestrations/services/SERVICE_ID/rules/RECOMMENDATION_ID/dismiss",
    ),
    "pagerduty.recommendations.delete_accepted_rule": (
        "DELETE",
        "/recommendations/event_orchestrations/services/SERVICE_ID/accepted_rules/RULE_ID",
    ),
    "pagerduty.sre_agent.list_memories": ("GET", "/sre_agent/memories"),
    "pagerduty.sre_agent.update_memory": ("PUT", "/sre_agent/memories/MEMORY_ID"),
    "pagerduty.sre_agent.delete_memory": ("DELETE", "/sre_agent/memories/MEMORY_ID"),
    "pagerduty.event_orchestrations.list": ("GET", "/event_orchestrations"),
    "pagerduty.event_orchestrations.get": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID",
    ),
    "pagerduty.event_orchestrations.create": ("POST", "/event_orchestrations"),
    "pagerduty.event_orchestrations.update": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID",
    ),
    "pagerduty.event_orchestrations.delete": (
        "DELETE",
        "/event_orchestrations/ORCHESTRATION_ID",
    ),
    "pagerduty.event_orchestrations.list_integrations": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/integrations",
    ),
    "pagerduty.event_orchestrations.create_integration": (
        "POST",
        "/event_orchestrations/ORCHESTRATION_ID/integrations",
    ),
    "pagerduty.event_orchestrations.get_integration": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/integrations/INTEGRATION_ID",
    ),
    "pagerduty.event_orchestrations.update_integration": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/integrations/INTEGRATION_ID",
    ),
    "pagerduty.event_orchestrations.delete_integration": (
        "DELETE",
        "/event_orchestrations/ORCHESTRATION_ID/integrations/INTEGRATION_ID",
    ),
    "pagerduty.event_orchestrations.migrate_integration": (
        "POST",
        "/event_orchestrations/ORCHESTRATION_ID/integrations/migration",
    ),
    "pagerduty.event_orchestrations.get_global_rules": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/global",
    ),
    "pagerduty.event_orchestrations.update_global_rules": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/global",
    ),
    "pagerduty.event_orchestrations.get_router": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/router",
    ),
    "pagerduty.event_orchestrations.update_router": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/router",
    ),
    "pagerduty.event_orchestrations.get_unrouted_rules": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/unrouted",
    ),
    "pagerduty.event_orchestrations.update_unrouted_rules": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/unrouted",
    ),
    "pagerduty.event_orchestrations.get_service_rules": (
        "GET",
        "/event_orchestrations/services/SERVICE_ID",
    ),
    "pagerduty.event_orchestrations.update_service_rules": (
        "PUT",
        "/event_orchestrations/services/SERVICE_ID",
    ),
    "pagerduty.event_orchestrations.get_service_active": (
        "GET",
        "/event_orchestrations/services/SERVICE_ID/active",
    ),
    "pagerduty.event_orchestrations.set_service_active": (
        "PUT",
        "/event_orchestrations/services/SERVICE_ID/active",
    ),
    "pagerduty.event_orchestrations.list_cache_variables": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables",
    ),
    "pagerduty.event_orchestrations.create_cache_variable": (
        "POST",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables",
    ),
    "pagerduty.event_orchestrations.get_cache_variable": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables/CACHE_VARIABLE_ID",
    ),
    "pagerduty.event_orchestrations.update_cache_variable": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables/CACHE_VARIABLE_ID",
    ),
    "pagerduty.event_orchestrations.delete_cache_variable": (
        "DELETE",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables/CACHE_VARIABLE_ID",
    ),
    "pagerduty.event_orchestrations.get_cache_variable_data": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables/CACHE_VARIABLE_ID/data",
    ),
    "pagerduty.event_orchestrations.set_cache_variable_data": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables/CACHE_VARIABLE_ID/data",
    ),
    "pagerduty.event_orchestrations.delete_cache_variable_data": (
        "DELETE",
        "/event_orchestrations/ORCHESTRATION_ID/cache_variables/CACHE_VARIABLE_ID/data",
    ),
    "pagerduty.event_orchestrations.list_service_cache_variables": (
        "GET",
        "/event_orchestrations/services/SERVICE_ID/cache_variables",
    ),
    "pagerduty.event_orchestrations.create_service_cache_variable": (
        "POST",
        "/event_orchestrations/services/SERVICE_ID/cache_variables",
    ),
    "pagerduty.event_orchestrations.get_service_cache_variable": (
        "GET",
        "/event_orchestrations/services/SERVICE_ID/cache_variables/CACHE_VARIABLE_ID",
    ),
    "pagerduty.event_orchestrations.update_service_cache_variable": (
        "PUT",
        "/event_orchestrations/services/SERVICE_ID/cache_variables/CACHE_VARIABLE_ID",
    ),
    "pagerduty.event_orchestrations.delete_service_cache_variable": (
        "DELETE",
        "/event_orchestrations/services/SERVICE_ID/cache_variables/CACHE_VARIABLE_ID",
    ),
    "pagerduty.event_orchestrations.get_service_cache_variable_data": (
        "GET",
        "/event_orchestrations/services/SERVICE_ID/cache_variables/CACHE_VARIABLE_ID/data",
    ),
    "pagerduty.event_orchestrations.set_service_cache_variable_data": (
        "PUT",
        "/event_orchestrations/services/SERVICE_ID/cache_variables/CACHE_VARIABLE_ID/data",
    ),
    "pagerduty.event_orchestrations.delete_service_cache_variable_data": (
        "DELETE",
        "/event_orchestrations/services/SERVICE_ID/cache_variables/CACHE_VARIABLE_ID/data",
    ),
    "pagerduty.event_orchestrations.list_enablements": (
        "GET",
        "/event_orchestrations/ORCHESTRATION_ID/enablements",
    ),
    "pagerduty.event_orchestrations.update_enablement": (
        "PUT",
        "/event_orchestrations/ORCHESTRATION_ID/enablements/aiops",
    ),
    "pagerduty.status_pages.list": ("GET", "/status_pages"),
    "pagerduty.status_pages.list_impacts": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/impacts",
    ),
    "pagerduty.status_pages.get_impact": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/impacts/IMPACT_ID",
    ),
    "pagerduty.status_pages.list_services": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/services",
    ),
    "pagerduty.status_pages.get_service": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/services/SERVICE_ID",
    ),
    "pagerduty.status_pages.list_severities": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/severities",
    ),
    "pagerduty.status_pages.get_severity": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/severities/SEVERITY_ID",
    ),
    "pagerduty.status_pages.list_statuses": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/statuses",
    ),
    "pagerduty.status_pages.get_status": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/statuses/STATUS_ID",
    ),
    "pagerduty.status_pages.list_posts": ("GET", "/status_pages/STATUS_PAGE_ID/posts"),
    "pagerduty.status_pages.create_post": (
        "POST",
        "/status_pages/STATUS_PAGE_ID/posts",
    ),
    "pagerduty.status_pages.get_post": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID",
    ),
    "pagerduty.status_pages.update_post": (
        "PUT",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID",
    ),
    "pagerduty.status_pages.delete_post": (
        "DELETE",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID",
    ),
    "pagerduty.status_pages.list_post_updates": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/post_updates",
    ),
    "pagerduty.status_pages.create_post_update": (
        "POST",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/post_updates",
    ),
    "pagerduty.status_pages.get_post_update": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/post_updates/POST_UPDATE_ID",
    ),
    "pagerduty.status_pages.update_post_update": (
        "PUT",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/post_updates/POST_UPDATE_ID",
    ),
    "pagerduty.status_pages.delete_post_update": (
        "DELETE",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/post_updates/POST_UPDATE_ID",
    ),
    "pagerduty.status_pages.get_postmortem": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/postmortem",
    ),
    "pagerduty.status_pages.set_postmortem": (
        "PUT",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/postmortem",
    ),
    "pagerduty.status_pages.delete_postmortem": (
        "DELETE",
        "/status_pages/STATUS_PAGE_ID/posts/POST_ID/postmortem",
    ),
    "pagerduty.status_pages.list_subscriptions": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/subscriptions",
    ),
    "pagerduty.status_pages.create_subscription": (
        "POST",
        "/status_pages/STATUS_PAGE_ID/subscriptions",
    ),
    "pagerduty.status_pages.get_subscription": (
        "GET",
        "/status_pages/STATUS_PAGE_ID/subscriptions/SUBSCRIPTION_ID",
    ),
    "pagerduty.status_pages.delete_subscription": (
        "DELETE",
        "/status_pages/STATUS_PAGE_ID/subscriptions/SUBSCRIPTION_ID",
    ),
    "pagerduty.automation_actions.list": ("GET", "/automation_actions/actions"),
    "pagerduty.automation_actions.get": (
        "GET",
        "/automation_actions/actions/ACTION_ID",
    ),
    "pagerduty.automation_actions.create": ("POST", "/automation_actions/actions"),
    "pagerduty.automation_actions.update": (
        "PUT",
        "/automation_actions/actions/ACTION_ID",
    ),
    "pagerduty.automation_actions.delete": (
        "DELETE",
        "/automation_actions/actions/ACTION_ID",
    ),
    "pagerduty.automation_actions.list_services": (
        "GET",
        "/automation_actions/actions/ACTION_ID/services",
    ),
    "pagerduty.automation_actions.associate_service": (
        "POST",
        "/automation_actions/actions/ACTION_ID/services",
    ),
    "pagerduty.automation_actions.get_service_association": (
        "GET",
        "/automation_actions/actions/ACTION_ID/services/SERVICE_ID",
    ),
    "pagerduty.automation_actions.disassociate_service": (
        "DELETE",
        "/automation_actions/actions/ACTION_ID/services/SERVICE_ID",
    ),
    "pagerduty.automation_actions.list_teams": (
        "GET",
        "/automation_actions/actions/ACTION_ID/teams",
    ),
    "pagerduty.automation_actions.associate_team": (
        "POST",
        "/automation_actions/actions/ACTION_ID/teams",
    ),
    "pagerduty.automation_actions.get_team_association": (
        "GET",
        "/automation_actions/actions/ACTION_ID/teams/TEAM_ID",
    ),
    "pagerduty.automation_actions.disassociate_team": (
        "DELETE",
        "/automation_actions/actions/ACTION_ID/teams/TEAM_ID",
    ),
    "pagerduty.automation_actions.list_invocations": (
        "GET",
        "/automation_actions/invocations",
    ),
    "pagerduty.automation_actions.get_invocation": (
        "GET",
        "/automation_actions/invocations/INVOCATION_ID",
    ),
    "pagerduty.automation_actions.list_runners": ("GET", "/automation_actions/runners"),
    "pagerduty.automation_actions.get_runner": (
        "GET",
        "/automation_actions/runners/RUNNER_ID",
    ),
    "pagerduty.automation_actions.create_runner": (
        "POST",
        "/automation_actions/runners",
    ),
    "pagerduty.automation_actions.update_runner": (
        "PUT",
        "/automation_actions/runners/RUNNER_ID",
    ),
    "pagerduty.automation_actions.delete_runner": (
        "DELETE",
        "/automation_actions/runners/RUNNER_ID",
    ),
    "pagerduty.automation_actions.list_runner_teams": (
        "GET",
        "/automation_actions/runners/RUNNER_ID/teams",
    ),
    "pagerduty.automation_actions.associate_runner_team": (
        "POST",
        "/automation_actions/runners/RUNNER_ID/teams",
    ),
    "pagerduty.automation_actions.get_runner_team_association": (
        "GET",
        "/automation_actions/runners/RUNNER_ID/teams/TEAM_ID",
    ),
    "pagerduty.automation_actions.disassociate_runner_team": (
        "DELETE",
        "/automation_actions/runners/RUNNER_ID/teams/TEAM_ID",
    ),
    "pagerduty.shift_schedules.list": ("GET", "/v3/schedules"),
    "pagerduty.shift_schedules.get": ("GET", "/v3/schedules/SCHEDULE_ID"),
    "pagerduty.shift_schedules.create": ("POST", "/v3/schedules"),
    "pagerduty.shift_schedules.update": ("PUT", "/v3/schedules/SCHEDULE_ID"),
    "pagerduty.shift_schedules.delete": ("DELETE", "/v3/schedules/SCHEDULE_ID"),
    "pagerduty.shift_schedules.list_audit_records": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/audit/records",
    ),
    "pagerduty.shift_schedules.list_custom_shifts": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/custom_shifts",
    ),
    "pagerduty.shift_schedules.create_custom_shifts": (
        "POST",
        "/v3/schedules/SCHEDULE_ID/custom_shifts",
    ),
    "pagerduty.shift_schedules.get_custom_shift": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/custom_shifts/CUSTOM_SHIFT_ID",
    ),
    "pagerduty.shift_schedules.update_custom_shift": (
        "PUT",
        "/v3/schedules/SCHEDULE_ID/custom_shifts/CUSTOM_SHIFT_ID",
    ),
    "pagerduty.shift_schedules.delete_custom_shift": (
        "DELETE",
        "/v3/schedules/SCHEDULE_ID/custom_shifts/CUSTOM_SHIFT_ID",
    ),
    "pagerduty.shift_schedules.list_overrides": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/overrides",
    ),
    "pagerduty.shift_schedules.create_overrides": (
        "POST",
        "/v3/schedules/SCHEDULE_ID/overrides",
    ),
    "pagerduty.shift_schedules.get_override": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/overrides/OVERRIDE_ID",
    ),
    "pagerduty.shift_schedules.update_override": (
        "PUT",
        "/v3/schedules/SCHEDULE_ID/overrides/OVERRIDE_ID",
    ),
    "pagerduty.shift_schedules.delete_override": (
        "DELETE",
        "/v3/schedules/SCHEDULE_ID/overrides/OVERRIDE_ID",
    ),
    "pagerduty.shift_schedules.list_rotations": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/rotations",
    ),
    "pagerduty.shift_schedules.create_rotation": (
        "POST",
        "/v3/schedules/SCHEDULE_ID/rotations",
    ),
    "pagerduty.shift_schedules.get_rotation": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID",
    ),
    "pagerduty.shift_schedules.delete_rotation": (
        "DELETE",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID",
    ),
    "pagerduty.shift_schedules.list_rotation_events": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID/events",
    ),
    "pagerduty.shift_schedules.create_rotation_event": (
        "POST",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID/events",
    ),
    "pagerduty.shift_schedules.get_rotation_event": (
        "GET",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID/events/EVENT_ID",
    ),
    "pagerduty.shift_schedules.update_rotation_event": (
        "PUT",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID/events/EVENT_ID",
    ),
    "pagerduty.shift_schedules.delete_rotation_event": (
        "DELETE",
        "/v3/schedules/SCHEDULE_ID/rotations/ROTATION_ID/events/EVENT_ID",
    ),
    "pagerduty.enrichment.list_servicenow_integrations": (
        "GET",
        "/enrichment/integrations/servicenow",
    ),
    "pagerduty.enrichment.create_servicenow_integration": (
        "POST",
        "/enrichment/integrations/servicenow",
    ),
    "pagerduty.enrichment.get_servicenow_integration": (
        "GET",
        "/enrichment/integrations/servicenow/INTEGRATION_ID",
    ),
    "pagerduty.enrichment.delete_servicenow_integration": (
        "DELETE",
        "/enrichment/integrations/servicenow/INTEGRATION_ID",
    ),
    "pagerduty.enrichment.add_servicenow_table": (
        "POST",
        "/enrichment/integrations/servicenow/INTEGRATION_ID/tables",
    ),
    "pagerduty.enrichment.update_servicenow_table": (
        "PUT",
        "/enrichment/integrations/servicenow/INTEGRATION_ID/tables/TABLE_ID",
    ),
    "pagerduty.enrichment.delete_servicenow_table": (
        "DELETE",
        "/enrichment/integrations/servicenow/INTEGRATION_ID/tables/TABLE_ID",
    ),
    "pagerduty.enrichment.enable_servicenow_table": (
        "POST",
        "/enrichment/integrations/servicenow/INTEGRATION_ID/tables/TABLE_ID/enable",
    ),
    "pagerduty.enrichment.test_servicenow_table": (
        "GET",
        "/enrichment/integrations/servicenow/INTEGRATION_ID/tables/TABLE_ID/test",
    ),
    "pagerduty.enrichment.create_servicenow_credentials": (
        "POST",
        "/enrichment/integrations/servicenow/credentials",
    ),
    "pagerduty.enrichment.get_servicenow_credentials": (
        "GET",
        "/enrichment/integrations/servicenow/credentials/CREDENTIALS_ID",
    ),
    "pagerduty.enrichment.update_servicenow_credentials": (
        "PUT",
        "/enrichment/integrations/servicenow/credentials/CREDENTIALS_ID",
    ),
    "pagerduty.enrichment.delete_servicenow_credentials": (
        "DELETE",
        "/enrichment/integrations/servicenow/credentials/CREDENTIALS_ID",
    ),
    "pagerduty.enrichment.query": ("POST", "/enrichment/query"),
    "pagerduty.enrichment.list_schemas": ("GET", "/enrichment/schemas"),
    "pagerduty.enrichment.get_schema": ("GET", "/enrichment/schemas/SCHEMA_ID"),
    "pagerduty.enrichment.create_schema": ("POST", "/enrichment/schemas"),
    "pagerduty.enrichment.update_schema": ("PUT", "/enrichment/schemas/SCHEMA_ID"),
    "pagerduty.enrichment.delete_schema": ("DELETE", "/enrichment/schemas/SCHEMA_ID"),
    "pagerduty.enrichment.list_records": (
        "GET",
        "/enrichment/schemas/SCHEMA_ID/records",
    ),
    "pagerduty.enrichment.delete_record": (
        "DELETE",
        "/enrichment/schemas/SCHEMA_ID/records/RECORD_ID",
    ),
    "pagerduty.event_enrichments.list": ("GET", "/enrichment/event_enrichments"),
    "pagerduty.event_enrichments.get": (
        "GET",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID",
    ),
    "pagerduty.event_enrichments.create": ("POST", "/enrichment/event_enrichments"),
    "pagerduty.event_enrichments.update": (
        "PUT",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID",
    ),
    "pagerduty.event_enrichments.delete": (
        "DELETE",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID",
    ),
    "pagerduty.event_enrichments.get_default": (
        "GET",
        "/enrichment/event_enrichments/default",
    ),
    "pagerduty.event_enrichments.set_default": (
        "PUT",
        "/enrichment/event_enrichments/default",
    ),
    "pagerduty.event_enrichments.list_associations": (
        "GET",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID/associations",
    ),
    "pagerduty.event_enrichments.add_associations": (
        "POST",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID/associations",
    ),
    "pagerduty.event_enrichments.remove_associations": (
        "DELETE",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID/associations",
    ),
    "pagerduty.event_enrichments.get_rules": (
        "GET",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID/rules",
    ),
    "pagerduty.event_enrichments.update_rules": (
        "PUT",
        "/enrichment/event_enrichments/EVENT_ENRICHMENT_ID/rules",
    ),
    "pagerduty.analytics.list_raw_incident_responses": (
        "GET",
        "/analytics/raw/incidents/INCIDENT_ID/responses",
    ),
}


def _sample(name, schema, index=0):
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "integer":
        return 5 + index
    if kind == "boolean":
        return True
    if kind == "object":
        return {"k": name}
    if kind == "array":
        items = schema.get("items", {})
        if items.get("type") == "object":
            return [{"k": name}]
        if "enum" in items:
            return [items["enum"][0]]
        return [f"{name.upper()}_1"]
    return name.upper()


def _sample_params(capability_id):
    props = CAPS[capability_id]["parameter_schema"]["properties"]
    return {k: _sample(k, v, i) for i, (k, v) in enumerate(props.items())}


def _on_wire(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return [_on_wire(v) for v in value]
    return value


def _refs_to_wire(refs, params, target):
    for name, field, ref_type in refs:
        if name not in params:
            continue
        value = params[name]
        if isinstance(value, list):
            target[field] = [{"id": v, "type": ref_type} for v in value]
        else:
            target[field] = {"id": value, "type": ref_type}


def _expected_request(op, params):
    query = {}
    for spec in op.query:
        name, _, wire = spec.partition(":")
        if name in params:
            value = params[name]
            key = wire or (f"{name}[]" if isinstance(value, list) else name)
            query[key] = _on_wire(value)
    if op.page or op.offset_page:
        for name in ("limit", "offset"):
            if name in params:
                query[name] = params[name]
    if op.page and "total" in params:
        query["total"] = _on_wire(params["total"])
    if op.body is None and not op.top and not op.top_refs and not op.defaults:
        return query, None
    obj = {"type": op.obj_type} if op.obj_type else {}
    for spec in op.fields:
        name, _, field = spec.partition(":")
        if name in params:
            obj[field or name] = params[name]
    _refs_to_wire(op.refs, params, obj)
    body = {op.body: obj} if op.body else {}
    for field, value in op.defaults:
        (obj if op.body else body).setdefault(field, value)
    for spec in op.top:
        name, _, field = spec.partition(":")
        if name in params:
            body[field or name] = params[name]
    _refs_to_wire(op.top_refs, params, body)
    return query, body


def _spec_names(specs):
    return {s.partition(":")[0] for s in specs}


def _consumed(op):
    names = set(re.findall(r"{(\w+)}", op.path))
    names |= _spec_names(op.query) | _spec_names(op.fields) | _spec_names(op.top)
    names |= {r[0] for r in op.refs} | {r[0] for r in op.top_refs}
    if op.page:
        names |= {"limit", "offset", "total"}
    if op.offset_page:
        names |= {"limit", "offset"}
    return names


class TestCapabilityRegistry:
    def test_every_capability_has_a_handler(self):
        adapter = _make_adapter()
        with patch("adapter.requests.Session.request") as mock_request:
            mock_request.return_value = MockResponse(200, {"ok": True})
            for cid in CAPS:
                try:
                    adapter.execute(cid, {}, CREDS)
                except ExecutionError as e:
                    assert "unknown capability" not in e.message, cid

    def test_routes_table_covers_every_op(self):
        assert set(ROUTES) == set(OPS)

    def test_op_params_match_schema(self):
        for cid, op in OPS.items():
            schema = CAPS[cid]["parameter_schema"]
            props = set(schema["properties"])
            required = set(schema.get("required", []))
            path_params = set(re.findall(r"{(\w+)}", op.path))
            assert path_params <= required, cid
            assert _consumed(op) - {"total", "offset", "limit"} <= props, cid
            assert props <= _consumed(op), (cid, props - _consumed(op))
            assert set(op.required_body) <= required, cid

    def test_write_scope_is_not_annotated_read(self):
        for cid, cap in CAPS.items():
            if cap["required_scopes"] == ["write"]:
                assert cap["effect"] != "read", cid

    def test_every_scoped_capability_is_in_a_scope_option(self):
        listed = {
            c
            for cap in CAPABILITIES
            for so in cap.get("scope_options", [])
            for c in so["capabilities"]
        }
        for cid, cap in CAPS.items():
            if cap["required_scopes"]:
                assert cid in listed, cid

    def test_param_descriptions_are_short_ui_copy(self):
        def walk(schema, cid):
            for name, prop in schema.get("properties", {}).items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cid, name)
                assert "—" not in desc and "–" not in desc, (cid, name)
                if prop.get("type") == "object":
                    walk(prop, cid)
                if isinstance(prop.get("items"), dict):
                    walk(prop["items"], cid)

        for cid, cap in CAPS.items():
            assert len(cap["description"]) <= 100, cid
            walk(cap["parameter_schema"], cid)

    def test_wire_renames_are_deliberate(self):
        renames = {
            (kind, name, wire)
            for op in OPS.values()
            for kind in ("query", "fields", "top")
            for name, _, wire in (s.partition(":") for s in getattr(op, kind))
            if wire and wire != name
        }
        assert renames == {
            ("fields", "addon_type", "type"),
            ("fields", "channel_type", "type"),
            ("fields", "contact_type", "type"),
            ("fields", "grouping_type", "type"),
            ("fields", "integration_type", "type"),
            ("fields", "priority_id", "id"),
            ("fields", "priority_order", "order"),
            ("fields", "runner_id", "runner"),
            ("query", "delegation_type", "type"),
            ("query", "memory_type", "type"),
            ("query", "reassignment_team_id", "reassignment_team"),
            ("query", "session_type", "type"),
            ("query", "statuses", "status[]"),
            ("top", "value", "cache_variable_data"),
        }

    def test_scope_labels_cover_the_whole_account(self):
        labels = {
            so["scope"]: so["label"]
            for cap in CAPABILITIES
            for so in cap.get("scope_options", [])
        }
        assert labels == {
            "read": "Read all PagerDuty account data, including users and audit logs",
            "write": "Create, change, and delete any PagerDuty account resource",
        }

    def test_contact_methods_accept_whatsapp(self):
        for cid in (
            "pagerduty.users.create_contact_method",
            "pagerduty.users.update_contact_method",
        ):
            enum = CAPS[cid]["parameter_schema"]["properties"]["contact_type"]["enum"]
            assert "whatsapp_contact_method" in enum, cid

    def test_offset_only_lists_do_not_offer_total(self):
        for cid, op in OPS.items():
            if op.offset_page:
                props = CAPS[cid]["parameter_schema"]["properties"]
                assert {"limit", "offset"} <= set(props), cid
                assert "total" not in props, cid

    def test_new_capability_params_have_descriptions(self):
        for cid in OPS:
            for name, prop in CAPS[cid]["parameter_schema"]["properties"].items():
                assert prop.get("description"), (cid, name)


@pytest.mark.parametrize("capability_id", sorted(OPS))
@patch("adapter.requests.Session.request")
def test_declarative_route(mock_request, capability_id):
    op = OPS[capability_id]
    params = _sample_params(capability_id)
    payload = {"id": "OBJ1", "summary": "sample"}
    response = {op.key: payload, "more": False} if op.key else {"id": "OBJ1"}
    mock_request.return_value = MockResponse(200, response)
    creds = {**CREDS, "from_email": "ops@example.com"}

    result = _make_adapter().execute(capability_id, params, creds)

    method, path = ROUTES[capability_id]
    args, kwargs = mock_request.call_args
    assert args[0] == method
    assert args[1] == f"https://api.pagerduty.com{path}"
    assert kwargs["headers"]["Authorization"] == "Bearer test-bearer-token"
    assert ("From" in kwargs["headers"]) == op.actor
    expected_query, expected_body = _expected_request(op, params)
    assert (kwargs.get("params") or {}) == expected_query, capability_id
    assert kwargs.get("json") == expected_body, capability_id
    if op.key:
        assert result[op.key] == payload
        assert result["more"] is False
    else:
        assert result["id"] == "OBJ1"


class TestRouteBehaviour:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_offset_only_list_drops_total(self, mock_request):
        mock_request.return_value = MockResponse(200, {"orchestrations": []})
        self.adapter.execute(
            "pagerduty.event_orchestrations.list",
            {"limit": 500, "offset": 20, "total": True},
            CREDS,
        )
        assert mock_request.call_args[1]["params"] == {"limit": 100, "offset": 20}

    @patch("adapter.requests.Session.request")
    def test_services_create_builds_references(self, mock_request):
        mock_request.return_value = MockResponse(201, {"service": {"id": "S1"}})
        result = self.adapter.execute(
            "pagerduty.services.create",
            {"name": "API", "escalation_policy_id": "EP1", "team_ids": ["T1", "T2"]},
            CREDS,
        )
        body = mock_request.call_args[1]["json"]
        assert body == {
            "service": {
                "type": "service",
                "name": "API",
                "escalation_policy": {
                    "id": "EP1",
                    "type": "escalation_policy_reference",
                },
                "teams": [
                    {"id": "T1", "type": "team_reference"},
                    {"id": "T2", "type": "team_reference"},
                ],
            }
        }
        assert result == {"service": {"id": "S1"}}

    @patch("adapter.requests.Session.request")
    def test_merge_sends_incident_references(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, {"user": {"email": "alice@example.com"}}),
            MockResponse(200, {"incident": {"id": "P1"}}),
        ]
        self.adapter.execute(
            "pagerduty.incidents.merge",
            {"incident_id": "P1", "source_incident_ids": ["P2", "P3"]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/incidents/P1/merge")
        assert kwargs["headers"]["From"] == "alice@example.com"
        assert kwargs["json"] == {
            "source_incidents": [
                {"id": "P2", "type": "incident_reference"},
                {"id": "P3", "type": "incident_reference"},
            ]
        }

    def test_missing_required_body_param(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.merge", {"incident_id": "P1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "source_incident_ids" in exc.value.message

    def test_missing_path_param(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.services.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_required_query_param(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.schedules.list_overrides",
                {"schedule_id": "S1", "since": "2026-01-01T00:00:00Z"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "until" in exc.value.message

    @patch("adapter.requests.Session.request")
    def test_path_params_are_percent_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"service": {"id": "x"}})
        self.adapter.execute(
            "pagerduty.services.list_enablements", {"service_id": "a/b?c"}, CREDS
        )
        assert mock_request.call_args[0][1] == (
            "https://api.pagerduty.com/services/a%2Fb%3Fc/enablements"
        )

    def test_dot_segments_are_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.tags.get", {"tag_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_existing_handlers_encode_path_params(self, mock_request):
        mock_request.return_value = MockResponse(200, {"incident": {"id": "x"}})
        self.adapter.execute("pagerduty.incidents.get", {"incident_id": "a/b"}, CREDS)
        assert mock_request.call_args[0][1].endswith("/incidents/a%2Fb")

    @patch("adapter.requests.Session.request")
    def test_delete_returns_success(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "pagerduty.teams.delete",
            {"team_id": "T1", "reassignment_team_id": "T2"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "DELETE"
        assert kwargs["params"] == {"reassignment_team": "T2"}
        assert result == {"success": True}

    @patch("adapter.requests.Session.request")
    def test_cursor_pagination_passes_through(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"records": [{"id": "R1"}], "limit": 10, "next_cursor": "abc"}
        )
        result = self.adapter.execute(
            "pagerduty.audit_records.list",
            {"cursor": "prev", "limit": 10, "actions": ["update"]},
            CREDS,
        )
        query = mock_request.call_args[1]["params"]
        assert query == {"cursor": "prev", "limit": 10, "actions[]": ["update"]}
        assert result == {"records": [{"id": "R1"}], "limit": 10, "next_cursor": "abc"}

    @patch("adapter.requests.Session.request")
    def test_offset_pagination_caps_limit(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"tags": [], "limit": 100, "offset": 200, "more": True, "total": 900}
        )
        result = self.adapter.execute(
            "pagerduty.tags.list", {"limit": 500, "offset": 200, "total": True}, CREDS
        )
        query = mock_request.call_args[1]["params"]
        assert query == {"limit": 100, "offset": 200, "total": "true"}
        assert result["more"] is True and result["total"] == 900

    @patch("adapter.requests.Session.request")
    def test_contact_method_type_param_maps_to_type(self, mock_request):
        mock_request.return_value = MockResponse(201, {"contact_method": {"id": "C1"}})
        self.adapter.execute(
            "pagerduty.users.create_contact_method",
            {
                "user_id": "U1",
                "contact_type": "sms_contact_method",
                "label": "Mobile",
                "address": "5555550100",
                "country_code": 1,
            },
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "contact_method": {
                "type": "sms_contact_method",
                "label": "Mobile",
                "address": "5555550100",
                "country_code": 1,
            }
        }

    @patch("adapter.requests.Session.request")
    def test_review_status_filter_is_not_bracketed(self, mock_request):
        mock_request.return_value = MockResponse(200, {"incident_reviews": []})
        self.adapter.execute(
            "pagerduty.incident_reviews.list", {"status": ["completed"]}, CREDS
        )
        assert mock_request.call_args[1]["params"] == {"status": ["completed"]}


class TestCredentialScrubbing:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_integration_key_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"integration": {"id": "I1", "integration_key": "abcdef1234567890wxyz"}},
        )
        result = self.adapter.execute(
            "pagerduty.services.get_integration",
            {"service_id": "S1", "integration_id": "I1"},
            CREDS,
        )
        assert result["integration"]["integration_key"] == "***wxyz"

    @patch("adapter.requests.Session.request")
    def test_webhook_secret_masked_in_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "webhook_subscriptions": [
                    {"id": "W1", "delivery_method": {"secret": "s3cr3tvalue9876"}},
                    {"id": "W2", "delivery_method": {"secret": None}},
                ]
            },
        )
        result = self.adapter.execute("pagerduty.webhook_subscriptions.list", {}, CREDS)
        subs = result["webhook_subscriptions"]
        assert subs[0]["delivery_method"]["secret"] == "***9876"
        assert subs[1]["delivery_method"]["secret"] is None

    @patch("adapter.requests.Session.request")
    def test_oauth_client_secret_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"oauth_client": {"id": "O1", "client_secret": "topsecretvalue"}}
        )
        result = self.adapter.execute(
            "pagerduty.webhook_subscriptions.create_oauth_client",
            {
                "name": "n",
                "client_id": "cid",
                "client_secret": "topsecretvalue",
                "token_url": "https://auth.example.com/token",
            },
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "oauth_client": {
                "name": "n",
                "client_id": "cid",
                "client_secret": "topsecretvalue",
                "token_url": "https://auth.example.com/token",
                "grant_type": "client_credentials",
            }
        }
        assert result["oauth_client"]["client_secret"] == "***alue"

    @patch("adapter.requests.Session.request")
    def test_workflow_connection_secrets_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"connection": [{"id": "C1", "name": "jira", "secrets": {"token": "abc"}}]},
        )
        result = self.adapter.execute(
            "pagerduty.workflow_integrations.get_connection",
            {"integration_id": "WI1", "connection_id": "C1"},
            CREDS,
        )
        assert result == {
            "connection": [{"id": "C1", "name": "jira", "secrets": "***"}]
        }

    @patch("adapter.requests.Session.request")
    def test_workflow_connection_create_wraps_body(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"connection": [{"id": "C1", "name": "http", "secrets": None}]}
        )
        result = self.adapter.execute(
            "pagerduty.workflow_integrations.create_connection",
            {
                "integration_id": "http-api",
                "name": "http",
                "service_url": "https://hooks.example.com",
                "secrets": {"Authentication Headers": "x-api-key: 1234abcd"},
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/workflows/integrations/http-api/connections",
        )
        assert kwargs["json"] == {
            "connection": {
                "name": "http",
                "service_url": "https://hooks.example.com",
                "secrets": {"Authentication Headers": "x-api-key: 1234abcd"},
            }
        }
        assert result == {"connection": [{"id": "C1", "name": "http", "secrets": None}]}

    @patch("adapter.requests.Session.request")
    def test_servicenow_credentials_password_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "credentials": {
                    "id": "CR1",
                    "instance_endpoint": "https://acme.service-now.com",
                    "user": "integration_user",
                    "password": "hunter22",
                }
            },
        )
        result = self.adapter.execute(
            "pagerduty.enrichment.create_servicenow_credentials",
            {
                "instance_endpoint": "https://acme.service-now.com",
                "user": "integration_user",
                "password": "hunter22",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/enrichment/integrations/servicenow/credentials",
        )
        assert kwargs["json"] == {
            "credentials": {
                "instance_endpoint": "https://acme.service-now.com",
                "user": "integration_user",
                "password": "hunter22",
            }
        }
        assert result["credentials"]["password"] == "***er22"
        assert result["credentials"]["user"] == "integration_user"

    @patch("adapter.requests.Session.request")
    def test_servicenow_credentials_get_without_password(self, mock_request):
        creds = {"id": "CR1", "user": "integration_user", "deleted_at": None}
        mock_request.return_value = MockResponse(200, {"credentials": creds})
        result = self.adapter.execute(
            "pagerduty.enrichment.get_servicenow_credentials",
            {"credentials_id": "CR1"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert (args[0], args[1]) == (
            "GET",
            "https://api.pagerduty.com/enrichment/integrations/servicenow/credentials/CR1",
        )
        assert result == {"credentials": creds}

    def test_servicenow_credentials_create_requires_password(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.enrichment.create_servicenow_credentials",
                {"instance_endpoint": "https://acme.service-now.com", "user": "u"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "password" in exc.value.message

    @patch("adapter.requests.Session.request")
    def test_regenerated_private_url_key_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"private_url_key": "ABCDEFGHIJKLMNOP"}
        )
        result = self.adapter.execute(
            "pagerduty.users.regenerate_private_url_key", {"user_id": "U1"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/users/U1/regenerate_private_url_key",
        )
        assert "json" not in kwargs
        assert result == {"private_url_key": "***MNOP"}


class TestCompositeBodies:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_bulk_update_incidents(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"incidents": [{"id": "P1", "status": "resolved"}]}
        )
        result = self.adapter.execute(
            "pagerduty.incidents.bulk_update",
            {"incident_ids": ["P1", "P2"], "status": "resolved"},
            {**CREDS, "from_email": "ops@example.com"},
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("PUT", "https://api.pagerduty.com/incidents")
        assert kwargs["headers"]["From"] == "ops@example.com"
        assert kwargs["json"] == {
            "incidents": [
                {"id": "P1", "type": "incident_reference", "status": "resolved"},
                {"id": "P2", "type": "incident_reference", "status": "resolved"},
            ]
        }
        assert result["incidents"][0]["status"] == "resolved"

    def test_bulk_update_needs_a_change(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.bulk_update", {"incident_ids": ["P1"]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_bulk_update_alerts(self, mock_request):
        mock_request.return_value = MockResponse(200, {"alerts": [{"id": "A1"}]})
        result = self.adapter.execute(
            "pagerduty.incidents.bulk_update_alerts",
            {"incident_id": "P1", "alert_ids": ["A1"], "status": "resolved"},
            {**CREDS, "from_email": "ops@example.com"},
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "PUT",
            "https://api.pagerduty.com/incidents/P1/alerts",
        )
        assert kwargs["json"] == {
            "alerts": [{"id": "A1", "type": "alert_reference", "status": "resolved"}]
        }
        assert result == {"alerts": [{"id": "A1"}]}

    @patch("adapter.requests.Session.request")
    def test_create_responder_request(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"responder_request": {"id": "RR1"}}
        )
        result = self.adapter.execute(
            "pagerduty.incidents.create_responder_request",
            {
                "incident_id": "P1",
                "requester_id": "U1",
                "message": "need db help",
                "user_ids": ["U2"],
                "escalation_policy_ids": ["EP1"],
            },
            {**CREDS, "from_email": "ops@example.com"},
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/incidents/P1/responder_requests",
        )
        assert kwargs["json"] == {
            "requester_id": "U1",
            "message": "need db help",
            "responder_request_targets": [
                {"responder_request_target": {"id": "U2", "type": "user_reference"}},
                {
                    "responder_request_target": {
                        "id": "EP1",
                        "type": "escalation_policy_reference",
                    }
                },
            ],
        }
        assert result == {"responder_request": {"id": "RR1"}}

    def test_responder_request_needs_targets(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.incidents.create_responder_request",
                {"incident_id": "P1", "requester_id": "U1", "message": "m"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_cancel_responder_requests(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"responder_request_targets": [{"id": "U2"}]}
        )
        self.adapter.execute(
            "pagerduty.incidents.cancel_responder_requests",
            {"incident_id": "P1", "requester_id": "U1", "user_ids": ["U2"]},
            {**CREDS, "from_email": "ops@example.com"},
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "PUT",
            "https://api.pagerduty.com/incidents/P1/responder_requests/cancel",
        )
        assert kwargs["json"] == {
            "requester_id": "U1",
            "responder_request_targets": [{"id": "U2", "type": "user_reference"}],
        }

    @patch("adapter.requests.Session.request")
    def test_associate_dependencies(self, mock_request):
        mock_request.return_value = MockResponse(200, {"relationships": [{"id": "D1"}]})
        result = self.adapter.execute(
            "pagerduty.service_dependencies.associate",
            {
                "relationships": [
                    {"supporting_service_id": "S1", "dependent_service_id": "BS1"}
                ]
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/service_dependencies/associate",
        )
        assert kwargs["json"] == {
            "relationships": [
                {
                    "supporting_service": {"id": "S1", "type": "service"},
                    "dependent_service": {"id": "BS1", "type": "business_service"},
                }
            ]
        }
        assert result == {"relationships": [{"id": "D1"}]}

    @patch("adapter.requests.Session.request")
    def test_disassociate_dependencies(self, mock_request):
        mock_request.return_value = MockResponse(200, {"relationships": []})
        self.adapter.execute(
            "pagerduty.service_dependencies.disassociate",
            {
                "relationships": [
                    {
                        "supporting_service_id": "S1",
                        "supporting_service_type": "service",
                        "dependent_service_id": "S2",
                        "dependent_service_type": "service",
                    }
                ]
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/service_dependencies/disassociate")
        rel = kwargs["json"]["relationships"][0]
        assert rel["dependent_service"] == {"id": "S2", "type": "service"}

    def test_dependency_needs_both_ids(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.service_dependencies.associate",
                {"relationships": [{"supporting_service_id": "S1"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_change_entity_tags(self, mock_request):
        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute(
            "pagerduty.tags.change_entity_tags",
            {
                "entity_type": "teams",
                "entity_id": "T1",
                "add_labels": ["db"],
                "add_tag_ids": ["TG1"],
                "remove_tag_ids": ["TG2"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/teams/T1/change_tags",
        )
        assert kwargs["json"] == {
            "add": [
                {"type": "tag", "label": "db"},
                {"type": "tag_reference", "id": "TG1"},
            ],
            "remove": [{"type": "tag_reference", "id": "TG2"}],
        }
        assert result == {"success": True}

    def test_change_entity_tags_needs_a_change(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.tags.change_entity_tags",
                {"entity_type": "teams", "entity_id": "T1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_webhook_subscription(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "webhook_subscription": {
                    "id": "W1",
                    "delivery_method": {"secret": "whsec_abcdef123456"},
                }
            },
        )
        result = self.adapter.execute(
            "pagerduty.webhook_subscriptions.create",
            {
                "url": "https://hooks.example.com/pd",
                "events": ["incident.triggered"],
                "filter_type": "service_reference",
                "filter_id": "S1",
                "custom_headers": [{"name": "X-Env", "value": "prod"}],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/webhook_subscriptions",
        )
        assert kwargs["json"] == {
            "webhook_subscription": {
                "type": "webhook_subscription",
                "delivery_method": {
                    "type": "http_delivery_method",
                    "url": "https://hooks.example.com/pd",
                    "custom_headers": [{"name": "X-Env", "value": "prod"}],
                },
                "events": ["incident.triggered"],
                "filter": {"type": "service_reference", "id": "S1"},
            }
        }
        assert result["webhook_subscription"]["delivery_method"]["secret"] == "***3456"

    @patch("adapter.requests.Session.request")
    def test_account_webhook_needs_no_filter_id(self, mock_request):
        mock_request.return_value = MockResponse(200, {"webhook_subscription": {}})
        self.adapter.execute(
            "pagerduty.webhook_subscriptions.create",
            {
                "url": "https://hooks.example.com/pd",
                "events": ["incident.resolved"],
                "filter_type": "account_reference",
            },
            CREDS,
        )
        body = mock_request.call_args[1]["json"]["webhook_subscription"]
        assert body["filter"] == {"type": "account_reference"}

    @patch("adapter.requests.Session.request")
    def test_render_template(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"templated_fields": {"message": "hi"}, "warnings": None, "errors": []},
        )
        result = self.adapter.execute(
            "pagerduty.templates.render",
            {
                "template_id": "TP1",
                "incident_id": "P1",
                "status_update_message": "rolling back",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/templates/TP1/render",
        )
        assert kwargs["json"] == {
            "incident_id": "P1",
            "status_update": {"message": "rolling back"},
        }
        assert result["templated_fields"] == {"message": "hi"}


class TestAnalyticsAndSecurity:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_raw_incidents_body_and_cursor(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": "P1"}], "first": "a", "last": "z", "more": True}
        )
        result = self.adapter.execute(
            "pagerduty.analytics.list_raw_incidents",
            {
                "filters": {"created_at_start": "2026-01-01T00:00:00Z"},
                "limit": 50,
                "starting_after": "m",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/analytics/raw/incidents",
        )
        assert kwargs["json"] == {
            "filters": {"created_at_start": "2026-01-01T00:00:00Z"},
            "limit": 50,
            "starting_after": "m",
        }
        assert result == {
            "data": [{"id": "P1"}],
            "more": True,
            "first": "a",
            "last": "z",
        }

    @patch("adapter.requests.Session.request")
    def test_session_configuration_type_query(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"session_configurations": [{"type": "web"}]}
        )
        self.adapter.execute(
            "pagerduty.session_configurations.update",
            {
                "session_type": "web",
                "absolute_session_ttl": 86400,
                "idle_session_ttl": 3600,
            },
            CREDS,
        )
        kwargs = mock_request.call_args[1]
        assert kwargs["params"] == {"type": "web"}
        assert kwargs["json"] == {
            "session_configuration": {
                "absolute_session_ttl": 86400,
                "idle_session_ttl": 3600,
            }
        }

    def test_session_configuration_delete_needs_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("pagerduty.session_configurations.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEventOrchestrations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_routing_keys_masked_in_orchestration_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "orchestrations": [
                    {
                        "id": "O1",
                        "integrations": [
                            {
                                "id": "I1",
                                "parameters": {"routing_key": "R0abcdefgh1234"},
                            }
                        ],
                    }
                ],
                "more": False,
            },
        )
        result = self.adapter.execute(
            "pagerduty.event_orchestrations.list", {"sort_by": "name:asc"}, CREDS
        )
        assert mock_request.call_args[1]["params"] == {"sort_by": "name:asc"}
        integration = result["orchestrations"][0]["integrations"][0]
        assert integration["parameters"]["routing_key"] == "***1234"

    @patch("adapter.requests.Session.request")
    def test_create_integration_masks_routing_key(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {"integration": {"id": "I1", "parameters": {"routing_key": "R0zzzz9876"}}},
        )
        result = self.adapter.execute(
            "pagerduty.event_orchestrations.create_integration",
            {"orchestration_id": "O1", "label": "Datadog"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/event_orchestrations/O1/integrations",
        )
        assert kwargs["json"] == {"integration": {"label": "Datadog"}}
        assert result["integration"]["parameters"]["routing_key"] == "***9876"

    @patch("adapter.requests.Session.request")
    def test_set_service_active_sends_false(self, mock_request):
        mock_request.return_value = MockResponse(200, {"active": False})
        result = self.adapter.execute(
            "pagerduty.event_orchestrations.set_service_active",
            {"service_id": "S1", "active": False},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == (
            "https://api.pagerduty.com/event_orchestrations/services/S1/active"
        )
        assert kwargs["json"] == {"active": False}
        assert result == {"active": False}

    @patch("adapter.requests.Session.request")
    def test_cache_variable_data_body(self, mock_request):
        mock_request.return_value = MockResponse(200, {"cache_variable_data": 85.1})
        self.adapter.execute(
            "pagerduty.event_orchestrations.set_service_cache_variable_data",
            {"service_id": "S1", "cache_variable_id": "CV1", "value": 85.1},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "PUT",
            "https://api.pagerduty.com/event_orchestrations/services/S1"
            "/cache_variables/CV1/data",
        )
        assert kwargs["json"] == {"cache_variable_data": 85.1}

    @patch("adapter.requests.Session.request")
    def test_cache_variable_create_body(self, mock_request):
        mock_request.return_value = MockResponse(201, {"cache_variable": {"id": "CV1"}})
        self.adapter.execute(
            "pagerduty.event_orchestrations.create_cache_variable",
            {
                "orchestration_id": "O1",
                "name": "count",
                "configuration": {"type": "trigger_event_count", "ttl_seconds": 30},
            },
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "cache_variable": {
                "name": "count",
                "configuration": {"type": "trigger_event_count", "ttl_seconds": 30},
            }
        }


class TestStatusPages:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_post_update_builds_references(self, mock_request):
        mock_request.return_value = MockResponse(201, {"post_update": {"id": "U1"}})
        impacted = [
            {
                "service": {"id": "SV1", "type": "status_page_service"},
                "impact": {"id": "IM1", "type": "status_page_impact"},
            }
        ]
        result = self.adapter.execute(
            "pagerduty.status_pages.create_post_update",
            {
                "status_page_id": "SP1",
                "post_id": "PO1",
                "message": "Investigating",
                "status_id": "ST1",
                "severity_id": "SE1",
                "impacted_services": impacted,
                "notify_subscribers": False,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/status_pages/SP1/posts/PO1/post_updates",
        )
        assert kwargs["json"] == {
            "post_update": {
                "type": "status_page_post_update",
                "message": "Investigating",
                "impacted_services": impacted,
                "notify_subscribers": False,
                "update_frequency_ms": None,
                "post": {"id": "PO1", "type": "status_page_post"},
                "status": {"id": "ST1", "type": "status_page_status"},
                "severity": {"id": "SE1", "type": "status_page_severity"},
            }
        }
        assert result == {"post_update": {"id": "U1"}}

    @patch("adapter.requests.Session.request")
    def test_update_post_update_keeps_given_frequency(self, mock_request):
        mock_request.return_value = MockResponse(200, {"post_update": {"id": "U1"}})
        self.adapter.execute(
            "pagerduty.status_pages.update_post_update",
            {
                "status_page_id": "SP1",
                "post_id": "PO1",
                "post_update_id": "U1",
                "message": "Fixed",
                "status_id": "ST1",
                "severity_id": "SE1",
                "impacted_services": [{"service": {"id": "SV1"}}],
                "notify_subscribers": True,
                "update_frequency_ms": 1800000,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/status_pages/SP1/posts/PO1/post_updates/U1")
        assert kwargs["json"]["post_update"]["update_frequency_ms"] == 1800000

    @patch("adapter.requests.Session.request")
    def test_create_subscription_references_page(self, mock_request):
        mock_request.return_value = MockResponse(201, {"subscription": {"id": "SB1"}})
        self.adapter.execute(
            "pagerduty.status_pages.create_subscription",
            {
                "status_page_id": "SP1",
                "channel": "email",
                "contact": "ops@example.com",
                "subscribable_object": {"id": "SP1", "type": "status_page"},
            },
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "subscription": {
                "type": "status_page_subscription",
                "channel": "email",
                "contact": "ops@example.com",
                "subscribable_object": {"id": "SP1", "type": "status_page"},
                "status_page": {"id": "SP1", "type": "status_page"},
            }
        }

    @patch("adapter.requests.Session.request")
    def test_list_posts_filters_and_paging(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"posts": [{"id": "PO1"}], "more": True, "offset": 0, "limit": 10}
        )
        result = self.adapter.execute(
            "pagerduty.status_pages.list_posts",
            {
                "status_page_id": "SP1",
                "post_type": "incident",
                "statuses": ["ST1", "ST2"],
                "limit": 10,
            },
            CREDS,
        )
        assert mock_request.call_args[1]["params"] == {
            "post_type": "incident",
            "status[]": ["ST1", "ST2"],
            "limit": 10,
        }
        assert result == {
            "posts": [{"id": "PO1"}],
            "more": True,
            "offset": 0,
            "limit": 10,
        }

    def test_post_update_requires_severity(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.status_pages.create_post_update",
                {
                    "status_page_id": "SP1",
                    "post_id": "PO1",
                    "message": "m",
                    "status_id": "ST1",
                    "impacted_services": [{"service": {"id": "SV1"}}],
                    "notify_subscribers": True,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "severity_id" in exc.value.message


class TestAutomationActions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_invoke_wraps_incident_metadata(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"invocation": {"id": "INV1", "state": "prepared"}}
        )
        result = self.adapter.execute(
            "pagerduty.automation_actions.invoke",
            {"action_id": "A1", "incident_id": "Q1", "alert_id": "AL1"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/automation_actions/actions/A1/invocations",
        )
        assert kwargs["json"] == {
            "invocation": {"metadata": {"incident_id": "Q1", "alert_id": "AL1"}}
        }
        assert result == {"invocation": {"id": "INV1", "state": "prepared"}}

    def test_invoke_requires_incident(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.automation_actions.invoke", {"action_id": "A1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_invoke_rejects_path_traversal(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.automation_actions.invoke",
                {"action_id": "..", "incident_id": "Q1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_action_body(self, mock_request):
        mock_request.return_value = MockResponse(201, {"action": {"id": "A1"}})
        self.adapter.execute(
            "pagerduty.automation_actions.create",
            {
                "name": "restart",
                "description": "Restart the app",
                "action_type": "script",
                "runner_id": "R1",
                "action_data_reference": {"script": "systemctl restart app"},
                "service_ids": ["S1"],
            },
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "action": {
                "action_type": "script",
                "name": "restart",
                "description": "Restart the app",
                "runner": "R1",
                "action_data_reference": {"script": "systemctl restart app"},
                "services": [{"id": "S1", "type": "service_reference"}],
            }
        }

    @patch("adapter.requests.Session.request")
    def test_associate_team_sends_reference(self, mock_request):
        mock_request.return_value = MockResponse(201, {"team": {"id": "T1"}})
        self.adapter.execute(
            "pagerduty.automation_actions.associate_runner_team",
            {"runner_id": "R1", "team_id": "T1"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (
            args[1] == "https://api.pagerduty.com/automation_actions/runners/R1/teams"
        )
        assert kwargs["json"] == {"team": {"id": "T1", "type": "team_reference"}}

    @patch("adapter.requests.Session.request")
    def test_runner_api_key_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"runner": {"id": "R1", "runbook_api_key": "rbk_secret_value_42"}}
        )
        result = self.adapter.execute(
            "pagerduty.automation_actions.create_runner",
            {
                "runner_type": "runbook",
                "name": "rba",
                "description": "Runbook host",
                "runbook_base_uri": "acme.runbook.pagerduty.cloud",
                "runbook_api_key": "rbk_secret_value_42",
            },
            CREDS,
        )
        assert result["runner"]["runbook_api_key"] == "***e_42"


class TestShiftSchedules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_schedule_with_teams(self, mock_request):
        mock_request.return_value = MockResponse(201, {"schedule": {"id": "SC1"}})
        result = self.adapter.execute(
            "pagerduty.shift_schedules.create",
            {"name": "Eng", "time_zone": "UTC", "team_ids": ["T1"]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == ("POST", "https://api.pagerduty.com/v3/schedules")
        assert kwargs["json"] == {
            "schedule": {
                "name": "Eng",
                "time_zone": "UTC",
                "teams": [{"id": "T1", "type": "team_reference"}],
            }
        }
        assert result == {"schedule": {"id": "SC1"}}

    @patch("adapter.requests.Session.request")
    def test_list_schedules_team_filter(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"schedules": [{"id": "SC1"}], "more": False, "limit": 25}
        )
        self.adapter.execute(
            "pagerduty.shift_schedules.list",
            {"team_ids": ["T1", "T2"], "query": "eng", "limit": 500},
            CREDS,
        )
        assert mock_request.call_args[1]["params"] == {
            "query": "eng",
            "team_ids[]": ["T1", "T2"],
            "limit": 100,
        }

    def test_list_overrides_needs_range(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.shift_schedules.list_overrides",
                {"schedule_id": "SC1", "since": "2026-01-01T00:00:00Z"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "until" in exc.value.message

    @patch("adapter.requests.Session.request")
    def test_create_rotation_sends_no_body(self, mock_request):
        mock_request.return_value = MockResponse(201, {"rotation": {"id": "RO1"}})
        result = self.adapter.execute(
            "pagerduty.shift_schedules.create_rotation", {"schedule_id": "SC1"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/v3/schedules/SC1/rotations",
        )
        assert kwargs.get("json") is None
        assert result == {"rotation": {"id": "RO1"}}

    @patch("adapter.requests.Session.request")
    def test_update_override_typed_body(self, mock_request):
        mock_request.return_value = MockResponse(200, {"override": {"id": "OV1"}})
        self.adapter.execute(
            "pagerduty.shift_schedules.update_override",
            {
                "schedule_id": "SC1",
                "override_id": "OV1",
                "start_time": "2026-03-01T09:00:00Z",
                "end_time": "2026-03-01T17:00:00Z",
                "overriding_member": {"type": "user_member", "user_id": "U1"},
            },
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "override": {
                "type": "override_shift",
                "start_time": "2026-03-01T09:00:00Z",
                "end_time": "2026-03-01T17:00:00Z",
                "overriding_member": {"type": "user_member", "user_id": "U1"},
            }
        }


class TestEnrichment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_upload_csv_sends_text_body(self, mock_request):
        mock_request.return_value = MockResponse(
            202, {"upload_id": "UP1", "schema_id": "SC1", "status": "accepted"}
        )
        result = self.adapter.execute(
            "pagerduty.enrichment.upload_records_csv",
            {"schema_id": "SC1", "csv": "host,owner\nweb1,ops\n", "filename": "h.csv"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/enrichment/schemas/SC1/records",
        )
        assert kwargs["headers"]["Content-Type"] == "text/csv"
        assert kwargs["headers"]["Authorization"] == "Bearer test-bearer-token"
        assert kwargs["data"] == b"host,owner\nweb1,ops\n"
        assert kwargs["params"] == {"filename": "h.csv"}
        assert "json" not in kwargs
        assert result["upload_id"] == "UP1"

    def test_upload_csv_rejects_oversized_payload(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "pagerduty.enrichment.upload_records_csv",
                {"schema_id": "SC1", "csv": "x" * 1_000_001},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_query_body(self, mock_request):
        mock_request.return_value = MockResponse(200, {"records": [{"id": "R1"}]})
        result = self.adapter.execute(
            "pagerduty.enrichment.query",
            {"schema_id": "SC1", "query": [{"field": "host", "value": "web1"}]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "POST",
            "https://api.pagerduty.com/enrichment/query",
        )
        assert kwargs["json"] == {
            "schema_id": "SC1",
            "query": [{"field": "host", "value": "web1"}],
        }
        assert result == {"records": [{"id": "R1"}]}

    @patch("adapter.requests.Session.request")
    def test_set_default_event_enrichment(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"default": {"id": "EE1"}, "previous_default": {"id": "EE0"}}
        )
        result = self.adapter.execute(
            "pagerduty.event_enrichments.set_default",
            {"event_enrichment_id": "EE1"},
            CREDS,
        )
        assert mock_request.call_args[1]["json"] == {
            "default": {"id": "EE1", "type": "event_enrichment_reference"}
        }
        assert result == {"default": {"id": "EE1"}, "previous_default": {"id": "EE0"}}

    @patch("adapter.requests.Session.request")
    def test_remove_associations_sends_delete_body(self, mock_request):
        mock_request.return_value = MockResponse(200, {"status": "ok"})
        assoc = [{"id": "S1", "type": "service_reference"}]
        self.adapter.execute(
            "pagerduty.event_enrichments.remove_associations",
            {"event_enrichment_id": "EE1", "associations": assoc},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "DELETE",
            "https://api.pagerduty.com/enrichment/event_enrichments/EE1/associations",
        )
        assert kwargs["json"] == {"associations": assoc}


class TestAnalyticsIncidentResponses:
    @patch("adapter.requests.Session.request")
    def test_options_sent_as_json_body(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "incident_id": "Q1",
                "limit": 10,
                "order": "asc",
                "responses": [{"responder_id": "U1"}],
            },
        )
        result = _make_adapter().execute(
            "pagerduty.analytics.list_raw_incident_responses",
            {"incident_id": "Q1", "limit": 10, "order": "asc"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert (args[0], args[1]) == (
            "GET",
            "https://api.pagerduty.com/analytics/raw/incidents/Q1/responses",
        )
        assert kwargs["json"] == {"limit": 10, "order": "asc"}
        assert result == {"responses": [{"responder_id": "U1"}], "limit": 10}
