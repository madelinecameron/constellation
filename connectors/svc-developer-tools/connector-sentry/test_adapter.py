"""Tests for the Sentry adapter. Uses unittest.mock to mock the requests library."""

import pytest
from unittest.mock import patch

from adapter import SentryAdapter
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)


CREDS = {"auth_token": "test-token", "organization_slug": "my-org"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.text = text
        self.headers = headers or {}
        self.content = b"x" if json_data is not None else b""

    def json(self):
        return self._json


def _make_adapter() -> SentryAdapter:
    a = SentryAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# ------------------------------------------------------------------ Verify --


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_success_issues_one_request(self, mock_request):
        mock_request.return_value = MockResponse(200, {"slug": "my-org"})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "sentry.get_organization"
        assert mock_request.call_count == 1
        args, kwargs = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://sentry.io/api/0/organizations/my-org/"
        assert kwargs["params"] == {"detailed": "0"}

    @patch("adapter.requests.Session.request")
    def test_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "sentry.get_organization"
        )
        assert not cap.get("destructive")


# ---------------------------------------------------------------- Projects --


class TestListProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_projects(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "1",
                    "slug": "web-frontend",
                    "name": "Web Frontend",
                    "platform": "javascript",
                    "status": "active",
                    "dateCreated": "2026-01-01T00:00:00Z",
                }
            ],
            headers={
                "Link": (
                    "<https://sentry.io/api/0/organizations/my-org/projects/?cursor=c1>;"
                    ' rel="next"; results="true"; cursor="c1"'
                )
            },
        )

        result = self.adapter.execute("sentry.list_projects", {}, CREDS)

        assert len(result["projects"]) == 1
        assert result["projects"][0]["slug"] == "web-frontend"
        assert result["next_cursor"] == "c1"

        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

    @patch("adapter.requests.Session.request")
    def test_next_cursor_none_when_results_false(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [],
            headers={
                "Link": (
                    "<https://sentry.io/api/0/organizations/my-org/projects/?cursor=c2>;"
                    ' rel="next"; results="false"; cursor="c2"'
                )
            },
        )
        result = self.adapter.execute("sentry.list_projects", {}, CREDS)
        assert result["next_cursor"] is None


class TestListTeams:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_teams(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "10",
                    "slug": "backend",
                    "name": "Backend",
                    "memberCount": 5,
                }
            ],
        )
        result = self.adapter.execute("sentry.list_teams", {}, CREDS)
        assert result["teams"][0]["slug"] == "backend"
        assert result["teams"][0]["memberCount"] == 5


class TestListOrgMembers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_members(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "u1",
                    "email": "alice@example.com",
                    "name": "Alice",
                    "role": "admin",
                    "user": {"username": "alice"},
                }
            ],
        )
        result = self.adapter.execute(
            "sentry.list_organization_members", {"query": "ali"}, CREDS
        )
        assert result["members"][0]["email"] == "alice@example.com"
        assert result["members"][0]["user"] == "alice"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["query"] == "ali"


# ------------------------------------------------------------------ Issues --


class TestListIssues:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_issues_with_defaults(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "100",
                    "shortId": "WEB-1",
                    "title": "Boom",
                    "culprit": "?(boom)",
                    "level": "error",
                    "status": "unresolved",
                    "count": "42",
                    "userCount": 3,
                    "firstSeen": "2026-05-01T00:00:00Z",
                    "lastSeen": "2026-05-02T00:00:00Z",
                    "permalink": "https://sentry.io/...",
                }
            ],
        )

        result = self.adapter.execute(
            "sentry.list_issues", {"project_slug": "web-frontend"}, CREDS
        )
        assert result["issues"][0]["shortId"] == "WEB-1"

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["query"] == "is:unresolved"
        assert kwargs["params"]["statsPeriod"] == "24h"
        assert kwargs["params"]["sort"] == "date"
        assert kwargs["params"]["limit"] == 25

    @patch("adapter.requests.Session.request")
    def test_caps_limit_at_100(self, mock_request):
        mock_request.return_value = MockResponse(200, [])
        self.adapter.execute(
            "sentry.list_issues",
            {"project_slug": "web-frontend", "limit": 500},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["limit"] == 100

    def test_missing_project_slug(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_issues", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetIssue:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_issue(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "100", "title": "Boom", "metadata": {"value": "x"}}
        )
        result = self.adapter.execute("sentry.get_issue", {"issue_id": "100"}, CREDS)
        assert result["issue"]["title"] == "Boom"

    def test_missing_issue_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.get_issue", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListIssueEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_events(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "abc", "eventID": "abc", "dateCreated": "2026-05-02"}]
        )
        result = self.adapter.execute(
            "sentry.list_issue_events",
            {"issue_id": "100", "full": True},
            CREDS,
        )
        assert len(result["events"]) == 1
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["full"] == "true"


class TestGetEvent:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_event(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"eventID": "abc", "entries": [{"type": "exception"}]}
        )
        result = self.adapter.execute(
            "sentry.get_event",
            {"project_slug": "web-frontend", "event_id": "abc"},
            CREDS,
        )
        assert result["event"]["eventID"] == "abc"

    def test_missing_event_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "sentry.get_event", {"project_slug": "web-frontend"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateIssue:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_resolves_issue(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "100", "status": "resolved"}
        )
        result = self.adapter.execute(
            "sentry.update_issue",
            {"issue_id": "100", "status": "resolved"},
            CREDS,
        )
        assert result["issue"]["status"] == "resolved"
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"status": "resolved"}

    @patch("adapter.requests.Session.request")
    def test_reassigns_issue(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "100", "assignedTo": {"name": "alice"}}
        )
        self.adapter.execute(
            "sentry.update_issue",
            {"issue_id": "100", "assignedTo": "alice"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["assignedTo"] == "alice"

    def test_no_fields_to_update(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.update_issue", {"issue_id": "100"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteIssue:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "sentry.delete_issue",
            {"issue_id": "100"},
            CREDS,
        )
        assert result == {"deleted": True, "issue_id": "100"}


class TestAddIssueComment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_posts_comment(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "c1", "data": {"text": "Nice"}}
        )
        result = self.adapter.execute(
            "sentry.add_issue_comment",
            {"issue_id": "100", "text": "Nice"},
            CREDS,
        )
        assert result["comment"]["id"] == "c1"
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"text": "Nice"}

    def test_missing_text(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.add_issue_comment", {"issue_id": "100"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ---------------------------------------------------------------- Releases --


class TestListReleases:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_releases(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "version": "frontend@2.3.4",
                    "shortVersion": "2.3.4",
                    "dateCreated": "2026-05-01T00:00:00Z",
                    "dateReleased": "2026-05-02T00:00:00Z",
                    "projects": [{"slug": "web-frontend", "name": "Web Frontend"}],
                    "lastEvent": "2026-05-03T00:00:00Z",
                }
            ],
        )
        result = self.adapter.execute(
            "sentry.list_releases", {"project": "web-frontend"}, CREDS
        )
        assert result["releases"][0]["version"] == "frontend@2.3.4"
        assert result["releases"][0]["projects"][0]["slug"] == "web-frontend"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["project"] == "web-frontend"


class TestGetRelease:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_release(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"version": "frontend@2.3.4", "deploys": []}
        )
        result = self.adapter.execute(
            "sentry.get_release", {"version": "frontend@2.3.4"}, CREDS
        )
        assert result["release"]["version"] == "frontend@2.3.4"

    def test_missing_version(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.get_release", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ----------------------------------------------------- Project metadata ----


class TestListAlertRules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_scrubs_actions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "r1",
                    "name": "High-error rule",
                    "conditions": [{"id": "events"}],
                    "actions": [
                        {
                            "id": "slack",
                            "workspace": "T123",
                            "channel": "#alerts",
                            "tags": "level",
                        }
                    ],
                }
            ],
        )
        result = self.adapter.execute(
            "sentry.list_alert_rules",
            {"project_slug": "web-frontend"},
            CREDS,
        )
        assert "actions" not in result["rules"][0]
        assert result["rules"][0]["name"] == "High-error rule"


class TestListEnvironments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_environments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {"id": "1", "name": "production", "isHidden": False},
                {"id": "2", "name": "staging", "isHidden": False},
            ],
        )
        result = self.adapter.execute(
            "sentry.list_environments",
            {"project_slug": "web-frontend"},
            CREDS,
        )
        assert [e["name"] for e in result["environments"]] == [
            "production",
            "staging",
        ]


# ---------------------------------------------------------------- Discover --


class TestSearchEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_data_meta(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"title": "Boom", "count()": 42}],
                "meta": {"fields": {"count()": "integer"}},
            },
        )
        result = self.adapter.execute(
            "sentry.search_events",
            {
                "query": "event.type:error",
                "field": ["title", "count()"],
                "project": ["web-frontend"],
                "per_page": 200,
            },
            CREDS,
        )
        assert result["data"][0]["title"] == "Boom"
        assert "fields" in result["meta"]
        _, kwargs = mock_request.call_args
        # caps per_page to 100
        assert kwargs["params"]["per_page"] == 100
        assert kwargs["params"]["field"] == ["title", "count()"]


