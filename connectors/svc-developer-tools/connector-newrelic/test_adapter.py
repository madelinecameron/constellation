"""Tests for the New Relic adapter. Uses unittest.mock to mock the requests library."""

import json as _json
from unittest.mock import patch

import pytest
from adapter import NewRelicAdapter
from capabilities import CAPABILITIES
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)

CREDS = {"access_token": "NRAK-test-api-key"}


class MockResponse:
    def __init__(self, status_code, json_data=None, headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.text = _json.dumps(json_data) if json_data else ""
        self.headers = headers or {}
        self.content = b"x" if json_data else b""

    def json(self):
        return self._json


def _make_adapter() -> NewRelicAdapter:
    a = NewRelicAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


def gql_response(data):
    """Build a standard NerdGraph response."""
    return {"data": data}


def gql_error(message):
    """Build a NerdGraph error response."""
    return {"errors": [{"message": message}]}


class TestGetUser:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_user(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "user": {
                            "id": 12345,
                            "email": "alice@example.com",
                            "name": "Alice",
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute("newrelic.get_user", {}, CREDS)

        assert result["user"]["id"] == 12345
        assert result["user"]["email"] == "alice@example.com"
        _, kwargs = mock_post.call_args
        assert kwargs["headers"]["Api-Key"] == "NRAK-test-api-key"

    @patch("adapter.requests.Session.request")
    def test_unauthorized_raises_invalid_token(self, mock_post):
        mock_post.return_value = MockResponse(200, gql_error("UNAUTHORIZED token"))

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.get_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_probes_get_user_once(self, mock_request):
        mock_request.return_value = MockResponse(
            200, gql_response({"actor": {"user": {"id": 1, "email": "a@b.c"}}})
        )

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "newrelic.get_user"
        assert mock_request.call_count == 1
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == "https://api.newrelic.com/graphql"
        assert "actor" in kwargs["json"]["query"]

    @patch("adapter.requests.Session.request")
    def test_verify_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"error": "unauthorized"})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "newrelic.get_user")
        assert not cap.get("destructive")


class TestNrqlQuery:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_results(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"actor": {"account": {"nrql": {"results": [{"count": 42}]}}}}
            ),
        )

        result = self.adapter.execute(
            "newrelic.nrql.query",
            {
                "account_id": 12345,
                "query": "SELECT count(*) FROM Transaction SINCE 1 hour ago",
            },
            CREDS,
        )

        assert result["results"] == [{"count": 42}]
        _, kwargs = mock_post.call_args
        assert kwargs["headers"]["Api-Key"] == "NRAK-test-api-key"

    def test_missing_account_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.nrql.query", {"query": "SELECT 1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_query(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.nrql.query", {"account_id": 12345}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSearchEntities:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_entities(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {
                                        "guid": "MTIzNHxBUE18QVBQTElDQVRJT058NTY3OA",
                                        "name": "my-service",
                                        "entityType": "APM_APPLICATION_ENTITY",
                                        "domain": "APM",
                                        "type": "APPLICATION",
                                        "reporting": True,
                                        "alertSeverity": "NOT_CONFIGURED",
                                        "tags": [
                                            {"key": "language", "values": ["python"]}
                                        ],
                                    }
                                ],
                                "nextCursor": None,
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.entities.search",
            {
                "query": "domain = 'APM' AND type = 'APPLICATION'",
            },
            CREDS,
        )

        assert len(result["entities"]) == 1
        assert result["entities"][0]["name"] == "my-service"
        assert result["entities"][0]["tags"]["language"] == ["python"]
        assert "next_cursor" not in result

    @patch("adapter.requests.Session.request")
    def test_pagination(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {
                                        "guid": "abc",
                                        "name": "svc",
                                        "entityType": "APM_APPLICATION_ENTITY",
                                        "domain": "APM",
                                        "type": "APPLICATION",
                                        "reporting": True,
                                        "alertSeverity": None,
                                        "tags": [],
                                    }
                                ],
                                "nextCursor": "cursor123",
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.entities.search", {"query": "name = 'svc'"}, CREDS
        )
        assert result["next_cursor"] == "cursor123"

    def test_missing_query(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.entities.search", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetEntity:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_entity(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "guid": "abc123",
                            "name": "my-app",
                            "entityType": "APM_APPLICATION_ENTITY",
                            "domain": "APM",
                            "type": "APPLICATION",
                            "reporting": True,
                            "alertSeverity": "CRITICAL",
                            "tags": [{"key": "env", "values": ["production"]}],
                            "applicationId": 5678,
                            "language": "python",
                            "runningAgentVersions": {
                                "minVersion": "8.0.0",
                                "maxVersion": "8.1.0",
                            },
                            "settings": {"apdexTarget": 0.5},
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.entities.get", {"guid": "abc123"}, CREDS
        )

        entity = result["entity"]
        assert entity["name"] == "my-app"
        assert entity["application_id"] == 5678
        assert entity["language"] == "python"
        assert entity["apdex_target"] == 0.5

    @patch("adapter.requests.Session.request")
    def test_entity_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entity": None}})
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.entities.get", {"guid": "bad-guid"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_missing_guid(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.entities.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetGoldenMetrics:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_metrics(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "goldenMetrics": {
                                "metrics": [
                                    {
                                        "name": "responseTimeMs",
                                        "title": "Response time",
                                        "unit": "MS",
                                        "query": "SELECT average(duration) FROM Transaction",
                                    },
                                    {
                                        "name": "throughput",
                                        "title": "Throughput",
                                        "unit": "REQUESTS_PER_MINUTE",
                                        "query": "SELECT rate(count(*), 1 minute) FROM Transaction",
                                    },
                                ]
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.entities.get_golden_metrics", {"guid": "abc"}, CREDS
        )

        assert len(result["metrics"]) == 2
        assert result["metrics"][0]["name"] == "responseTimeMs"
        assert result["metrics"][1]["unit"] == "REQUESTS_PER_MINUTE"


class TestListDashboards:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_dashboards(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {
                                        "guid": "dash1",
                                        "name": "Production Overview",
                                        "permissions": "PUBLIC_READ_WRITE",
                                        "owner": {"email": "user@example.com"},
                                        "createdAt": "2026-01-01T00:00:00Z",
                                        "updatedAt": "2026-01-15T00:00:00Z",
                                    }
                                ],
                                "nextCursor": None,
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.dashboards.list", {"account_id": 12345}, CREDS
        )

        assert len(result["dashboards"]) == 1
        assert result["dashboards"][0]["name"] == "Production Overview"
        assert result["dashboards"][0]["owner_email"] == "user@example.com"

    def test_missing_account_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.dashboards.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetDashboard:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_dashboard_details(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "guid": "dash1",
                            "name": "Production Overview",
                            "description": "Main prod dashboard",
                            "permissions": "PUBLIC_READ_WRITE",
                            "owner": {"email": "user@example.com"},
                            "createdAt": "2026-01-01",
                            "updatedAt": "2026-01-15",
                            "pages": [
                                {
                                    "guid": "page1",
                                    "name": "Overview",
                                    "widgets": [
                                        {
                                            "id": "widget1",
                                            "title": "Throughput",
                                            "visualization": {"id": "viz.line"},
                                            "rawConfiguration": {
                                                "nrqlQueries": [
                                                    {
                                                        "query": "SELECT rate(count(*), 1 minute) FROM Transaction"
                                                    }
                                                ]
                                            },
                                        }
                                    ],
                                }
                            ],
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.dashboards.get", {"guid": "dash1"}, CREDS
        )

        dash = result["dashboard"]
        assert dash["name"] == "Production Overview"
        assert len(dash["pages"]) == 1
        assert dash["pages"][0]["widgets"][0]["title"] == "Throughput"
        assert dash["pages"][0]["widgets"][0]["visualization"] == "viz.line"

    @patch("adapter.requests.Session.request")
    def test_dashboard_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entity": None}})
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.dashboards.get", {"guid": "bad"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestCreateDashboard:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_dashboard(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "dashboardCreate": {
                        "entityResult": {"guid": "new-dash", "name": "My Dashboard"},
                        "errors": None,
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.dashboards.create",
            {
                "account_id": 12345,
                "name": "My Dashboard",
                "pages": [{"name": "Page 1", "widgets": []}],
            },
            CREDS,
        )

        assert result["dashboard"]["guid"] == "new-dash"
        assert result["dashboard"]["name"] == "My Dashboard"

    @patch("adapter.requests.Session.request")
    def test_create_dashboard_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "dashboardCreate": {
                        "entityResult": None,
                        "errors": [
                            {
                                "description": "Invalid widget configuration",
                                "type": "INVALID_INPUT",
                            }
                        ],
                    }
                }
            ),
        )

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "newrelic.dashboards.create",
                {
                    "account_id": 12345,
                    "name": "Bad Dashboard",
                    "pages": [{"name": "Page 1", "widgets": []}],
                },
                CREDS,
            )

    def test_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.dashboards.create",
                {
                    "account_id": 12345,
                    "pages": [{"name": "Page 1"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteDashboard:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_dashboard(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"dashboardDelete": {"status": "SUCCESS", "errors": None}}),
        )

        result = self.adapter.execute(
            "newrelic.dashboards.delete", {"guid": "dash1"}, CREDS
        )

        assert result["deleted"] is True
        assert result["guid"] == "dash1"


class TestListAlertPolicies:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_policies(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {
                                "policiesSearch": {
                                    "policies": [
                                        {
                                            "id": "pol1",
                                            "name": "Default Policy",
                                            "incidentPreference": "PER_POLICY",
                                        },
                                    ],
                                    "nextCursor": None,
                                    "totalCount": 1,
                                }
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.alerts.list_policies", {"account_id": 12345}, CREDS
        )

        assert len(result["policies"]) == 1
        assert result["policies"][0]["name"] == "Default Policy"
        assert result["total_count"] == 1


class TestListAlertConditions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_conditions(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {
                                "nrqlConditionsSearch": {
                                    "nrqlConditions": [
                                        {
                                            "id": "cond1",
                                            "name": "High Error Rate",
                                            "enabled": True,
                                            "nrql": {
                                                "query": "SELECT count(*) FROM TransactionError"
                                            },
                                            "terms": [
                                                {
                                                    "threshold": 5,
                                                    "thresholdDuration": 300,
                                                    "thresholdOccurrences": "ALL",
                                                    "operator": "ABOVE",
                                                    "priority": "CRITICAL",
                                                }
                                            ],
                                        },
                                    ],
                                    "nextCursor": None,
                                    "totalCount": 1,
                                }
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.alerts.list_conditions",
            {
                "account_id": 12345,
                "policy_id": "pol1",
            },
            CREDS,
        )

        assert len(result["conditions"]) == 1
        assert result["conditions"][0]["name"] == "High Error Rate"
        assert (
            result["conditions"][0]["nrql_query"]
            == "SELECT count(*) FROM TransactionError"
        )

    def test_missing_policy_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.list_conditions", {"account_id": 12345}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateAlertCondition:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_condition(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "alertsNrqlConditionStaticCreate": {
                        "id": "new-cond",
                        "name": "High Latency",
                        "enabled": True,
                        "nrql": {"query": "SELECT average(duration) FROM Transaction"},
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.alerts.create_condition",
            {
                "account_id": 12345,
                "policy_id": "pol1",
                "name": "High Latency",
                "nrql_query": "SELECT average(duration) FROM Transaction",
                "terms": [
                    {
                        "threshold": 1.0,
                        "thresholdDuration": 300,
                        "thresholdOccurrences": "ALL",
                        "operator": "ABOVE",
                        "priority": "CRITICAL",
                    }
                ],
            },
            CREDS,
        )

        assert result["condition"]["id"] == "new-cond"
        assert result["condition"]["name"] == "High Latency"

    def test_missing_terms(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.create_condition",
                {
                    "account_id": 12345,
                    "policy_id": "pol1",
                    "name": "Test",
                    "nrql_query": "SELECT 1",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateDeploymentMarker:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_marker(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "changeTrackingCreateDeployment": {
                        "deployment": {
                            "deploymentId": "dep1",
                            "entityGuid": "abc123",
                            "version": "v1.2.3",
                            "description": "Production release",
                            "timestamp": "2026-03-29T00:00:00Z",
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.deployments.create_marker",
            {
                "entity_guid": "abc123",
                "version": "v1.2.3",
                "description": "Production release",
                "user": "deploy-bot",
                "commit": "abc123def",
            },
            CREDS,
        )

        dep = result["deployment"]
        assert dep["deployment_id"] == "dep1"
        assert dep["version"] == "v1.2.3"

    def test_missing_version(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.deployments.create_marker",
                {
                    "entity_guid": "abc123",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_post):
        mock_post.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.nrql.query", {"account_id": 1, "query": "SELECT 1"}, CREDS
            )
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_post):
        mock_post.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.nrql.query", {"account_id": 1, "query": "SELECT 1"}, CREDS
            )
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_post):
        mock_post.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.nrql.query", {"account_id": 1, "query": "SELECT 1"}, CREDS
            )
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_post):
        mock_post.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.nrql.query", {"account_id": 1, "query": "SELECT 1"}, CREDS
            )
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_graphql_error_raises_upstream(self, mock_post):
        mock_post.return_value = MockResponse(200, gql_error("Something went wrong"))

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "newrelic.nrql.query", {"account_id": 1, "query": "SELECT 1"}, CREDS
            )

    @patch("adapter.requests.Session.request")
    def test_graphql_unauthorized_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_error("UNAUTHORIZED: invalid API key")
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.nrql.query", {"account_id": 1, "query": "SELECT 1"}, CREDS
            )
        assert exc.value.code == INVALID_TOKEN


# ---------------------------------------------------------------------------
# Phase-2 net-new capabilities
# ---------------------------------------------------------------------------


class TestCreateAlertPolicy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_policy(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "alertsPolicyCreate": {
                        "id": "p-1",
                        "name": "Prod alerts",
                        "incidentPreference": "PER_POLICY",
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.alerts.create_policy",
            {
                "account_id": 1,
                "name": "Prod alerts",
                "incident_preference": "PER_POLICY",
            },
            CREDS,
        )

        assert result["policy"]["id"] == "p-1"


class TestDeleteAlertPolicy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_policy(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsPolicyDelete": {"id": "p-1"}})
        )

        result = self.adapter.execute(
            "newrelic.alerts.delete_policy",
            {"account_id": 1, "policy_id": "p-1"},
            CREDS,
        )

        assert result["deleted"] is True
        assert result["policy_id"] == "p-1"


class TestDeleteAlertCondition:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_condition(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsConditionDelete": {"id": "c-1"}})
        )

        result = self.adapter.execute(
            "newrelic.alerts.delete_condition",
            {"account_id": 1, "condition_id": "c-1"},
            CREDS,
        )

        assert result["deleted"] is True
        assert result["condition_id"] == "c-1"


class TestSyntheticsMonitors:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_monitors(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {
                                        "guid": "g-1",
                                        "name": "Login monitor",
                                        "monitorType": "SIMPLE",
                                        "period": 5,
                                        "monitorSummary": {
                                            "status": "PASSING",
                                            "locationsRunning": 3,
                                            "locationsFailing": 0,
                                        },
                                    }
                                ],
                                "nextCursor": None,
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.synthetics.list_monitors", {"account_id": 1}, CREDS
        )

        assert len(result["monitors"]) == 1
        assert result["monitors"][0]["status"] == "PASSING"

    @patch("adapter.requests.Session.request")
    def test_get_monitor(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "guid": "g-1",
                            "name": "Login monitor",
                            "monitorType": "SIMPLE",
                            "period": 5,
                            "monitoredUrl": "https://example.com/login",
                            "monitorSummary": {
                                "status": "PASSING",
                                "locationsRunning": 3,
                                "locationsFailing": 0,
                            },
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.synthetics.get_monitor", {"guid": "g-1"}, CREDS
        )

        assert result["monitor"]["monitored_url"] == "https://example.com/login"

    @patch("adapter.requests.Session.request")
    def test_get_monitor_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entity": None}})
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.synthetics.get_monitor", {"guid": "missing"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestWorkloads:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_workloads(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "workload": {
                                "collections": [
                                    {
                                        "guid": "wg-1",
                                        "name": "Checkout",
                                        "description": "Checkout services",
                                        "permalink": "https://one.newrelic.com/...",
                                        "createdAt": 1,
                                        "updatedAt": 2,
                                    }
                                ]
                            }
                        }
                    }
                }
            ),
        )

        result = self.adapter.execute(
            "newrelic.workloads.list", {"account_id": 1}, CREDS
        )

        assert len(result["workloads"]) == 1
        assert result["workloads"][0]["name"] == "Checkout"

    def test_missing_account_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.workloads.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEntitySearchFragments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_dashboards_list_uses_outline_fragment(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entitySearch": {"results": {}}}})
        )
        self.adapter.execute("newrelic.dashboards.list", {"account_id": 1}, CREDS)
        query = mock_post.call_args.kwargs["json"]["query"]
        assert "... on DashboardEntityOutline" in query

    @patch("adapter.requests.Session.request")
    def test_synthetics_list_uses_outline_fragment(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entitySearch": {"results": {}}}})
        )
        self.adapter.execute(
            "newrelic.synthetics.list_monitors", {"account_id": 1}, CREDS
        )
        query = mock_post.call_args.kwargs["json"]["query"]
        assert "... on SyntheticMonitorEntityOutline" in query

    @patch("adapter.requests.Session.request")
    def test_conditions_search_criteria_input_type(self, mock_post):
        mock_post.return_value = MockResponse(200, gql_response({}))
        self.adapter.execute(
            "newrelic.alerts.list_conditions",
            {"account_id": 1, "policy_id": "9"},
            CREDS,
        )
        query = mock_post.call_args.kwargs["json"]["query"]
        assert "AlertsNrqlConditionsSearchCriteriaInput" in query


def _sent(mock):
    return mock.call_args.kwargs["json"]


class TestCapabilityDeclarations:
    def test_every_capability_has_handler_and_scope_option(self):

        adapter = _make_adapter()
        options = {
            o["scope"]: o["capabilities"]
            for c in CAPABILITIES
            for o in c.get("scope_options", [])
        }
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        for cap in CAPABILITIES:
            for scope in cap["required_scopes"]:
                assert cap["capability_id"] in options[scope]
            with patch("adapter.requests.Session.request") as mock_post:
                mock_post.return_value = MockResponse(200, gql_response({}))
                try:
                    adapter.execute(cap["capability_id"], {}, CREDS)
                except ExecutionError as e:
                    assert "unknown capability" not in e.message

    def test_enum_sources_point_at_list_capabilities(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                if "x-enum-from" in prop:
                    assert prop["x-enum-from"] in ids, (cap["capability_id"], name)
                    assert prop.get("x-enum-value-path", "$.").startswith("$."), name

    def test_writes_are_destructive(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            if "nerdgraph:write" in cap["required_scopes"]:
                assert cap.get("destructive") is True, cap["capability_id"]

    def test_param_descriptions_are_short_and_dash_free(self):
        from capabilities import CAPABILITIES

        def walk(node):
            if isinstance(node, dict):
                if isinstance(node.get("description"), str):
                    yield node["description"]
                for v in node.values():
                    yield from walk(v)
            elif isinstance(node, list):
                for v in node:
                    yield from walk(v)

        for cap in CAPABILITIES:
            for desc in walk(cap["parameter_schema"]):
                assert len(desc) <= 100, desc
                assert "—" not in desc and "–" not in desc, desc


class TestAccounts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_accounts(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "accounts": [
                            {"id": 1, "name": "Prod"},
                            {"id": 2, "name": "Dev"},
                        ]
                    }
                }
            ),
        )
        result = self.adapter.execute("newrelic.accounts.list", {}, CREDS)
        assert result == {
            "accounts": [{"id": 1, "name": "Prod"}, {"id": 2, "name": "Dev"}]
        }
        assert mock_post.call_args.args[0] == "POST"
        assert mock_post.call_args.args[1] == "https://api.newrelic.com/graphql"
        assert "accounts {" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_get_organization(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"actor": {"organization": {"id": "org-1", "name": "Acme"}}}),
        )
        result = self.adapter.execute("newrelic.accounts.get_organization", {}, CREDS)
        assert result["organization"] == {"id": "org-1", "name": "Acme"}
        assert "organization {" in _sent(mock_post)["query"]


class TestNrqlQueryAccounts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cross_account_query(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "nrql": {"results": [{"count": 3}], "metadata": {"facets": []}}
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.nrql.query_accounts",
            {
                "account_ids": [1, "2"],
                "query": "SELECT count(*) FROM Log",
                "timeout": 30,
            },
            CREDS,
        )
        assert result["results"] == [{"count": 3}]
        sent = _sent(mock_post)
        assert sent["variables"] == {
            "accountIds": [1, 2],
            "nrql": "SELECT count(*) FROM Log",
            "timeout": 30,
        }
        assert "nrql(accounts: $accountIds" in sent["query"]

    def test_rejects_non_integer_account(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.nrql.query_accounts",
                {"account_ids": ["abc"], "query": "SELECT 1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestEntityTagsAndRelationships:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_many(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entities": [
                            {
                                "guid": "g1",
                                "name": "svc",
                                "accountId": 1,
                                "tags": [{"key": "env", "values": ["prod"]}],
                            }
                        ]
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.entities.get_many", {"guids": ["g1"]}, CREDS
        )
        assert result["entities"][0]["tags"] == {"env": ["prod"]}
        assert result["entities"][0]["account_id"] == 1
        assert _sent(mock_post)["variables"] == {"guids": ["g1"]}

    def test_get_many_rejects_too_many(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.entities.get_many",
                {"guids": [str(i) for i in range(26)]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_add_tags(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"taggingAddTagsToEntity": {"errors": []}})
        )
        result = self.adapter.execute(
            "newrelic.entities.add_tags",
            {"guid": "g1", "tags": {"team": ["core"], "env": "prod"}},
            CREDS,
        )
        assert result == {"updated": True, "guid": "g1"}
        sent = _sent(mock_post)
        assert "taggingAddTagsToEntity(guid: $guid, tags: $tags)" in sent["query"]
        assert sent["variables"]["tags"] == [
            {"key": "team", "values": ["core"]},
            {"key": "env", "values": ["prod"]},
        ]

    @patch("adapter.requests.Session.request")
    def test_replace_tags_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "taggingReplaceTagsOnEntity": {
                        "errors": [{"message": "bad key", "type": "INVALID"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.entities.replace_tags",
                {"guid": "g1", "tags": {"a": ["b"]}},
                CREDS,
            )
        assert exc.value.message == "bad key"

    @patch("adapter.requests.Session.request")
    def test_delete_tags(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"taggingDeleteTagFromEntity": {"errors": []}})
        )
        result = self.adapter.execute(
            "newrelic.entities.delete_tags", {"guid": "g1", "keys": ["team"]}, CREDS
        )
        assert result["deleted"] is True
        assert _sent(mock_post)["variables"] == {"guid": "g1", "tagKeys": ["team"]}

    @patch("adapter.requests.Session.request")
    def test_delete_tag_values(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"taggingDeleteTagValuesFromEntity": {"errors": []}})
        )
        self.adapter.execute(
            "newrelic.entities.delete_tag_values",
            {"guid": "g1", "tags": {"team": ["a", "b"]}},
            CREDS,
        )
        assert _sent(mock_post)["variables"]["tagValues"] == [
            {"key": "team", "value": "a"},
            {"key": "team", "value": "b"},
        ]

    @patch("adapter.requests.Session.request")
    def test_list_relationships(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "relatedEntities": {
                                "results": [
                                    {
                                        "type": "CALLS",
                                        "createdAt": 1,
                                        "source": {
                                            "guid": "g1",
                                            "accountId": 1,
                                            "entity": {"name": "a"},
                                        },
                                        "target": {
                                            "guid": "g2",
                                            "accountId": 1,
                                            "entity": {"name": "b"},
                                        },
                                    }
                                ],
                                "nextCursor": "c2",
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.entities.list_relationships",
            {"guid": "g1", "cursor": "c1"},
            CREDS,
        )
        assert result["relationships"][0]["target"]["name"] == "b"
        assert result["next_cursor"] == "c2"
        assert _sent(mock_post)["variables"] == {"guid": "g1", "cursor": "c1"}

    @patch("adapter.requests.Session.request")
    def test_list_relationships_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entity": None}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.entities.list_relationships", {"guid": "x"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_create_and_delete_relationship(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "entityRelationshipUserDefinedCreateOrReplace": {"errors": []},
                    "entityRelationshipUserDefinedDelete": {"errors": []},
                }
            ),
        )
        params = {"source_guid": "g1", "target_guid": "g2", "type": "CALLS"}
        result = self.adapter.execute(
            "newrelic.entities.create_relationship", params, CREDS
        )
        assert result["relationship"]["type"] == "CALLS"
        assert (
            "entityRelationshipUserDefinedCreateOrReplace" in _sent(mock_post)["query"]
        )
        result = self.adapter.execute(
            "newrelic.entities.delete_relationship",
            {"source_guid": "g1", "target_guid": "g2"},
            CREDS,
        )
        assert result["deleted"] is True
        assert _sent(mock_post)["variables"] == {
            "sourceEntityGuid": "g1",
            "targetEntityGuid": "g2",
        }