# ----------------------------------------------------------- Error mapping --


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_auth_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "sentry.list_projects", {}, {"organization_slug": "my-org"}
            )
        assert exc.value.code == INVALID_TOKEN

    def test_missing_organization_slug(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_projects", {}, {"auth_token": "t"})
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_projects", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.get_issue", {"issue_id": "999"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_projects", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_projects", {}, CREDS)
        assert exc.value.retryable is True


# ---------------------------------------------------------------------------
# Phase-2 net-new capabilities
# ---------------------------------------------------------------------------


class TestListReleaseDeploys:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_deploys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "dep-1",
                    "environment": "production",
                    "name": "frontend@2.3.4",
                    "url": "https://example.com",
                    "dateStarted": "2026-05-01T00:00:00Z",
                    "dateFinished": "2026-05-01T00:05:00Z",
                }
            ],
        )

        result = self.adapter.execute(
            "sentry.list_release_deploys", {"version": "frontend@2.3.4"}, CREDS
        )

        assert len(result["deploys"]) == 1
        assert result["deploys"][0]["environment"] == "production"

    def test_missing_version(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_release_deploys", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListMonitors:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_monitors(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "mon-1",
                    "slug": "billing-cron",
                    "name": "Billing nightly",
                    "status": "active",
                    "type": "cron_job",
                    "config": {"schedule": "0 2 * * *"},
                }
            ],
        )

        result = self.adapter.execute(
            "sentry.list_monitors", {"project": "web-frontend"}, CREDS
        )

        assert len(result["monitors"]) == 1
        assert result["monitors"][0]["schedule"] == "0 2 * * *"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["project"] == "web-frontend"

    @patch("adapter.requests.Session.request")
    def test_empty_response(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        result = self.adapter.execute("sentry.list_monitors", {}, CREDS)

        assert result["monitors"] == []


class TestListDashboards:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_dashboards(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "dash-1",
                    "title": "Frontend perf",
                    "dateCreated": "2026-01-01T00:00:00Z",
                    "createdBy": {"email": "alice@example.com"},
                }
            ],
        )

        result = self.adapter.execute("sentry.list_dashboards", {}, CREDS)

        assert len(result["dashboards"]) == 1
        assert result["dashboards"][0]["createdBy"] == "alice@example.com"

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("sentry.list_dashboards", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


# ---------------------------------------------------------------------------
# Expanded API coverage
# ---------------------------------------------------------------------------

BASE = "https://sentry.io/api/0"
NEXT_LINK = {
    "Link": (
        "<https://sentry.io/api/0/x/?cursor=n1>;"
        ' rel="next"; results="true"; cursor="n1"'
    )
}


def _assert_call(mock_request, method, path, query=None, body=None):
    args, kwargs = mock_request.call_args
    assert args[0] == method
    assert args[1] == f"{BASE}{path}"
    sent = kwargs.get("params") or {}
    for key, value in sent.items():
        assert not isinstance(value, bool), (key, sent)
    if query is not None:
        for key, value in query.items():
            assert sent.get(key) == value, (key, sent)
    if body is not None:
        assert kwargs.get("json") == body
    assert kwargs["headers"]["Authorization"] == "Bearer test-token"


def _run_case(case):
    adapter = _make_adapter()
    with patch("adapter.requests.Session.request") as mock_request:
        mock_request.return_value = MockResponse(
            case.get("status", 200),
            case.get("response"),
            headers=case.get("headers"),
        )
        result = adapter.execute(case["cap"], case.get("params", {}), CREDS)
        _assert_call(
            mock_request,
            case["method"],
            case["path"],
            query=case.get("query"),
            body=case.get("body"),
        )
    for key, value in (case.get("result") or {}).items():
        assert result[key] == value, (key, result)
    return result


ORG_CASES = [
    {
        "cap": "sentry.list_organizations",
        "params": {"query": "acme", "owner": True},
        "response": [{"slug": "acme"}],
        "headers": NEXT_LINK,
        "method": "GET",
        "path": "/organizations/",
        "query": {"query": "acme", "owner": "1"},
        "result": {"organizations": [{"slug": "acme"}], "next_cursor": "n1"},
    },
    {
        "cap": "sentry.get_organization",
        "params": {"detailed": "0"},
        "response": {"slug": "my-org"},
        "method": "GET",
        "path": "/organizations/my-org/",
        "query": {"detailed": "0"},
        "result": {"organization": {"slug": "my-org"}},
    },
    {
        "cap": "sentry.update_organization",
        "params": {"name": "Acme", "require2FA": True, "openMembership": False},
        "response": {"name": "Acme"},
        "method": "PUT",
        "path": "/organizations/my-org/",
        "body": {"name": "Acme", "require2FA": True, "openMembership": False},
        "result": {"organization": {"name": "Acme"}},
    },
    {
        "cap": "sentry.resolve_short_id",
        "params": {"short_id": "WEB-12"},
        "response": {"groupId": "100", "projectSlug": "web"},
        "method": "GET",
        "path": "/organizations/my-org/shortids/WEB-12/",
        "result": {"resolved": {"groupId": "100", "projectSlug": "web"}},
    },
    {
        "cap": "sentry.resolve_event_id",
        "params": {"event_id": "abc123"},
        "response": {"groupId": "100"},
        "method": "GET",
        "path": "/organizations/my-org/eventids/abc123/",
        "result": {"resolved": {"groupId": "100"}},
    },
    {
        "cap": "sentry.get_organization_stats",
        "params": {"category": "error", "groupBy": ["outcome", "project"]},
        "response": {"groups": []},
        "method": "GET",
        "path": "/organizations/my-org/stats_v2/",
        "query": {
            "field": "sum(quantity)",
            "groupBy": ["outcome", "project"],
            "statsPeriod": "24h",
            "category": "error",
        },
        "result": {"stats": {"groups": []}},
    },
    {
        "cap": "sentry.get_organization_stats_summary",
        "params": {"statsPeriod": "7d"},
        "response": {"projects": []},
        "method": "GET",
        "path": "/organizations/my-org/stats-summary/",
        "query": {"field": "sum(quantity)", "statsPeriod": "7d"},
        "result": {"summary": {"projects": []}},
    },
    {
        "cap": "sentry.list_repositories",
        "params": {"query": "web", "per_page": 500},
        "response": [{"id": "5", "name": "acme/web"}],
        "method": "GET",
        "path": "/organizations/my-org/repos/",
        "query": {"query": "web", "per_page": 100},
        "result": {"repositories": [{"id": "5", "name": "acme/web"}]},
    },
    {
        "cap": "sentry.list_repository_commits",
        "params": {"repo_id": "5", "cursor": "c9"},
        "response": [{"id": "deadbeef"}],
        "method": "GET",
        "path": "/organizations/my-org/repos/5/commits/",
        "query": {"cursor": "c9"},
        "result": {"commits": [{"id": "deadbeef"}], "next_cursor": None},
    },
    {
        "cap": "sentry.list_organization_environments",
        "params": {"visibility": "all"},
        "response": [{"name": "production"}],
        "method": "GET",
        "path": "/organizations/my-org/environments/",
        "query": {"visibility": "all"},
        "result": {"environments": [{"name": "production"}]},
    },
    {
        "cap": "sentry.list_relay_usage",
        "response": [{"relayId": "r1"}],
        "method": "GET",
        "path": "/organizations/my-org/relay_usage/",
        "result": {"relays": [{"relayId": "r1"}]},
    },
    {
        "cap": "sentry.get_organization_member",
        "params": {"member_id": "42"},
        "response": {"id": "42", "email": "a@example.com"},
        "method": "GET",
        "path": "/organizations/my-org/members/42/",
        "result": {"member": {"id": "42", "email": "a@example.com"}},
    },
    {
        "cap": "sentry.add_organization_member",
        "params": {
            "email": "new@example.com",
            "orgRole": "member",
            "teamRoles": [{"teamSlug": "backend", "role": "contributor"}],
            "sendInvite": False,
        },
        "status": 201,
        "response": {"id": "43"},
        "method": "POST",
        "path": "/organizations/my-org/members/",
        "body": {
            "email": "new@example.com",
            "orgRole": "member",
            "teamRoles": [{"teamSlug": "backend", "role": "contributor"}],
            "sendInvite": False,
        },
        "result": {"member": {"id": "43"}},
    },
    {
        "cap": "sentry.update_organization_member",
        "params": {"member_id": "42", "orgRole": "admin"},
        "response": {"id": "42", "orgRole": "admin"},
        "method": "PUT",
        "path": "/organizations/my-org/members/42/",
        "body": {"orgRole": "admin"},
        "result": {"member": {"id": "42", "orgRole": "admin"}},
    },
    {
        "cap": "sentry.delete_organization_member",
        "params": {"member_id": "42"},
        "status": 204,
        "method": "DELETE",
        "path": "/organizations/my-org/members/42/",
        "result": {"deleted": True, "member_id": "42"},
    },
    {
        "cap": "sentry.add_member_to_team",
        "params": {"member_id": "42", "team_slug": "backend"},
        "status": 201,
        "response": {"slug": "backend"},
        "method": "POST",
        "path": "/organizations/my-org/members/42/teams/backend/",
        "result": {"team": {"slug": "backend"}},
    },
    {
        "cap": "sentry.update_member_team_role",
        "params": {"member_id": "42", "team_slug": "backend", "teamRole": "admin"},
        "response": {"teamRole": "admin"},
        "method": "PUT",
        "path": "/organizations/my-org/members/42/teams/backend/",
        "body": {"teamRole": "admin"},
        "result": {"team": {"teamRole": "admin"}},
    },
    {
        "cap": "sentry.remove_member_from_team",
        "params": {"member_id": "42", "team_slug": "backend"},
        "status": 204,
        "method": "DELETE",
        "path": "/organizations/my-org/members/42/teams/backend/",
        "result": {"removed": True},
    },
    {
        "cap": "sentry.get_team",
        "params": {"team_slug": "backend", "expand": ["projects"]},
        "response": {"slug": "backend"},
        "method": "GET",
        "path": "/teams/my-org/backend/",
        "query": {"expand": ["projects"]},
        "result": {"team": {"slug": "backend"}},
    },
    {
        "cap": "sentry.create_team",
        "params": {"slug": "infra"},
        "status": 201,
        "response": {"slug": "infra"},
        "method": "POST",
        "path": "/organizations/my-org/teams/",
        "body": {"slug": "infra"},
        "result": {"team": {"slug": "infra"}},
    },
    {
        "cap": "sentry.update_team",
        "params": {"team_slug": "infra", "slug": "platform", "name": "Platform"},
        "response": {"slug": "platform"},
        "method": "PUT",
        "path": "/teams/my-org/infra/",
        "body": {"slug": "platform", "name": "Platform"},
        "result": {"team": {"slug": "platform"}},
    },
    {
        "cap": "sentry.delete_team",
        "params": {"team_slug": "infra"},
        "status": 204,
        "method": "DELETE",
        "path": "/teams/my-org/infra/",
        "result": {"deleted": True, "team_slug": "infra"},
    },
    {
        "cap": "sentry.list_team_members",
        "params": {"team_slug": "backend"},
        "response": [{"id": "42"}],
        "method": "GET",
        "path": "/teams/my-org/backend/members/",
        "result": {"members": [{"id": "42"}]},
    },
    {
        "cap": "sentry.list_team_projects",
        "params": {"team_slug": "backend"},
        "response": [{"slug": "web"}],
        "method": "GET",
        "path": "/teams/my-org/backend/projects/",
        "result": {"projects": [{"slug": "web"}]},
    },
    {
        "cap": "sentry.list_user_teams",
        "response": [{"slug": "backend"}],
        "method": "GET",
        "path": "/organizations/my-org/user-teams/",
        "result": {"teams": [{"slug": "backend"}]},
    },
]


@pytest.mark.parametrize("case", ORG_CASES, ids=[c["cap"] for c in ORG_CASES])
def test_org_member_team_capabilities(case):
    _run_case(case)


class TestOrganizationProjectKeys:
    @patch("adapter.requests.Session.request")
    def test_strips_secret_dsn(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "k1",
                    "public": "pub",
                    "secret": "shh",
                    "dsn": {
                        "public": "https://pub@o1.ingest.sentry.io/1",
                        "secret": "x",
                    },
                }
            ],
        )
        result = _make_adapter().execute(
            "sentry.list_organization_project_keys", {"status": "active"}, CREDS
        )
        key = result["keys"][0]
        assert "secret" not in key
        assert "secret" not in key["dsn"]
        assert key["dsn"]["public"].startswith("https://pub@")
        _assert_call(
            mock_request,
            "GET",
            "/organizations/my-org/project-keys/",
            query={"status": "active"},
        )