class TestDashboardsExtended:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "dashboardUpdate": {
                        "entityResult": {"guid": "d1", "name": "New", "updatedAt": "t"},
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.dashboards.update",
            {
                "guid": "d1",
                "name": "New",
                "permissions": "PRIVATE",
                "pages": [{"name": "P", "widgets": []}],
            },
            CREDS,
        )
        assert result["dashboard"] == {"guid": "d1", "name": "New", "updated_at": "t"}
        assert mock_post.call_count == 1
        sent = _sent(mock_post)
        assert "dashboardUpdate(guid: $guid, dashboard: $dashboard)" in sent["query"]
        assert sent["variables"]["dashboard"] == {
            "name": "New",
            "permissions": "PRIVATE",
            "pages": [{"name": "P", "widgets": []}],
        }

    @patch("adapter.requests.Session.request")
    def test_update_keeps_current_permissions(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response(
                    {"actor": {"entity": {"permissions": "PUBLIC_READ_ONLY"}}}
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {"dashboardUpdate": {"entityResult": {"guid": "d1"}, "errors": []}}
                ),
            ),
        ]
        self.adapter.execute(
            "newrelic.dashboards.update",
            {"guid": "d1", "name": "New", "pages": [{"name": "P", "widgets": []}]},
            CREDS,
        )
        calls = [c.kwargs["json"] for c in mock_post.call_args_list]
        assert "permissions" in calls[0]["query"]
        assert calls[0]["variables"] == {"guid": "d1"}
        assert calls[1]["variables"]["dashboard"]["permissions"] == "PUBLIC_READ_ONLY"

    @patch("adapter.requests.Session.request")
    def test_update_missing_dashboard_raises_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entity": None}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.dashboards.update",
                {"guid": "d1", "name": "New", "pages": [{"name": "P"}]},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert mock_post.call_count == 1

    @patch("adapter.requests.Session.request")
    def test_update_accepts_pages_from_get(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"dashboardUpdate": {"entityResult": {"guid": "d1"}, "errors": []}}
            ),
        )
        page = {
            "guid": "p1",
            "name": "P",
            "widgets": [
                {
                    "id": "w1",
                    "title": "Errors",
                    "visualization": "viz.line",
                    "layout": {"column": 1, "row": 1, "width": 4, "height": 3},
                    "configuration": {"nrqlQueries": [{"query": "SELECT 1"}]},
                }
            ],
        }
        self.adapter.execute(
            "newrelic.dashboards.update",
            {"guid": "d1", "name": "N", "permissions": "PRIVATE", "pages": [page]},
            CREDS,
        )
        assert _sent(mock_post)["variables"]["dashboard"]["pages"] == [
            {
                "guid": "p1",
                "name": "P",
                "widgets": [
                    {
                        "id": "w1",
                        "title": "Errors",
                        "visualization": {"id": "viz.line"},
                        "layout": {"column": 1, "row": 1, "width": 4, "height": 3},
                        "rawConfiguration": {"nrqlQueries": [{"query": "SELECT 1"}]},
                    }
                ],
            }
        ]

    @patch("adapter.requests.Session.request")
    def test_update_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "dashboardUpdate": {
                        "errors": [{"description": "invalid widget", "type": "INVALID"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.dashboards.update",
                {
                    "guid": "d1",
                    "name": "New",
                    "permissions": "PRIVATE",
                    "pages": [{"name": "P"}],
                },
                CREDS,
            )
        assert exc.value.message == "invalid widget"
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "error_type,code",
        [
            ("DASHBOARD_NOT_FOUND", NOT_FOUND),
            ("FORBIDDEN_OPERATION", INVALID_TOKEN),
            ("UNAUTHORIZED_ACCOUNT", INVALID_TOKEN),
            ("INVALID_INPUT", BAD_REQUEST),
            ("SOMETHING_ELSE", UPSTREAM_ERROR),
            (None, UPSTREAM_ERROR),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_payload_error_type_maps_to_code(self, mock_post, error_type, code):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "dashboardUndelete": {
                        "errors": [{"description": "nope", "type": error_type}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.dashboards.undelete", {"guid": "d1"}, CREDS)
        assert exc.value.code == code
        assert exc.value.message == "nope"

    @patch("adapter.requests.Session.request")
    def test_undelete(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"dashboardUndelete": {"errors": []}})
        )
        result = self.adapter.execute(
            "newrelic.dashboards.undelete", {"guid": "d1"}, CREDS
        )
        assert result == {"restored": True, "guid": "d1"}
        assert "dashboardUndelete(guid: $guid)" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_update_page(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"dashboardUpdatePage": {"errors": []}})
        )
        self.adapter.execute(
            "newrelic.dashboards.update_page",
            {"page_guid": "p1", "name": "Main", "widgets": [{"title": "W"}]},
            CREDS,
        )
        assert _sent(mock_post)["variables"] == {
            "guid": "p1",
            "page": {"name": "Main", "widgets": [{"title": "W"}]},
        }

    @patch("adapter.requests.Session.request")
    def test_update_widgets(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"dashboardUpdateWidgetsInPage": {"errors": []}})
        )
        self.adapter.execute(
            "newrelic.dashboards.update_widgets",
            {"page_guid": "p1", "widgets": [{"id": "w1", "title": "T"}]},
            CREDS,
        )
        sent = _sent(mock_post)
        assert "dashboardUpdateWidgetsInPage" in sent["query"]
        assert sent["variables"]["widgets"] == [{"id": "w1", "title": "T"}]

    @patch("adapter.requests.Session.request")
    def test_create_snapshot_url(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"dashboardCreateSnapshotUrl": "https://snap"})
        )
        result = self.adapter.execute(
            "newrelic.dashboards.create_snapshot_url", {"page_guid": "p1"}, CREDS
        )
        assert result == {"url": "https://snap", "page_guid": "p1"}
        sent = _sent(mock_post)
        assert "dashboardCreateSnapshotUrl(guid: $guid)" in sent["query"]
        assert sent["variables"] == {"guid": "p1"}

    def test_update_page_requires_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.dashboards.update_page", {"page_guid": "p1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_page_requires_widgets(self, mock_post):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.dashboards.update_page",
                {"page_guid": "p1", "name": "Renamed"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        mock_post.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_get_dashboard_returns_widget_layout(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "guid": "d1",
                            "pages": [
                                {
                                    "guid": "p1",
                                    "widgets": [
                                        {
                                            "id": "w1",
                                            "visualization": {"id": "viz.area"},
                                            "layout": {"row": 1},
                                        }
                                    ],
                                }
                            ],
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute("newrelic.dashboards.get", {"guid": "d1"}, CREDS)
        widget = result["dashboard"]["pages"][0]["widgets"][0]
        assert widget["layout"] == {"row": 1}
        assert widget["visualization"] == "viz.area"
        assert "layout { column row width height }" in _sent(mock_post)["query"]


class TestAlertsExtended:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_policy(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {
                                "policy": {
                                    "id": "7",
                                    "name": "P",
                                    "incidentPreference": "PER_POLICY",
                                    "accountId": 1,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.get_policy", {"account_id": 1, "policy_id": "7"}, CREDS
        )
        assert result["policy"]["incident_preference"] == "PER_POLICY"
        assert _sent(mock_post)["variables"] == {"accountId": 1, "id": "7"}

    @patch("adapter.requests.Session.request")
    def test_get_policy_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"account": {"alerts": {"policy": None}}}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.get_policy", {"account_id": 1, "policy_id": "7"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_update_policy(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"alertsPolicyUpdate": {"id": "7", "name": "Renamed"}}),
        )
        result = self.adapter.execute(
            "newrelic.alerts.update_policy",
            {"account_id": 1, "policy_id": "7", "name": "Renamed"},
            CREDS,
        )
        assert result["policy"]["name"] == "Renamed"
        sent = _sent(mock_post)
        assert "alertsPolicyUpdate" in sent["query"]
        assert sent["variables"]["policy"] == {"name": "Renamed"}

    def test_update_policy_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.update_policy",
                {"account_id": 1, "policy_id": "7"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_search_conditions(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {
                                "nrqlConditionsSearch": {
                                    "nrqlConditions": [
                                        {
                                            "id": "c1",
                                            "name": "Errors",
                                            "nrql": {"query": "SELECT 1"},
                                            "baselineDirection": "UPPER_ONLY",
                                        }
                                    ],
                                    "nextCursor": "n",
                                    "totalCount": 5,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.search_conditions",
            {"account_id": 1, "name_like": "Err"},
            CREDS,
        )
        assert result["conditions"][0]["nrql_query"] == "SELECT 1"
        assert result["conditions"][0]["baseline_direction"] == "UPPER_ONLY"
        assert result["total_count"] == 5
        assert result["next_cursor"] == "n"
        assert _sent(mock_post)["variables"]["searchCriteria"] == {"nameLike": "Err"}

    @patch("adapter.requests.Session.request")
    def test_get_condition(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {"nrqlCondition": {"id": "c1", "policyId": "7"}}
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.get_condition",
            {"account_id": 1, "condition_id": "c1"},
            CREDS,
        )
        assert result["condition"]["policy_id"] == "7"
        sent = _sent(mock_post)
        assert "nrqlCondition(id: $id)" in sent["query"]
        assert sent["variables"] == {"accountId": 1, "id": "c1"}

    @patch("adapter.requests.Session.request")
    def test_update_condition(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"alertsNrqlConditionStaticUpdate": {"id": "c1", "enabled": False}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.update_condition",
            {
                "account_id": 1,
                "condition_id": "c1",
                "enabled": False,
                "nrql_query": "SELECT 2",
            },
            CREDS,
        )
        assert result["condition"]["enabled"] is False
        sent = _sent(mock_post)
        assert "AlertsNrqlConditionUpdateStaticInput" in sent["query"]
        assert sent["variables"] == {
            "accountId": 1,
            "id": "c1",
            "condition": {"enabled": False, "nrql": {"query": "SELECT 2"}},
        }

    @patch("adapter.requests.Session.request")
    def test_create_baseline_condition(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsNrqlConditionBaselineCreate": {"id": "c9"}})
        )
        terms = [{"threshold": 3, "operator": "ABOVE", "priority": "CRITICAL"}]
        result = self.adapter.execute(
            "newrelic.alerts.create_baseline_condition",
            {
                "account_id": 1,
                "policy_id": "7",
                "name": "Anomaly",
                "nrql_query": "SELECT count(*) FROM Transaction",
                "terms": terms,
                "baseline_direction": "UPPER_ONLY",
            },
            CREDS,
        )
        assert result["condition"]["id"] == "c9"
        sent = _sent(mock_post)
        assert (
            "alertsNrqlConditionBaselineCreate(accountId: $accountId, policyId: $policyId"
            in sent["query"]
        )
        assert sent["variables"]["policyId"] == "7"
        assert sent["variables"]["condition"]["baselineDirection"] == "UPPER_ONLY"
        assert sent["variables"]["condition"]["enabled"] is True

    @patch("adapter.requests.Session.request")
    def test_update_baseline_condition(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsNrqlConditionBaselineUpdate": {"id": "c9"}})
        )
        self.adapter.execute(
            "newrelic.alerts.update_baseline_condition",
            {"account_id": 1, "condition_id": "c9", "baseline_direction": "LOWER_ONLY"},
            CREDS,
        )
        sent = _sent(mock_post)
        assert "AlertsNrqlConditionUpdateBaselineInput" in sent["query"]
        assert sent["variables"]["condition"] == {"baselineDirection": "LOWER_ONLY"}


class TestMutingRules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {"mutingRules": [{"id": "m1", "name": "Maint"}]}
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.list_muting_rules", {"account_id": 1}, CREDS
        )
        assert result["muting_rules"][0]["id"] == "m1"
        sent = _sent(mock_post)
        assert "mutingRules {" in sent["query"]
        assert sent["variables"] == {"accountId": 1}

    @patch("adapter.requests.Session.request")
    def test_get_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"account": {"alerts": {"mutingRule": None}}}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.get_muting_rule",
                {"account_id": 1, "rule_id": "m1"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsMutingRuleCreate": {"id": "m2"}})
        )
        condition = {
            "operator": "AND",
            "conditions": [
                {"attribute": "policyId", "operator": "EQUALS", "values": ["7"]}
            ],
        }
        result = self.adapter.execute(
            "newrelic.alerts.create_muting_rule",
            {
                "account_id": 1,
                "name": "Maint",
                "condition": condition,
                "action_on_window_ended": "DO_NOTHING",
            },
            CREDS,
        )
        assert result["muting_rule"]["id"] == "m2"
        assert _sent(mock_post)["variables"]["rule"] == {
            "enabled": True,
            "name": "Maint",
            "condition": condition,
            "actionOnMutingRuleWindowEnded": "DO_NOTHING",
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "alertsMutingRuleUpdate": {"id": "m2", "enabled": False},
                    "alertsMutingRuleDelete": {"id": "m2"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.update_muting_rule",
            {"account_id": 1, "rule_id": "m2", "enabled": False},
            CREDS,
        )
        assert result["muting_rule"]["enabled"] is False
        assert _sent(mock_post)["variables"]["rule"] == {"enabled": False}
        result = self.adapter.execute(
            "newrelic.alerts.delete_muting_rule",
            {"account_id": 1, "rule_id": "m2"},
            CREDS,
        )
        assert result == {"deleted": True, "rule_id": "m2"}


class TestIssues:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_issues_sends_opt_in_header(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "aiIssues": {
                                "issues": {
                                    "issues": [{"issueId": "i1", "state": "ACTIVATED"}],
                                    "nextCursor": "n1",
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.list_issues",
            {
                "account_id": 1,
                "states": ["ACTIVATED"],
                "start_time": 1000,
                "end_time": 2000,
            },
            CREDS,
        )
        assert result["issues"][0]["issueId"] == "i1"
        assert result["next_cursor"] == "n1"
        kwargs = mock_post.call_args.kwargs
        assert kwargs["headers"]["nerd-graph-unsafe-experimental-opt-in"] == "AiIssues"
        assert kwargs["json"]["variables"] == {
            "accountId": 1,
            "filter": {"states": ["ACTIVATED"]},
            "timeWindow": {"startTime": 1000, "endTime": 2000},
        }

    def test_list_issues_needs_both_window_ends(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.list_issues", {"account_id": 1, "start_time": 5}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_incidents(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "aiIssues": {
                                "incidents": {"incidents": [{"incidentId": "x"}]}
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.list_incidents",
            {"account_id": 1, "priority": "CRITICAL"},
            CREDS,
        )
        assert result["incidents"] == [{"incidentId": "x"}]
        assert "AiIssuesNewRelicIncident" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_acknowledge_and_resolve(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "aiIssuesAckIssue": {
                        "error": None,
                        "result": {"action": "ACK", "issueId": "i1"},
                    },
                    "aiIssuesResolveIssue": {
                        "error": None,
                        "result": {"action": "RESOLVE", "issueId": "i1"},
                    },
                }
            ),
        )
        params = {"account_id": 1, "issue_id": "i1"}
        result = self.adapter.execute(
            "newrelic.alerts.acknowledge_issue", params, CREDS
        )
        assert result == {"issue_id": "i1", "action": "ACK"}
        result = self.adapter.execute("newrelic.alerts.resolve_issue", params, CREDS)
        assert result["action"] == "RESOLVE"
        assert _sent(mock_post)["variables"] == {"accountId": 1, "issueId": "i1"}

    @patch("adapter.requests.Session.request")
    def test_unacknowledge_business_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"aiIssuesUnackIssue": {"error": "issue is closed"}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.unacknowledge_issue",
                {"account_id": 1, "issue_id": "i1"},
                CREDS,
            )
        assert exc.value.message == "issue is closed"


class TestNotifications:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_destinations(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "aiNotifications": {
                                "destinations": {
                                    "entities": [{"id": "d1", "name": "Ops email"}],
                                    "nextCursor": "c",
                                    "totalCount": 1,
                                    "error": None,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.notifications.list_destinations",
            {"account_id": 1, "type": "EMAIL"},
            CREDS,
        )
        assert result["destinations"][0]["id"] == "d1"
        assert result["next_cursor"] == "c"
        sent = _sent(mock_post)
        assert "AiNotificationsDestinationFilter" in sent["query"]
        assert "auth" not in sent["query"]
        assert sent["variables"]["filters"] == {"type": "EMAIL"}

    @patch("adapter.requests.Session.request")
    def test_list_channels_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "aiNotifications": {
                                "channels": {
                                    "error": {"description": "denied", "type": "X"}
                                }
                            }
                        }
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.notifications.list_channels", {"account_id": 1}, CREDS
            )
        assert exc.value.message == "denied"

    @patch("adapter.requests.Session.request")
    def test_create_destination(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "aiNotificationsCreateDestination": {
                        "destination": {"id": "d2"},
                        "error": None,
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.notifications.create_destination",
            {
                "account_id": 1,
                "name": "Hook",
                "type": "WEBHOOK",
                "properties": [{"key": "url", "value": "https://example.com/hook"}],
                "auth": {
                    "type": "TOKEN",
                    "token": {"prefix": "Bearer", "token": "s3cret"},
                },
            },
            CREDS,
        )
        assert result["destination"]["id"] == "d2"
        sent = _sent(mock_post)
        assert (
            "aiNotificationsCreateDestination(accountId: $accountId, destination: $destination)"
            in sent["query"]
        )
        assert sent["variables"]["destination"]["properties"] == [
            {"key": "url", "value": "https://example.com/hook"}
        ]
        assert sent["variables"]["destination"]["auth"]["type"] == "TOKEN"

    def test_create_destination_rejects_bad_properties(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.notifications.create_destination",
                {
                    "account_id": 1,
                    "name": "x",
                    "type": "EMAIL",
                    "properties": [{"value": "a"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_destination(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "aiNotificationsUpdateDestination": {
                        "destination": {"id": "d2", "active": False}
                    },
                    "aiNotificationsDeleteDestination": {"ids": ["d2"], "error": None},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.notifications.update_destination",
            {"account_id": 1, "destination_id": "d2", "active": False},
            CREDS,
        )
        assert result["destination"]["active"] is False
        assert _sent(mock_post)["variables"] == {
            "accountId": 1,
            "destinationId": "d2",
            "destination": {"active": False},
        }
        result = self.adapter.execute(
            "newrelic.notifications.delete_destination",
            {"account_id": 1, "destination_id": "d2"},
            CREDS,
        )
        assert result == {"deleted": True, "ids": ["d2"]}

    @patch("adapter.requests.Session.request")
    def test_channel_lifecycle(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "aiNotificationsCreateChannel": {"channel": {"id": "ch1"}},
                    "aiNotificationsUpdateChannel": {
                        "channel": {"id": "ch1", "name": "N"}
                    },
                    "aiNotificationsDeleteChannel": {"ids": ["ch1"]},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.notifications.create_channel",
            {
                "account_id": 1,
                "destination_id": "d1",
                "name": "Ops",
                "type": "EMAIL",
                "product": "IINT",
                "properties": [{"key": "subject", "value": "Alert"}],
            },
            CREDS,
        )
        assert result["channel"]["id"] == "ch1"
        assert _sent(mock_post)["variables"]["channel"] == {
            "destinationId": "d1",
            "name": "Ops",
            "type": "EMAIL",
            "product": "IINT",
            "properties": [{"key": "subject", "value": "Alert"}],
        }
        result = self.adapter.execute(
            "newrelic.notifications.update_channel",
            {"account_id": 1, "channel_id": "ch1", "name": "N"},
            CREDS,
        )
        assert result["channel"]["name"] == "N"
        result = self.adapter.execute(
            "newrelic.notifications.delete_channel",
            {"account_id": 1, "channel_id": "ch1"},
            CREDS,
        )
        assert result["deleted"] is True


class TestWorkflows:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "aiWorkflows": {
                                "workflows": {
                                    "entities": [{"id": "w1", "name": "Route"}],
                                    "totalCount": 1,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.workflows.list", {"account_id": 1, "name_like": "Ro"}, CREDS
        )
        assert result["workflows"][0]["id"] == "w1"
        assert result["total_count"] == 1
        assert _sent(mock_post)["variables"]["filters"] == {"nameLike": "Ro"}

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"aiWorkflowsCreateWorkflow": {"workflow": {"id": "w2"}, "errors": []}}
            ),
        )
        issues_filter = {
            "name": "f",
            "type": "FILTER",
            "predicates": [
                {
                    "attribute": "labels.policyIds",
                    "operator": "EXACTLY_MATCHES",
                    "values": ["7"],
                }
            ],
        }
        configs = [{"channelId": "ch1", "notificationTriggers": ["ACTIVATED"]}]
        result = self.adapter.execute(
            "newrelic.workflows.create",
            {
                "account_id": 1,
                "name": "Route",
                "issues_filter": issues_filter,
                "destination_configurations": configs,
                "enabled": False,
            },
            CREDS,
        )
        assert result["workflow"]["id"] == "w2"
        data = _sent(mock_post)["variables"]["createWorkflowData"]
        assert data["workflowEnabled"] is False
        assert data["destinationsEnabled"] is True
        assert data["mutingRulesHandling"] == "NOTIFY_ALL_ISSUES"
        assert data["issuesFilter"] == issues_filter
        assert data["destinationConfigurations"] == configs

    @patch("adapter.requests.Session.request")
    def test_create_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "aiWorkflowsCreateWorkflow": {
                        "errors": [{"description": "bad channel", "type": "X"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.workflows.create",
                {
                    "account_id": 1,
                    "name": "Route",
                    "issues_filter": {"type": "FILTER"},
                    "destination_configurations": [{"channelId": "x"}],
                },
                CREDS,
            )
        assert exc.value.message == "bad channel"

    @patch("adapter.requests.Session.request")
    def test_update_wraps_filter(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"aiWorkflowsUpdateWorkflow": {"workflow": {"id": "w2"}}})
        )
        self.adapter.execute(
            "newrelic.workflows.update",
            {
                "account_id": 1,
                "workflow_id": "w2",
                "issues_filter": {"id": "f1", "type": "FILTER", "predicates": []},
            },
            CREDS,
        )
        variables = _sent(mock_post)["variables"]
        assert variables["deleteUnusedChannels"] is False
        assert variables["updateWorkflowData"] == {
            "id": "w2",
            "issuesFilter": {
                "id": "f1",
                "filterInput": {"type": "FILTER", "predicates": []},
            },
        }

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"aiWorkflowsDeleteWorkflow": {"id": "w2", "errors": []}})
        )
        result = self.adapter.execute(
            "newrelic.workflows.delete",
            {"account_id": 1, "workflow_id": "w2", "delete_channels": True},
            CREDS,
        )
        assert result == {"deleted": True, "workflow_id": "w2"}
        assert _sent(mock_post)["variables"]["deleteChannels"] is True


class TestSyntheticsWrite:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_simple_monitor(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsCreateSimpleMonitor": {
                        "monitor": {"guid": "m1"},
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.create_simple_monitor",
            {
                "account_id": 1,
                "name": "Ping",
                "period": "EVERY_5_MINUTES",
                "uri": "https://example.com",
                "public_locations": ["AWS_US_EAST_1"],
                "private_locations": ["pl1"],
                "tags": {"team": ["web"]},
            },
            CREDS,
        )
        assert result["monitor"]["guid"] == "m1"
        sent = _sent(mock_post)
        assert "$monitor: SyntheticsCreateSimpleMonitorInput!" in sent["query"]
        assert sent["variables"] == {
            "accountId": 1,
            "monitor": {
                "name": "Ping",
                "period": "EVERY_5_MINUTES",
                "status": "ENABLED",
                "uri": "https://example.com",
                "tags": [{"key": "team", "values": ["web"]}],
                "locations": {"public": ["AWS_US_EAST_1"], "private": ["pl1"]},
            },
        }

    @patch("adapter.requests.Session.request")
    def test_create_script_api_monitor_wraps_private_locations(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"syntheticsCreateScriptApiMonitor": {"monitor": {"guid": "m2"}}}
            ),
        )
        self.adapter.execute(
            "newrelic.synthetics.create_script_api_monitor",
            {
                "account_id": 1,
                "name": "API",
                "period": "EVERY_HOUR",
                "script": "$http.get('https://x')",
                "private_locations": ["pl1"],
                "runtime": {"runtimeType": "NODE_API", "runtimeTypeVersion": "16.10"},
            },
            CREDS,
        )
        monitor = _sent(mock_post)["variables"]["monitor"]
        assert monitor["locations"] == {"private": [{"guid": "pl1"}]}
        assert monitor["script"] == "$http.get('https://x')"
        assert monitor["runtime"]["runtimeType"] == "NODE_API"

    @patch("adapter.requests.Session.request")
    def test_create_cert_check_maps_days(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"syntheticsCreateCertCheckMonitor": {"monitor": {"guid": "m3"}}}
            ),
        )
        self.adapter.execute(
            "newrelic.synthetics.create_cert_check_monitor",
            {
                "account_id": 1,
                "name": "Cert",
                "period": "EVERY_DAY",
                "domain": "example.com",
                "days_until_expiration": 14,
                "uri": "ignored",
            },
            CREDS,
        )
        monitor = _sent(mock_post)["variables"]["monitor"]
        assert monitor["numberDaysToFailBeforeCertExpires"] == 14
        assert "uri" not in monitor

    def test_create_requires_kind_fields(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.synthetics.create_step_monitor",
                {"account_id": 1, "name": "Steps", "period": "EVERY_HOUR"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_browser_monitor(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsUpdateSimpleBrowserMonitor": {
                        "monitor": {"guid": "m4", "status": "DISABLED"}
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.update_browser_monitor",
            {"guid": "m4", "status": "DISABLED"},
            CREDS,
        )
        assert result["monitor"]["status"] == "DISABLED"
        sent = _sent(mock_post)
        assert (
            "syntheticsUpdateSimpleBrowserMonitor(guid: $guid, monitor: $monitor)"
            in sent["query"]
        )
        assert sent["variables"] == {"guid": "m4", "monitor": {"status": "DISABLED"}}

    @patch("adapter.requests.Session.request")
    def test_update_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsUpdateStepMonitor": {
                        "errors": [{"description": "bad step", "type": "BAD_REQUEST"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.synthetics.update_step_monitor",
                {
                    "guid": "m5",
                    "steps": [{"ordinal": 0, "type": "NAVIGATE", "values": ["x"]}],
                },
                CREDS,
            )
        assert exc.value.message == "bad step"

    @patch("adapter.requests.Session.request")
    def test_delete_monitor_and_get_script(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsDeleteMonitor": {"deletedGuid": "m1"},
                    "actor": {
                        "account": {
                            "synthetics": {"script": {"text": "console.log(1)"}}
                        }
                    },
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.delete_monitor", {"guid": "m1"}, CREDS
        )
        assert result == {"deleted": True, "guid": "m1"}
        result = self.adapter.execute(
            "newrelic.synthetics.get_script", {"account_id": 1, "guid": "m1"}, CREDS
        )
        assert result["script"] == "console.log(1)"
        assert _sent(mock_post)["variables"] == {"accountId": 1, "monitorGuid": "m1"}


class TestSyntheticsLocationsAndCredentials:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_private_locations(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {"guid": "pl1", "name": "DC1", "accountId": 1}
                                ],
                                "nextCursor": "c",
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.list_private_locations", {"account_id": 1}, CREDS
        )
        assert result["private_locations"][0]["name"] == "DC1"
        assert result["next_cursor"] == "c"
        assert (
            _sent(mock_post)["variables"]["query"]
            == "domain = 'SYNTH' AND type = 'PRIVATE_LOCATION' AND accountId = 1"
        )

    def test_entity_search_rejects_injected_account(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.synthetics.list_private_locations",
                {"account_id": "1 OR name LIKE '%'"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_private_location_scrubs_key(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsCreatePrivateLocation": {
                        "guid": "pl2",
                        "name": "DC2",
                        "key": "minion-secret",
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.create_private_location",
            {"account_id": 1, "name": "DC2"},
            CREDS,
        )
        assert result["private_location"]["guid"] == "pl2"
        assert "key" not in result["private_location"]
        sent = _sent(mock_post)
        assert sent["variables"]["verifiedScriptExecution"] is False
        assert "key" not in sent["query"]

    @patch("adapter.requests.Session.request")
    def test_update_delete_purge_private_location(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsUpdatePrivateLocation": {"guid": "pl2", "shared": True},
                    "syntheticsDeletePrivateLocation": {"errors": []},
                    "syntheticsPurgePrivateLocationQueue": {"errors": []},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.update_private_location",
            {"guid": "pl2", "shared": True},
            CREDS,
        )
        assert result["private_location"]["shared"] is True
        assert _sent(mock_post)["variables"] == {"guid": "pl2", "shared": True}
        assert self.adapter.execute(
            "newrelic.synthetics.delete_private_location", {"guid": "pl2"}, CREDS
        ) == {"deleted": True, "guid": "pl2"}
        assert self.adapter.execute(
            "newrelic.synthetics.purge_private_location_queue", {"guid": "pl2"}, CREDS
        ) == {"purged": True, "guid": "pl2"}

    @patch("adapter.requests.Session.request")
    def test_list_secure_credentials(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {
                                        "guid": "s1",
                                        "name": "DB_PASSWORD",
                                        "description": "db",
                                    }
                                ]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.list_secure_credentials", {"account_id": 1}, CREDS
        )
        assert result["secure_credentials"][0]["key"] == "DB_PASSWORD"
        assert "SecureCredentialEntityOutline" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_secure_credential_lifecycle(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsCreateSecureCredential": {
                        "key": "API_TOKEN",
                        "errors": [],
                    },
                    "syntheticsUpdateSecureCredential": {
                        "key": "API_TOKEN",
                        "description": "d",
                    },
                    "syntheticsDeleteSecureCredential": {"key": "API_TOKEN"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.create_secure_credential",
            {"account_id": 1, "key": "API_TOKEN", "value": "hunter2"},
            CREDS,
        )
        assert result["secure_credential"]["key"] == "API_TOKEN"
        assert "value" not in result["secure_credential"]
        sent = _sent(mock_post)
        assert "$value: SecureValue!" in sent["query"]
        assert sent["variables"]["value"] == "hunter2"

        self.adapter.execute(
            "newrelic.synthetics.update_secure_credential",
            {"account_id": 1, "key": "API_TOKEN", "description": "d"},
            CREDS,
        )
        sent = _sent(mock_post)
        assert "$value" not in sent["query"]
        assert sent["variables"] == {
            "accountId": 1,
            "key": "API_TOKEN",
            "description": "d",
        }

        result = self.adapter.execute(
            "newrelic.synthetics.delete_secure_credential",
            {"account_id": 1, "key": "API_TOKEN"},
            CREDS,
        )
        assert result == {"deleted": True, "key": "API_TOKEN"}


class TestServiceLevels:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entity": {
                            "serviceLevel": {
                                "indicators": [{"guid": "s1", "name": "Avail"}]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.service_levels.list", {"entity_guid": "e1"}, CREDS
        )
        assert result["service_levels"][0]["guid"] == "s1"
        assert _sent(mock_post)["variables"] == {"guid": "e1"}

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"serviceLevelCreate": {"guid": "s2"}})
        )
        objectives = [
            {"target": 99.9, "timeWindow": {"rolling": {"count": 7, "unit": "DAY"}}}
        ]
        result = self.adapter.execute(
            "newrelic.service_levels.create",
            {
                "account_id": 1,
                "entity_guid": "e1",
                "name": "Avail",
                "valid_events": {"from": "Transaction"},
                "bad_events": {"from": "Transaction", "where": "error IS true"},
                "objectives": objectives,
            },
            CREDS,
        )
        assert result["service_level"]["guid"] == "s2"
        sent = _sent(mock_post)
        assert "serviceLevelCreate(entityGuid: $entityGuid" in sent["query"]
        assert sent["variables"]["indicator"] == {
            "name": "Avail",
            "objectives": objectives,
            "events": {
                "validEvents": {"from": "Transaction"},
                "badEvents": {"from": "Transaction", "where": "error IS true"},
                "accountId": 1,
            },
        }

    def test_create_needs_good_or_bad(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.service_levels.create",
                {
                    "account_id": 1,
                    "entity_guid": "e1",
                    "name": "Avail",
                    "valid_events": {"from": "Transaction"},
                    "objectives": [{"target": 99}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_and_delete(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "serviceLevelUpdate": {"guid": "s2", "name": "New"},
                    "serviceLevelDelete": {"guid": "s2"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.service_levels.update", {"guid": "s2", "name": "New"}, CREDS
        )
        assert result["service_level"]["name"] == "New"
        assert _sent(mock_post)["variables"] == {
            "guid": "s2",
            "indicator": {"name": "New"},
        }
        result = self.adapter.execute(
            "newrelic.service_levels.delete", {"guid": "s2"}, CREDS
        )
        assert result == {"deleted": True, "guid": "s2"}


class TestWorkloadsExtended:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "workload": {
                                "collection": {
                                    "guid": "w1",
                                    "name": "Checkout",
                                    "entities": [{"guid": "e1"}],
                                    "scopeAccounts": {"accountIds": [1]},
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.workloads.get", {"account_id": 1, "guid": "w1"}, CREDS
        )
        assert result["workload"]["entity_guids"] == ["e1"]
        assert result["workload"]["scope_account_ids"] == [1]
        sent = _sent(mock_post)
        assert "collection(guid: $guid)" in sent["query"]
        assert sent["variables"] == {"accountId": 1, "guid": "w1"}

    @patch("adapter.requests.Session.request")
    def test_get_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"actor": {"account": {"workload": {"collection": None}}}}),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.workloads.get", {"account_id": 1, "guid": "w1"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"workloadCreate": {"guid": "w2", "name": "Checkout"}})
        )
        self.adapter.execute(
            "newrelic.workloads.create",
            {
                "account_id": 1,
                "name": "Checkout",
                "entity_search_queries": ["tags.team = 'pay'"],
                "scope_account_ids": [1, 2],
            },
            CREDS,
        )
        assert _sent(mock_post)["variables"] == {
            "accountId": 1,
            "workload": {
                "entityGuids": [],
                "name": "Checkout",
                "entitySearchQueries": [{"query": "tags.team = 'pay'"}],
                "scopeAccounts": {"accountIds": [1, 2]},
            },
        }

    @patch("adapter.requests.Session.request")
    def test_update_delete_duplicate(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "workloadUpdate": {"guid": "w2", "name": "Renamed"},
                    "workloadDelete": {"guid": "w2"},
                    "workloadDuplicate": {"guid": "w3", "name": "Copy"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.workloads.update", {"guid": "w2", "name": "Renamed"}, CREDS
        )
        assert result["workload"]["name"] == "Renamed"
        assert (
            "workloadUpdate(guid: $guid, workload: $workload)"
            in _sent(mock_post)["query"]
        )
        assert self.adapter.execute(
            "newrelic.workloads.delete", {"guid": "w2"}, CREDS
        ) == {"deleted": True, "guid": "w2"}
        result = self.adapter.execute(
            "newrelic.workloads.duplicate",
            {"account_id": 1, "source_guid": "w2", "name": "Copy"},
            CREDS,
        )
        assert result["workload"]["guid"] == "w3"
        assert _sent(mock_post)["variables"] == {
            "accountId": 1,
            "sourceGuid": "w2",
            "workload": {"name": "Copy"},
        }


class TestChangeTracking:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_event(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "changeTrackingCreateEvent": {
                        "changeTrackingEvent": {
                            "changeTrackingId": "ct1",
                            "category": "Deployment",
                            "timestamp": 1700000000000,
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.change_tracking.create_event",
            {
                "entity_search_query": "name = 'checkout'",
                "category": "Deployment",
                "type": "Basic",
                "description": "Release 42",
                "deployment": {"version": "42", "commit": "abc"},
            },
            CREDS,
        )
        assert result["event"]["change_tracking_id"] == "ct1"
        assert _sent(mock_post)["variables"]["changeTrackingEvent"] == {
            "categoryAndTypeData": {
                "kind": {"category": "Deployment", "type": "Basic"},
                "categoryFields": {"deployment": {"version": "42", "commit": "abc"}},
            },
            "entitySearch": {"query": "name = 'checkout'"},
            "description": "Release 42",
        }

    def test_create_event_requires_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.change_tracking.create_event",
                {"entity_search_query": "name = 'x'", "category": "Deployment"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestApiKeys:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_scrubs_key_material(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "apiAccess": {
                            "keySearch": {
                                "keys": [
                                    {
                                        "id": "k1",
                                        "name": "CI",
                                        "type": "USER",
                                        "key": "NRAK-SECRET",
                                        "userId": 9,
                                    }
                                ],
                                "nextCursor": "n",
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.api_keys.list", {"account_ids": [1], "types": ["USER"]}, CREDS
        )
        assert result["keys"][0]["id"] == "k1"
        assert "NRAK-SECRET" not in str(result)
        sent = _sent(mock_post)
        assert sent["variables"] == {
            "query": {"types": ["USER"], "scope": {"accountIds": [1]}}
        }
        assert "        key\n" not in sent["query"]

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "apiAccess": {
                            "key": {"id": "k1", "key": "NRII-SECRET", "type": "INGEST"}
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.api_keys.get", {"key_id": "k1", "key_type": "INGEST"}, CREDS
        )
        assert result["key"]["type"] == "INGEST"
        assert "NRII-SECRET" not in str(result)
        sent = _sent(mock_post)
        assert "key(id: $id, keyType: $keyType)" in sent["query"]
        assert sent["variables"] == {"id": "k1", "keyType": "INGEST"}

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "apiAccessUpdateKeys": {
                        "updatedKeys": [{"id": "k1", "name": "CI2"}],
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.api_keys.update",
            {"key_id": "k1", "key_type": "USER", "name": "CI2"},
            CREDS,
        )
        assert result["key"]["name"] == "CI2"
        assert _sent(mock_post)["variables"] == {
            "keys": {"user": [{"keyId": "k1", "name": "CI2"}]}
        }

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"apiAccessDeleteKeys": {"deletedKeys": [{"id": "k1"}], "errors": []}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.api_keys.delete", {"key_id": "k1", "key_type": "INGEST"}, CREDS
        )
        assert result == {"deleted": True, "key_id": "k1"}
        assert _sent(mock_post)["variables"] == {"keys": {"ingestKeyIds": ["k1"]}}

    def test_rejects_unknown_key_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.api_keys.delete", {"key_id": "k1", "key_type": "ADMIN"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "apiAccessDeleteKeys": {
                        "errors": [{"message": "not allowed", "type": "FORBIDDEN"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.api_keys.delete", {"key_id": "k1", "key_type": "USER"}, CREDS
            )
        assert exc.value.message == "not allowed"
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_create_user_key_never_returns_key_value(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "apiAccessCreateKeys": {
                        "createdKeys": [
                            {
                                "id": "k9",
                                "key": "NRAK-SECRET",
                                "name": "ci",
                                "type": "USER",
                                "accountId": 1,
                                "userId": 7,
                            }
                        ],
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.api_keys.create",
            {"key_type": "USER", "account_id": 1, "user_id": 7, "name": "ci"},
            CREDS,
        )
        assert result["key"]["id"] == "k9"
        assert result["key"]["user_id"] == 7
        assert "NRAK-SECRET" not in _json.dumps(result)
        sent = _sent(mock_post)
        assert "apiAccessCreateKeys(keys: $keys)" in sent["query"]
        assert "key" not in [line.strip() for line in sent["query"].splitlines()]
        assert sent["variables"] == {
            "keys": {"user": [{"accountId": 1, "name": "ci", "userId": 7}]}
        }

    @patch("adapter.requests.Session.request")
    def test_create_ingest_key(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "apiAccessCreateKeys": {
                        "createdKeys": [{"id": "k8", "ingestType": "LICENSE"}],
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.api_keys.create",
            {"key_type": "INGEST", "account_id": "1", "ingest_type": "LICENSE"},
            CREDS,
        )
        assert result["key"]["ingest_type"] == "LICENSE"
        assert _sent(mock_post)["variables"] == {
            "keys": {"ingest": [{"accountId": 1, "ingestType": "LICENSE"}]}
        }

    @pytest.mark.parametrize(
        "params",
        [
            {"key_type": "USER", "account_id": 1},
            {"key_type": "INGEST", "account_id": 1},
            {"key_type": "INGEST", "account_id": 1, "ingest_type": "ADMIN"},
            {"key_type": "USER", "user_id": 7},
        ],
    )
    def test_create_key_validates_params(self, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.api_keys.create", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_key_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "apiAccessCreateKeys": {
                        "createdKeys": [],
                        "errors": [{"message": "no such user", "type": "NOT_FOUND"}],
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.api_keys.create",
                {"key_type": "USER", "account_id": 1, "user_id": 7},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert exc.value.message == "no such user"


class TestUserManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_authentication_domains(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "organization": {
                            "userManagement": {
                                "authenticationDomains": {
                                    "authenticationDomains": [
                                        {
                                            "id": "ad1",
                                            "name": "Default",
                                            "provisioningType": "MANUAL",
                                        }
                                    ],
                                    "totalCount": 1,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.list_authentication_domains", {}, CREDS
        )
        assert result["authentication_domains"][0]["provisioning_type"] == "MANUAL"
        sent = _sent(mock_post)
        assert "authenticationDomains(cursor: $cursor)" in sent["query"]
        assert sent["variables"] == {}

    @patch("adapter.requests.Session.request")
    def test_list_users_with_filter(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "organization": {
                            "userManagement": {
                                "authenticationDomains": {
                                    "authenticationDomains": [
                                        {
                                            "id": "ad1",
                                            "users": {
                                                "users": [
                                                    {
                                                        "id": "u1",
                                                        "email": "a@example.com",
                                                        "type": {
                                                            "displayName": "Full platform"
                                                        },
                                                    }
                                                ],
                                                "nextCursor": "c",
                                            },
                                        }
                                    ]
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.list",
            {"authentication_domain_id": "ad1", "email": "a@example.com"},
            CREDS,
        )
        assert result["users"][0]["user_type"] == "Full platform"
        assert result["next_cursor"] == "c"
        sent = _sent(mock_post)
        assert "email: { eq: $email }" in sent["query"]
        assert sent["variables"] == {"domainId": ["ad1"], "email": "a@example.com"}

    @patch("adapter.requests.Session.request")
    def test_list_groups_unknown_domain(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "organization": {
                            "userManagement": {
                                "authenticationDomains": {"authenticationDomains": []}
                            }
                        }
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.users.list_groups", {"authentication_domain_id": "x"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_user_lifecycle(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "userManagementCreateUser": {
                        "createdUser": {"id": "u2", "email": "b@example.com"}
                    },
                    "userManagementUpdateUser": {
                        "user": {"id": "u2", "timeZone": "UTC"}
                    },
                    "userManagementDeleteUser": {"deletedUser": {"id": "u2"}},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.create",
            {
                "authentication_domain_id": "ad1",
                "email": "b@example.com",
                "name": "B",
                "user_type": "BASIC_USER_TIER",
            },
            CREDS,
        )
        assert result["user"]["id"] == "u2"
        assert _sent(mock_post)["variables"]["options"]["userType"] == "BASIC_USER_TIER"
        result = self.adapter.execute(
            "newrelic.users.update", {"user_id": "u2", "time_zone": "UTC"}, CREDS
        )
        assert result["user"]["time_zone"] == "UTC"
        assert _sent(mock_post)["variables"] == {
            "options": {"id": "u2", "timeZone": "UTC"}
        }
        result = self.adapter.execute("newrelic.users.delete", {"user_id": "u2"}, CREDS)
        assert result == {"deleted": True, "user_id": "u2"}

    @patch("adapter.requests.Session.request")
    def test_group_lifecycle_and_membership(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "userManagementCreateGroup": {
                        "group": {"id": "g1", "displayName": "SRE"}
                    },
                    "userManagementUpdateGroup": {
                        "group": {"id": "g1", "displayName": "Ops"}
                    },
                    "userManagementDeleteGroup": {"group": {"id": "g1"}},
                    "userManagementAddUsersToGroups": {
                        "groups": [{"id": "g1", "displayName": "Ops"}]
                    },
                    "userManagementRemoveUsersFromGroups": {"groups": [{"id": "g1"}]},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.create_group",
            {"authentication_domain_id": "ad1", "name": "SRE"},
            CREDS,
        )
        assert result["group"] == {"id": "g1", "name": "SRE"}
        assert "createGroupOptions: $options" in _sent(mock_post)["query"]
        result = self.adapter.execute(
            "newrelic.users.update_group", {"group_id": "g1", "name": "Ops"}, CREDS
        )
        assert result["group"]["name"] == "Ops"
        result = self.adapter.execute(
            "newrelic.users.add_to_groups",
            {"user_ids": ["u1"], "group_ids": ["g1"]},
            CREDS,
        )
        assert result["groups"][0]["id"] == "g1"
        assert _sent(mock_post)["variables"] == {
            "options": {"userIds": ["u1"], "groupIds": ["g1"]}
        }
        self.adapter.execute(
            "newrelic.users.remove_from_groups",
            {"user_ids": ["u1"], "group_ids": ["g1"]},
            CREDS,
        )
        assert "removeUsersFromGroupsOptions" in _sent(mock_post)["query"]
        result = self.adapter.execute(
            "newrelic.users.delete_group", {"group_id": "g1"}, CREDS
        )
        assert result == {"deleted": True, "group_id": "g1"}


class TestLogConfigurations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_parsing_rules_hides_deleted(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "logConfigurations": {
                                "parsingRules": [
                                    {"id": "p1", "deleted": False},
                                    {"id": "p2", "deleted": True},
                                ]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.logs.list_parsing_rules", {"account_id": 1}, CREDS
        )
        assert [r["id"] for r in result["parsing_rules"]] == ["p1"]
        assert "parsingRules {" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_create_parsing_rule(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "logConfigurationsCreateParsingRule": {
                        "rule": {"id": "p3"},
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.logs.create_parsing_rule",
            {
                "account_id": 1,
                "description": "nginx",
                "grok": "%{IP:ip}",
                "lucene": "logtype:nginx",
                "nrql": "SELECT * FROM Log WHERE logtype = 'nginx'",
            },
            CREDS,
        )
        assert result["parsing_rule"]["id"] == "p3"
        assert _sent(mock_post)["variables"]["rule"] == {
            "description": "nginx",
            "enabled": True,
            "grok": "%{IP:ip}",
            "lucene": "logtype:nginx",
            "nrql": "SELECT * FROM Log WHERE logtype = 'nginx'",
        }

    @patch("adapter.requests.Session.request")
    def test_update_parsing_rule_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "logConfigurationsUpdateParsingRule": {
                        "errors": [{"message": "invalid grok", "type": "INVALID_GROK"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.logs.update_parsing_rule",
                {
                    "account_id": 1,
                    "rule_id": "p3",
                    "description": "d",
                    "grok": "%{",
                    "lucene": "l",
                    "nrql": "n",
                },
                CREDS,
            )
        assert exc.value.message == "invalid grok"

    @patch("adapter.requests.Session.request")
    def test_delete_parsing_rule(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"logConfigurationsDeleteParsingRule": {"errors": []}})
        )
        result = self.adapter.execute(
            "newrelic.logs.delete_parsing_rule",
            {"account_id": 1, "rule_id": "p3"},
            CREDS,
        )
        assert result == {"deleted": True, "rule_id": "p3"}
        sent = _sent(mock_post)
        assert "logConfigurationsDeleteParsingRule(" in sent["query"]
        assert sent["variables"] == {"accountId": 1, "id": "p3"}

    @patch("adapter.requests.Session.request")
    def test_test_grok(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "logConfigurations": {
                                "testGrok": [
                                    {
                                        "logLine": "1.2.3.4",
                                        "matched": True,
                                        "attributes": [
                                            {"name": "ip", "value": "1.2.3.4"}
                                        ],
                                    }
                                ]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.logs.test_grok",
            {"account_id": 1, "grok": "%{IP:ip}", "log_lines": ["1.2.3.4"]},
            CREDS,
        )
        assert result["results"][0]["attributes"] == {"ip": "1.2.3.4"}
        sent = _sent(mock_post)
        assert "testGrok(grok: $grok, logLines: $logLines)" in sent["query"]
        assert sent["variables"] == {
            "accountId": 1,
            "grok": "%{IP:ip}",
            "logLines": ["1.2.3.4"],
        }

    @patch("adapter.requests.Session.request")
    def test_data_partition_rules(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "logConfigurationsCreateDataPartitionRule": {"rule": {"id": "d1"}},
                    "logConfigurationsUpdateDataPartitionRule": {
                        "rule": {"id": "d1", "enabled": False}
                    },
                    "logConfigurationsDeleteDataPartitionRule": {"errors": []},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.logs.create_data_partition_rule",
            {
                "account_id": 1,
                "target_data_partition": "Log_pay",
                "retention_policy": "STANDARD",
                "nrql": "service = 'pay'",
            },
            CREDS,
        )
        assert result["data_partition_rule"]["id"] == "d1"
        assert _sent(mock_post)["variables"]["rule"] == {
            "enabled": True,
            "nrql": "service = 'pay'",
            "retentionPolicy": "STANDARD",
            "targetDataPartition": "Log_pay",
        }
        self.adapter.execute(
            "newrelic.logs.update_data_partition_rule",
            {
                "account_id": 1,
                "rule_id": "d1",
                "enabled": False,
                "retention_policy": "X",
            },
            CREDS,
        )
        assert _sent(mock_post)["variables"]["rule"] == {"enabled": False, "id": "d1"}
        result = self.adapter.execute(
            "newrelic.logs.delete_data_partition_rule",
            {"account_id": 1, "rule_id": "d1"},
            CREDS,
        )
        assert result["deleted"] is True

    def test_create_partition_needs_selector(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.logs.create_data_partition_rule",
                {
                    "account_id": 1,
                    "target_data_partition": "Log_x",
                    "retention_policy": "STANDARD",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_obfuscation(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "logConfigurations": {
                                "obfuscationExpressions": [{"id": "e1", "name": "ssn"}],
                                "obfuscationRules": [{"id": "r1", "name": "mask"}],
                            }
                        }
                    },
                    "logConfigurationsCreateObfuscationExpression": {"id": "e2"},
                    "logConfigurationsUpdateObfuscationExpression": {
                        "id": "e2",
                        "name": "n",
                    },
                    "logConfigurationsDeleteObfuscationExpression": {"id": "e2"},
                    "logConfigurationsCreateObfuscationRule": {"id": "r2"},
                    "logConfigurationsUpdateObfuscationRule": {
                        "id": "r2",
                        "enabled": False,
                    },
                    "logConfigurationsDeleteObfuscationRule": {"id": "r2"},
                }
            ),
        )
        assert (
            self.adapter.execute(
                "newrelic.logs.list_obfuscation_expressions", {"account_id": 1}, CREDS
            )["obfuscation_expressions"][0]["id"]
            == "e1"
        )
        assert (
            self.adapter.execute(
                "newrelic.logs.list_obfuscation_rules", {"account_id": 1}, CREDS
            )["obfuscation_rules"][0]["id"]
            == "r1"
        )
        result = self.adapter.execute(
            "newrelic.logs.create_obfuscation_expression",
            {"account_id": 1, "name": "ssn", "regex": "\\d{3}-\\d{2}-\\d{4}"},
            CREDS,
        )
        assert result["obfuscation_expression"]["id"] == "e2"
        self.adapter.execute(
            "newrelic.logs.update_obfuscation_expression",
            {"account_id": 1, "expression_id": "e2", "name": "n"},
            CREDS,
        )
        assert _sent(mock_post)["variables"]["expression"] == {"id": "e2", "name": "n"}
        assert self.adapter.execute(
            "newrelic.logs.delete_obfuscation_expression",
            {"account_id": 1, "expression_id": "e2"},
            CREDS,
        ) == {"deleted": True, "expression_id": "e2"}
        actions = [{"attributes": ["message"], "expressionId": "e1", "method": "MASK"}]
        self.adapter.execute(
            "newrelic.logs.create_obfuscation_rule",
            {
                "account_id": 1,
                "name": "mask",
                "filter": "service = 'pay'",
                "actions": actions,
            },
            CREDS,
        )
        assert _sent(mock_post)["variables"]["rule"] == {
            "enabled": True,
            "name": "mask",
            "filter": "service = 'pay'",
            "actions": actions,
        }
        self.adapter.execute(
            "newrelic.logs.update_obfuscation_rule",
            {"account_id": 1, "rule_id": "r2", "enabled": False},
            CREDS,
        )
        assert _sent(mock_post)["variables"]["rule"] == {"id": "r2", "enabled": False}
        assert self.adapter.execute(
            "newrelic.logs.delete_obfuscation_rule",
            {"account_id": 1, "rule_id": "r2"},
            CREDS,
        ) == {"deleted": True, "rule_id": "r2"}


class TestOutlierAndCompoundConditions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_outlier(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "alertsNrqlConditionOutlierCreate": {
                        "id": "9",
                        "name": "Outliers",
                        "type": "OUTLIER",
                        "outlierConfiguration": {"epsilon": 1.5, "minimumPoints": 3},
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.create_outlier_condition",
            {
                "account_id": 1,
                "policy_id": "7",
                "name": "Outliers",
                "nrql_query": "SELECT count(*) FROM Transaction FACET host",
                "terms": [
                    {"threshold": 1, "operator": "ABOVE", "priority": "CRITICAL"}
                ],
                "outlier_configuration": {"epsilon": 1.5, "minimumPoints": 3},
            },
            CREDS,
        )
        assert result["condition"]["id"] == "9"
        assert result["condition"]["outlier_configuration"]["minimumPoints"] == 3
        sent = _sent(mock_post)
        assert "alertsNrqlConditionOutlierCreate(" in sent["query"]
        assert "AlertsNrqlConditionOutlierInput!" in sent["query"]
        assert sent["variables"]["policyId"] == "7"
        condition = sent["variables"]["condition"]
        assert condition["enabled"] is True
        assert condition["outlierConfiguration"] == {
            "dbscan": {"epsilon": 1.5, "minimumPoints": 3}
        }

    def test_create_outlier_needs_configuration(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.create_outlier_condition",
                {
                    "account_id": 1,
                    "policy_id": "7",
                    "name": "x",
                    "nrql_query": "SELECT 1",
                    "terms": [{"threshold": 1}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_outlier(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsNrqlConditionOutlierUpdate": {"id": "9"}})
        )
        self.adapter.execute(
            "newrelic.alerts.update_outlier_condition",
            {"account_id": 1, "condition_id": "9", "name": "Renamed"},
            CREDS,
        )
        sent = _sent(mock_post)
        assert "AlertsNrqlConditionUpdateOutlierInput!" in sent["query"]
        assert sent["variables"]["id"] == "9"
        assert sent["variables"]["condition"] == {"name": "Renamed"}

    @patch("adapter.requests.Session.request")
    def test_list_compound(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "alerts": {
                                "compoundConditions": {
                                    "items": [{"id": "c1", "name": "Both"}],
                                    "nextCursor": "n",
                                    "totalCount": 3,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.alerts.list_compound_conditions",
            {"account_id": 1, "condition_ids": ["c1"], "cursor": "p"},
            CREDS,
        )
        assert result == {
            "compound_conditions": [{"id": "c1", "name": "Both"}],
            "total_count": 3,
            "next_cursor": "n",
        }
        assert _sent(mock_post)["variables"] == {
            "accountId": 1,
            "filter": {"id": {"in": ["c1"]}},
            "cursor": "p",
        }

    @patch("adapter.requests.Session.request")
    def test_create_compound(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"alertsCompoundConditionCreate": {"id": "c2"}})
        )
        result = self.adapter.execute(
            "newrelic.alerts.create_compound_condition",
            {
                "account_id": 1,
                "policy_id": "7",
                "name": "Both",
                "component_conditions": [
                    {"id": "1", "alias": "a"},
                    {"id": "2", "alias": "b"},
                ],
                "trigger_expression": "a AND b",
                "facet_matching_behavior": "FACETS_IGNORED",
            },
            CREDS,
        )
        assert result["compound_condition"]["id"] == "c2"
        sent = _sent(mock_post)
        assert "compoundAlertCondition: $condition" in sent["query"]
        assert sent["variables"]["policyId"] == "7"
        assert sent["variables"]["condition"] == {
            "enabled": True,
            "name": "Both",
            "componentConditions": [
                {"id": "1", "alias": "a"},
                {"id": "2", "alias": "b"},
            ],
            "triggerExpression": "a AND b",
            "facetMatchingBehavior": "FACETS_IGNORED",
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_compound(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "alertsCompoundConditionUpdate": {"id": "c2"},
                    "alertsCompoundConditionDelete": {"id": "c2"},
                }
            ),
        )
        self.adapter.execute(
            "newrelic.alerts.update_compound_condition",
            {"account_id": 1, "condition_id": "c2", "enabled": False},
            CREDS,
        )
        assert _sent(mock_post)["variables"] == {
            "accountId": 1,
            "id": "c2",
            "condition": {"enabled": False},
        }
        result = self.adapter.execute(
            "newrelic.alerts.delete_compound_condition",
            {"account_id": 1, "condition_id": "c2"},
            CREDS,
        )
        assert result == {"deleted": True, "condition_id": "c2"}
        assert "alertsCompoundConditionDelete(" in _sent(mock_post)["query"]

    def test_update_compound_needs_fields(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.alerts.update_compound_condition",
                {"account_id": 1, "condition_id": "c2"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestSyntheticsDowntimesAndTests:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_steps(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "synthetics": {
                                "steps": [
                                    {"ordinal": 0, "type": "NAVIGATE", "values": ["u"]}
                                ]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.get_steps",
            {"account_id": 1, "monitor_guid": "m1"},
            CREDS,
        )
        assert result["steps"][0]["type"] == "NAVIGATE"
        assert _sent(mock_post)["variables"] == {"accountId": 1, "monitorGuid": "m1"}

    @patch("adapter.requests.Session.request")
    def test_list_downtimes(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {"guid": "d1", "name": "Nightly", "accountId": 1}
                                ],
                                "nextCursor": None,
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.list_monitor_downtimes", {"account_id": 1}, CREDS
        )
        assert result["downtimes"] == [
            {"guid": "d1", "name": "Nightly", "account_id": 1, "tags": {}}
        ]
        assert "type = 'MONITOR_DOWNTIME'" in _sent(mock_post)["variables"]["query"]

    @patch("adapter.requests.Session.request")
    def test_create_weekly(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"syntheticsCreateWeeklyMonitorDowntime": {"guid": "d2"}}),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.create_weekly_downtime",
            {
                "account_id": 1,
                "name": "Weekend",
                "start_time": "2026-11-01T02:00:00",
                "end_time": "2026-11-01T04:00:00",
                "timezone": "UTC",
                "monitor_guids": ["m1"],
                "maintenance_days": ["SATURDAY", "SUNDAY"],
            },
            CREDS,
        )
        assert result["downtime"]["guid"] == "d2"
        sent = _sent(mock_post)
        assert "syntheticsCreateWeeklyMonitorDowntime(" in sent["query"]
        assert "$maintenanceDays: [SyntheticsMonitorDowntimeWeekDays]!" in sent["query"]
        assert "maintenanceDays: $maintenanceDays" in sent["query"]
        assert sent["variables"] == {
            "accountId": 1,
            "name": "Weekend",
            "startTime": "2026-11-01T02:00:00",
            "endTime": "2026-11-01T04:00:00",
            "timezone": "UTC",
            "monitorGuids": ["m1"],
            "maintenanceDays": ["SATURDAY", "SUNDAY"],
        }

    def test_create_monthly_needs_frequency(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.synthetics.create_monthly_downtime",
                {
                    "account_id": 1,
                    "name": "x",
                    "start_time": "a",
                    "end_time": "b",
                    "timezone": "UTC",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_once(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"syntheticsCreateOnceMonitorDowntime": {"guid": "d3"}})
        )
        self.adapter.execute(
            "newrelic.synthetics.create_once_downtime",
            {
                "account_id": 1,
                "name": "Once",
                "start_time": "a",
                "end_time": "b",
                "timezone": "UTC",
            },
            CREDS,
        )
        query = _sent(mock_post)["query"]
        assert "syntheticsCreateOnceMonitorDowntime(" in query
        assert "endRepeat" not in query

    @patch("adapter.requests.Session.request")
    def test_update_and_delete(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "syntheticsEditMonitorDowntime": {"guid": "d1"},
                    "syntheticsDeleteMonitorDowntime": {"guid": "d1"},
                }
            ),
        )
        self.adapter.execute(
            "newrelic.synthetics.update_downtime",
            {
                "guid": "d1",
                "name": "Renamed",
                "schedule": "daily",
                "start_time": "2026-11-01T01:00:00",
            },
            CREDS,
        )
        assert _sent(mock_post)["variables"] == {
            "guid": "d1",
            "name": "Renamed",
            "daily": {"startTime": "2026-11-01T01:00:00"},
        }
        result = self.adapter.execute(
            "newrelic.synthetics.delete_downtime", {"guid": "d1"}, CREDS
        )
        assert result == {"deleted": True, "guid": "d1"}

    def test_update_times_need_schedule(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.synthetics.update_downtime",
                {"guid": "d1", "start_time": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_start_automated_test(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"syntheticsStartAutomatedTest": {"batchId": "b1"}})
        )
        result = self.adapter.execute(
            "newrelic.synthetics.start_automated_test",
            {
                "tests": [{"monitor_guid": "m1", "is_blocking": True}],
                "batch_name": "CI",
                "commit": "abc",
            },
            CREDS,
        )
        assert result == {"batch_id": "b1"}
        assert _sent(mock_post)["variables"] == {
            "tests": [{"monitorGuid": "m1", "config": {"isBlocking": True}}],
            "config": {"batchName": "CI", "commit": "abc"},
        }

    @patch("adapter.requests.Session.request")
    def test_automated_test_result(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "synthetics": {
                                "automatedTestResult": {"status": "PASSED", "tests": []}
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.get_automated_test_result",
            {"account_id": 1, "batch_id": "b1"},
            CREDS,
        )
        assert result["result"]["status"] == "PASSED"
        assert _sent(mock_post)["variables"] == {"accountId": 1, "batchId": "b1"}


class TestDataManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_pipeline_rules(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entityManagement": {
                            "entitySearch": {
                                "entities": [{"id": "r1", "name": "Drop debug"}],
                                "nextCursor": "n",
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.data_management.list_pipeline_cloud_rules", {"cursor": "c"}, CREDS
        )
        assert result == {
            "rules": [{"id": "r1", "name": "Drop debug"}],
            "next_cursor": "n",
        }
        sent = _sent(mock_post)
        assert sent["variables"] == {
            "query": "type = 'PIPELINE_CLOUD_RULE'",
            "cursor": "c",
        }
        assert "EntityManagementPipelineCloudRuleEntity" in sent["query"]

    @patch("adapter.requests.Session.request")
    def test_get_pipeline_rule_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"actor": {"entityManagement": {"entity": None}}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.data_management.get_pipeline_cloud_rule",
                {"rule_id": "r9"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_create_pipeline_rule(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"entityManagementCreatePipelineCloudRule": {"entity": {"id": "r2"}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.data_management.create_pipeline_cloud_rule",
            {
                "account_id": 5,
                "name": "Drop debug",
                "nrql": "DELETE FROM Log WHERE level = 'debug'",
                "tags": {"team": "core"},
            },
            CREDS,
        )
        assert result == {"rule": {"id": "r2"}}
        sent = _sent(mock_post)
        assert "entityManagementCreatePipelineCloudRule(" in sent["query"]
        assert sent["variables"] == {
            "pipelineCloudRuleEntity": {
                "name": "Drop debug",
                "nrql": "DELETE FROM Log WHERE level = 'debug'",
                "scope": {"id": "5", "type": "ACCOUNT"},
                "tags": [{"key": "team", "values": ["core"]}],
            }
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_pipeline_rule(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "entityManagementUpdatePipelineCloudRule": {"entity": {"id": "r2"}},
                    "entityManagementDelete": {"id": "r2"},
                }
            ),
        )
        self.adapter.execute(
            "newrelic.data_management.update_pipeline_cloud_rule",
            {"rule_id": "r2", "description": "d", "version": 3},
            CREDS,
        )
        sent = _sent(mock_post)
        assert "version: $version" in sent["query"]
        assert sent["variables"] == {
            "pipelineCloudRuleEntity": {"description": "d"},
            "id": "r2",
            "version": 3,
        }
        result = self.adapter.execute(
            "newrelic.data_management.delete_pipeline_cloud_rule",
            {"rule_id": "r2"},
            CREDS,
        )
        assert result == {"deleted": True, "id": "r2"}
        assert _sent(mock_post)["variables"] == {"id": "r2"}

    @patch("adapter.requests.Session.request")
    def test_limits(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "dataManagement": {
                                "limits": [{"name": "Log API requests", "value": 1}]
                            }
                        }
                    },
                    "dataManagementCreateAccountLimit": {"name": "Log API requests"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.data_management.list_limits", {"account_id": 1}, CREDS
        )
        assert result["limits"][0]["name"] == "Log API requests"
        result = self.adapter.execute(
            "newrelic.data_management.create_account_limit",
            {
                "account_id": 1,
                "limit_name": "Log API requests",
                "override_value": 10,
                "override_reason": "load test",
            },
            CREDS,
        )
        assert result["limit"]["name"] == "Log API requests"
        assert _sent(mock_post)["variables"]["accountLimit"] == {
            "limit": {"name": "Log API requests"},
            "overrideValue": 10,
            "overrideReason": "load test",
        }

    @patch("adapter.requests.Session.request")
    def test_list_e2m_by_id(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "eventsToMetrics": {"rulesById": {"rules": [{"id": "7"}]}}
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.data_management.list_events_to_metrics_rules",
            {"account_id": 1, "rule_ids": [7]},
            CREDS,
        )
        assert result == {"rules": [{"id": "7"}]}
        sent = _sent(mock_post)
        assert "rulesById(ruleIds: $ruleIds)" in sent["query"]
        assert sent["variables"] == {"accountId": 1, "ruleIds": ["7"]}

    @patch("adapter.requests.Session.request")
    def test_create_e2m(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "eventsToMetricsCreateRule": {
                        "successes": [{"id": "8"}],
                        "failures": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.data_management.create_events_to_metrics_rule",
            {"account_id": 1, "name": "m", "nrql": "SELECT count(*) FROM X"},
            CREDS,
        )
        assert result == {"rule": {"id": "8"}}
        sent = _sent(mock_post)
        assert "eventsToMetricsCreateRule(rules: $rules)" in sent["query"]
        assert sent["variables"] == {
            "rules": [{"accountId": 1, "name": "m", "nrql": "SELECT count(*) FROM X"}]
        }

    @patch("adapter.requests.Session.request")
    def test_e2m_failure_raises(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "eventsToMetricsUpdateRule": {
                        "successes": [],
                        "failures": [
                            {
                                "errors": [
                                    {"description": "rule not found", "reason": "X"}
                                ]
                            }
                        ],
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.data_management.update_events_to_metrics_rule",
                {"account_id": 1, "rule_id": "8", "enabled": False},
                CREDS,
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert "rule not found" in str(exc.value)

    @patch("adapter.requests.Session.request")
    def test_delete_e2m(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "eventsToMetricsDeleteRule": {
                        "successes": [{"id": "8"}],
                        "failures": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.data_management.delete_events_to_metrics_rule",
            {"account_id": 1, "rule_id": "8"},
            CREDS,
        )
        assert result == {"deleted": True, "rule_id": "8"}
        assert _sent(mock_post)["variables"] == {
            "rules": [{"accountId": 1, "ruleId": "8"}]
        }


class TestTeamsScorecardsCollections:
    def setup_method(self):
        self.adapter = _make_adapter()

    @staticmethod
    def _search(entities):
        return gql_response(
            {
                "actor": {
                    "entityManagement": {
                        "entitySearch": {"entities": entities, "nextCursor": None}
                    }
                }
            }
        )

    @patch("adapter.requests.Session.request")
    def test_list_teams(self, mock_post):
        mock_post.return_value = MockResponse(
            200, self._search([{"id": "t1", "name": "Core"}])
        )
        result = self.adapter.execute("newrelic.teams.list", {}, CREDS)
        assert result == {"teams": [{"id": "t1", "name": "Core"}]}
        sent = _sent(mock_post)
        assert sent["variables"] == {"query": "type = 'TEAM'"}
        assert "EntityManagementTeamEntity" in sent["query"]

    @patch("adapter.requests.Session.request")
    def test_create_team(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"entityManagementCreateTeam": {"entity": {"id": "t2"}}}),
        )
        result = self.adapter.execute(
            "newrelic.teams.create",
            {
                "name": "Core",
                "managers": ["u1"],
                "scope_type": "ORGANIZATION",
                "scope_id": "org-1",
            },
            CREDS,
        )
        assert result == {"team": {"id": "t2"}}
        sent = _sent(mock_post)
        assert "teamEntity: EntityManagementTeamEntityCreateInput!" in sent["query"]
        assert sent["variables"] == {
            "teamEntity": {
                "name": "Core",
                "managers": ["u1"],
                "scope": {"type": "ORGANIZATION", "id": "org-1"},
            }
        }

    def test_create_team_partial_scope(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.teams.create",
                {"name": "Core", "scope_type": "ACCOUNT"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_team(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "entityManagementUpdateTeam": {"entity": {"id": "t2"}},
                    "entityManagementDelete": {"id": "t2"},
                }
            ),
        )
        self.adapter.execute(
            "newrelic.teams.update", {"team_id": "t2", "aliases": ["c"]}, CREDS
        )
        assert _sent(mock_post)["variables"] == {
            "teamEntity": {"aliases": ["c"]},
            "id": "t2",
        }
        result = self.adapter.execute(
            "newrelic.teams.delete", {"team_id": "t2", "version": 4}, CREDS
        )
        assert result == {"deleted": True, "id": "t2"}
        assert _sent(mock_post)["variables"] == {"id": "t2", "version": 4}

    @patch("adapter.requests.Session.request")
    def test_get_scorecard(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entityManagement": {"entity": {"id": "s1", "name": "Ready"}}
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.scorecards.get", {"scorecard_id": "s1"}, CREDS
        )
        assert result["scorecard"]["id"] == "s1"
        assert "EntityManagementScorecardEntity" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_update_scorecard_keeps_current_description(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response(
                    {
                        "actor": {
                            "entityManagement": {
                                "entity": {"id": "s1", "description": "Old"}
                            }
                        }
                    }
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {"entityManagementUpdateScorecard": {"entity": {"id": "s1"}}}
                ),
            ),
        ]
        self.adapter.execute(
            "newrelic.scorecards.update", {"scorecard_id": "s1", "name": "N"}, CREDS
        )
        calls = [c.kwargs["json"] for c in mock_post.call_args_list]
        assert "EntityManagementScorecardEntity { description }" in calls[0]["query"]
        assert calls[0]["variables"] == {"id": "s1"}
        assert "entityManagementUpdateScorecard" in calls[1]["query"]
        assert calls[1]["variables"]["scorecardEntity"] == {
            "name": "N",
            "description": "Old",
        }

    @patch("adapter.requests.Session.request")
    def test_update_scorecard_with_description_skips_lookup(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"entityManagementUpdateScorecard": {"entity": {"id": "s1"}}}),
        )
        self.adapter.execute(
            "newrelic.scorecards.update",
            {"scorecard_id": "s1", "description": "D"},
            CREDS,
        )
        assert mock_post.call_count == 1
        assert _sent(mock_post)["variables"] == {
            "scorecardEntity": {"description": "D"},
            "id": "s1",
        }

    @patch("adapter.requests.Session.request")
    def test_create_rule_adds_to_scorecard(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response(
                    {
                        "actor": {
                            "entityManagement": {
                                "entity": {"id": "s1", "rules": {"id": "col-9"}}
                            }
                        }
                    }
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {"entityManagementCreateScorecardRule": {"entity": {"id": "r1"}}}
                ),
            ),
            MockResponse(
                200, gql_response({"entityManagementAddCollectionMembers": ["r1"]})
            ),
        ]
        result = self.adapter.execute(
            "newrelic.scorecards.create_rule",
            {
                "name": "Has alerts",
                "nrql_query": "SELECT 1 FROM Entity FACET id",
                "account_ids": [1],
                "scorecard_id": "s1",
            },
            CREDS,
        )
        assert result == {"rule": {"id": "r1"}, "scorecard_id": "s1"}
        calls = [c.kwargs["json"] for c in mock_post.call_args_list]
        assert calls[0]["variables"] == {"id": "s1"}
        assert calls[1]["variables"]["scorecardRuleEntity"] == {
            "enabled": True,
            "name": "Has alerts",
            "nrqlEngine": {
                "query": "SELECT 1 FROM Entity FACET id",
                "accounts": [1],
                "joinAccounts": [],
            },
        }
        assert calls[2]["variables"] == {"collectionId": "col-9", "ids": ["r1"]}

    @patch("adapter.requests.Session.request")
    def test_create_rule_without_rules_collection_creates_nothing(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"actor": {"entityManagement": {"entity": {"id": "s1", "rules": None}}}}
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.scorecards.create_rule",
                {
                    "name": "R",
                    "nrql_query": "SELECT 1",
                    "account_ids": [1],
                    "scorecard_id": "s1",
                },
                CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert mock_post.call_count == 1

    def test_create_rule_rejects_non_numeric_account(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.scorecards.create_rule",
                {"name": "R", "nrql_query": "SELECT 1", "account_ids": ["prod"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_rule(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response({"actor": {"entityManagement": {"entity": {"id": "r1"}}}}),
            ),
            MockResponse(
                200,
                gql_response(
                    {"entityManagementUpdateScorecardRule": {"entity": {"id": "r1"}}}
                ),
            ),
        ]
        self.adapter.execute(
            "newrelic.scorecards.update_rule",
            {"rule_id": "r1", "enabled": False},
            CREDS,
        )
        calls = [c.kwargs["json"] for c in mock_post.call_args_list]
        assert (
            "EntityManagementScorecardRuleEntity { description }" in calls[0]["query"]
        )
        assert calls[1]["variables"] == {
            "scorecardRuleEntity": {"enabled": False, "description": ""},
            "id": "r1",
        }

    @patch("adapter.requests.Session.request")
    def test_collection_members(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entityManagement": {
                            "collectionElements": {
                                "entities": [{"id": "e1"}],
                                "nextCursor": "n",
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.collections.list_members", {"collection_id": "c1"}, CREDS
        )
        assert result == {"members": [{"id": "e1"}], "next_cursor": "n"}
        assert _sent(mock_post)["variables"] == {"id": "c1"}

    @patch("adapter.requests.Session.request")
    def test_add_and_remove_members(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "entityManagementAddCollectionMembers": ["e1"],
                    "entityManagementRemoveCollectionMembers": ["e1"],
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.collections.add_members",
            {"collection_id": "c1", "member_ids": ["e1"]},
            CREDS,
        )
        assert result == {"collection_id": "c1", "added": ["e1"]}
        sent = _sent(mock_post)
        assert "entityManagementAddCollectionMembers(" in sent["query"]
        assert sent["variables"] == {"collectionId": "c1", "ids": ["e1"]}
        result = self.adapter.execute(
            "newrelic.collections.remove_members",
            {"collection_id": "c1", "member_ids": ["e1"]},
            CREDS,
        )
        assert result == {"collection_id": "c1", "removed": ["e1"]}

    @patch("adapter.requests.Session.request")
    def test_create_collection(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"entityManagementCreateCollection": {"entity": {"id": "c2"}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.collections.create",
            {"name": "Owned", "scope_type": "ACCOUNT", "scope_id": 5},
            CREDS,
        )
        assert result == {"collection": {"id": "c2"}}
        assert _sent(mock_post)["variables"] == {
            "collectionEntity": {
                "name": "Owned",
                "scope": {"type": "ACCOUNT", "id": "5"},
            }
        }


class TestApmAndHistory:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_key_transactions(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entitySearch": {
                            "results": {
                                "entities": [
                                    {"guid": "k1", "name": "Checkout", "accountId": 1}
                                ],
                                "nextCursor": "n",
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.apm.list_key_transactions", {"account_id": 1}, CREDS
        )
        assert result["key_transactions"][0]["guid"] == "k1"
        assert result["next_cursor"] == "n"
        assert _sent(mock_post)["variables"] == {
            "query": "type = 'KEY_TRANSACTION' AND accountId = 1"
        }

    @patch("adapter.requests.Session.request")
    def test_create_key_transaction(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"keyTransactionCreate": {"guid": "k2"}})
        )
        result = self.adapter.execute(
            "newrelic.apm.create_key_transaction",
            {
                "application_guid": "app",
                "name": "Checkout",
                "metric_name": "WebTransaction/Controller/checkout",
                "apdex_target": 0.5,
                "browser_apdex_target": 2,
            },
            CREDS,
        )
        assert result == {"key_transaction": {"guid": "k2"}}
        assert _sent(mock_post)["variables"] == {
            "applicationGuid": "app",
            "name": "Checkout",
            "metricName": "WebTransaction/Controller/checkout",
            "apdexTarget": 0.5,
            "browserApdexTarget": 2,
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_key_transaction(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "keyTransactionUpdate": {"name": "New", "apdexTarget": 1},
                    "keyTransactionDelete": {"success": True},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.apm.update_key_transaction",
            {"guid": "k2", "apdex_target": 1},
            CREDS,
        )
        assert result["key_transaction"]["guid"] == "k2"
        assert _sent(mock_post)["variables"] == {"guid": "k2", "apdexTarget": 1}
        result = self.adapter.execute(
            "newrelic.apm.delete_key_transaction", {"guid": "k2"}, CREDS
        )
        assert result == {"deleted": True, "guid": "k2"}

    @patch("adapter.requests.Session.request")
    def test_create_browser_app_never_selects_loader(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"agentApplicationCreateBrowser": {"guid": "b1", "name": "Web"}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.apm.create_browser_application",
            {"account_id": 1, "name": "Web", "loader_type": "SPA"},
            CREDS,
        )
        assert result["application"]["guid"] == "b1"
        sent = _sent(mock_post)
        assert "loaderScript" not in sent["query"]
        assert sent["variables"] == {
            "accountId": 1,
            "name": "Web",
            "settings": {"loaderType": "SPA"},
        }

    @patch("adapter.requests.Session.request")
    def test_enable_browser(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"agentApplicationEnableApmBrowser": {"name": "App"}})
        )
        result = self.adapter.execute(
            "newrelic.apm.enable_browser_monitoring", {"guid": "a1"}, CREDS
        )
        assert result == {"application": {"guid": "a1", "name": "App"}}
        assert _sent(mock_post)["variables"] == {"guid": "a1"}

    @patch("adapter.requests.Session.request")
    def test_update_settings(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"agentApplicationSettingsUpdate": {"guid": "a1", "errors": []}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.apm.update_application_settings",
            {"guid": "a1", "apm_config": {"apdexTarget": 0.3}},
            CREDS,
        )
        assert result["application"]["guid"] == "a1"
        sent = _sent(mock_post)
        assert "jsLoaderScript" not in sent["query"]
        assert sent["variables"] == {
            "guid": "a1",
            "settings": {"apmConfig": {"apdexTarget": 0.3}},
        }

    @patch("adapter.requests.Session.request")
    def test_update_settings_errors(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "agentApplicationSettingsUpdate": {
                        "errors": [{"description": "bad apdex", "field": "apdexTarget"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.apm.update_application_settings",
                {"guid": "a1", "alias": "x"},
                CREDS,
            )
        assert "bad apdex" in str(exc.value)

    @patch("adapter.requests.Session.request")
    def test_delete_application(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"agentApplicationDelete": {"success": True}})
        )
        result = self.adapter.execute(
            "newrelic.apm.delete_application", {"guid": "a1"}, CREDS
        )
        assert result == {"deleted": True, "guid": "a1"}
        assert "agentApplicationDelete(guid: $guid)" in _sent(mock_post)["query"]

    @pytest.mark.parametrize(
        "capability,mutation",
        [
            ("newrelic.apm.delete_application", "agentApplicationDelete"),
            ("newrelic.apm.delete_key_transaction", "keyTransactionDelete"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_delete_without_success_raises(self, mock_post, capability, mutation):
        mock_post.return_value = MockResponse(
            200, gql_response({mutation: {"success": False}})
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, {"guid": "a1"}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    @patch("adapter.requests.Session.request")
    def test_nrql_history(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "queryHistory": {
                            "nrql": [
                                {
                                    "query": "SELECT 1",
                                    "accountIds": [1],
                                    "createdAt": 5,
                                }
                            ]
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute("newrelic.nrql.list_history", {}, CREDS)
        assert result == {
            "queries": [{"query": "SELECT 1", "account_ids": [1], "created_at": 5}]
        }
        assert "queryHistory { nrql" in _sent(mock_post)["query"]


class TestAuthorizationManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_roles(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "organization": {
                            "authorizationManagement": {
                                "roles": {
                                    "roles": [{"id": "1", "name": "all_product_admin"}],
                                    "totalCount": 1,
                                }
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.list_roles", {"role_ids": [1]}, CREDS
        )
        assert result == {
            "roles": [{"id": "1", "name": "all_product_admin"}],
            "total_count": 1,
        }
        assert _sent(mock_post)["variables"] == {"id": ["1"]}

    @patch("adapter.requests.Session.request")
    def test_list_roles_passes_cursor(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "organization": {
                            "authorizationManagement": {
                                "roles": {"roles": [], "nextCursor": "c3"}
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.list_roles", {"cursor": "c2"}, CREDS
        )
        assert result == {"roles": [], "next_cursor": "c3"}
        sent = _sent(mock_post)
        assert "roles(cursor: $cursor, id: $id)" in sent["query"]
        assert sent["variables"] == {"cursor": "c2"}

    @patch("adapter.requests.Session.request")
    def test_grant_access(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "authorizationManagementGrantAccess": {
                        "accessGrants": [{"id": "g1"}],
                        "roles": [{"id": "r1", "accountId": 5}],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.users.grant_access",
            {
                "group_id": "grp",
                "account_access_grants": [{"accountId": 5, "roleId": "1254"}],
                "organization_role_ids": ["1"],
            },
            CREDS,
        )
        assert result == {
            "group_id": "grp",
            "access_grant_ids": ["g1"],
            "roles": [{"id": "r1", "accountId": 5}],
        }
        sent = _sent(mock_post)
        assert "authorizationManagementGrantAccess(grantAccessOptions:" in sent["query"]
        assert sent["variables"]["options"] == {
            "groupId": "grp",
            "accountAccessGrants": [{"accountId": 5, "roleId": "1254"}],
            "organizationAccessGrants": [{"roleId": "1"}],
        }

    @patch("adapter.requests.Session.request")
    def test_revoke_access(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"authorizationManagementRevokeAccess": {"roles": []}}),
        )
        self.adapter.execute(
            "newrelic.users.revoke_access",
            {"group_id": "grp", "organization_role_ids": ["1"]},
            CREDS,
        )
        sent = _sent(mock_post)
        assert "AuthorizationManagementRevokeAccess" in sent["query"]
        assert "revokeAccessOptions: $options" in sent["query"]

    def test_grant_needs_a_grant(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.users.grant_access", {"group_id": "grp"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCloudAndTracing:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_linked_accounts(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"actor": {"cloud": {"linkedAccounts": [{"id": 3, "name": "prod"}]}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.cloud.list_linked_accounts", {"provider": "aws"}, CREDS
        )
        assert result == {"linked_accounts": [{"id": 3, "name": "prod"}]}
        assert _sent(mock_post)["variables"] == {"provider": "aws"}

    @patch("adapter.requests.Session.request")
    def test_get_linked_account_not_found(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"actor": {"account": {"cloud": {"linkedAccount": None}}}}),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.cloud.get_linked_account",
                {"account_id": 1, "linked_account_id": 3},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_link_aws(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "cloudLinkAccount": {
                        "linkedAccounts": [{"id": 4, "name": "prod"}],
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.cloud.link_aws_account",
            {
                "account_id": 1,
                "name": "prod",
                "arn": "arn:aws:iam::1:role/NR",
                "metric_collection_mode": "PUSH",
            },
            CREDS,
        )
        assert result == {"linked_account": {"id": 4, "name": "prod"}}
        assert _sent(mock_post)["variables"]["accounts"] == {
            "aws": [
                {
                    "name": "prod",
                    "arn": "arn:aws:iam::1:role/NR",
                    "metricCollectionMode": "PUSH",
                }
            ]
        }

    @patch("adapter.requests.Session.request")
    def test_link_azure_sends_secret_without_selecting_it(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"cloudLinkAccount": {"linkedAccounts": [{"id": 5}]}}),
        )
        self.adapter.execute(
            "newrelic.cloud.link_azure_account",
            {
                "account_id": 1,
                "name": "az",
                "application_id": "app",
                "client_secret": "s3cret",
                "subscription_id": "sub",
                "tenant_id": "ten",
            },
            CREDS,
        )
        sent = _sent(mock_post)
        assert sent["variables"]["accounts"]["azure"][0]["clientSecret"] == "s3cret"
        assert "clientSecret" not in sent["query"]

    @patch("adapter.requests.Session.request")
    def test_link_error_raises(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "cloudLinkAccount": {
                        "linkedAccounts": [],
                        "errors": [{"type": "X", "message": "role not assumable"}],
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.cloud.link_gcp_account",
                {"account_id": 1, "name": "g", "project_id": "p"},
                CREDS,
            )
        assert "role not assumable" in str(exc.value)

    @patch("adapter.requests.Session.request")
    def test_rename_and_unlink(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "cloudRenameAccount": {"linkedAccounts": [{"id": 3, "name": "n"}]},
                    "cloudUnlinkAccount": {"unlinkedAccounts": [{"id": 3}]},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.cloud.rename_account",
            {"account_id": 1, "linked_account_id": 3, "name": "n"},
            CREDS,
        )
        assert result["linked_account"]["name"] == "n"
        assert _sent(mock_post)["variables"]["accounts"] == [
            {"linkedAccountId": 3, "name": "n"}
        ]
        result = self.adapter.execute(
            "newrelic.cloud.unlink_account",
            {"account_id": 1, "linked_account_id": 3},
            CREDS,
        )
        assert result == {"unlinked": True, "linked_account_id": 3}

    @patch("adapter.requests.Session.request")
    def test_configure_integrations(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "cloudConfigureIntegration": {
                        "integrations": [{"id": 9}],
                        "errors": [],
                    }
                }
            ),
        )
        integrations = {"aws": {"s3": [{"linkedAccountId": 3}]}}
        result = self.adapter.execute(
            "newrelic.cloud.configure_integrations",
            {"account_id": 1, "integrations": integrations},
            CREDS,
        )
        assert result == {"integrations": [{"id": 9}]}
        sent = _sent(mock_post)
        assert "$integrations: CloudIntegrationsInput!" in sent["query"]
        assert sent["variables"]["integrations"] == integrations

    @patch("adapter.requests.Session.request")
    def test_disable_integrations(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"cloudDisableIntegration": {"disabledIntegrations": [{"id": 9}]}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.cloud.disable_integrations",
            {
                "account_id": 1,
                "integrations": {"aws": {"s3": [{"linkedAccountId": 3}]}},
            },
            CREDS,
        )
        assert result == {"integrations": [{"id": 9}]}
        assert "CloudDisableIntegrationsInput!" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_trace_observers(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response(
                    {
                        "actor": {
                            "account": {
                                "edge": {"tracing": {"traceObservers": [{"id": 7}]}}
                            }
                        }
                    }
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {
                        "edgeCreateTraceObserver": {
                            "responses": [{"traceObserver": {"id": 8}, "errors": []}]
                        }
                    }
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {
                        "edgeDeleteTraceObservers": {
                            "responses": [{"traceObserver": {"id": 8}}]
                        }
                    }
                ),
            ),
        ]
        result = self.adapter.execute(
            "newrelic.tracing.list_trace_observers", {"account_id": 1}, CREDS
        )
        assert result == {"trace_observers": [{"id": 7}]}
        result = self.adapter.execute(
            "newrelic.tracing.create_trace_observer",
            {"account_id": 1, "name": "us", "provider_region": "AWS_US_EAST_1"},
            CREDS,
        )
        assert result == {"trace_observer": {"id": 8}}
        assert _sent(mock_post)["variables"] == {
            "accountId": 1,
            "configs": [{"name": "us", "providerRegion": "AWS_US_EAST_1"}],
        }
        result = self.adapter.execute(
            "newrelic.tracing.delete_trace_observer",
            {"account_id": 1, "observer_id": 8},
            CREDS,
        )
        assert result == {"deleted": True, "observer_id": 8}
        assert _sent(mock_post)["variables"]["configs"] == [{"id": 8}]


class TestNotebooksAndWorkflowAutomation:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_and_get_notebooks(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response(
                    {
                        "actor": {
                            "entityManagement": {
                                "entitySearch": {
                                    "entities": [{"id": "n1", "name": "Runbook"}],
                                    "nextCursor": None,
                                }
                            }
                        }
                    }
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {
                        "actor": {
                            "entityManagement": {
                                "entity": {"id": "n1", "content": {"id": "b1"}}
                            }
                        }
                    }
                ),
            ),
        ]
        result = self.adapter.execute("newrelic.notebooks.list", {}, CREDS)
        assert result == {"notebooks": [{"id": "n1", "name": "Runbook"}]}
        assert _sent(mock_post)["variables"] == {"query": "type = 'NOTEBOOK'"}
        result = self.adapter.execute(
            "newrelic.notebooks.get", {"notebook_id": "n1"}, CREDS
        )
        assert result["notebook"]["content"] == {"id": "b1"}
        assert "EntityManagementNotebookEntity" in _sent(mock_post)["query"]

    @patch("adapter.requests.Session.request")
    def test_delete_notebook(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"entityManagementDelete": {"id": "n1"}})
        )
        result = self.adapter.execute(
            "newrelic.notebooks.delete", {"notebook_id": "n1"}, CREDS
        )
        assert result == {"deleted": True, "id": "n1"}
        sent = _sent(mock_post)
        assert "entityManagementDelete(id: $id, version: $version)" in sent["query"]
        assert sent["variables"] == {"id": "n1"}

    @patch("adapter.requests.Session.request")
    def test_get_workflow(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "workflowAutomation": {
                                "workflow": {"definition": {"name": "wf", "version": 2}}
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.workflow_automation.get", {"account_id": 1, "name": "wf"}, CREDS
        )
        assert result == {"definition": {"name": "wf", "version": 2}}
        sent = _sent(mock_post)
        assert "workflow(name: $name)" in sent["query"]
        assert sent["variables"] == {"accountId": 1, "name": "wf"}

    @patch("adapter.requests.Session.request")
    def test_create_workflow(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "workflowAutomationCreateWorkflowDefinition": {
                        "definition": {"name": "wf", "version": 1}
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.workflow_automation.create",
            {"account_id": 1, "yaml": "name: wf\nsteps: []", "tags": {"t": "x"}},
            CREDS,
        )
        assert result == {"definition": {"name": "wf", "version": 1}}
        assert _sent(mock_post)["variables"] == {
            "definition": {"yaml": "name: wf\nsteps: []"},
            "scope": {"id": "1", "type": "ACCOUNT"},
            "tags": [{"key": "t", "values": ["x"]}],
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_workflow(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "workflowAutomationUpdateWorkflowDefinition": {
                        "definition": {"version": 3}
                    },
                    "workflowAutomationDeleteWorkflowDefinition": {
                        "definition": {"name": "wf"}
                    },
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.workflow_automation.update",
            {"account_id": 1, "yaml": "name: wf"},
            CREDS,
        )
        assert result == {"definition": {"version": 3}}
        assert (
            "WorkflowAutomationUpdateWorkflowDefinitionInput!"
            in _sent(mock_post)["query"]
        )
        result = self.adapter.execute(
            "newrelic.workflow_automation.delete",
            {"account_id": 1, "name": "wf"},
            CREDS,
        )
        assert result == {"deleted": True, "name": "wf"}
        assert _sent(mock_post)["variables"]["definition"] == {"name": "wf"}


class TestCustomerAdministration:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_org_accounts(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "customerAdministration": {
                        "accounts": {
                            "items": [{"id": 1, "name": "Prod"}],
                            "nextCursor": "n",
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.organization.list_accounts",
            {"organization_id": "org", "status": "ACTIVE", "cursor": "c"},
            CREDS,
        )
        assert result == {"accounts": [{"id": 1, "name": "Prod"}], "next_cursor": "n"}
        sent = _sent(mock_post)
        assert "customerAdministration" in sent["query"]
        assert sent["variables"] == {
            "filter": {"organizationId": {"eq": "org"}, "status": {"eq": "ACTIVE"}},
            "cursor": "c",
        }

    @patch("adapter.requests.Session.request")
    def test_list_account_shares(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"customerAdministration": {"accountShares": {"items": [{"id": "s"}]}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.organization.list_account_shares", {"account_id": 4}, CREDS
        )
        assert result == {"account_shares": [{"id": "s"}]}
        assert _sent(mock_post)["variables"] == {"filter": {"accountId": {"eq": 4}}}

    @patch("adapter.requests.Session.request")
    def test_list_grants(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"customerAdministration": {"grants": {"items": [{"id": 1}]}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.organization.list_grants",
            {"group_id": "g", "role_id": 1254},
            CREDS,
        )
        assert result == {"grants": [{"id": 1}]}
        assert _sent(mock_post)["variables"] == {
            "filter": {"groupId": {"eq": "g"}, "roleId": {"eq": 1254}}
        }

    def test_list_grants_needs_filter(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("newrelic.organization.list_grants", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccountManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_managed(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "organization": {
                            "accountManagement": {
                                "managedAccounts": [{"id": 9, "name": "Staging"}]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.accounts.list_managed", {"is_canceled": False}, CREDS
        )
        assert result == {"accounts": [{"id": 9, "name": "Staging"}]}
        assert _sent(mock_post)["variables"] == {"isCanceled": False}

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"accountManagementCreateAccount": {"managedAccount": {"id": 10}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.accounts.create", {"name": "Dev", "region_code": "eu01"}, CREDS
        )
        assert result == {"account": {"id": 10}}
        assert _sent(mock_post)["variables"] == {
            "managedAccount": {"name": "Dev", "regionCode": "eu01"}
        }

    @patch("adapter.requests.Session.request")
    def test_rename_and_cancel(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "accountManagementUpdateAccount": {
                        "managedAccount": {"id": 10, "name": "Dev2"}
                    },
                    "accountManagementCancelAccount": {"id": 10, "isCanceled": True},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.accounts.rename", {"account_id": 10, "name": "Dev2"}, CREDS
        )
        assert result == {"account": {"id": 10, "name": "Dev2"}}
        assert _sent(mock_post)["variables"] == {
            "managedAccount": {"id": 10, "name": "Dev2"}
        }
        result = self.adapter.execute(
            "newrelic.accounts.cancel", {"account_id": 10}, CREDS
        )
        assert result == {"account": {"id": 10, "isCanceled": True}}
        assert _sent(mock_post)["variables"] == {"id": 10}


class TestPathpoint:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_flow(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {"pathPoint": {"flow": {"guid": "f1", "version": 3}}}
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.pathpoint.get_flow", {"account_id": 1, "guid": "f1"}, CREDS
        )
        assert result == {"flow": {"guid": "f1", "version": 3}}
        sent = _sent(mock_post)
        assert "pathPoint { flow(guid: $guid)" in sent["query"]
        assert sent["variables"] == {"accountId": 1, "guid": "f1"}

    @patch("adapter.requests.Session.request")
    def test_create_flow(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"pathPointCreate": {"guid": "f2"}})
        )
        result = self.adapter.execute(
            "newrelic.pathpoint.create_flow",
            {"account_id": 1, "flow": {"name": "Checkout", "stages": []}},
            CREDS,
        )
        assert result == {"flow": {"guid": "f2"}}
        assert _sent(mock_post)["variables"] == {
            "pathpoint": {"name": "Checkout", "stages": []},
            "scope": {"id": 1, "type": "ACCOUNT"},
        }

    def test_update_flow_needs_version(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.pathpoint.update_flow",
                {"guid": "f2", "flow": {"name": "Checkout"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_flow(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "pathPointUpdate": {"guid": "f2", "version": 4},
                    "pathPointDelete": {"guid": "f2"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.pathpoint.update_flow",
            {"guid": "f2", "flow": {"name": "Checkout", "version": 3}},
            CREDS,
        )
        assert result["flow"]["version"] == 4
        assert "PathPointFlowUpdateInput!" in _sent(mock_post)["query"]
        result = self.adapter.execute(
            "newrelic.pathpoint.delete_flow", {"guid": "f2"}, CREDS
        )
        assert result == {"deleted": True, "guid": "f2"}


class TestFleetControl:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_fleets(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "entityManagement": {
                            "entitySearch": {
                                "entities": [{"id": "f1"}],
                                "nextCursor": None,
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute("newrelic.fleets.list", {}, CREDS)
        assert result == {"fleets": [{"id": "f1"}]}
        sent = _sent(mock_post)
        assert sent["variables"] == {"query": "type = 'FLEET'"}
        assert "EntityManagementFleetEntity" in sent["query"]

    @patch("adapter.requests.Session.request")
    def test_create_fleet(self, mock_post):
        mock_post.return_value = MockResponse(
            200, gql_response({"fleetControlCreateFleet": {"entity": {"id": "f2"}}})
        )
        result = self.adapter.execute(
            "newrelic.fleets.create",
            {
                "name": "Hosts",
                "managed_entity_type": "HOST",
                "operating_system": "LINUX",
                "scope_type": "ORGANIZATION",
                "scope_id": "org",
            },
            CREDS,
        )
        assert result == {"fleet": {"id": "f2"}}
        assert _sent(mock_post)["variables"] == {
            "fleetEntity": {
                "name": "Hosts",
                "managedEntityType": "HOST",
                "operatingSystem": {"type": "LINUX"},
                "scope": {"type": "ORGANIZATION", "id": "org"},
            }
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_fleet(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "fleetControlUpdateFleet": {"entity": {"id": "f2"}},
                    "fleetControlDeleteFleet": {"id": "f2"},
                }
            ),
        )
        self.adapter.execute(
            "newrelic.fleets.update", {"fleet_id": "f2", "name": "N"}, CREDS
        )
        assert _sent(mock_post)["variables"] == {
            "id": "f2",
            "fleetUpdate": {"name": "N"},
        }
        result = self.adapter.execute(
            "newrelic.fleets.delete", {"fleet_id": "f2"}, CREDS
        )
        assert result == {"deleted": True, "fleet_id": "f2"}

    @patch("adapter.requests.Session.request")
    def test_members(self, mock_post):
        mock_post.side_effect = [
            MockResponse(
                200,
                gql_response(
                    {
                        "actor": {
                            "fleetControl": {
                                "fleetMembers": {
                                    "items": [{"id": "h1"}],
                                    "nextCursor": None,
                                }
                            }
                        }
                    }
                ),
            ),
            MockResponse(
                200,
                gql_response(
                    {
                        "fleetControlAddFleetMembers": {
                            "fleetId": "f1",
                            "members": [{"ring": "canary", "entityIds": ["h1"]}],
                        }
                    }
                ),
            ),
        ]
        result = self.adapter.execute(
            "newrelic.fleets.list_members", {"fleet_id": "f1", "ring": "canary"}, CREDS
        )
        assert result == {"members": [{"id": "h1"}]}
        assert _sent(mock_post)["variables"] == {
            "filter": {"fleetId": "f1", "ring": "canary"}
        }
        result = self.adapter.execute(
            "newrelic.fleets.add_members",
            {"fleet_id": "f1", "ring": "canary", "entity_ids": ["h1"]},
            CREDS,
        )
        assert result == {
            "fleet_id": "f1",
            "members": [{"ring": "canary", "entityIds": ["h1"]}],
        }
        assert _sent(mock_post)["variables"]["members"] == [
            {"ring": "canary", "entityIds": ["h1"]}
        ]

    @patch("adapter.requests.Session.request")
    def test_deployments(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "fleetControlCreateFleetDeployment": {"entity": {"id": "d1"}},
                    "fleetControlDeploy": {"id": "d1"},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.fleets.create_deployment",
            {"fleet_id": "f1", "name": "v2", "configuration_version_ids": ["c1"]},
            CREDS,
        )
        assert result == {"deployment": {"id": "d1"}}
        assert _sent(mock_post)["variables"] == {
            "fleetDeployment": {
                "fleetId": "f1",
                "name": "v2",
                "configurationVersionList": [{"id": "c1"}],
            }
        }
        result = self.adapter.execute(
            "newrelic.fleets.deploy",
            {"deployment_id": "d1", "rings": ["canary", "default"]},
            CREDS,
        )
        assert result == {"deployment_id": "d1", "started": True}
        assert _sent(mock_post)["variables"]["policy"] == {
            "ringDeploymentPolicy": {"ringsToDeploy": ["canary", "default"]}
        }

    @patch("adapter.requests.Session.request")
    def test_update_and_delete_deployment(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "fleetControlUpdateFleetDeployment": {"entity": {"id": "d1"}},
                    "fleetControlDeleteFleetDeployment": {"id": "d1"},
                }
            ),
        )
        self.adapter.execute(
            "newrelic.fleets.update_deployment",
            {"deployment_id": "d1", "description": "x"},
            CREDS,
        )
        assert _sent(mock_post)["variables"] == {
            "id": "d1",
            "fleetDeploymentUpdate": {"description": "x"},
        }
        result = self.adapter.execute(
            "newrelic.fleets.delete_deployment", {"deployment_id": "d1"}, CREDS
        )
        assert result == {"deleted": True, "deployment_id": "d1"}


class TestOrganizationAdmin:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_rename(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "organizationUpdate": {
                        "organizationInformation": {"id": "org", "name": "Acme"},
                        "errors": [],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.organization.rename",
            {"organization_id": "org", "name": "Acme"},
            CREDS,
        )
        assert result == {"organization": {"id": "org", "name": "Acme"}}
        assert _sent(mock_post)["variables"] == {
            "organizationId": "org",
            "organization": {"name": "Acme"},
        }

    @patch("adapter.requests.Session.request")
    def test_rename_error(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "organizationUpdate": {
                        "errors": [{"message": "not allowed", "type": "X"}]
                    }
                }
            ),
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.organization.rename",
                {"organization_id": "org", "name": "Acme"},
                CREDS,
            )
        assert "not allowed" in str(exc.value)

    @patch("adapter.requests.Session.request")
    def test_update_and_revoke_share(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "organizationUpdateSharedAccount": {"sharedAccount": {"id": "s1"}},
                    "organizationRevokeSharedAccount": {"sharedAccount": {"id": "s1"}},
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.organization.update_account_share",
            {"share_id": "s1", "limiting_role_id": 1254},
            CREDS,
        )
        assert result == {"account_share": {"id": "s1"}}
        assert _sent(mock_post)["variables"] == {
            "sharedAccount": {"id": "s1", "limitingRoleId": 1254}
        }
        result = self.adapter.execute(
            "newrelic.organization.revoke_account_share", {"share_id": "s1"}, CREDS
        )
        assert result == {"revoked": True, "account_share": {"id": "s1"}}
        assert "organizationRevokeSharedAccount(" in _sent(mock_post)["query"]


def _em_search_response(entities, next_cursor=None):
    page = {"entities": entities}
    if next_cursor:
        page["nextCursor"] = next_cursor
    return gql_response({"actor": {"entityManagement": {"entitySearch": page}}})


class TestRemainingCoverage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability,suffix,params,field,value",
        [
            (
                "create_browser_monitor",
                "SimpleBrowserMonitor",
                {"uri": "https://x", "browsers": ["CHROME"]},
                "browsers",
                ["CHROME"],
            ),
            (
                "create_script_browser_monitor",
                "ScriptBrowserMonitor",
                {"script": "$browser.get('https://x')"},
                "script",
                "$browser.get('https://x')",
            ),
            (
                "create_broken_links_monitor",
                "BrokenLinksMonitor",
                {"uri": "https://x"},
                "uri",
                "https://x",
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_create_monitor_kinds(
        self, mock_post, capability, suffix, params, field, value
    ):
        mock_post.return_value = MockResponse(
            200,
            gql_response({f"syntheticsCreate{suffix}": {"monitor": {"guid": "m"}}}),
        )
        result = self.adapter.execute(
            f"newrelic.synthetics.{capability}",
            {"account_id": 1, "name": "M", "period": "EVERY_HOUR", **params},
            CREDS,
        )
        assert result == {"monitor": {"guid": "m"}}
        sent = _sent(mock_post)
        assert f"$monitor: SyntheticsCreate{suffix}Input!" in sent["query"]
        assert f"syntheticsCreate{suffix}(accountId: $accountId" in sent["query"]
        assert sent["variables"]["accountId"] == 1
        assert sent["variables"]["monitor"][field] == value
        assert sent["variables"]["monitor"]["status"] == "ENABLED"

    @pytest.mark.parametrize(
        "capability,suffix,params,field,value",
        [
            (
                "update_simple_monitor",
                "SimpleMonitor",
                {"uri": "https://y"},
                "uri",
                "https://y",
            ),
            (
                "update_script_api_monitor",
                "ScriptApiMonitor",
                {"script": "s"},
                "script",
                "s",
            ),
            (
                "update_script_browser_monitor",
                "ScriptBrowserMonitor",
                {"script": "s"},
                "script",
                "s",
            ),
            (
                "update_cert_check_monitor",
                "CertCheckMonitor",
                {"days_until_expiration": 7},
                "numberDaysToFailBeforeCertExpires",
                7,
            ),
            (
                "update_broken_links_monitor",
                "BrokenLinksMonitor",
                {"uri": "https://y"},
                "uri",
                "https://y",
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_update_monitor_kinds(
        self, mock_post, capability, suffix, params, field, value
    ):
        mock_post.return_value = MockResponse(
            200,
            gql_response({f"syntheticsUpdate{suffix}": {"monitor": {"guid": "m"}}}),
        )
        self.adapter.execute(
            f"newrelic.synthetics.{capability}", {"guid": "m", **params}, CREDS
        )
        sent = _sent(mock_post)
        assert f"$monitor: SyntheticsUpdate{suffix}Input!" in sent["query"]
        assert (
            f"syntheticsUpdate{suffix}(guid: $guid, monitor: $monitor)" in sent["query"]
        )
        assert sent["variables"] == {"guid": "m", "monitor": {field: value}}

    @patch("adapter.requests.Session.request")
    def test_create_daily_downtime_sends_end_repeat(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"syntheticsCreateDailyMonitorDowntime": {"guid": "d4"}}),
        )
        result = self.adapter.execute(
            "newrelic.synthetics.create_daily_downtime",
            {
                "account_id": 1,
                "name": "Nightly",
                "start_time": "2026-11-01T01:00:00",
                "end_time": "2026-11-01T02:00:00",
                "timezone": "UTC",
                "end_repeat": {"onRepeat": 10},
            },
            CREDS,
        )
        assert result == {"downtime": {"guid": "d4"}}
        sent = _sent(mock_post)
        assert "syntheticsCreateDailyMonitorDowntime(" in sent["query"]
        assert "$endRepeat: SyntheticsDateWindowEndConfig" in sent["query"]
        assert "endRepeat: $endRepeat" in sent["query"]
        assert sent["variables"]["endRepeat"] == {"onRepeat": 10}

    @patch("adapter.requests.Session.request")
    def test_list_data_partition_rules_skips_deleted(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "actor": {
                        "account": {
                            "logConfigurations": {
                                "dataPartitionRules": [
                                    {"id": "r1", "deleted": False},
                                    {"id": "r2", "deleted": True},
                                ]
                            }
                        }
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.logs.list_data_partition_rules", {"account_id": 5}, CREDS
        )
        assert result == {"data_partition_rules": [{"id": "r1", "deleted": False}]}
        sent = _sent(mock_post)
        assert "dataPartitionRules {" in sent["query"]
        assert sent["variables"] == {"accountId": 5}

    @patch("adapter.requests.Session.request")
    def test_get_team(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"actor": {"entityManagement": {"entity": {"id": "t1", "aliases": []}}}}
            ),
        )
        result = self.adapter.execute("newrelic.teams.get", {"team_id": "t1"}, CREDS)
        assert result == {"team": {"id": "t1", "aliases": []}}
        sent = _sent(mock_post)
        assert "EntityManagementTeamEntity" in sent["query"]
        assert sent["variables"] == {"id": "t1"}

    @pytest.mark.parametrize(
        "capability,entity_type,key",
        [
            ("newrelic.scorecards.list", "SCORECARD", "scorecards"),
            ("newrelic.scorecards.list_rules", "SCORECARD_RULE", "rules"),
            ("newrelic.collections.list", "COLLECTION", "collections"),
            ("newrelic.fleets.list_deployments", "FLEET_DEPLOYMENT", "deployments"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_entity_management_lists(self, mock_post, capability, entity_type, key):
        mock_post.return_value = MockResponse(
            200, _em_search_response([{"id": "e1"}], next_cursor="n2")
        )
        result = self.adapter.execute(capability, {"cursor": "n1"}, CREDS)
        assert result == {key: [{"id": "e1"}], "next_cursor": "n2"}
        sent = _sent(mock_post)
        assert "entitySearch(query: $query, cursor: $cursor)" in sent["query"]
        assert sent["variables"] == {"query": f"type = '{entity_type}'", "cursor": "n1"}

    @patch("adapter.requests.Session.request")
    def test_create_scorecard(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response({"entityManagementCreateScorecard": {"entity": {"id": "s2"}}}),
        )
        result = self.adapter.execute(
            "newrelic.scorecards.create",
            {
                "name": "Readiness",
                "description": "Prod checks",
                "scope_type": "ORGANIZATION",
                "scope_id": "org-1",
            },
            CREDS,
        )
        assert result == {"scorecard": {"id": "s2"}}
        sent = _sent(mock_post)
        assert (
            "$scorecardEntity: EntityManagementScorecardEntityCreateInput!"
            in sent["query"]
        )
        assert sent["variables"] == {
            "scorecardEntity": {
                "name": "Readiness",
                "description": "Prod checks",
                "scope": {"type": "ORGANIZATION", "id": "org-1"},
            }
        }

    @pytest.mark.parametrize(
        "capability,param",
        [
            ("newrelic.scorecards.delete", "scorecard_id"),
            ("newrelic.scorecards.delete_rule", "rule_id"),
            ("newrelic.collections.delete", "collection_id"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_entity_management_deletes(self, mock_post, capability, param):
        mock_post.return_value = MockResponse(
            200, gql_response({"entityManagementDelete": {"id": "x1"}})
        )
        result = self.adapter.execute(capability, {param: "x1", "version": 3}, CREDS)
        assert result == {"deleted": True, "id": "x1"}
        sent = _sent(mock_post)
        assert "entityManagementDelete(id: $id, version: $version)" in sent["query"]
        assert sent["variables"] == {"id": "x1", "version": 3}

    @patch("adapter.requests.Session.request")
    def test_update_collection(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {"entityManagementUpdateCollection": {"entity": {"id": "c1"}}}
            ),
        )
        result = self.adapter.execute(
            "newrelic.collections.update",
            {"collection_id": "c1", "name": "Renamed"},
            CREDS,
        )
        assert result == {"collection": {"id": "c1"}}
        sent = _sent(mock_post)
        assert "entityManagementUpdateCollection(" in sent["query"]
        assert sent["variables"] == {
            "collectionEntity": {"name": "Renamed"},
            "id": "c1",
        }

    def test_update_collection_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "newrelic.collections.update", {"collection_id": "c1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_remove_fleet_members(self, mock_post):
        mock_post.return_value = MockResponse(
            200,
            gql_response(
                {
                    "fleetControlRemoveFleetMembers": {
                        "fleetId": "f1",
                        "members": [{"ring": "canary", "entityIds": ["h1"]}],
                    }
                }
            ),
        )
        result = self.adapter.execute(
            "newrelic.fleets.remove_members",
            {"fleet_id": "f1", "ring": "canary", "entity_ids": ["h1"]},
            CREDS,
        )
        assert result == {
            "fleet_id": "f1",
            "members": [{"ring": "canary", "entityIds": ["h1"]}],
        }
        sent = _sent(mock_post)
        assert "fleetControlRemoveFleetMembers(fleetId: $fleetId" in sent["query"]
        assert sent["variables"] == {
            "fleetId": "f1",
            "members": [{"ring": "canary", "entityIds": ["h1"]}],
        }