class TestPathSegments:
    @patch("adapter.requests.Session.request")
    def test_segments_are_percent_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        _make_adapter().execute("sentry.get_team", {"team_slug": "a/../b?x=1"}, CREDS)
        _assert_call(mock_request, "GET", "/teams/my-org/a%2F..%2Fb%3Fx%3D1/")

    @pytest.mark.parametrize("cap", ["sentry.update_issue", "sentry.delete_issue"])
    @patch("adapter.requests.Session.request")
    def test_issue_id_query_string_stays_in_segment(self, mock_request, cap):
        mock_request.return_value = MockResponse(200, {})
        _make_adapter().execute(
            cap, {"issue_id": "?query=is:unresolved&x=", "status": "resolved"}, CREDS
        )
        _assert_call(
            mock_request,
            mock_request.call_args.args[0],
            "/organizations/my-org/issues/%3Fquery%3Dis%3Aunresolved%26x%3D/",
        )

    @patch("adapter.requests.Session.request")
    def test_issue_id_traversal_stays_in_segment(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        _make_adapter().execute(
            "sentry.get_issue", {"issue_id": "../../projects/o/web/keys"}, CREDS
        )
        _assert_call(
            mock_request,
            "GET",
            "/organizations/my-org/issues/..%2F..%2Fprojects%2Fo%2Fweb%2Fkeys/",
        )

    @pytest.mark.parametrize("cap", ["sentry.update_issue", "sentry.delete_issue"])
    def test_issue_id_dot_segment_rejected(self, cap):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                cap, {"issue_id": "..", "status": "resolved"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("sentry.get_team", {"team_slug": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_organization_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("sentry.update_organization", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_member_team_role_requires_role(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_member_team_role",
                {"member_id": "1", "team_slug": "t"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilityRegistry:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _make_adapter()
        for cap in CAPABILITIES:
            with patch("adapter.requests.Session.request") as mock_request:
                mock_request.return_value = MockResponse(200, {})
                try:
                    adapter.execute(cap["capability_id"], {}, CREDS)
                except ExecutionError as exc:
                    assert "unknown capability" not in str(exc), cap["capability_id"]

    def test_capability_ids_are_unique(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_parameter_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                desc = prop.get("description")
                if desc is None:
                    continue
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc

    def test_enum_sources_exist_and_return_the_referenced_key(self):
        import re

        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                source = prop.get("x-enum-from")
                if not source:
                    continue
                assert source in ids, (cap["capability_id"], name)
                key = re.match(r"^\$\.(\w+)\[\*\]", prop["x-enum-value-path"]).group(1)
                with patch("adapter.requests.Session.request") as mock_request:
                    mock_request.return_value = MockResponse(200, [])
                    deps = {d: "x" for d in prop.get("x-enum-depends-on", [])}
                    result = _make_adapter().execute(source, deps, CREDS)
                assert key in result, (source, key)

    def test_write_capabilities_are_not_read_only(self):
        from capabilities import CAPABILITIES

        prefixes = (
            "create_",
            "update_",
            "delete_",
            "add_",
            "remove_",
            "bulk_",
            "enable_",
            "disable_",
            "start_",
        )
        for cap in CAPABILITIES:
            action = cap["capability_id"].split(".", 1)[1]
            if action.startswith(prefixes):
                assert cap["effect"] in ("write", "destructive"), cap["capability_id"]


P = "/projects/my-org/web"

PROJECT_CASES = [
    {
        "cap": "sentry.create_project",
        "params": {"team_slug": "backend", "name": "API", "platform": "python"},
        "status": 201,
        "response": {"slug": "api", "securityToken": "tok"},
        "method": "POST",
        "path": "/teams/my-org/backend/projects/",
        "body": {"name": "API", "platform": "python"},
        "result": {"project": {"slug": "api"}},
    },
    {
        "cap": "sentry.update_project",
        "params": {"project_slug": "web", "resolveAge": 72, "isBookmarked": True},
        "response": {"slug": "web"},
        "method": "PUT",
        "path": f"{P}/",
        "body": {"resolveAge": 72, "isBookmarked": True},
        "result": {"project": {"slug": "web"}},
    },
    {
        "cap": "sentry.delete_project",
        "params": {"project_slug": "web"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/",
        "result": {"deleted": True, "project_slug": "web"},
    },
    {
        "cap": "sentry.list_project_keys",
        "params": {"project_slug": "web", "status": "active"},
        "response": [{"id": "k1", "secret": "s"}],
        "method": "GET",
        "path": f"{P}/keys/",
        "query": {"status": "active"},
        "result": {"keys": [{"id": "k1"}]},
    },
    {
        "cap": "sentry.get_project_key",
        "params": {"project_slug": "web", "key_id": "k1"},
        "response": {"id": "k1", "secret": "s", "dsn": {"secret": "x", "public": "p"}},
        "method": "GET",
        "path": f"{P}/keys/k1/",
        "result": {"key": {"id": "k1", "dsn": {"public": "p"}}},
    },
    {
        "cap": "sentry.create_project_key",
        "params": {
            "project_slug": "web",
            "name": "ci",
            "rateLimit": {"window": 60, "count": 10},
        },
        "status": 201,
        "response": {"id": "k2", "secret": "s"},
        "method": "POST",
        "path": f"{P}/keys/",
        "body": {"name": "ci", "rateLimit": {"window": 60, "count": 10}},
        "result": {"key": {"id": "k2"}},
    },
    {
        "cap": "sentry.update_project_key",
        "params": {"project_slug": "web", "key_id": "k1", "isActive": False},
        "response": {"id": "k1", "isActive": False},
        "method": "PUT",
        "path": f"{P}/keys/k1/",
        "body": {"isActive": False},
        "result": {"key": {"id": "k1", "isActive": False}},
    },
    {
        "cap": "sentry.delete_project_key",
        "params": {"project_slug": "web", "key_id": "k1"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/keys/k1/",
        "result": {"deleted": True, "key_id": "k1"},
    },
    {
        "cap": "sentry.list_project_members",
        "params": {"project_slug": "web"},
        "response": [{"id": "1"}],
        "method": "GET",
        "path": f"{P}/members/",
        "result": {"members": [{"id": "1"}]},
    },
    {
        "cap": "sentry.list_project_users",
        "params": {"project_slug": "web", "query": "email:a@example.com"},
        "response": [{"id": "u1"}],
        "method": "GET",
        "path": f"{P}/users/",
        "query": {"query": "email:a@example.com"},
        "result": {"users": [{"id": "u1"}]},
    },
    {
        "cap": "sentry.list_project_teams",
        "params": {"project_slug": "web"},
        "response": [{"slug": "backend"}],
        "method": "GET",
        "path": f"{P}/teams/",
        "result": {"teams": [{"slug": "backend"}]},
    },
    {
        "cap": "sentry.add_project_team",
        "params": {"project_slug": "web", "team_slug": "backend"},
        "status": 201,
        "response": {"slug": "web"},
        "method": "POST",
        "path": f"{P}/teams/backend/",
        "result": {"project": {"slug": "web"}},
    },
    {
        "cap": "sentry.remove_project_team",
        "params": {"project_slug": "web", "team_slug": "backend"},
        "response": {"slug": "web"},
        "method": "DELETE",
        "path": f"{P}/teams/backend/",
        "result": {"project": {"slug": "web"}},
    },
    {
        "cap": "sentry.list_service_hooks",
        "params": {"project_slug": "web"},
        "response": [{"id": "h1", "url": "https://x", "secret": "s"}],
        "method": "GET",
        "path": f"{P}/hooks/",
        "result": {"hooks": [{"id": "h1", "url": "https://x"}]},
    },
    {
        "cap": "sentry.get_service_hook",
        "params": {"project_slug": "web", "hook_id": "h1"},
        "response": {"id": "h1", "secret": "s"},
        "method": "GET",
        "path": f"{P}/hooks/h1/",
        "result": {"hook": {"id": "h1"}},
    },
    {
        "cap": "sentry.create_service_hook",
        "params": {
            "project_slug": "web",
            "url": "https://x",
            "events": ["event.created"],
        },
        "status": 201,
        "response": {"id": "h2", "secret": "s"},
        "method": "POST",
        "path": f"{P}/hooks/",
        "body": {"url": "https://x", "events": ["event.created"]},
        "result": {"hook": {"id": "h2"}},
    },
    {
        "cap": "sentry.update_service_hook",
        "params": {
            "project_slug": "web",
            "hook_id": "h2",
            "url": "https://y",
            "events": ["event.alert"],
        },
        "response": {"id": "h2", "url": "https://y", "secret": "s"},
        "method": "PUT",
        "path": f"{P}/hooks/h2/",
        "body": {"url": "https://y", "events": ["event.alert"]},
        "result": {"hook": {"id": "h2", "url": "https://y"}},
    },
    {
        "cap": "sentry.delete_service_hook",
        "params": {"project_slug": "web", "hook_id": "h2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/hooks/h2/",
        "result": {"deleted": True, "hook_id": "h2"},
    },
    {
        "cap": "sentry.list_project_filters",
        "params": {"project_slug": "web"},
        "response": [{"id": "localhost", "active": True}],
        "method": "GET",
        "path": f"{P}/filters/",
        "result": {"filters": [{"id": "localhost", "active": True}]},
    },
    {
        "cap": "sentry.update_project_filter",
        "params": {"project_slug": "web", "filter_id": "localhost", "active": False},
        "status": 204,
        "method": "PUT",
        "path": f"{P}/filters/localhost/",
        "body": {"active": False},
        "result": {"updated": True, "filter_id": "localhost", "active": False},
    },
    {
        "cap": "sentry.get_project_ownership",
        "params": {"project_slug": "web"},
        "response": {"raw": "path:src/* #backend"},
        "method": "GET",
        "path": f"{P}/ownership/",
        "result": {"ownership": {"raw": "path:src/* #backend"}},
    },
    {
        "cap": "sentry.update_project_ownership",
        "params": {
            "project_slug": "web",
            "raw": "path:api/* #backend",
            "fallthrough": False,
        },
        "response": {"raw": "path:api/* #backend"},
        "method": "PUT",
        "path": f"{P}/ownership/",
        "body": {"raw": "path:api/* #backend", "fallthrough": False},
        "result": {"ownership": {"raw": "path:api/* #backend"}},
    },
    {
        "cap": "sentry.get_project_environment",
        "params": {"project_slug": "web", "environment": "prod eu"},
        "response": {"name": "prod eu"},
        "method": "GET",
        "path": f"{P}/environments/prod%20eu/",
        "result": {"environment": {"name": "prod eu"}},
    },
    {
        "cap": "sentry.update_project_environment",
        "params": {"project_slug": "web", "environment": "staging", "isHidden": True},
        "response": {"name": "staging", "isHidden": True},
        "method": "PUT",
        "path": f"{P}/environments/staging/",
        "body": {"isHidden": True},
        "result": {"environment": {"name": "staging", "isHidden": True}},
    },
    {
        "cap": "sentry.list_user_feedback",
        "params": {"project_slug": "web"},
        "response": [{"id": "f1", "comments": "broken"}],
        "method": "GET",
        "path": f"{P}/user-feedback/",
        "result": {"feedback": [{"id": "f1", "comments": "broken"}]},
    },
    {
        "cap": "sentry.list_project_tag_values",
        "params": {"project_slug": "web", "key": "browser"},
        "response": [{"value": "Chrome"}],
        "method": "GET",
        "path": f"{P}/tags/browser/values/",
        "result": {"values": [{"value": "Chrome"}]},
    },
    {
        "cap": "sentry.list_project_debug_files",
        "params": {"project_slug": "web", "debug_id": "d1"},
        "response": [{"id": "f1"}],
        "method": "GET",
        "path": f"{P}/files/dsyms/",
        "query": {"debug_id": "d1"},
        "result": {"debug_files": [{"id": "f1"}]},
    },
    {
        "cap": "sentry.list_project_repositories",
        "params": {"project_slug": "web", "includeMappingCount": True},
        "response": [{"id": "5"}],
        "method": "GET",
        "path": f"{P}/repo/",
        "query": {"includeMappingCount": "1"},
        "result": {"repositories": [{"id": "5"}]},
    },
    {
        "cap": "sentry.list_project_releases",
        "params": {"project_slug": "web", "query": "2.3"},
        "response": [{"version": "web@2.3.4"}],
        "method": "GET",
        "path": f"{P}/releases/",
        "query": {"query": "2.3", "per_page": 25},
        "result": {"releases": [{"version": "web@2.3.4"}]},
    },
    {
        "cap": "sentry.get_project_stats",
        "params": {"project_slug": "web", "resolution": "1h"},
        "response": [[1700000000, 4]],
        "method": "GET",
        "path": f"{P}/stats/",
        "query": {"stat": "received", "resolution": "1h"},
        "result": {"stats": [[1700000000, 4]]},
    },
]


PROJECT_CASES.append(
    {
        "cap": "sentry.create_project",
        "params": {"name": "Solo"},
        "status": 201,
        "response": {"slug": "solo"},
        "method": "POST",
        "path": "/organizations/my-org/projects/",
        "body": {"name": "Solo"},
        "result": {"project": {"slug": "solo"}},
    }
)


@pytest.mark.parametrize(
    "case", PROJECT_CASES, ids=[f"{c['cap']}-{i}" for i, c in enumerate(PROJECT_CASES)]
)
def test_project_capabilities(case):
    _run_case(case)


class TestGetProject:
    @patch("adapter.requests.Session.request")
    def test_drops_security_token_and_plugins(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"slug": "web", "securityToken": "tok", "plugins": [{"id": "webhooks"}]},
        )
        result = _make_adapter().execute(
            "sentry.get_project", {"project_slug": "web"}, CREDS
        )
        assert result == {"project": {"slug": "web"}}
        _assert_call(mock_request, "GET", f"{P}/")

    def test_update_project_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_project", {"project_slug": "web"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_environment_requires_bool(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_project_environment",
                {"project_slug": "web", "environment": "prod"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_fields_match_schema(self):
        from adapter import _PROJECT_UPDATE_FIELDS
        from capabilities import _PROJECT_UPDATE_PROPS

        assert set(_PROJECT_UPDATE_FIELDS) == set(_PROJECT_UPDATE_PROPS)


ISSUES = "/organizations/my-org/issues"

ISSUE_CASES = [
    {
        "cap": "sentry.list_organization_issues",
        "params": {"project": ["web", "api"], "statsPeriod": "14d", "limit": 10},
        "response": [{"id": "100", "shortId": "WEB-1", "project": {"slug": "web"}}],
        "headers": NEXT_LINK,
        "method": "GET",
        "path": f"{ISSUES}/",
        "query": {
            "query": "is:unresolved",
            "sort": "date",
            "limit": 10,
            "project": ["web", "api"],
            "statsPeriod": "14d",
        },
        "result": {"next_cursor": "n1"},
    },
    {
        "cap": "sentry.bulk_update_issues",
        "params": {"issue_ids": ["1", "2"], "status": "resolved", "priority": "low"},
        "response": {"status": "resolved"},
        "method": "PUT",
        "path": f"{ISSUES}/",
        "query": {"id": ["1", "2"]},
        "body": {"status": "resolved", "priority": "low"},
        "result": {"result": {"status": "resolved"}, "issue_ids": ["1", "2"]},
    },
    {
        "cap": "sentry.bulk_delete_issues",
        "params": {"issue_ids": ["1", "2"]},
        "status": 204,
        "method": "DELETE",
        "path": f"{ISSUES}/",
        "query": {"id": ["1", "2"]},
        "result": {"deleted": True, "issue_ids": ["1", "2"]},
    },
    {
        "cap": "sentry.get_issue_event",
        "params": {"issue_id": "100"},
        "response": {"eventID": "abc"},
        "method": "GET",
        "path": f"{ISSUES}/100/events/latest/",
        "result": {"event": {"eventID": "abc"}},
    },
    {
        "cap": "sentry.get_issue_event",
        "params": {"issue_id": "100", "event_id": "abc", "environment": ["prod"]},
        "response": {"eventID": "abc"},
        "method": "GET",
        "path": f"{ISSUES}/100/events/abc/",
        "query": {"environment": ["prod"]},
        "result": {"event": {"eventID": "abc"}},
    },
    {
        "cap": "sentry.list_issue_hashes",
        "params": {"issue_id": "100", "full": False},
        "response": [{"id": "h1"}],
        "method": "GET",
        "path": f"{ISSUES}/100/hashes/",
        "query": {"full": "false"},
        "result": {"hashes": [{"id": "h1"}]},
    },
    {
        "cap": "sentry.get_issue_tag",
        "params": {"issue_id": "100", "key": "browser"},
        "response": {"key": "browser", "topValues": []},
        "method": "GET",
        "path": f"{ISSUES}/100/tags/browser/",
        "result": {"tag": {"key": "browser", "topValues": []}},
    },
    {
        "cap": "sentry.list_issue_tag_values",
        "params": {"issue_id": "100", "key": "browser", "sort": "count"},
        "response": [{"value": "Chrome", "count": 3}],
        "method": "GET",
        "path": f"{ISSUES}/100/tags/browser/values/",
        "query": {"sort": "count"},
        "result": {"values": [{"value": "Chrome", "count": 3}]},
    },
    {
        "cap": "sentry.list_issue_external_issues",
        "params": {"issue_id": "100"},
        "response": [{"id": "e1", "displayName": "JIRA-1"}],
        "method": "GET",
        "path": f"{ISSUES}/100/external-issues/",
        "result": {"external_issues": [{"id": "e1", "displayName": "JIRA-1"}]},
    },
    {
        "cap": "sentry.get_issue_autofix",
        "params": {"issue_id": "100"},
        "response": {"autofix": None},
        "method": "GET",
        "path": f"{ISSUES}/100/autofix/",
        "result": {"autofix": {"autofix": None}},
    },
    {
        "cap": "sentry.start_issue_autofix",
        "params": {"issue_id": "100", "user_context": "focus on db layer"},
        "status": 202,
        "response": {"run_id": 7},
        "method": "POST",
        "path": f"{ISSUES}/100/autofix/",
        "body": {"stopping_point": "root_cause", "user_context": "focus on db layer"},
        "result": {"autofix": {"run_id": 7}},
    },
    {
        "cap": "sentry.list_project_events",
        "params": {"project_slug": "web", "full": True, "statsPeriod": "1h"},
        "response": [{"eventID": "abc"}],
        "method": "GET",
        "path": f"{P}/events/",
        "query": {"full": "true", "statsPeriod": "1h"},
        "result": {"events": [{"eventID": "abc"}]},
    },
    {
        "cap": "sentry.list_event_attachments",
        "params": {"project_slug": "web", "event_id": "abc", "query": "is:screenshot"},
        "response": [{"id": "a1", "name": "screenshot.png"}],
        "method": "GET",
        "path": f"{P}/events/abc/attachments/",
        "query": {"query": "is:screenshot"},
        "result": {"attachments": [{"id": "a1", "name": "screenshot.png"}]},
    },
    {
        "cap": "sentry.get_event_attachment",
        "params": {"project_slug": "web", "event_id": "abc", "attachment_id": "a1"},
        "response": {"id": "a1", "size": 10},
        "method": "GET",
        "path": f"{P}/events/abc/attachments/a1/",
        "result": {"attachment": {"id": "a1", "size": 10}},
    },
    {
        "cap": "sentry.get_event_source_map_debug",
        "params": {"project_slug": "web", "event_id": "abc"},
        "response": {"errors": []},
        "method": "GET",
        "path": f"{P}/events/abc/source-map-debug/",
        "result": {"debug": {"errors": []}},
    },
]


@pytest.mark.parametrize(
    "case", ISSUE_CASES, ids=[f"{c['cap']}-{i}" for i, c in enumerate(ISSUE_CASES)]
)
def test_issue_event_capabilities(case):
    _run_case(case)


class TestOrganizationIssues:
    @patch("adapter.requests.Session.request")
    def test_projects_issue_summary(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [{"id": "100", "shortId": "WEB-1", "project": {"slug": "web"}, "x": 1}],
        )
        result = _make_adapter().execute("sentry.list_organization_issues", {}, CREDS)
        issue = result["issues"][0]
        assert issue["shortId"] == "WEB-1"
        assert issue["project"] == "web"
        assert "x" not in issue

    def test_bulk_update_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.bulk_update_issues", {"status": "resolved"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_update_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.bulk_update_issues", {"issue_ids": ["1"]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_delete_rejects_empty_list(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.bulk_delete_issues", {"issue_ids": []}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_delete_rejects_more_than_100(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.bulk_delete_issues",
                {"issue_ids": [str(i) for i in range(101)]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_issue_passes_new_fields(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "100"})
        _make_adapter().execute(
            "sentry.update_issue",
            {"issue_id": "100", "status": "ignored", "ignoreDuration": 60},
            CREDS,
        )
        _assert_call(
            mock_request,
            "PUT",
            f"{ISSUES}/100/",
            body={"status": "ignored", "ignoreDuration": 60},
        )


R = "/organizations/my-org/releases/web%402.3.4"

RELEASE_CASES = [
    {
        "cap": "sentry.create_release",
        "params": {
            "version": "web@2.3.4",
            "projects": ["web"],
            "refs": [{"repository": "acme/web", "commit": "abc"}],
        },
        "status": 201,
        "response": {"version": "web@2.3.4"},
        "method": "POST",
        "path": "/organizations/my-org/releases/",
        "body": {
            "version": "web@2.3.4",
            "projects": ["web"],
            "refs": [{"repository": "acme/web", "commit": "abc"}],
        },
        "result": {"release": {"version": "web@2.3.4"}},
    },
    {
        "cap": "sentry.update_release",
        "params": {"version": "web@2.3.4", "dateReleased": "2026-10-01T00:00:00Z"},
        "response": {"version": "web@2.3.4"},
        "method": "PUT",
        "path": f"{R}/",
        "body": {"dateReleased": "2026-10-01T00:00:00Z"},
        "result": {"release": {"version": "web@2.3.4"}},
    },
    {
        "cap": "sentry.delete_release",
        "params": {"version": "web@2.3.4"},
        "status": 204,
        "method": "DELETE",
        "path": f"{R}/",
        "result": {"deleted": True, "version": "web@2.3.4"},
    },
    {
        "cap": "sentry.create_release_deploy",
        "params": {"version": "web@2.3.4", "environment": "production"},
        "status": 201,
        "response": {"id": "d1", "environment": "production"},
        "method": "POST",
        "path": f"{R}/deploys/",
        "body": {"environment": "production"},
        "result": {"deploy": {"id": "d1", "environment": "production"}},
    },
    {
        "cap": "sentry.list_release_commits",
        "params": {"version": "web@2.3.4"},
        "response": [{"id": "abc"}],
        "method": "GET",
        "path": f"{R}/commits/",
        "result": {"commits": [{"id": "abc"}]},
    },
    {
        "cap": "sentry.list_release_commits",
        "params": {"version": "web@2.3.4", "project_slug": "web"},
        "response": [{"id": "abc"}],
        "method": "GET",
        "path": f"{P}/releases/web%402.3.4/commits/",
        "result": {"commits": [{"id": "abc"}]},
    },
    {
        "cap": "sentry.list_release_commit_files",
        "params": {"version": "web@2.3.4"},
        "response": [{"filename": "src/app.js"}],
        "method": "GET",
        "path": f"{R}/commitfiles/",
        "result": {"files": [{"filename": "src/app.js"}]},
    },
    {
        "cap": "sentry.list_release_files",
        "params": {"version": "web@2.3.4", "query": ["app.js"]},
        "response": [{"id": "f1", "name": "~/app.js"}],
        "method": "GET",
        "path": f"{R}/files/",
        "query": {"query": ["app.js"]},
        "result": {"files": [{"id": "f1", "name": "~/app.js"}]},
    },
    {
        "cap": "sentry.get_release_file",
        "params": {"version": "web@2.3.4", "file_id": "f1"},
        "response": {"id": "f1"},
        "method": "GET",
        "path": f"{R}/files/f1/",
        "result": {"file": {"id": "f1"}},
    },
    {
        "cap": "sentry.update_release_file",
        "params": {
            "version": "web@2.3.4",
            "file_id": "f1",
            "name": "~/main.js",
            "project_slug": "web",
        },
        "response": {"id": "f1", "name": "~/main.js"},
        "method": "PUT",
        "path": f"{P}/releases/web%402.3.4/files/f1/",
        "body": {"name": "~/main.js"},
        "result": {"file": {"id": "f1", "name": "~/main.js"}},
    },
    {
        "cap": "sentry.delete_release_file",
        "params": {"version": "web@2.3.4", "file_id": "f1", "project_slug": "web"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/releases/web%402.3.4/files/f1/",
        "result": {"deleted": True, "file_id": "f1"},
    },
    {
        "cap": "sentry.list_release_threshold_statuses",
        "params": {
            "start": "2026-10-01",
            "end": "2026-10-02",
            "release": ["web@2.3.4"],
        },
        "response": {"web-web@2.3.4": []},
        "method": "GET",
        "path": "/organizations/my-org/release-threshold-statuses/",
        "query": {"start": "2026-10-01", "end": "2026-10-02", "release": ["web@2.3.4"]},
        "result": {"statuses": {"web-web@2.3.4": []}},
    },
    {
        "cap": "sentry.get_sessions",
        "params": {
            "field": ["crash_free_rate(session)"],
            "groupBy": ["release"],
            "includeSeries": False,
        },
        "response": {"groups": []},
        "method": "GET",
        "path": "/organizations/my-org/sessions/",
        "query": {
            "field": ["crash_free_rate(session)"],
            "groupBy": ["release"],
            "statsPeriod": "24h",
            "includeSeries": 0,
        },
        "result": {"sessions": {"groups": []}},
    },
    {
        "cap": "sentry.get_release_setup_completion",
        "params": {"project_slug": "web"},
        "response": [{"step": "commit", "complete": True}],
        "method": "GET",
        "path": f"{P}/releases/completion/",
        "result": {"steps": [{"step": "commit", "complete": True}]},
    },
]


@pytest.mark.parametrize(
    "case", RELEASE_CASES, ids=[f"{c['cap']}-{i}" for i, c in enumerate(RELEASE_CASES)]
)
def test_release_capabilities(case):
    _run_case(case)


class TestReleaseValidation:
    def test_create_release_requires_projects(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.create_release", {"version": "web@1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_release_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_release", {"version": "web@1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_sessions_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("sentry.get_sessions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_release_passes_health_flags(self, mock_request):
        mock_request.return_value = MockResponse(200, {"version": "web@1"})
        _make_adapter().execute(
            "sentry.get_release",
            {
                "version": "web@1",
                "health": True,
                "adoptionStages": True,
                "project": "web",
            },
            CREDS,
        )
        _assert_call(
            mock_request,
            "GET",
            "/organizations/my-org/releases/web%401/",
            query={"health": "1", "adoptionStages": "1", "project": "web"},
        )


ORG = "/organizations/my-org"
MONITOR_CONFIG = {"schedule_type": "crontab", "schedule": "0 2 * * *"}

INSIGHT_CASES = [
    {
        "cap": "sentry.get_monitor",
        "params": {"monitor_slug": "billing-cron"},
        "response": {"slug": "billing-cron"},
        "method": "GET",
        "path": f"{ORG}/monitors/billing-cron/",
        "result": {"monitor": {"slug": "billing-cron"}},
    },
    {
        "cap": "sentry.create_monitor",
        "params": {"project": "web", "name": "Billing", "config": MONITOR_CONFIG},
        "status": 201,
        "response": {"slug": "billing"},
        "method": "POST",
        "path": f"{ORG}/monitors/",
        "body": {"project": "web", "name": "Billing", "config": MONITOR_CONFIG},
        "result": {"monitor": {"slug": "billing"}},
    },
    {
        "cap": "sentry.update_monitor",
        "params": {
            "monitor_slug": "billing",
            "project": "web",
            "name": "Billing",
            "config": MONITOR_CONFIG,
            "is_muted": True,
        },
        "response": {"slug": "billing"},
        "method": "PUT",
        "path": f"{ORG}/monitors/billing/",
        "body": {
            "project": "web",
            "name": "Billing",
            "config": MONITOR_CONFIG,
            "is_muted": True,
        },
        "result": {"monitor": {"slug": "billing"}},
    },
    {
        "cap": "sentry.delete_monitor",
        "params": {"monitor_slug": "billing", "environment": ["staging"]},
        "status": 202,
        "method": "DELETE",
        "path": f"{ORG}/monitors/billing/",
        "query": {"environment": ["staging"]},
        "result": {"deleted": True, "monitor_slug": "billing"},
    },
    {
        "cap": "sentry.list_monitor_checkins",
        "params": {"monitor_slug": "billing"},
        "response": [{"id": "c1", "status": "ok"}],
        "method": "GET",
        "path": f"{ORG}/monitors/billing/checkins/",
        "result": {"checkins": [{"id": "c1", "status": "ok"}]},
    },
    {
        "cap": "sentry.get_dashboard",
        "params": {"dashboard_id": "7"},
        "response": {"id": "7", "widgets": []},
        "method": "GET",
        "path": f"{ORG}/dashboards/7/",
        "result": {"dashboard": {"id": "7", "widgets": []}},
    },
    {
        "cap": "sentry.create_dashboard",
        "params": {"title": "Errors", "projects": [-1], "period": "7d"},
        "status": 201,
        "response": {"id": "8"},
        "method": "POST",
        "path": f"{ORG}/dashboards/",
        "body": {"title": "Errors", "projects": [-1], "period": "7d"},
        "result": {"dashboard": {"id": "8"}},
    },
    {
        "cap": "sentry.update_dashboard",
        "params": {"dashboard_id": "8", "title": "Errors v2"},
        "response": {"id": "8", "title": "Errors v2"},
        "method": "PUT",
        "path": f"{ORG}/dashboards/8/",
        "body": {"title": "Errors v2"},
        "result": {"dashboard": {"id": "8", "title": "Errors v2"}},
    },
    {
        "cap": "sentry.delete_dashboard",
        "params": {"dashboard_id": "8"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/dashboards/8/",
        "result": {"deleted": True, "dashboard_id": "8"},
    },
    {
        "cap": "sentry.list_saved_queries",
        "params": {"query": "errors"},
        "response": [{"id": "1", "name": "Top errors"}],
        "method": "GET",
        "path": f"{ORG}/discover/saved/",
        "query": {"query": "errors", "per_page": 25},
        "result": {"saved_queries": [{"id": "1", "name": "Top errors"}]},
    },
    {
        "cap": "sentry.get_saved_query",
        "params": {"query_id": "1"},
        "response": {"id": "1"},
        "method": "GET",
        "path": f"{ORG}/discover/saved/1/",
        "result": {"saved_query": {"id": "1"}},
    },
    {
        "cap": "sentry.create_saved_query",
        "params": {
            "name": "Top errors",
            "queryDataset": "error-events",
            "fields": ["title", "count()"],
        },
        "status": 201,
        "response": {"id": "2"},
        "method": "POST",
        "path": f"{ORG}/discover/saved/",
        "body": {
            "name": "Top errors",
            "queryDataset": "error-events",
            "fields": ["title", "count()"],
        },
        "result": {"saved_query": {"id": "2"}},
    },
    {
        "cap": "sentry.update_saved_query",
        "params": {"query_id": "2", "name": "Top errors", "range": "7d"},
        "response": {"id": "2"},
        "method": "PUT",
        "path": f"{ORG}/discover/saved/2/",
        "body": {"name": "Top errors", "range": "7d"},
        "result": {"saved_query": {"id": "2"}},
    },
    {
        "cap": "sentry.delete_saved_query",
        "params": {"query_id": "2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/discover/saved/2/",
        "result": {"deleted": True, "query_id": "2"},
    },
    {
        "cap": "sentry.list_organization_tags",
        "params": {"dataset": "events", "project": ["1"]},
        "response": [{"key": "browser", "totalValues": 4}],
        "method": "GET",
        "path": f"{ORG}/tags/",
        "query": {"dataset": "events", "project": ["1"]},
        "result": {"tags": [{"key": "browser", "totalValues": 4}]},
    },
    {
        "cap": "sentry.get_trace",
        "params": {"trace_id": "a" * 32},
        "response": [{"event_id": "e1"}],
        "method": "GET",
        "path": f"{ORG}/trace/{'a' * 32}/",
        "query": {"statsPeriod": "14d"},
        "result": {"trace": [{"event_id": "e1"}]},
    },
    {
        "cap": "sentry.get_trace_meta",
        "params": {"trace_id": "a" * 32, "statsPeriod": "1d"},
        "response": {"errors": 1, "span_count": 10},
        "method": "GET",
        "path": f"{ORG}/trace-meta/{'a' * 32}/",
        "query": {"statsPeriod": "1d"},
        "result": {"meta": {"errors": 1, "span_count": 10}},
    },
    {
        "cap": "sentry.get_events_timeseries",
        "params": {"dataset": "spans", "yAxis": "p95(span.duration)", "interval": 3600},
        "response": {"timeSeries": []},
        "method": "GET",
        "path": f"{ORG}/events-timeseries/",
        "query": {
            "dataset": "spans",
            "yAxis": "p95(span.duration)",
            "interval": 3600,
            "statsPeriod": "24h",
        },
        "result": {"timeseries": {"timeSeries": []}},
    },
    {
        "cap": "sentry.list_trace_item_attributes",
        "params": {"dataset": "logs", "substringMatch": "http"},
        "response": [{"key": "http.method"}],
        "method": "GET",
        "path": f"{ORG}/trace-items/attributes/",
        "query": {"dataset": "logs", "substringMatch": "http"},
        "result": {"attributes": [{"key": "http.method"}]},
    },
]


@pytest.mark.parametrize("case", INSIGHT_CASES, ids=[c["cap"] for c in INSIGHT_CASES])
def test_cron_dashboard_explore_capabilities(case):
    _run_case(case)


class TestInsightValidation:
    def test_update_monitor_requires_config(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_monitor",
                {"monitor_slug": "billing", "project": "web", "name": "Billing"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_dashboard_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_dashboard", {"dashboard_id": "8"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_timeseries_requires_dataset(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("sentry.get_events_timeseries", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_write_fields_match_schema(self):
        from adapter import _DASHBOARD_FIELDS, _SAVED_QUERY_FIELDS
        from capabilities import _DASHBOARD_WRITE_PROPS, _SAVED_QUERY_WRITE_PROPS

        assert set(_DASHBOARD_FIELDS) == set(_DASHBOARD_WRITE_PROPS)
        assert set(_SAVED_QUERY_FIELDS) == set(_SAVED_QUERY_WRITE_PROPS)

    @patch("adapter.requests.Session.request")
    def test_search_events_returns_next_cursor(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [], "meta": {}}, headers=NEXT_LINK
        )
        result = _make_adapter().execute(
            "sentry.search_events",
            {"dataset": "errors", "field": ["title"], "cursor": "c1"},
            CREDS,
        )
        assert result["next_cursor"] == "n1"
        _assert_call(
            mock_request,
            "GET",
            f"{ORG}/events/",
            query={"dataset": "errors", "cursor": "c1"},
        )


REPLAY = f"{P}/replays/r1/"

REPLAY_CASES = [
    {
        "cap": "sentry.list_replays",
        "params": {"query": "count_errors:>0", "sort": "-started_at", "per_page": 5},
        "response": {"data": [{"id": "r1"}]},
        "headers": NEXT_LINK,
        "method": "GET",
        "path": f"{ORG}/replays/",
        "query": {"query": "count_errors:>0", "sort": "-started_at", "per_page": 5},
        "result": {"replays": [{"id": "r1"}], "next_cursor": "n1"},
    },
    {
        "cap": "sentry.get_replay",
        "params": {"replay_id": "r1"},
        "response": {"data": {"id": "r1", "duration": 30}},
        "method": "GET",
        "path": f"{ORG}/replays/r1/",
        "result": {"replay": {"id": "r1", "duration": 30}},
    },
    {
        "cap": "sentry.get_replay_count",
        "params": {"query": "issue.id:[100]"},
        "response": {"100": 3},
        "method": "GET",
        "path": f"{ORG}/replay-count/",
        "query": {"query": "issue.id:[100]", "data_source": "errors"},
        "result": {"counts": {"100": 3}},
    },
    {
        "cap": "sentry.list_replay_selectors",
        "params": {"sort": "-count_rage_clicks"},
        "response": {"data": [{"dom_element": "button.pay"}]},
        "method": "GET",
        "path": f"{ORG}/replay-selectors/",
        "query": {"sort": "-count_rage_clicks", "per_page": 25},
        "result": {"selectors": [{"dom_element": "button.pay"}]},
    },
    {
        "cap": "sentry.list_replay_clicks",
        "params": {
            "project_slug": "web",
            "replay_id": "r1",
            "query": "click.tag:button",
        },
        "response": {"data": [{"node_id": 4}]},
        "method": "GET",
        "path": f"{REPLAY}clicks/",
        "query": {"query": "click.tag:button"},
        "result": {"clicks": [{"node_id": 4}]},
    },
    {
        "cap": "sentry.list_replay_viewers",
        "params": {"project_slug": "web", "replay_id": "r1"},
        "response": {"data": {"viewed_by": [{"id": "u1"}]}},
        "method": "GET",
        "path": f"{REPLAY}viewed-by/",
        "result": {"viewers": [{"id": "u1"}]},
    },
    {
        "cap": "sentry.delete_replay",
        "params": {"project_slug": "web", "replay_id": "r1"},
        "status": 204,
        "method": "DELETE",
        "path": REPLAY,
        "result": {"deleted": True, "replay_id": "r1"},
    },
    {
        "cap": "sentry.list_replay_deletion_jobs",
        "params": {"project_slug": "web"},
        "response": {"data": [{"id": 1, "status": "pending"}]},
        "method": "GET",
        "path": f"{P}/replays/jobs/delete/",
        "result": {"jobs": [{"id": 1, "status": "pending"}]},
    },
    {
        "cap": "sentry.get_replay_deletion_job",
        "params": {"project_slug": "web", "job_id": "1"},
        "response": {"data": {"id": 1, "status": "completed"}},
        "method": "GET",
        "path": f"{P}/replays/jobs/delete/1/",
        "result": {"job": {"id": 1, "status": "completed"}},
    },
    {
        "cap": "sentry.create_replay_deletion_job",
        "params": {
            "project_slug": "web",
            "rangeStart": "2026-10-01T00:00:00Z",
            "rangeEnd": "2026-10-02T00:00:00Z",
        },
        "status": 201,
        "response": {"data": {"id": 2}},
        "method": "POST",
        "path": f"{P}/replays/jobs/delete/",
        "body": {
            "data": {
                "rangeStart": "2026-10-01T00:00:00Z",
                "rangeEnd": "2026-10-02T00:00:00Z",
                "environments": [],
                "query": "",
            }
        },
        "result": {"job": {"id": 2}},
    },
]


@pytest.mark.parametrize("case", REPLAY_CASES, ids=[c["cap"] for c in REPLAY_CASES])
def test_replay_capabilities(case):
    _run_case(case)


def test_replay_count_requires_query():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute("sentry.get_replay_count", {}, CREDS)
    assert exc.value.code == BAD_REQUEST


INTEGRATION = f"{ORG}/integrations/9/"
ISSUE_INTEGRATION = f"{ISSUES}/100/integrations/9/"

INTEGRATION_CASES = [
    {
        "cap": "sentry.list_integrations",
        "params": {"providerKey": "slack"},
        "response": [{"id": "9", "name": "Acme Slack", "configData": {"token": "x"}}],
        "method": "GET",
        "path": f"{ORG}/integrations/",
        "query": {"providerKey": "slack"},
        "result": {"integrations": [{"id": "9", "name": "Acme Slack"}]},
    },
    {
        "cap": "sentry.get_integration",
        "params": {"integration_id": "9"},
        "response": {"id": "9", "configOrganization": [{"name": "api_key"}]},
        "method": "GET",
        "path": INTEGRATION,
        "result": {"integration": {"id": "9"}},
    },
    {
        "cap": "sentry.delete_integration",
        "params": {"integration_id": "9"},
        "status": 204,
        "method": "DELETE",
        "path": INTEGRATION,
        "result": {"deleted": True, "integration_id": "9"},
    },
    {
        "cap": "sentry.list_integration_repositories",
        "params": {"integration_id": "9", "search": "web", "installableOnly": True},
        "response": {"repos": [{"identifier": "acme/web"}]},
        "method": "GET",
        "path": f"{INTEGRATION}repos/",
        "query": {"search": "web", "installableOnly": "true"},
        "result": {"repositories": [{"identifier": "acme/web"}]},
    },
    {
        "cap": "sentry.list_integration_channels",
        "params": {"integration_id": "9"},
        "response": {"results": [{"id": "C1", "name": "alerts"}]},
        "method": "GET",
        "path": f"{INTEGRATION}channels/",
        "result": {"channels": [{"id": "C1", "name": "alerts"}]},
    },
    {
        "cap": "sentry.validate_integration_channel",
        "params": {"integration_id": "9", "channel": "#alerts"},
        "response": {"valid": True},
        "method": "GET",
        "path": f"{INTEGRATION}channel-validate/",
        "query": {"channel": "#alerts"},
        "result": {"validation": {"valid": True}},
    },
    {
        "cap": "sentry.list_sentry_apps",
        "response": [
            {"slug": "deployer", "clientSecret": "s", "webhookHeaders": {"X": "y"}}
        ],
        "method": "GET",
        "path": f"{ORG}/sentry-apps/",
        "result": {"apps": [{"slug": "deployer"}]},
    },
    {
        "cap": "sentry.list_sentry_app_installations",
        "response": [{"uuid": "u1", "status": "installed"}],
        "method": "GET",
        "path": f"{ORG}/sentry-app-installations/",
        "result": {"installations": [{"uuid": "u1", "status": "installed"}]},
    },
    {
        "cap": "sentry.list_sentry_app_components",
        "response": [{"type": "issue-link"}],
        "method": "GET",
        "path": f"{ORG}/sentry-app-components/",
        "result": {"components": [{"type": "issue-link"}]},
    },
    {
        "cap": "sentry.list_code_mappings",
        "params": {"integrationId": "9"},
        "response": [{"id": "3", "stackRoot": "app/"}],
        "method": "GET",
        "path": f"{ORG}/code-mappings/",
        "query": {"integrationId": "9", "per_page": 25},
        "result": {"code_mappings": [{"id": "3", "stackRoot": "app/"}]},
    },
    {
        "cap": "sentry.create_code_mapping",
        "params": {
            "project_id": 1,
            "repository_id": 5,
            "stack_root": "app/",
            "source_root": "src/",
            "integration_id": 9,
        },
        "status": 201,
        "response": {"id": "3"},
        "method": "POST",
        "path": f"{ORG}/code-mappings/",
        "body": {
            "project_id": 1,
            "repository_id": 5,
            "stack_root": "app/",
            "source_root": "src/",
            "integration_id": 9,
        },
        "result": {"code_mapping": {"id": "3"}},
    },
    {
        "cap": "sentry.update_code_mapping",
        "params": {
            "config_id": "3",
            "project_id": 1,
            "repository_id": 5,
            "stack_root": "app/",
            "source_root": "lib/",
            "default_branch": "main",
        },
        "response": {"id": "3"},
        "method": "PUT",
        "path": f"{ORG}/code-mappings/3/",
        "body": {
            "project_id": 1,
            "repository_id": 5,
            "stack_root": "app/",
            "source_root": "lib/",
            "default_branch": "main",
        },
        "result": {"code_mapping": {"id": "3"}},
    },
    {
        "cap": "sentry.delete_code_mapping",
        "params": {"config_id": "3"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/code-mappings/3/",
        "result": {"deleted": True, "config_id": "3"},
    },
    {
        "cap": "sentry.list_codeowners_associations",
        "params": {"provider": "github"},
        "response": {"web": {"associations": {}}},
        "method": "GET",
        "path": f"{ORG}/codeowners-associations/",
        "query": {"provider": "github"},
        "result": {"associations": {"web": {"associations": {}}}},
    },
    {
        "cap": "sentry.create_external_user",
        "params": {
            "user_id": 4,
            "external_name": "@octocat",
            "provider": "github",
            "integration_id": 9,
        },
        "status": 201,
        "response": {"id": "11"},
        "method": "POST",
        "path": f"{ORG}/external-users/",
        "body": {
            "user_id": 4,
            "external_name": "@octocat",
            "provider": "github",
            "integration_id": 9,
        },
        "result": {"external_user": {"id": "11"}},
    },
    {
        "cap": "sentry.update_external_user",
        "params": {
            "external_user_id": "11",
            "user_id": 4,
            "external_name": "@octo",
            "provider": "github",
            "integration_id": 9,
        },
        "response": {"id": "11"},
        "method": "PUT",
        "path": f"{ORG}/external-users/11/",
        "body": {
            "user_id": 4,
            "external_name": "@octo",
            "provider": "github",
            "integration_id": 9,
            "id": 11,
        },
        "result": {"external_user": {"id": "11"}},
    },
    {
        "cap": "sentry.delete_external_user",
        "params": {"external_user_id": "11"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/external-users/11/",
        "result": {"deleted": True},
    },
    {
        "cap": "sentry.create_external_team",
        "params": {
            "team_slug": "backend",
            "team_id": 2,
            "external_name": "@acme/backend",
            "provider": "github",
            "integration_id": 9,
        },
        "status": 201,
        "response": {"id": "12"},
        "method": "POST",
        "path": "/teams/my-org/backend/external-teams/",
        "body": {
            "team_id": 2,
            "external_name": "@acme/backend",
            "provider": "github",
            "integration_id": 9,
        },
        "result": {"external_team": {"id": "12"}},
    },
    {
        "cap": "sentry.update_external_team",
        "params": {
            "external_team_id": "12",
            "team_slug": "backend",
            "team_id": 2,
            "external_name": "@acme/be",
            "provider": "github",
            "integration_id": 9,
        },
        "response": {"id": "12"},
        "method": "PUT",
        "path": "/teams/my-org/backend/external-teams/12/",
        "body": {
            "team_id": 2,
            "external_name": "@acme/be",
            "provider": "github",
            "integration_id": 9,
        },
        "result": {"external_team": {"id": "12"}},
    },
    {
        "cap": "sentry.delete_external_team",
        "params": {"team_slug": "backend", "external_team_id": "12"},
        "status": 204,
        "method": "DELETE",
        "path": "/teams/my-org/backend/external-teams/12/",
        "result": {"deleted": True},
    },
    {
        "cap": "sentry.link_project_repository",
        "params": {"project_slug": "web", "repositoryId": 5},
        "status": 201,
        "response": {"id": "5"},
        "method": "POST",
        "path": f"{P}/repo/",
        "body": {"repositoryId": 5},
        "result": {"repository": {"id": "5"}},
    },
    {
        "cap": "sentry.get_stacktrace_link",
        "params": {"project_slug": "web", "file": "app/views.py", "platform": "python"},
        "response": {"sourceUrl": "https://github.com/acme/web/blob/main/src/views.py"},
        "method": "GET",
        "path": f"{P}/stacktrace-link/",
        "query": {"file": "app/views.py", "platform": "python"},
        "result": {
            "link": {"sourceUrl": "https://github.com/acme/web/blob/main/src/views.py"}
        },
    },
    {
        "cap": "sentry.list_issue_integrations",
        "params": {"issue_id": "100"},
        "response": [{"id": "9", "provider": {"key": "jira"}}],
        "method": "GET",
        "path": f"{ISSUES}/100/integrations/",
        "result": {"integrations": [{"id": "9", "provider": {"key": "jira"}}]},
    },
    {
        "cap": "sentry.get_issue_integration_config",
        "params": {"issue_id": "100", "integration_id": "9"},
        "response": {"id": "9", "createIssueConfig": [{"name": "project"}]},
        "method": "GET",
        "path": ISSUE_INTEGRATION,
        "query": {"action": "create"},
        "result": {"config": {"id": "9", "createIssueConfig": [{"name": "project"}]}},
    },
    {
        "cap": "sentry.create_external_issue",
        "params": {
            "issue_id": "100",
            "integration_id": "9",
            "title": "Crash on checkout",
            "fields": {"project": "10000", "issuetype": "10001"},
        },
        "status": 201,
        "response": {"id": "e1", "key": "PROJ-12"},
        "method": "POST",
        "path": ISSUE_INTEGRATION,
        "body": {
            "project": "10000",
            "issuetype": "10001",
            "title": "Crash on checkout",
        },
        "result": {"external_issue": {"id": "e1", "key": "PROJ-12"}},
    },
    {
        "cap": "sentry.link_external_issue",
        "params": {
            "issue_id": "100",
            "integration_id": "9",
            "externalIssue": "PROJ-12",
        },
        "response": {"id": "e1"},
        "method": "PUT",
        "path": ISSUE_INTEGRATION,
        "body": {"externalIssue": "PROJ-12"},
        "result": {"external_issue": {"id": "e1"}},
    },
    {
        "cap": "sentry.unlink_external_issue",
        "params": {"issue_id": "100", "integration_id": "9", "external_issue_id": "e1"},
        "status": 204,
        "method": "DELETE",
        "path": ISSUE_INTEGRATION,
        "query": {"externalIssue": "e1"},
        "result": {"unlinked": True, "external_issue_id": "e1"},
    },
]


INTEGRATION_CASES.append(
    {
        "cap": "sentry.list_integration_providers",
        "params": {"providerKey": "github"},
        "response": {"providers": [{"key": "github", "canAdd": True}]},
        "method": "GET",
        "path": f"{ORG}/config/integrations/",
        "query": {"providerKey": "github"},
        "result": {"providers": [{"key": "github", "canAdd": True}]},
    }
)


@pytest.mark.parametrize(
    "case", INTEGRATION_CASES, ids=[c["cap"] for c in INTEGRATION_CASES]
)
def test_integration_capabilities(case):
    _run_case(case)


class TestIntegrationValidation:
    def test_external_issue_fields_must_be_object(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.create_external_issue",
                {"issue_id": "1", "integration_id": "9", "title": "t", "fields": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_explicit_title_overrides_fields(self):
        with patch("adapter.requests.Session.request") as mock_request:
            mock_request.return_value = MockResponse(201, {"id": "e1"})
            _make_adapter().execute(
                "sentry.create_external_issue",
                {
                    "issue_id": "1",
                    "integration_id": "9",
                    "title": "real",
                    "fields": {"title": "spoof"},
                },
                CREDS,
            )
            _, kwargs = mock_request.call_args
            assert kwargs["json"]["title"] == "real"

    def test_update_external_user_needs_numeric_id(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_external_user",
                {
                    "external_user_id": "abc",
                    "user_id": 4,
                    "external_name": "@o",
                    "provider": "github",
                    "integration_id": 9,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_code_mapping_fields_match_schema(self):
        from adapter import _CODE_MAPPING_FIELDS
        from capabilities import _CODE_MAPPING_PROPS

        assert set(_CODE_MAPPING_FIELDS) == set(_CODE_MAPPING_PROPS)


ALERT_CASES = [
    {
        "cap": "sentry.list_detectors",
        "params": {"project": ["1"], "type": ["metric_issue"], "enabled": True},
        "response": [{"id": "d1", "name": "p95 latency"}],
        "method": "GET",
        "path": f"{ORG}/detectors/",
        "query": {"project": ["1"], "type": ["metric_issue"], "enabled": "true"},
        "result": {"detectors": [{"id": "d1", "name": "p95 latency"}]},
    },
    {
        "cap": "sentry.get_detector",
        "params": {"detector_id": "d1"},
        "response": {"id": "d1"},
        "method": "GET",
        "path": f"{ORG}/detectors/d1/",
        "result": {"detector": {"id": "d1"}},
    },
    {
        "cap": "sentry.create_detector",
        "params": {
            "project_slug": "web",
            "name": "p95 latency",
            "type": "metric_issue",
            "config": {"detectionType": "static"},
        },
        "status": 201,
        "response": {"id": "d2"},
        "method": "POST",
        "path": f"{ORG}/projects/web/detectors/",
        "body": {
            "name": "p95 latency",
            "type": "metric_issue",
            "config": {"detectionType": "static"},
        },
        "result": {"detector": {"id": "d2"}},
    },
    {
        "cap": "sentry.update_detector",
        "params": {
            "detector_id": "d2",
            "name": "p95",
            "type": "metric_issue",
            "enabled": False,
        },
        "response": {"id": "d2"},
        "method": "PUT",
        "path": f"{ORG}/detectors/d2/",
        "body": {"name": "p95", "type": "metric_issue", "enabled": False},
        "result": {"detector": {"id": "d2"}},
    },
    {
        "cap": "sentry.delete_detector",
        "params": {"detector_id": "d2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/detectors/d2/",
        "result": {"deleted": True, "detector_id": "d2"},
    },
    {
        "cap": "sentry.bulk_update_detectors",
        "params": {"detector_ids": ["d1", "d2"], "enabled": False},
        "response": [{"id": "d1"}, {"id": "d2"}],
        "method": "PUT",
        "path": f"{ORG}/detectors/",
        "query": {"id": ["d1", "d2"]},
        "body": {"enabled": False},
        "result": {"detector_ids": ["d1", "d2"]},
    },
    {
        "cap": "sentry.bulk_delete_detectors",
        "params": {"detector_ids": ["d1"]},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/detectors/",
        "query": {"id": ["d1"]},
        "result": {"deleted": True, "detector_ids": ["d1"]},
    },
    {
        "cap": "sentry.list_workflows",
        "params": {"detector": ["d1"]},
        "response": [{"id": "w1"}],
        "method": "GET",
        "path": f"{ORG}/workflows/",
        "query": {"detector": ["d1"], "per_page": 25},
        "result": {"workflows": [{"id": "w1"}]},
    },
    {
        "cap": "sentry.get_workflow",
        "params": {"workflow_id": "w1"},
        "response": {"id": "w1"},
        "method": "GET",
        "path": f"{ORG}/workflows/w1/",
        "result": {"workflow": {"id": "w1"}},
    },
    {
        "cap": "sentry.create_workflow",
        "params": {"name": "Page on-call", "detector_ids": ["d1"], "enabled": True},
        "status": 201,
        "response": {"id": "w2"},
        "method": "POST",
        "path": f"{ORG}/workflows/",
        "body": {"name": "Page on-call", "detector_ids": ["d1"], "enabled": True},
        "result": {"workflow": {"id": "w2"}},
    },
    {
        "cap": "sentry.update_workflow",
        "params": {"workflow_id": "w2", "name": "Page on-call", "environment": "prod"},
        "response": {"id": "w2"},
        "method": "PUT",
        "path": f"{ORG}/workflows/w2/",
        "body": {"name": "Page on-call", "environment": "prod"},
        "result": {"workflow": {"id": "w2"}},
    },
    {
        "cap": "sentry.delete_workflow",
        "params": {"workflow_id": "w2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/workflows/w2/",
        "result": {"deleted": True, "workflow_id": "w2"},
    },
    {
        "cap": "sentry.bulk_update_workflows",
        "params": {"workflow_ids": ["w1"], "enabled": True},
        "response": [{"id": "w1"}],
        "method": "PUT",
        "path": f"{ORG}/workflows/",
        "query": {"id": ["w1"]},
        "body": {"enabled": True},
        "result": {"workflows": [{"id": "w1"}], "workflow_ids": ["w1"]},
    },
    {
        "cap": "sentry.bulk_delete_workflows",
        "params": {"workflow_ids": ["w1"]},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/workflows/",
        "query": {"id": ["w1"]},
        "result": {"deleted": True, "workflow_ids": ["w1"]},
    },
    {
        "cap": "sentry.list_notification_actions",
        "params": {"triggerType": "spike-protection"},
        "response": [{"id": "a1", "serviceType": "slack"}],
        "method": "GET",
        "path": f"{ORG}/notifications/actions/",
        "query": {"triggerType": "spike-protection"},
        "result": {"actions": [{"id": "a1", "serviceType": "slack"}]},
    },
    {
        "cap": "sentry.get_notification_action",
        "params": {"action_id": "a1"},
        "response": {"id": "a1"},
        "method": "GET",
        "path": f"{ORG}/notifications/actions/a1/",
        "result": {"action": {"id": "a1"}},
    },
    {
        "cap": "sentry.create_notification_action",
        "params": {
            "service_type": "slack",
            "integration_id": 9,
            "target_identifier": "C1",
            "target_display": "#alerts",
            "projects": ["web"],
        },
        "status": 201,
        "response": {"id": "a2"},
        "method": "POST",
        "path": f"{ORG}/notifications/actions/",
        "body": {
            "service_type": "slack",
            "integration_id": 9,
            "target_identifier": "C1",
            "target_display": "#alerts",
            "projects": ["web"],
            "trigger_type": "spike-protection",
        },
        "result": {"action": {"id": "a2"}},
    },
    {
        "cap": "sentry.update_notification_action",
        "params": {"action_id": "a2", "service_type": "email"},
        "response": {"id": "a2"},
        "method": "PUT",
        "path": f"{ORG}/notifications/actions/a2/",
        "body": {"service_type": "email", "trigger_type": "spike-protection"},
        "result": {"action": {"id": "a2"}},
    },
    {
        "cap": "sentry.delete_notification_action",
        "params": {"action_id": "a2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/notifications/actions/a2/",
        "result": {"deleted": True, "action_id": "a2"},
    },
    {
        "cap": "sentry.enable_spike_protection",
        "params": {"projects": ["web"]},
        "status": 201,
        "method": "POST",
        "path": f"{ORG}/spike-protections/",
        "body": {"projects": ["web"]},
        "result": {"enabled": True, "projects": ["web"]},
    },
    {
        "cap": "sentry.disable_spike_protection",
        "params": {"projects": ["$all"]},
        "status": 200,
        "method": "DELETE",
        "path": f"{ORG}/spike-protections/",
        "body": {"projects": ["$all"]},
        "result": {"enabled": False, "projects": ["$all"]},
    },
    {
        "cap": "sentry.list_flag_logs",
        "params": {"flag": ["new-checkout"], "statsPeriod": "7d"},
        "response": {"data": [{"id": 1, "flag": "new-checkout"}]},
        "method": "GET",
        "path": f"{ORG}/flags/logs/",
        "query": {"flag": ["new-checkout"], "statsPeriod": "7d", "per_page": 25},
        "result": {"logs": [{"id": 1, "flag": "new-checkout"}]},
    },
    {
        "cap": "sentry.get_flag_log",
        "params": {"flag_log_id": "1"},
        "response": {"data": {"id": 1, "action": "updated"}},
        "method": "GET",
        "path": f"{ORG}/flags/logs/1/",
        "result": {"log": {"id": 1, "action": "updated"}},
    },
]


@pytest.mark.parametrize("case", ALERT_CASES, ids=[c["cap"] for c in ALERT_CASES])
def test_alerting_capabilities(case):
    _run_case(case)


class TestAlertingValidation:
    def test_bulk_detector_update_requires_enabled(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.bulk_update_detectors", {"detector_ids": ["d1"]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_workflow_delete_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("sentry.bulk_delete_workflows", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_spike_protection_requires_projects(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.enable_spike_protection", {"projects": []}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_detector_requires_type(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_detector", {"detector_id": "d1", "name": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_write_fields_match_schema(self):
        from adapter import (
            _DETECTOR_FIELDS,
            _NOTIFICATION_ACTION_FIELDS,
            _ORGANIZATION_UPDATE_FIELDS,
            _WORKFLOW_FIELDS,
        )
        from capabilities import (
            CAPABILITIES,
            _DETECTOR_WRITE_PROPS,
            _NOTIFICATION_ACTION_PROPS,
            _WORKFLOW_WRITE_PROPS,
        )

        assert set(_DETECTOR_FIELDS) == set(_DETECTOR_WRITE_PROPS)
        assert set(_WORKFLOW_FIELDS) == set(_WORKFLOW_WRITE_PROPS)
        assert set(_NOTIFICATION_ACTION_FIELDS) == set(_NOTIFICATION_ACTION_PROPS)
        org = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "sentry.update_organization"
        )
        assert set(_ORGANIZATION_UPDATE_FIELDS) == set(
            org["parameter_schema"]["properties"]
        )


CONDITIONS = [{"type": "error_message", "operator": "contains", "value": ["timeout"]}]

PROJECT_CONFIG_CASES = [
    {
        "cap": "sentry.list_project_codeowners",
        "params": {"project_slug": "web", "expand": ["codeMapping"]},
        "response": [{"id": "co1"}],
        "method": "GET",
        "path": f"{P}/codeowners/",
        "query": {"expand": ["codeMapping"]},
        "result": {"codeowners": [{"id": "co1"}]},
    },
    {
        "cap": "sentry.get_project_codeowners",
        "params": {"project_slug": "web", "codeowners_id": "co1"},
        "response": {"id": "co1"},
        "method": "GET",
        "path": f"{P}/codeowners/co1/",
        "result": {"codeowners": {"id": "co1"}},
    },
    {
        "cap": "sentry.create_project_codeowners",
        "params": {"project_slug": "web", "raw": "* @acme/web", "codeMappingId": "3"},
        "status": 201,
        "response": {"id": "co2"},
        "method": "POST",
        "path": f"{P}/codeowners/",
        "body": {"raw": "* @acme/web", "codeMappingId": "3"},
        "result": {"codeowners": {"id": "co2"}},
    },
    {
        "cap": "sentry.update_project_codeowners",
        "params": {"project_slug": "web", "codeowners_id": "co2", "raw": "* @acme/be"},
        "response": {"id": "co2"},
        "method": "PUT",
        "path": f"{P}/codeowners/co2/",
        "body": {"raw": "* @acme/be"},
        "result": {"codeowners": {"id": "co2"}},
    },
    {
        "cap": "sentry.delete_project_codeowners",
        "params": {"project_slug": "web", "codeowners_id": "co2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/codeowners/co2/",
        "result": {"deleted": True, "codeowners_id": "co2"},
    },
    {
        "cap": "sentry.list_custom_inbound_filters",
        "params": {"project_slug": "web"},
        "response": [{"id": "drop-timeouts"}],
        "method": "GET",
        "path": f"{P}/custom-inbound-filters/",
        "result": {"filters": [{"id": "drop-timeouts"}]},
    },
    {
        "cap": "sentry.get_custom_inbound_filter",
        "params": {"project_slug": "web", "filter_id": "drop-timeouts"},
        "response": {"id": "drop-timeouts"},
        "method": "GET",
        "path": f"{P}/custom-inbound-filters/drop-timeouts/",
        "result": {"filter": {"id": "drop-timeouts"}},
    },
    {
        "cap": "sentry.create_custom_inbound_filter",
        "params": {
            "project_slug": "web",
            "filter_id": "drop-timeouts",
            "dataType": "error",
            "conditions": CONDITIONS,
            "active": True,
        },
        "status": 201,
        "response": {"id": "drop-timeouts"},
        "method": "POST",
        "path": f"{P}/custom-inbound-filters/",
        "body": {
            "id": "drop-timeouts",
            "dataType": "error",
            "conditions": CONDITIONS,
            "active": True,
        },
        "result": {"filter": {"id": "drop-timeouts"}},
    },
    {
        "cap": "sentry.update_custom_inbound_filter",
        "params": {
            "project_slug": "web",
            "filter_id": "drop-timeouts",
            "dataType": "all",
            "conditions": CONDITIONS,
        },
        "response": {"id": "drop-timeouts"},
        "method": "PUT",
        "path": f"{P}/custom-inbound-filters/drop-timeouts/",
        "body": {"id": "drop-timeouts", "dataType": "all", "conditions": CONDITIONS},
        "result": {"filter": {"id": "drop-timeouts"}},
    },
    {
        "cap": "sentry.delete_custom_inbound_filter",
        "params": {"project_slug": "web", "filter_id": "drop-timeouts"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/custom-inbound-filters/drop-timeouts/",
        "result": {"deleted": True, "filter_id": "drop-timeouts"},
    },
    {
        "cap": "sentry.list_symbol_sources",
        "params": {"project_slug": "web", "source_id": "s3-main"},
        "response": {"id": "s3-main", "secret_key": {"hidden-secret": True}},
        "method": "GET",
        "path": f"{P}/symbol-sources/",
        "query": {"id": "s3-main"},
        "result": {"sources": [{"id": "s3-main"}]},
    },
    {
        "cap": "sentry.create_symbol_source",
        "params": {
            "project_slug": "web",
            "type": "s3",
            "name": "Main",
            "bucket": "syms",
            "access_key": "AKIA",
            "secret_key": "shh",
        },
        "status": 201,
        "response": {"id": "s1", "secret_key": "shh"},
        "method": "POST",
        "path": f"{P}/symbol-sources/",
        "body": {
            "type": "s3",
            "name": "Main",
            "bucket": "syms",
            "access_key": "AKIA",
            "secret_key": "shh",
        },
        "result": {"source": {"id": "s1"}},
    },
    {
        "cap": "sentry.update_symbol_source",
        "params": {
            "project_slug": "web",
            "source_id": "s1",
            "type": "http",
            "name": "S",
        },
        "response": {"id": "s1"},
        "method": "PUT",
        "path": f"{P}/symbol-sources/",
        "query": {"id": "s1"},
        "body": {"type": "http", "name": "S", "id": "s1"},
        "result": {"source": {"id": "s1"}},
    },
    {
        "cap": "sentry.delete_symbol_source",
        "params": {"project_slug": "web", "source_id": "s1"},
        "status": 204,
        "method": "DELETE",
        "path": f"{P}/symbol-sources/",
        "query": {"id": "s1"},
        "result": {"deleted": True, "source_id": "s1"},
    },
    {
        "cap": "sentry.bulk_update_project_environments",
        "params": {
            "project_slug": "web",
            "environmentNames": ["qa", "dev"],
            "isHidden": True,
        },
        "response": [{"name": "qa"}, {"name": "dev"}],
        "method": "PUT",
        "path": f"{P}/environments/",
        "body": {"environmentNames": ["qa", "dev"], "isHidden": True},
        "result": {"updated": ["qa", "dev"]},
    },
    {
        "cap": "sentry.bulk_upsert_code_mappings",
        "params": {
            "project": "web",
            "repository": "acme/web",
            "mappings": [{"stackRoot": "app/", "sourceRoot": "src/"}],
        },
        "response": {"created": 1, "updated": 0},
        "method": "POST",
        "path": f"{ORG}/code-mappings/bulk/",
        "body": {
            "project": "web",
            "repository": "acme/web",
            "mappings": [{"stackRoot": "app/", "sourceRoot": "src/"}],
        },
        "result": {"result": {"created": 1, "updated": 0}},
    },
    {
        "cap": "sentry.list_code_mapping_prefixes",
        "params": {"project_slug": "web"},
        "response": {"prefixes": ["app/"]},
        "method": "GET",
        "path": f"{P}/code-mapping-prefixes/stack/",
        "result": {"prefixes": {"prefixes": ["app/"]}},
    },
]


@pytest.mark.parametrize(
    "case", PROJECT_CONFIG_CASES, ids=[c["cap"] for c in PROJECT_CONFIG_CASES]
)
def test_project_config_capabilities(case):
    _run_case(case)


class TestProjectConfigValidation:
    def test_inbound_filter_requires_conditions(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.create_custom_inbound_filter",
                {"project_slug": "web", "filter_id": "f", "dataType": "error"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_environments_requires_names(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.bulk_update_project_environments",
                {"project_slug": "web", "environmentNames": [], "isHidden": True},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_symbol_source_fields_match_schema(self):
        from adapter import _SYMBOL_SOURCE_FIELDS
        from capabilities import _SYMBOL_SOURCE_PROPS

        assert set(_SYMBOL_SOURCE_FIELDS) == set(_SYMBOL_SOURCE_PROPS)


EXPLORE_EXTRA_CASES = [
    {
        "cap": "sentry.list_issue_views",
        "params": {"createdBy": "me"},
        "response": [{"id": "v1", "name": "Mine"}],
        "method": "GET",
        "path": f"{ORG}/group-search-views/",
        "query": {"createdBy": "me"},
        "result": {"views": [{"id": "v1", "name": "Mine"}]},
    },
    {
        "cap": "sentry.create_issue_view",
        "params": {"name": "Prod errors", "query": "level:error", "projects": [-1]},
        "status": 201,
        "response": {"id": "v2"},
        "method": "POST",
        "path": f"{ORG}/group-search-views/",
        "body": {
            "name": "Prod errors",
            "query": "level:error",
            "projects": [-1],
            "environments": [],
            "timeFilters": {"period": "14d"},
        },
        "result": {"view": {"id": "v2"}},
    },
    {
        "cap": "sentry.star_service_span",
        "params": {"project_id": 1, "service_span": "/checkout"},
        "status": 201,
        "method": "POST",
        "path": f"{ORG}/starred-service-spans/",
        "body": {"project_id": 1, "service_span": "/checkout"},
        "result": {"starred": True, "service_span": "/checkout"},
    },
    {
        "cap": "sentry.unstar_service_span",
        "params": {"project_id": 1, "service_span": "/checkout"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/starred-service-spans/",
        "query": {"project_id": 1, "service_span": "/checkout"},
        "result": {"starred": False},
    },
    {
        "cap": "sentry.get_dropped_events",
        "params": {"dataset": "errors", "outcome": "rate_limited"},
        "response": {"timeSeries": []},
        "method": "GET",
        "path": f"{ORG}/events-dropped/",
        "query": {"dataset": "errors", "outcome": "rate_limited", "statsPeriod": "24h"},
        "result": {"dropped": {"timeSeries": []}},
    },
    {
        "cap": "sentry.list_trace_metrics",
        "params": {"query": "name:queue.depth", "contextOnly": True},
        "response": {"data": [{"name": "queue.depth"}]},
        "method": "GET",
        "path": f"{ORG}/trace-items/metrics/",
        "query": {"query": "name:queue.depth", "contextOnly": "true"},
        "result": {"metrics": [{"name": "queue.depth"}]},
    },
    {
        "cap": "sentry.get_trace_item_stats",
        "params": {"statsType": ["attributeDistributions"], "query": "span.op:db"},
        "response": {"data": []},
        "method": "GET",
        "path": f"{ORG}/trace-items/stats/",
        "query": {"statsType": ["attributeDistributions"], "query": "span.op:db"},
        "result": {"stats": {"data": []}},
    },
    {
        "cap": "sentry.list_ai_conversations",
        "params": {"statsPeriod": "7d"},
        "response": [{"conversationId": "c1"}],
        "method": "GET",
        "path": f"{ORG}/agents/conversations/",
        "query": {"statsPeriod": "7d", "per_page": 10},
        "result": {"conversations": [{"conversationId": "c1"}]},
    },
    {
        "cap": "sentry.get_ai_conversation",
        "params": {"conversation_id": "c1", "view": "transcript"},
        "response": [{"role": "user"}],
        "headers": NEXT_LINK,
        "method": "GET",
        "path": f"{ORG}/agents/conversations/c1/",
        "query": {"view": "transcript"},
        "result": {"conversation": [{"role": "user"}], "next_cursor": "n1"},
    },
    {
        "cap": "sentry.get_profiling_flamegraph",
        "params": {"query": "transaction:/checkout", "dataSource": "profiles"},
        "response": {"shared": {"frames": []}},
        "method": "GET",
        "path": f"{ORG}/profiling/flamegraph/",
        "query": {"query": "transaction:/checkout", "dataSource": "profiles"},
        "result": {"flamegraph": {"shared": {"frames": []}}},
    },
    {
        "cap": "sentry.get_profiling_flamegraph",
        "params": {"dataSource": "functions", "fingerprint": 3735928559},
        "response": {"shared": {"frames": []}},
        "method": "GET",
        "path": f"{ORG}/profiling/flamegraph/",
        "query": {"dataSource": "functions", "fingerprint": 3735928559},
        "result": {"flamegraph": {"shared": {"frames": []}}},
    },
    {
        "cap": "sentry.get_profiling_chunks",
        "params": {"project": "1", "profiler_id": "p1", "statsPeriod": "1h"},
        "response": {"chunk": {}},
        "method": "GET",
        "path": f"{ORG}/profiling/chunks/",
        "query": {"project": "1", "profiler_id": "p1", "statsPeriod": "1h"},
        "result": {"chunks": {"chunk": {}}},
    },
    {
        "cap": "sentry.get_profile",
        "params": {"project_slug": "web", "profile_id": "pf1"},
        "response": {"profile": {"samples": []}},
        "method": "GET",
        "path": f"{P}/profiling/profiles/pf1/",
        "result": {"profile": {"profile": {"samples": []}}},
    },
    {
        "cap": "sentry.list_seer_models",
        "response": {"models": [{"name": "m1"}]},
        "method": "GET",
        "path": "/seer/models/",
        "result": {"models": [{"name": "m1"}]},
    },
]


@pytest.mark.parametrize(
    "case", EXPLORE_EXTRA_CASES, ids=[c["cap"] for c in EXPLORE_EXTRA_CASES]
)
def test_explore_extra_capabilities(case):
    _run_case(case)


def test_trace_item_stats_requires_stats_type():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute("sentry.get_trace_item_stats", {}, CREDS)
    assert exc.value.code == BAD_REQUEST


SHA = "a" * 40

PLATFORM_CASES = [
    {
        "cap": "sentry.list_data_forwarders",
        "response": [
            {
                "id": "f1",
                "provider": "segment",
                "config": {"write_key": "wk"},
                "projectConfigs": [
                    {
                        "overrides": {"write_key": "o", "x": "1"},
                        "effectiveConfig": {
                            "write_key": "e",
                            "secret_key": "sk",
                            "token": "t",
                            "region": "us-east-1",
                        },
                    }
                ],
            }
        ],
        "method": "GET",
        "path": f"{ORG}/forwarding/",
        "result": {
            "forwarders": [
                {
                    "id": "f1",
                    "provider": "segment",
                    "config": {},
                    "projectConfigs": [
                        {
                            "overrides": {"x": "1"},
                            "effectiveConfig": {"region": "us-east-1"},
                        }
                    ],
                }
            ]
        },
    },
    {
        "cap": "sentry.create_data_forwarder",
        "params": {
            "organization_id": 1,
            "provider": "splunk",
            "config": {"instance_url": "https://hec", "token": "t"},
        },
        "status": 201,
        "response": {
            "id": "f2",
            "config": {"instance_url": "https://hec", "token": "t"},
        },
        "method": "POST",
        "path": f"{ORG}/forwarding/",
        "body": {
            "organization_id": 1,
            "provider": "splunk",
            "config": {"instance_url": "https://hec", "token": "t"},
        },
        "result": {
            "forwarder": {"id": "f2", "config": {"instance_url": "https://hec"}}
        },
    },
    {
        "cap": "sentry.update_data_forwarder",
        "params": {
            "data_forwarder_id": "f2",
            "organization_id": 1,
            "provider": "splunk",
            "is_enabled": False,
        },
        "response": {"id": "f2"},
        "method": "PUT",
        "path": f"{ORG}/forwarding/f2/",
        "body": {"organization_id": 1, "provider": "splunk", "is_enabled": False},
        "result": {"forwarder": {"id": "f2"}},
    },
    {
        "cap": "sentry.delete_data_forwarder",
        "params": {"data_forwarder_id": "f2"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/forwarding/f2/",
        "result": {"deleted": True},
    },
    {
        "cap": "sentry.get_sentry_app",
        "params": {"sentry_app_slug": "deployer"},
        "response": {
            "slug": "deployer",
            "clientSecret": "s",
            "webhookHeaders": {"Authorization": "x"},
            "owner": {"id": 1, "slug": "my-org"},
        },
        "method": "GET",
        "path": "/sentry-apps/deployer/",
        "result": {"app": {"slug": "deployer", "owner": {"id": 1, "slug": "my-org"}}},
    },
    {
        "cap": "sentry.update_repository_settings",
        "params": {"repositoryIds": [5], "enabledCodeReview": True},
        "response": [{"id": "5"}],
        "method": "PUT",
        "path": f"{ORG}/repos/settings/",
        "body": {"repositoryIds": [5], "enabledCodeReview": True},
        "result": {"repositories": [{"id": "5"}]},
    },
    {
        "cap": "sentry.delete_issue_external_issue",
        "params": {"issue_id": "100", "external_issue_id": "e1"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ISSUES}/100/external-issues/e1/",
        "result": {"deleted": True, "external_issue_id": "e1"},
    },
    {
        "cap": "sentry.get_build_install_details",
        "params": {"artifact_id": "b1"},
        "response": {"platform": "apple"},
        "method": "GET",
        "path": f"{ORG}/preprodartifacts/b1/install-details/",
        "result": {"install": {"platform": "apple"}},
    },
    {
        "cap": "sentry.get_build_size_analysis",
        "params": {"artifact_id": "b1", "baseArtifactId": "b0"},
        "response": {"download_size": 10},
        "method": "GET",
        "path": f"{ORG}/preprodartifacts/b1/size-analysis/",
        "query": {"baseArtifactId": "b0"},
        "result": {"analysis": {"download_size": 10}},
    },
    {
        "cap": "sentry.get_latest_installable_build",
        "params": {"project_slug": "web", "appId": "com.acme.app", "platform": "apple"},
        "response": {"buildVersion": "1.2"},
        "method": "GET",
        "path": f"{P}/preprodartifacts/build-distribution/latest/",
        "query": {"appId": "com.acme.app", "platform": "apple"},
        "result": {"build": {"buildVersion": "1.2"}},
    },
    {
        "cap": "sentry.get_size_status_check_rules",
        "params": {"project_slug": "web"},
        "response": {"rules": []},
        "method": "GET",
        "path": f"{P}/preprod/size-analysis/status-check-rules/",
        "result": {"rules": {"rules": []}},
    },
    {
        "cap": "sentry.skip_size_status_check",
        "params": {
            "project_slug": "web",
            "sha": SHA,
            "repository": "acme/app",
            "provider": "github",
        },
        "status": 201,
        "method": "POST",
        "path": f"{P}/preprod/size-analysis/status-checks/skip/",
        "body": {"sha": SHA, "repository": "acme/app", "provider": "github"},
        "result": {"skipped": True, "sha": SHA},
    },
    {
        "cap": "sentry.get_snapshot",
        "params": {"snapshot_id": "s1", "compact_metadata": True},
        "response": {"id": "s1"},
        "method": "GET",
        "path": f"{ORG}/preprodartifacts/snapshots/s1/",
        "query": {"compact_metadata": "1"},
        "result": {"snapshot": {"id": "s1"}},
    },
    {
        "cap": "sentry.get_latest_base_snapshot",
        "params": {"app_id": "com.acme.app", "branch": "main"},
        "response": {"id": "s0"},
        "method": "GET",
        "path": f"{ORG}/preprodartifacts/snapshots/latest-base/",
        "query": {"app_id": "com.acme.app", "branch": "main"},
        "result": {"snapshot": {"id": "s0"}},
    },
    {
        "cap": "sentry.delete_snapshot",
        "params": {"snapshot_id": "s1"},
        "status": 204,
        "method": "DELETE",
        "path": f"{ORG}/preprodartifacts/snapshots/s1/",
        "result": {"deleted": True, "snapshot_id": "s1"},
    },
    {
        "cap": "sentry.get_snapshot_status_check_rules",
        "params": {"project_slug": "web"},
        "response": {"failOnAdded": True},
        "method": "GET",
        "path": f"{P}/preprod/snapshots/status-check-rules/",
        "result": {"rules": {"failOnAdded": True}},
    },
    {
        "cap": "sentry.skip_snapshot_status_check",
        "params": {
            "project_slug": "web",
            "sha": SHA,
            "repository": "acme/app",
            "provider": "github",
        },
        "status": 201,
        "method": "POST",
        "path": f"{P}/preprod/snapshots/status-checks/skip/",
        "body": {"sha": SHA, "repository": "acme/app", "provider": "github"},
        "result": {"skipped": True},
    },
]


@pytest.mark.parametrize("case", PLATFORM_CASES, ids=[c["cap"] for c in PLATFORM_CASES])
def test_platform_capabilities(case):
    _run_case(case)


OWNED_APP = {"slug": "deployer", "owner": {"id": 1, "slug": "my-org"}}
FOREIGN_APP = {"slug": "deployer", "owner": {"id": 2, "slug": "other-org"}}


class TestSentryAppOwnership:
    @patch("adapter.requests.Session.request")
    def test_update_checks_owner_then_puts(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, OWNED_APP),
            MockResponse(200, {**OWNED_APP, "clientSecret": "s"}),
        ]
        result = _make_adapter().execute(
            "sentry.update_sentry_app",
            {
                "sentry_app_slug": "deployer",
                "name": "Deployer",
                "scopes": ["project:read"],
                "webhookUrl": "https://hooks.example.com",
            },
            CREDS,
        )
        first, second = mock_request.call_args_list
        assert first.args[:2] == ("GET", f"{BASE}/sentry-apps/deployer/")
        _assert_call(
            mock_request,
            "PUT",
            "/sentry-apps/deployer/",
            body={
                "name": "Deployer",
                "scopes": ["project:read"],
                "webhookUrl": "https://hooks.example.com",
            },
        )
        assert result == {"app": OWNED_APP}

    @patch("adapter.requests.Session.request")
    def test_delete_checks_owner_then_deletes(self, mock_request):
        mock_request.side_effect = [MockResponse(200, OWNED_APP), MockResponse(204)]
        result = _make_adapter().execute(
            "sentry.delete_sentry_app", {"sentry_app_slug": "deployer"}, CREDS
        )
        _assert_call(mock_request, "DELETE", "/sentry-apps/deployer/")
        assert result == {"deleted": True, "sentry_app_slug": "deployer"}

    @pytest.mark.parametrize(
        "cap, params",
        [
            ("sentry.get_sentry_app", {}),
            ("sentry.update_sentry_app", {"name": "D", "scopes": []}),
            ("sentry.delete_sentry_app", {}),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_app_owned_by_another_org_is_not_found(self, mock_request, cap, params):
        mock_request.return_value = MockResponse(200, FOREIGN_APP)
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                cap, {"sentry_app_slug": "deployer", **params}, CREDS
            )
        assert exc.value.code == NOT_FOUND
        assert mock_request.call_count == 1
        assert mock_request.call_args.args[0] == "GET"


class TestPlatformValidation:
    def test_update_sentry_app_requires_scopes(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_sentry_app",
                {"sentry_app_slug": "deployer", "name": "D"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_repository_settings_requires_a_setting(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "sentry.update_repository_settings", {"repositoryIds": [5]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_field_lists_match_schema(self):
        from adapter import _FORWARDER_FIELDS, _SENTRY_APP_FIELDS
        from capabilities import CAPABILITIES, _FORWARDER_PROPS

        assert set(_FORWARDER_FIELDS) == set(_FORWARDER_PROPS)
        app = next(
            c for c in CAPABILITIES if c["capability_id"] == "sentry.update_sentry_app"
        )
        assert set(_SENTRY_APP_FIELDS) == set(app["parameter_schema"]["properties"]) - {
            "sentry_app_slug"
        }
