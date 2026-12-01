"""Tests for the Snyk adapter. Mocks the requests library."""

import pytest
from unittest.mock import patch

from adapter import SnykAdapter, REST_VERSION
from capabilities import CAPABILITIES
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)


CREDS = {"api_token": "test-token"}
ORG = "11111111-1111-1111-1111-111111111111"
PROJ = "22222222-2222-2222-2222-222222222222"
ISSUE = "33333333-3333-3333-3333-333333333333"


class MockResponse:
    def __init__(self, status_code, json_data=None, headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.headers = headers or {}
        self.content = b"x" if json_data is not None else b""
        self.text = ""

    def json(self):
        return self._json


def _make_adapter() -> SnykAdapter:
    a = SnykAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# ------------------------------------------------------------------- Auth --


class TestAuthHeader:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_uses_token_prefix_not_bearer(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": {}})
        self.adapter.execute("snyk.get_self", {}, CREDS)
        _, kwargs = mock_request.call_args
        # Snyk requires "token <api_token>", NOT "Bearer".
        assert kwargs["headers"]["Authorization"] == "token test-token"

    @patch("adapter.requests.Session.request")
    def test_pins_rest_version(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        self.adapter.execute("snyk.list_orgs", {}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["version"] == REST_VERSION

    def test_missing_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.list_orgs", {}, {})
        assert exc.value.code == INVALID_TOKEN


# ------------------------------------------------------------------- Self --


class TestGetSelf:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_self_data(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": {
                    "id": "user-1",
                    "attributes": {"name": "Alice", "username": "alice"},
                }
            },
        )
        result = self.adapter.execute("snyk.get_self", {}, CREDS)
        assert result["data"]["id"] == "user-1"


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_probes_get_self_once(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": {"id": "user-1"}})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "snyk.get_self"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.snyk.io/rest/self"

    @patch("adapter.requests.Session.request")
    def test_verify_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"errors": [{"detail": "bad"}]})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "snyk.get_self")
        assert not cap.get("destructive")


# ------------------------------------------------------------------- Orgs --


class TestListOrgs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_orgs_with_next_cursor(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {
                        "id": ORG,
                        "attributes": {"name": "Acme", "slug": "acme"},
                    }
                ],
                "links": {
                    "next": "/rest/orgs?starting_after=abc123&version=2024-10-15"
                },
            },
        )
        result = self.adapter.execute("snyk.list_orgs", {"limit": 50}, CREDS)
        assert result["data"][0]["id"] == ORG
        assert result["data"][0]["attributes"]["slug"] == "acme"
        assert result["next_cursor"] == "abc123"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["limit"] == 50

    @patch("adapter.requests.Session.request")
    def test_caps_limit_at_100(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        self.adapter.execute("snyk.list_orgs", {"limit": 500}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["limit"] == 100

    @pytest.mark.parametrize("limit,sent", [(1, 10), (25, 30), (90, 90)])
    @patch("adapter.requests.Session.request")
    def test_rounds_limit_up_to_a_multiple_of_ten(self, mock_request, limit, sent):
        mock_request.return_value = MockResponse(200, {"data": []})
        self.adapter.execute("snyk.list_orgs", {"limit": limit}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["limit"] == sent

    @patch("adapter.requests.Session.request")
    def test_no_next_link_yields_no_cursor(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"data": [], "links": {}},
        )
        result = self.adapter.execute("snyk.list_orgs", {}, CREDS)
        assert result["next_cursor"] is None


class TestGetOrg:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_requires_org_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.get_org", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_returns_org(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": {"id": ORG, "attributes": {"name": "Acme"}}}
        )
        result = self.adapter.execute("snyk.get_org", {"org_id": ORG}, CREDS)
        assert result["data"]["id"] == ORG


# --------------------------------------------------------------- Projects --


class TestListProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_requires_org_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.list_projects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_returns_projects_with_filters(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {
                        "id": PROJ,
                        "attributes": {
                            "name": "acme/web",
                            "type": "npm",
                            "origin": "github",
                            "status": "active",
                            "target_reference": "main",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "snyk.list_projects",
            {"org_id": ORG, "origins": "github", "types": "npm"},
            CREDS,
        )
        assert result["data"][0]["id"] == PROJ
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["origins"] == "github"
        assert kwargs["params"]["types"] == "npm"


class TestGetProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_requires_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.get_project", {"org_id": ORG}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_returns_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": {"id": PROJ, "attributes": {"name": "acme/web"}}}
        )
        result = self.adapter.execute(
            "snyk.get_project", {"org_id": ORG, "project_id": PROJ}, CREDS
        )
        assert result["data"]["id"] == PROJ


class TestDeleteProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "snyk.delete_project",
            {"org_id": ORG, "project_id": PROJ},
            CREDS,
        )
        assert result == {"deleted": True, "project_id": PROJ}
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["version"] == REST_VERSION


# ----------------------------------------------------------------- Issues --


class TestListIssues:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_filters_and_pagination(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {
                        "id": ISSUE,
                        "attributes": {
                            "title": "Prototype pollution",
                            "key": "SNYK-JS-LODASH-1",
                            "effective_severity_level": "high",
                            "status": "open",
                            "type": "package_vulnerability",
                            "ignored": False,
                            "problems": [{"id": "CVE-2020-0001"}],
                            "coordinates": [{"remedies": []}],
                        },
                    }
                ],
                "links": {"next": "/rest/orgs/x/issues?starting_after=p1"},
            },
        )
        result = self.adapter.execute(
            "snyk.list_issues",
            {
                "org_id": ORG,
                "scan_item.id": PROJ,
                "effective_severity_level": "high",
                "ignored": False,
            },
            CREDS,
        )
        assert result["data"][0]["id"] == ISSUE
        assert result["data"][0]["attributes"]["status"] == "open"
        assert result["next_cursor"] == "p1"
        _, kwargs = mock_request.call_args
        # scan_item.type defaults to "project" when scan_item.id is set.
        assert kwargs["params"]["scan_item.type"] == "project"
        assert kwargs["params"]["scan_item.id"] == PROJ
        assert kwargs["params"]["effective_severity_level"] == "high"
        assert kwargs["params"]["ignored"] == "false"

    def test_requires_org_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.list_issues", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetIssue:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_issue(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": {
                    "id": ISSUE,
                    "attributes": {"title": "RCE", "problems": []},
                }
            },
        )
        result = self.adapter.execute(
            "snyk.get_issue", {"org_id": ORG, "issue_id": ISSUE}, CREDS
        )
        assert result["data"]["id"] == ISSUE


class TestListProjectIssues:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_posts_v1_aggregated(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "issues": [
                    {
                        "id": "snyk:lib:1",
                        "issueType": "vuln",
                        "pkgName": "lodash",
                        "pkgVersions": ["4.17.15"],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "snyk.list_project_issues",
            {
                "org_id": ORG,
                "project_id": PROJ,
                "filters": {"severities": ["high"]},
                "includeDescription": True,
            },
            CREDS,
        )
        assert result["issues"][0]["pkgName"] == "lodash"
        _, kwargs = mock_request.call_args
        # v1 surface uses Bearer-free "token" header, JSON content-type.
        assert kwargs["headers"]["Authorization"] == "token test-token"
        assert kwargs["headers"]["Content-Type"] == "application/json"
        assert kwargs["json"]["filters"] == {"severities": ["high"]}
        assert kwargs["json"]["includeDescription"] is True
        # v1 endpoint — no `version` query param.
        assert "params" not in kwargs or "version" not in (kwargs.get("params") or {})


class TestListDepGraph:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_dep_graph(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"depGraph": {"nodes": [{"nodeId": "root"}], "pkgs": []}}
        )
        result = self.adapter.execute(
            "snyk.list_dep_graph",
            {"org_id": ORG, "project_id": PROJ},
            CREDS,
        )
        assert result["depGraph"]["nodes"][0]["nodeId"] == "root"


# ---------------------------------------------------------------- Ignores --


class TestListIgnores:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_ignores_map(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"snyk:lib:1": [{"reason": "accepted", "reasonType": "wont-fix"}]},
        )
        result = self.adapter.execute(
            "snyk.list_ignores", {"org_id": ORG, "project_id": PROJ}, CREDS
        )
        assert "snyk:lib:1" in result["ignores"]


class TestAddIgnore:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_requires_reason_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "snyk.add_ignore",
                {"org_id": ORG, "project_id": PROJ, "issue_id": "snyk:lib:1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_posts_ignore(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"reason": "accepted risk", "reasonType": "wont-fix"}
        )
        result = self.adapter.execute(
            "snyk.add_ignore",
            {
                "org_id": ORG,
                "project_id": PROJ,
                "issue_id": "snyk:lib:1",
                "reasonType": "wont-fix",
                "reason": "accepted risk",
                "disregardIfFixable": True,
            },
            CREDS,
        )
        assert result["ignore"]["reasonType"] == "wont-fix"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["reasonType"] == "wont-fix"
        assert kwargs["json"]["disregardIfFixable"] is True


class TestDeleteIgnore:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "snyk.delete_ignore",
            {
                "org_id": ORG,
                "project_id": PROJ,
                "issue_id": "snyk:lib:1",
            },
            CREDS,
        )
        assert result == {"deleted": True, "issue_id": "snyk:lib:1"}


# ---------------------------------------------------------------- Targets --


class TestListTargets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_targets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {
                        "id": "tgt-1",
                        "attributes": {
                            "displayName": "acme/web",
                            "url": "https://github.com/acme/web",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("snyk.list_targets", {"org_id": ORG}, CREDS)
        assert result["data"][0]["attributes"]["displayName"] == "acme/web"


# ---------------------------------------------------------- Error mapping --


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.list_orgs", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.get_org", {"org_id": ORG}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.list_orgs", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("snyk.list_orgs", {}, CREDS)
        assert exc.value.retryable is True


# ------------------------------------------------- Expanded API coverage --

GROUP = "44444444-4444-4444-4444-444444444444"
TENANT = "55555555-5555-5555-5555-555555555555"
OTHER = "66666666-6666-6666-6666-666666666666"
ROLE = "77777777-7777-7777-7777-777777777777"
BASE = "https://api.snyk.io"

LIST_PAGE = {
    "data": [{"id": OTHER, "attributes": {"name": "x"}}],
    "links": {"next": "/rest/x?starting_after=c2&version=2024-10-15"},
}
ONE = {"data": {"id": OTHER, "attributes": {"name": "x"}}}


def _rest_list_case(cap, params, path, query=None, version=REST_VERSION):
    return (
        cap,
        params,
        LIST_PAGE,
        "GET",
        path,
        {"version": version, **(query or {})},
        None,
        {"data": LIST_PAGE["data"], "next_cursor": "c2"},
    )


def _rest_one_case(
    cap, params, method, path, body=None, query=None, version=REST_VERSION
):
    return (
        cap,
        params,
        ONE,
        method,
        path,
        {"version": version, **(query or {})},
        body,
        {"data": ONE["data"]},
    )


def _rest_delete_case(cap, params, path, result, query=None):
    return (
        cap,
        params,
        None,
        "DELETE",
        path,
        {"version": REST_VERSION, **(query or {})},
        None,
        result,
    )


def _v1_case(cap, params, method, path, response, result, body=None, query=None):
    return (cap, params, response, method, path, query, body, result)


REST_CASES = [
    _rest_one_case(
        "snyk.get_target",
        {"org_id": ORG, "target_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/targets/{OTHER}",
    ),
    _rest_delete_case(
        "snyk.delete_target",
        {"org_id": ORG, "target_id": OTHER},
        f"/rest/orgs/{ORG}/targets/{OTHER}",
        {"deleted": True, "target_id": OTHER},
    ),
    _rest_one_case(
        "snyk.update_org",
        {"org_id": ORG, "name": "Acme"},
        "PATCH",
        f"/rest/orgs/{ORG}",
        {"data": {"type": "org", "id": ORG, "attributes": {"name": "Acme"}}},
    ),
    _rest_list_case(
        "snyk.list_groups",
        {"limit": 10},
        "/rest/groups",
        {"limit": 10},
        version=f"{REST_VERSION}~beta",
    ),
    _rest_one_case(
        "snyk.get_group",
        {"group_id": GROUP},
        "GET",
        f"/rest/groups/{GROUP}",
        version=f"{REST_VERSION}~beta",
    ),
    _rest_list_case(
        "snyk.list_group_orgs",
        {"group_id": GROUP, "slug": "acme"},
        f"/rest/groups/{GROUP}/orgs",
        {"slug": "acme"},
    ),
    _rest_list_case("snyk.list_tenants", {"name": "t"}, "/rest/tenants", {"name": "t"}),
    _rest_one_case(
        "snyk.get_tenant", {"tenant_id": TENANT}, "GET", f"/rest/tenants/{TENANT}"
    ),
    _rest_one_case(
        "snyk.update_tenant",
        {"tenant_id": TENANT, "name": "New"},
        "PATCH",
        f"/rest/tenants/{TENANT}",
        {"data": {"type": "tenant", "id": TENANT, "attributes": {"name": "New"}}},
    ),
    _rest_list_case(
        "snyk.list_org_memberships",
        {"org_id": ORG, "email": "a@b.co", "sort_order": "ASC"},
        f"/rest/orgs/{ORG}/memberships",
        {"email": "a@b.co", "sort_order": "ASC"},
    ),
    _rest_one_case(
        "snyk.create_org_membership",
        {"org_id": ORG, "user_id": OTHER, "role_id": ROLE},
        "POST",
        f"/rest/orgs/{ORG}/memberships",
        {
            "data": {
                "type": "org_membership",
                "relationships": {
                    "org": {"data": {"id": ORG, "type": "org"}},
                    "role": {"data": {"id": ROLE, "type": "org_role"}},
                    "user": {"data": {"id": OTHER, "type": "user"}},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_org_membership",
        {"org_id": ORG, "membership_id": OTHER, "role_id": ROLE},
        "PATCH",
        f"/rest/orgs/{ORG}/memberships/{OTHER}",
        {
            "data": {
                "type": "org_membership",
                "id": OTHER,
                "attributes": {},
                "relationships": {"role": {"data": {"id": ROLE, "type": "org_role"}}},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_org_membership",
        {"org_id": ORG, "membership_id": OTHER},
        f"/rest/orgs/{ORG}/memberships/{OTHER}",
        {"deleted": True, "membership_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_group_memberships",
        {"group_id": GROUP, "include_group_membership_count": True},
        f"/rest/groups/{GROUP}/memberships",
        {"include_group_membership_count": "true"},
    ),
    _rest_one_case(
        "snyk.create_group_membership",
        {"group_id": GROUP, "user_id": OTHER, "role_id": ROLE},
        "POST",
        f"/rest/groups/{GROUP}/memberships",
        {
            "data": {
                "type": "group_membership",
                "relationships": {
                    "group": {"data": {"id": GROUP, "type": "group"}},
                    "role": {"data": {"id": ROLE, "type": "group_role"}},
                    "user": {"data": {"id": OTHER, "type": "user"}},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_group_membership",
        {"group_id": GROUP, "membership_id": OTHER, "role_id": ROLE},
        "PATCH",
        f"/rest/groups/{GROUP}/memberships/{OTHER}",
        {
            "data": {
                "type": "group_membership",
                "id": OTHER,
                "attributes": {},
                "relationships": {"role": {"data": {"id": ROLE, "type": "group_role"}}},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_group_membership",
        {"group_id": GROUP, "membership_id": OTHER, "cascade": True},
        f"/rest/groups/{GROUP}/memberships/{OTHER}",
        {"deleted": True, "membership_id": OTHER},
        {"cascade": "true"},
    ),
    _rest_list_case(
        "snyk.list_group_user_org_memberships",
        {"group_id": GROUP, "user_id": OTHER},
        f"/rest/groups/{GROUP}/org_memberships",
        {"user_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_org_invites", {"org_id": ORG}, f"/rest/orgs/{ORG}/invites"
    ),
    _rest_one_case(
        "snyk.create_org_invite",
        {"org_id": ORG, "email": "a@b.co", "role_id": ROLE},
        "POST",
        f"/rest/orgs/{ORG}/invites",
        {
            "data": {
                "type": "org_invitation",
                "attributes": {"email": "a@b.co", "role": ROLE},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_org_invite",
        {"org_id": ORG, "invite_id": OTHER},
        f"/rest/orgs/{ORG}/invites/{OTHER}",
        {"deleted": True, "invite_id": OTHER},
    ),
    _rest_one_case(
        "snyk.update_project",
        {
            "org_id": ORG,
            "project_id": PROJ,
            "test_frequency": "weekly",
            "owner_id": OTHER,
        },
        "PATCH",
        f"/rest/orgs/{ORG}/projects/{PROJ}",
        {
            "data": {
                "type": "project",
                "id": PROJ,
                "attributes": {"test_frequency": "weekly"},
                "relationships": {"owner": {"data": {"id": OTHER, "type": "user"}}},
            }
        },
    ),
    (
        "snyk.bulk_delete_projects",
        {"org_id": ORG, "project_ids": [PROJ], "exclude_from_future_scans": True},
        None,
        "POST",
        f"/rest/orgs/{ORG}/projects/bulk-delete",
        {"version": REST_VERSION},
        {
            "data": [{"id": PROJ, "type": "project"}],
            "meta": {"exclude_from_future_scans": True},
        },
        {"deleted": True, "project_ids": [PROJ]},
    ),
    (
        "snyk.get_project_sbom",
        {
            "org_id": ORG,
            "project_id": PROJ,
            "format": "cyclonedx1.6+json",
            "exclude": ["licenses"],
        },
        {"bomFormat": "CycloneDX"},
        "GET",
        f"/rest/orgs/{ORG}/projects/{PROJ}/sbom",
        {
            "version": REST_VERSION,
            "format": "cyclonedx1.6+json",
            "exclude": ["licenses"],
        },
        None,
        {"sbom": {"bomFormat": "CycloneDX"}},
    ),
    _rest_list_case(
        "snyk.list_group_issues",
        {"group_id": GROUP, "scan_item.id": PROJ, "status": "open"},
        f"/rest/groups/{GROUP}/issues",
        {"scan_item.id": PROJ, "scan_item.type": "project", "status": "open"},
    ),
    _rest_one_case(
        "snyk.get_group_issue",
        {"group_id": GROUP, "issue_id": ISSUE},
        "GET",
        f"/rest/groups/{GROUP}/issues/{ISSUE}",
    ),
    (
        "snyk.list_package_issues",
        {"org_id": ORG, "purl": "pkg:npm/lodash@4.17.15", "limit": 5000},
        {"data": [{"id": "SNYK-JS-1"}], "meta": {"package": {"name": "lodash"}}},
        "GET",
        f"/rest/orgs/{ORG}/packages/pkg%3Anpm%2Flodash%404.17.15/issues",
        {"version": REST_VERSION, "limit": 1000},
        None,
        {"data": [{"id": "SNYK-JS-1"}], "meta": {"package": {"name": "lodash"}}},
    ),
    (
        "snyk.list_issues_for_packages",
        {"org_id": ORG, "purls": ["pkg:pypi/django@3.2.0"]},
        {"data": [{"id": "SNYK-PY-1"}], "meta": {"errors": []}},
        "POST",
        f"/rest/orgs/{ORG}/packages/issues",
        {"version": REST_VERSION},
        {
            "data": {
                "type": "resource",
                "attributes": {"purls": ["pkg:pypi/django@3.2.0"]},
            }
        },
        {"data": [{"id": "SNYK-PY-1"}], "meta": {"errors": []}},
    ),
    _rest_list_case(
        "snyk.list_collections",
        {"org_id": ORG, "is_generated": False},
        f"/rest/orgs/{ORG}/collections",
        {"is_generated": "false"},
    ),
    _rest_one_case(
        "snyk.get_collection",
        {"org_id": ORG, "collection_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/collections/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_collection",
        {"org_id": ORG, "name": "Critical apps"},
        "POST",
        f"/rest/orgs/{ORG}/collections",
        {"data": {"type": "collection", "attributes": {"name": "Critical apps"}}},
    ),
    _rest_one_case(
        "snyk.update_collection",
        {"org_id": ORG, "collection_id": OTHER, "name": "Renamed"},
        "PATCH",
        f"/rest/orgs/{ORG}/collections/{OTHER}",
        {
            "data": {
                "type": "collection",
                "id": OTHER,
                "attributes": {"name": "Renamed"},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_collection",
        {"org_id": ORG, "collection_id": OTHER},
        f"/rest/orgs/{ORG}/collections/{OTHER}",
        {"deleted": True, "collection_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_collection_projects",
        {"org_id": ORG, "collection_id": OTHER, "target_id": OTHER},
        f"/rest/orgs/{ORG}/collections/{OTHER}/relationships/projects",
        {"target_id": OTHER},
    ),
    (
        "snyk.add_collection_projects",
        {"org_id": ORG, "collection_id": OTHER, "project_ids": [PROJ]},
        None,
        "POST",
        f"/rest/orgs/{ORG}/collections/{OTHER}/relationships/projects",
        {"version": REST_VERSION},
        {"data": [{"id": PROJ, "type": "project"}]},
        {"added": True, "project_ids": [PROJ]},
    ),
    (
        "snyk.remove_collection_projects",
        {"org_id": ORG, "collection_id": OTHER, "project_ids": [PROJ]},
        None,
        "DELETE",
        f"/rest/orgs/{ORG}/collections/{OTHER}/relationships/projects",
        {"version": REST_VERSION},
        {"data": [{"id": PROJ, "type": "project"}]},
        {"removed": True, "project_ids": [PROJ]},
    ),
    _rest_list_case(
        "snyk.list_container_images",
        {"org_id": ORG, "names": ["nginx", "redis"]},
        f"/rest/orgs/{ORG}/container_images",
        {"names": "nginx,redis"},
    ),
    _rest_one_case(
        "snyk.get_container_image",
        {"org_id": ORG, "image_id": "sha256:abc"},
        "GET",
        f"/rest/orgs/{ORG}/container_images/sha256:abc",
    ),
    _rest_list_case(
        "snyk.list_container_image_target_refs",
        {"org_id": ORG, "image_id": "sha256:abc"},
        f"/rest/orgs/{ORG}/container_images/sha256:abc/relationships/image_target_refs",
    ),
    _rest_list_case(
        "snyk.list_policies",
        {"org_id": ORG, "review": "pending", "expires_never": True},
        f"/rest/orgs/{ORG}/policies",
        {"review": "pending", "expires_never": "true"},
    ),
    _rest_one_case(
        "snyk.get_policy",
        {"org_id": ORG, "policy_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/policies/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_policy",
        {
            "org_id": ORG,
            "name": "Ignore FP",
            "finding_key": "abc123",
            "ignore_type": "not-vulnerable",
            "reason": "false positive",
        },
        "POST",
        f"/rest/orgs/{ORG}/policies",
        {
            "data": {
                "type": "policy",
                "attributes": {
                    "name": "Ignore FP",
                    "action_type": "ignore",
                    "action": {
                        "data": {
                            "ignore_type": "not-vulnerable",
                            "reason": "false positive",
                        }
                    },
                    "conditions_group": {
                        "logical_operator": "and",
                        "conditions": [
                            {
                                "field": "snyk/asset/finding/v1",
                                "operator": "includes",
                                "value": "abc123",
                            }
                        ],
                    },
                    "source": "api",
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_policy",
        {"org_id": ORG, "policy_id": OTHER, "review": "approved"},
        "PATCH",
        f"/rest/orgs/{ORG}/policies/{OTHER}",
        {"data": {"type": "policy", "id": OTHER, "attributes": {"review": "approved"}}},
    ),
    _rest_delete_case(
        "snyk.delete_policy",
        {"org_id": ORG, "policy_id": OTHER},
        f"/rest/orgs/{ORG}/policies/{OTHER}",
        {"deleted": True, "policy_id": OTHER},
    ),
    _rest_one_case(
        "snyk.create_org_export",
        {
            "org_id": ORG,
            "dataset": "issues",
            "include_deleted": True,
            "url_expiration_seconds": "600",
        },
        "POST",
        f"/rest/orgs/{ORG}/export",
        {
            "data": {
                "type": "resource",
                "attributes": {
                    "dataset": "issues",
                    "formats": ["csv"],
                    "url_expiration_seconds": 600,
                },
            }
        },
        {"include_deleted": "true"},
    ),
    _rest_one_case(
        "snyk.get_org_export_status",
        {"org_id": ORG, "export_id": "exp-1"},
        "GET",
        f"/rest/orgs/{ORG}/jobs/export/exp-1",
    ),
    _rest_one_case(
        "snyk.get_org_export",
        {"org_id": ORG, "export_id": "exp-1"},
        "GET",
        f"/rest/orgs/{ORG}/export/exp-1",
    ),
    _rest_one_case(
        "snyk.create_group_export",
        {"group_id": GROUP, "dataset": "usage", "filters": {"orgs": [ORG]}},
        "POST",
        f"/rest/groups/{GROUP}/export",
        {
            "data": {
                "type": "resource",
                "attributes": {
                    "dataset": "usage",
                    "formats": ["csv"],
                    "filters": {"orgs": [ORG]},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.get_group_export_status",
        {"group_id": GROUP, "export_id": "exp-1"},
        "GET",
        f"/rest/groups/{GROUP}/jobs/export/exp-1",
    ),
    _rest_one_case(
        "snyk.get_group_export",
        {"group_id": GROUP, "export_id": "exp-1"},
        "GET",
        f"/rest/groups/{GROUP}/export/exp-1",
    ),
    _rest_delete_case(
        "snyk.delete_org_service_account",
        {"org_id": ORG, "service_account_id": OTHER},
        f"/rest/orgs/{ORG}/service_accounts/{OTHER}",
        {"deleted": True, "service_account_id": OTHER},
    ),
    _rest_delete_case(
        "snyk.delete_group_service_account",
        {"group_id": GROUP, "service_account_id": OTHER},
        f"/rest/groups/{GROUP}/service_accounts/{OTHER}",
        {"deleted": True, "service_account_id": OTHER},
    ),
    _rest_one_case(
        "snyk.get_org_iac_settings",
        {"org_id": ORG},
        "GET",
        f"/rest/orgs/{ORG}/settings/iac",
    ),
    _rest_one_case(
        "snyk.update_org_iac_settings",
        {
            "org_id": ORG,
            "custom_rules_enabled": True,
            "oci_registry_url": "https://r.io/rules",
        },
        "PATCH",
        f"/rest/orgs/{ORG}/settings/iac",
        {
            "data": {
                "type": "iac_settings",
                "attributes": {
                    "custom_rules": {
                        "oci_registry_url": "https://r.io/rules",
                        "is_enabled": True,
                    }
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.get_group_iac_settings",
        {"group_id": GROUP},
        "GET",
        f"/rest/groups/{GROUP}/settings/iac",
    ),
    _rest_one_case(
        "snyk.update_group_iac_settings",
        {"group_id": GROUP, "custom_rules_enabled": False},
        "PATCH",
        f"/rest/groups/{GROUP}/settings/iac",
        {
            "data": {
                "type": "iac_settings",
                "attributes": {"custom_rules": {"is_enabled": False}},
            }
        },
    ),
    _rest_one_case(
        "snyk.get_org_sast_settings",
        {"org_id": ORG},
        "GET",
        f"/rest/orgs/{ORG}/settings/sast",
    ),
    _rest_one_case(
        "snyk.update_org_sast_settings",
        {"org_id": ORG, "sast_enabled": True},
        "PATCH",
        f"/rest/orgs/{ORG}/settings/sast",
        {
            "data": {
                "type": "sast_settings",
                "id": ORG,
                "attributes": {"sast_enabled": True},
            }
        },
    ),
    _rest_one_case(
        "snyk.get_pr_template",
        {"group_id": GROUP},
        "GET",
        f"/rest/groups/{GROUP}/settings/pull_request_template",
    ),
    _rest_one_case(
        "snyk.set_pr_template",
        {"group_id": GROUP, "title": "Snyk fix"},
        "POST",
        f"/rest/groups/{GROUP}/settings/pull_request_template",
        {
            "data": {
                "type": "pull_request_template",
                "attributes": {"title": "Snyk fix"},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_pr_template",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/settings/pull_request_template",
        {"deleted": True, "group_id": GROUP},
    ),
    _rest_list_case(
        "snyk.list_custom_base_images",
        {"org_id": ORG, "repository": "alpine"},
        "/rest/custom_base_images",
        {"org_id": ORG, "repository": "alpine"},
    ),
    _rest_one_case(
        "snyk.get_custom_base_image",
        {"custom_base_image_id": OTHER},
        "GET",
        f"/rest/custom_base_images/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_custom_base_image",
        {
            "project_id": PROJ,
            "include_in_recommendations": True,
            "versioning_schema": {"type": "semver"},
        },
        "POST",
        "/rest/custom_base_images",
        {
            "data": {
                "type": "custom_base_image",
                "attributes": {
                    "project_id": PROJ,
                    "include_in_recommendations": True,
                    "versioning_schema": {"type": "semver"},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_custom_base_image",
        {"custom_base_image_id": OTHER, "include_in_recommendations": False},
        "PATCH",
        f"/rest/custom_base_images/{OTHER}",
        {
            "data": {
                "type": "custom_base_image",
                "id": OTHER,
                "attributes": {"include_in_recommendations": False},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_custom_base_image",
        {"custom_base_image_id": OTHER},
        f"/rest/custom_base_images/{OTHER}",
        {"deleted": True, "custom_base_image_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_personal_access_tokens", {}, "/rest/self/personal_access_tokens"
    ),
    _rest_delete_case(
        "snyk.delete_personal_access_token",
        {"token_id": OTHER},
        f"/rest/self/personal_access_tokens/{OTHER}",
        {"deleted": True, "token_id": OTHER},
    ),
    _rest_list_case("snyk.list_self_apps", {}, "/rest/self/apps"),
    _rest_delete_case(
        "snyk.revoke_self_app",
        {"app_id": OTHER},
        f"/rest/self/apps/{OTHER}",
        {"revoked": True, "app_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_self_app_sessions",
        {"app_id": OTHER},
        f"/rest/self/apps/{OTHER}/sessions",
    ),
    _rest_delete_case(
        "snyk.revoke_self_app_session",
        {"app_id": OTHER, "session_id": ROLE},
        f"/rest/self/apps/{OTHER}/sessions/{ROLE}",
        {"revoked": True, "session_id": ROLE},
    ),
    _rest_list_case("snyk.list_self_app_installs", {}, "/rest/self/apps/installs"),
    _rest_delete_case(
        "snyk.delete_self_app_install",
        {"install_id": OTHER},
        f"/rest/self/apps/installs/{OTHER}",
        {"deleted": True, "install_id": OTHER},
    ),
    _rest_one_case(
        "snyk.get_slack_settings",
        {"org_id": ORG, "bot_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/slack_app/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_slack_settings",
        {
            "org_id": ORG,
            "bot_id": OTHER,
            "severity_threshold": "high",
            "target_channel_id": "C1",
        },
        "POST",
        f"/rest/orgs/{ORG}/slack_app/{OTHER}",
        {
            "data": {
                "type": "slack",
                "attributes": {"severity_threshold": "high", "target_channel_id": "C1"},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_slack_settings",
        {"org_id": ORG, "bot_id": OTHER},
        f"/rest/orgs/{ORG}/slack_app/{OTHER}",
        {"deleted": True, "bot_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_slack_project_settings",
        {"org_id": ORG, "bot_id": OTHER},
        f"/rest/orgs/{ORG}/slack_app/{OTHER}/projects",
    ),
    _rest_one_case(
        "snyk.create_slack_project_settings",
        {
            "org_id": ORG,
            "bot_id": OTHER,
            "project_id": PROJ,
            "severity_threshold": "low",
            "target_channel_id": "C1",
        },
        "POST",
        f"/rest/orgs/{ORG}/slack_app/{OTHER}/projects/{PROJ}",
        {
            "data": {
                "type": "slack",
                "attributes": {"severity_threshold": "low", "target_channel_id": "C1"},
            }
        },
    ),
    _rest_one_case(
        "snyk.update_slack_project_settings",
        {"org_id": ORG, "bot_id": OTHER, "project_id": PROJ, "is_active": False},
        "PATCH",
        f"/rest/orgs/{ORG}/slack_app/{OTHER}/projects/{PROJ}",
        {"data": {"type": "slack", "id": PROJ, "attributes": {"is_active": False}}},
    ),
    _rest_delete_case(
        "snyk.delete_slack_project_settings",
        {"org_id": ORG, "bot_id": OTHER, "project_id": PROJ},
        f"/rest/orgs/{ORG}/slack_app/{OTHER}/projects/{PROJ}",
        {"deleted": True, "project_id": PROJ},
    ),
    _rest_list_case(
        "snyk.list_slack_channels",
        {"org_id": ORG, "slack_tenant_id": "T1"},
        f"/rest/orgs/{ORG}/slack_app/T1/channels",
    ),
    _rest_one_case(
        "snyk.get_slack_channel",
        {"org_id": ORG, "slack_tenant_id": "T1", "channel_id": "C1"},
        "GET",
        f"/rest/orgs/{ORG}/slack_app/T1/channels/C1",
    ),
]


V1_CASES = [
    _v1_case(
        "snyk.get_user",
        {"user_id": OTHER},
        "GET",
        f"/v1/user/{OTHER}",
        {"id": OTHER},
        {"user": {"id": OTHER}},
    ),
    _v1_case(
        "snyk.get_user_notification_settings",
        {"org_id": ORG, "project_id": PROJ},
        "GET",
        f"/v1/user/me/notification-settings/org/{ORG}/project/{PROJ}",
        {"new-issues-remediations": {"enabled": True}},
        {"settings": {"new-issues-remediations": {"enabled": True}}},
    ),
    _v1_case(
        "snyk.update_user_notification_settings",
        {"org_id": ORG, "settings": {"weekly-report": {"enabled": False}}},
        "PUT",
        f"/v1/user/me/notification-settings/org/{ORG}",
        {"weekly-report": {"enabled": False}},
        {"settings": {"weekly-report": {"enabled": False}}},
        {"weekly-report": {"enabled": False}},
    ),
    _v1_case(
        "snyk.get_org_notification_settings",
        {"org_id": ORG},
        "GET",
        f"/v1/org/{ORG}/notification-settings",
        {"test-limit": {"enabled": True}},
        {"settings": {"test-limit": {"enabled": True}}},
    ),
    _v1_case(
        "snyk.update_org_notification_settings",
        {"org_id": ORG, "settings": {"test-limit": {"enabled": False}}},
        "PUT",
        f"/v1/org/{ORG}/notification-settings",
        {"test-limit": {"enabled": False}},
        {"settings": {"test-limit": {"enabled": False}}},
        {"test-limit": {"enabled": False}},
    ),
    _v1_case(
        "snyk.get_group_settings",
        {"group_id": GROUP},
        "GET",
        f"/v1/group/{GROUP}/settings",
        {"sessionLength": 30},
        {"settings": {"sessionLength": 30}},
    ),
    _v1_case(
        "snyk.update_group_settings",
        {"group_id": GROUP, "request_access_enabled": True, "session_length": 60},
        "PUT",
        f"/v1/group/{GROUP}/settings",
        {"sessionLength": 60},
        {"settings": {"sessionLength": 60}},
        {"requestAccess": {"enabled": True}, "sessionLength": 60},
    ),
    _v1_case(
        "snyk.list_group_members",
        {"group_id": GROUP},
        "GET",
        f"/v1/group/{GROUP}/members",
        [{"id": OTHER}],
        {"members": [{"id": OTHER}]},
    ),
    _v1_case(
        "snyk.add_group_org_member",
        {"group_id": GROUP, "org_id": ORG, "user_id": OTHER, "role": "collaborator"},
        "POST",
        f"/v1/group/{GROUP}/org/{ORG}/members",
        None,
        {"added": True, "user_id": OTHER, "result": {}},
        {"userId": OTHER, "role": "collaborator"},
    ),
    _v1_case(
        "snyk.list_group_tags",
        {"group_id": GROUP, "page": 2, "per_page": 50},
        "GET",
        f"/v1/group/{GROUP}/tags",
        {"tags": [{"key": "team", "value": "web"}]},
        {"tags": [{"key": "team", "value": "web"}]},
        query={"page": 2, "perPage": 50},
    ),
    _v1_case(
        "snyk.delete_group_tag",
        {"group_id": GROUP, "key": "team", "value": "web", "force": True},
        "POST",
        f"/v1/group/{GROUP}/tags/delete",
        None,
        {"deleted": True, "key": "team", "value": "web"},
        {"key": "team", "value": "web", "force": True},
    ),
    _v1_case(
        "snyk.list_group_roles",
        {"group_id": GROUP},
        "GET",
        f"/v1/group/{GROUP}/roles",
        [{"name": "Org Admin", "publicId": ROLE}],
        {"roles": [{"name": "Org Admin", "publicId": ROLE}]},
    ),
    _v1_case(
        "snyk.create_org",
        {"name": "New", "group_id": GROUP, "source_org_id": ORG},
        "POST",
        "/v1/org",
        {"id": OTHER, "name": "New"},
        {"org": {"id": OTHER, "name": "New"}},
        {"name": "New", "groupId": GROUP, "sourceOrgId": ORG},
    ),
    _v1_case(
        "snyk.delete_org",
        {"org_id": ORG},
        "DELETE",
        f"/v1/org/{ORG}",
        None,
        {"deleted": True, "org_id": ORG},
    ),
    _v1_case(
        "snyk.list_org_members",
        {"org_id": ORG, "include_group_admins": True},
        "GET",
        f"/v1/org/{ORG}/members",
        [{"id": OTHER, "role": "admin"}],
        {"members": [{"id": OTHER, "role": "admin"}]},
        query={"includeGroupAdmins": "true"},
    ),
    _v1_case(
        "snyk.get_org_settings",
        {"org_id": ORG},
        "GET",
        f"/v1/org/{ORG}/settings",
        {"requestAccess": {"enabled": True}},
        {"settings": {"requestAccess": {"enabled": True}}},
    ),
    _v1_case(
        "snyk.update_org_settings",
        {"org_id": ORG, "request_access_enabled": False},
        "PUT",
        f"/v1/org/{ORG}/settings",
        {"requestAccess": {"enabled": False}},
        {"settings": {"requestAccess": {"enabled": False}}},
        {"requestAccess": {"enabled": False}},
    ),
    _v1_case(
        "snyk.update_org_member_role",
        {"org_id": ORG, "user_id": OTHER, "role_id": ROLE},
        "PUT",
        f"/v1/org/{ORG}/members/update/{OTHER}",
        None,
        {"updated": True, "user_id": OTHER},
        {"rolePublicId": ROLE},
    ),
    _v1_case(
        "snyk.remove_org_member",
        {"org_id": ORG, "user_id": OTHER},
        "DELETE",
        f"/v1/org/{ORG}/members/{OTHER}",
        None,
        {"removed": True, "user_id": OTHER},
    ),
    _v1_case(
        "snyk.provision_org_user",
        {"org_id": ORG, "email": "a@b.co", "role_id": ROLE},
        "POST",
        f"/v1/org/{ORG}/provision",
        {"email": "a@b.co"},
        {"provision": {"email": "a@b.co"}},
        {"email": "a@b.co", "rolePublicId": ROLE},
    ),
    _v1_case(
        "snyk.list_org_provisions",
        {"org_id": ORG},
        "GET",
        f"/v1/org/{ORG}/provision",
        [{"email": "a@b.co"}],
        {"provisions": [{"email": "a@b.co"}]},
    ),
    _v1_case(
        "snyk.delete_org_provision",
        {"org_id": ORG, "email": "a@b.co"},
        "DELETE",
        f"/v1/org/{ORG}/provision",
        None,
        {"deleted": True, "email": "a@b.co"},
        query={"email": "a@b.co"},
    ),
    _v1_case(
        "snyk.list_entitlements",
        {"org_id": ORG},
        "GET",
        f"/v1/org/{ORG}/entitlements",
        {"api": True},
        {"entitlements": {"api": True}},
    ),
    _v1_case(
        "snyk.get_entitlement",
        {"org_id": ORG, "entitlement_key": "api"},
        "GET",
        f"/v1/org/{ORG}/entitlement/api",
        True,
        {"entitlement_key": "api", "value": True},
    ),
    _v1_case(
        "snyk.list_integrations",
        {"org_id": ORG},
        "GET",
        f"/v1/org/{ORG}/integrations",
        {"github": OTHER},
        {"integrations": {"github": OTHER}},
    ),
    _v1_case(
        "snyk.get_integration_by_type",
        {"org_id": ORG, "integration_type": "github"},
        "GET",
        f"/v1/org/{ORG}/integrations/github",
        {"id": OTHER},
        {"integration": {"id": OTHER}},
    ),
    _v1_case(
        "snyk.get_integration_settings",
        {"org_id": ORG, "integration_id": OTHER},
        "GET",
        f"/v1/org/{ORG}/integrations/{OTHER}/settings",
        {"pullRequestTestEnabled": True},
        {"settings": {"pullRequestTestEnabled": True}},
    ),
    _v1_case(
        "snyk.update_integration_settings",
        {
            "org_id": ORG,
            "integration_id": OTHER,
            "settings": {"pullRequestTestEnabled": False},
        },
        "PUT",
        f"/v1/org/{ORG}/integrations/{OTHER}/settings",
        {"pullRequestTestEnabled": False},
        {"settings": {"pullRequestTestEnabled": False}},
        {"pullRequestTestEnabled": False},
    ),
    _v1_case(
        "snyk.get_import_job",
        {"org_id": ORG, "integration_id": OTHER, "job_id": "job-1"},
        "GET",
        f"/v1/org/{ORG}/integrations/{OTHER}/import/job-1",
        {"id": "job-1", "status": "complete"},
        {"job": {"id": "job-1", "status": "complete"}},
    ),
    _v1_case(
        "snyk.activate_project",
        {"org_id": ORG, "project_id": PROJ},
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/activate",
        None,
        {"activated": True, "project_id": PROJ},
    ),
    _v1_case(
        "snyk.deactivate_project",
        {"org_id": ORG, "project_id": PROJ},
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/deactivate",
        None,
        {"deactivated": True, "project_id": PROJ},
    ),
    _v1_case(
        "snyk.move_project",
        {"org_id": ORG, "project_id": PROJ, "target_org_id": OTHER},
        "PUT",
        f"/v1/org/{ORG}/project/{PROJ}/move",
        {"originOrg": ORG, "destinationOrg": OTHER},
        {"moved": True, "result": {"originOrg": ORG, "destinationOrg": OTHER}},
        {"targetOrgId": OTHER},
    ),
    _v1_case(
        "snyk.add_project_tag",
        {"org_id": ORG, "project_id": PROJ, "key": "team", "value": "web"},
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/tags",
        {"tags": [{"key": "team", "value": "web"}]},
        {"tags": [{"key": "team", "value": "web"}]},
        {"key": "team", "value": "web"},
    ),
    _v1_case(
        "snyk.remove_project_tag",
        {"org_id": ORG, "project_id": PROJ, "key": "team", "value": "web"},
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/tags/remove",
        {"tags": []},
        {"tags": []},
        {"key": "team", "value": "web"},
    ),
    _v1_case(
        "snyk.apply_project_attributes",
        {"org_id": ORG, "project_id": PROJ, "lifecycle": ["production"]},
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/attributes",
        {"attributes": {"lifecycle": ["production"]}},
        {"attributes": {"lifecycle": ["production"]}},
        {"lifecycle": ["production"]},
    ),
    _v1_case(
        "snyk.get_project_settings",
        {"org_id": ORG, "project_id": PROJ},
        "GET",
        f"/v1/org/{ORG}/project/{PROJ}/settings",
        {"pullRequestTestEnabled": True},
        {"settings": {"pullRequestTestEnabled": True}},
    ),
    _v1_case(
        "snyk.update_project_settings",
        {
            "org_id": ORG,
            "project_id": PROJ,
            "settings": {"autoDepUpgradeEnabled": True},
        },
        "PUT",
        f"/v1/org/{ORG}/project/{PROJ}/settings",
        {"autoDepUpgradeEnabled": True},
        {"settings": {"autoDepUpgradeEnabled": True}},
        {"autoDepUpgradeEnabled": True},
    ),
    _v1_case(
        "snyk.delete_project_settings",
        {"org_id": ORG, "project_id": PROJ},
        "DELETE",
        f"/v1/org/{ORG}/project/{PROJ}/settings",
        None,
        {"deleted": True, "project_id": PROJ},
    ),
    _v1_case(
        "snyk.list_project_snapshots",
        {"org_id": ORG, "project_id": PROJ, "image_id": "sha256:abc", "per_page": 5},
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/history",
        {"snapshots": [{"id": OTHER}], "total": 1},
        {"snapshots": [{"id": OTHER}], "total": 1},
        {"filters": {"imageId": "sha256:abc"}},
        {"perPage": 5},
    ),
    _v1_case(
        "snyk.list_snapshot_issues",
        {
            "org_id": ORG,
            "project_id": PROJ,
            "snapshot_id": OTHER,
            "includeDescription": True,
        },
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/history/{OTHER}/aggregated-issues",
        {"issues": [{"id": "SNYK-JS-1"}]},
        {"issues": [{"id": "SNYK-JS-1"}]},
        {"includeDescription": True},
    ),
    _v1_case(
        "snyk.list_issue_paths",
        {"org_id": ORG, "project_id": PROJ, "issue_id": "SNYK-JS-1"},
        "GET",
        f"/v1/org/{ORG}/project/{PROJ}/issue/SNYK-JS-1/paths",
        {"paths": [[{"name": "a"}]], "snapshotId": OTHER, "total": 1},
        {"paths": [[{"name": "a"}]], "snapshotId": OTHER, "total": 1},
    ),
    _v1_case(
        "snyk.get_ignore",
        {"org_id": ORG, "project_id": PROJ, "issue_id": "npm:qs:20140806-1"},
        "GET",
        f"/v1/org/{ORG}/project/{PROJ}/ignore/npm:qs:20140806-1",
        [{"*": {"reasonType": "wont-fix"}}],
        {"ignores": [{"*": {"reasonType": "wont-fix"}}]},
    ),
    _v1_case(
        "snyk.replace_ignores",
        {
            "org_id": ORG,
            "project_id": PROJ,
            "issue_id": "SNYK-JS-1",
            "ignores": [{"reasonType": "wont-fix", "disregardIfFixable": False}],
        },
        "PUT",
        f"/v1/org/{ORG}/project/{PROJ}/ignore/SNYK-JS-1",
        [{"*": {"reasonType": "wont-fix"}}],
        {"ignores": [{"*": {"reasonType": "wont-fix"}}]},
        [{"reasonType": "wont-fix", "disregardIfFixable": False}],
    ),
    _v1_case(
        "snyk.list_jira_issues",
        {"org_id": ORG, "project_id": PROJ},
        "GET",
        f"/v1/org/{ORG}/project/{PROJ}/jira-issues",
        {"SNYK-JS-1": [{"jiraIssue": {"key": "SEC-1"}}]},
        {"jira_issues": {"SNYK-JS-1": [{"jiraIssue": {"key": "SEC-1"}}]}},
    ),
    _v1_case(
        "snyk.create_jira_issue",
        {
            "org_id": ORG,
            "project_id": PROJ,
            "issue_id": "SNYK-JS-1",
            "jira_project_id": "10001",
            "issue_type_id": "10002",
            "summary": "Fix lodash",
        },
        "POST",
        f"/v1/org/{ORG}/project/{PROJ}/issue/SNYK-JS-1/jira-issue",
        {"SNYK-JS-1": [{"jiraIssue": {"key": "SEC-2"}}]},
        {"jira_issue": {"SNYK-JS-1": [{"jiraIssue": {"key": "SEC-2"}}]}},
        {
            "fields": {
                "project": {"id": "10001"},
                "issuetype": {"id": "10002"},
                "summary": "Fix lodash",
            }
        },
    ),
    _v1_case(
        "snyk.list_dependencies",
        {
            "org_id": ORG,
            "sort_by": "severity",
            "order": "desc",
            "page": 1,
            "filters": {"languages": ["js"]},
        },
        "POST",
        f"/v1/org/{ORG}/dependencies",
        {"results": [{"id": "lodash@4.17.15"}], "total": 1},
        {"results": [{"id": "lodash@4.17.15"}], "total": 1},
        {"filters": {"languages": ["js"]}},
        {"sortBy": "severity", "order": "desc", "page": 1},
    ),
    _v1_case(
        "snyk.list_licenses",
        {"org_id": ORG, "sort_by": "license"},
        "POST",
        f"/v1/org/{ORG}/licenses",
        {"results": [{"id": "MIT"}], "total": 1},
        {"results": [{"id": "MIT"}], "total": 1},
        {},
        {"sortBy": "license"},
    ),
    _v1_case(
        "snyk.test_manifest",
        {
            "package_manager": "npm",
            "target_contents": "{}",
            "additional_contents": ["{}"],
            "org_id": ORG,
        },
        "POST",
        "/v1/test/npm",
        {"ok": True, "issues": {}},
        {"result": {"ok": True, "issues": {}}},
        {
            "encoding": "plain",
            "files": {"target": {"contents": "{}"}, "additional": [{"contents": "{}"}]},
        },
        {"org": ORG},
    ),
    _v1_case(
        "snyk.test_dep_graph",
        {"dep_graph": {"schemaVersion": "1.2.0"}, "org_id": ORG},
        "POST",
        "/v1/test/dep-graph",
        {"ok": False},
        {"result": {"ok": False}},
        {"depGraph": {"schemaVersion": "1.2.0"}},
        {"org": ORG},
    ),
    _v1_case(
        "snyk.monitor_dep_graph",
        {
            "dep_graph": {"schemaVersion": "1.2.0"},
            "org_id": ORG,
            "prune_dep_graph": True,
            "target_framework": "net6.0",
        },
        "POST",
        "/v1/monitor/dep-graph",
        {"ok": True, "id": OTHER},
        {"result": {"ok": True, "id": OTHER}},
        {"depGraph": {"schemaVersion": "1.2.0"}, "meta": {"targetFramework": "net6.0"}},
        {"org": ORG, "prune-dep-graph": "true"},
    ),
    _v1_case(
        "snyk.list_reporting_latest_issues",
        {"filters": {"orgs": [ORG]}, "per_page": 10, "sort_by": "severity"},
        "POST",
        "/v1/reporting/issues/latest",
        {"results": [], "total": 0},
        {"report": {"results": [], "total": 0}},
        {"filters": {"orgs": [ORG]}},
        {"perPage": 10, "sortBy": "severity"},
    ),
    _v1_case(
        "snyk.list_reporting_issues",
        {
            "filters": {"orgs": [ORG]},
            "from": "2026-01-01",
            "to": "2026-01-31",
            "group_by": "issue",
        },
        "POST",
        "/v1/reporting/issues",
        {"results": [], "total": 0},
        {"report": {"results": [], "total": 0}},
        {"filters": {"orgs": [ORG]}},
        {"from": "2026-01-01", "to": "2026-01-31", "groupBy": "issue"},
    ),
    _v1_case(
        "snyk.get_reporting_latest_issue_counts",
        {"filters": {"orgs": [ORG]}, "group_by": "severity"},
        "POST",
        "/v1/reporting/counts/issues/latest",
        {"results": [{"count": 3}]},
        {"report": {"results": [{"count": 3}]}},
        {"filters": {"orgs": [ORG]}},
        {"groupBy": "severity"},
    ),
    _v1_case(
        "snyk.get_reporting_issue_counts",
        {"filters": {"orgs": [ORG]}, "from": "2026-01-01", "to": "2026-01-31"},
        "POST",
        "/v1/reporting/counts/issues",
        {"results": []},
        {"report": {"results": []}},
        {"filters": {"orgs": [ORG]}},
        {"from": "2026-01-01", "to": "2026-01-31"},
    ),
    _v1_case(
        "snyk.get_reporting_latest_project_counts",
        {"filters": {"orgs": [ORG]}},
        "POST",
        "/v1/reporting/counts/projects/latest",
        {"results": [{"count": 9}]},
        {"report": {"results": [{"count": 9}]}},
        {"filters": {"orgs": [ORG]}},
    ),
    _v1_case(
        "snyk.get_reporting_project_counts",
        {"filters": {"orgs": [ORG]}, "from": "2026-01-01", "to": "2026-01-02"},
        "POST",
        "/v1/reporting/counts/projects",
        {"results": []},
        {"report": {"results": []}},
        {"filters": {"orgs": [ORG]}},
        {"from": "2026-01-01", "to": "2026-01-02"},
    ),
    _v1_case(
        "snyk.get_reporting_test_counts",
        {
            "filters": {"orgs": [ORG], "isPrivate": True},
            "from": "2026-01-01",
            "to": "2026-01-02",
        },
        "POST",
        "/v1/reporting/counts/tests",
        {"results": []},
        {"report": {"results": []}},
        {"filters": {"orgs": [ORG], "isPrivate": True}},
        {"from": "2026-01-01", "to": "2026-01-02"},
    ),
    _v1_case(
        "snyk.delete_webhook",
        {"org_id": ORG, "webhook_id": OTHER},
        "DELETE",
        f"/v1/org/{ORG}/webhooks/{OTHER}",
        None,
        {"deleted": True, "webhook_id": OTHER},
    ),
    _v1_case(
        "snyk.ping_webhook",
        {"org_id": ORG, "webhook_id": OTHER},
        "POST",
        f"/v1/org/{ORG}/webhooks/{OTHER}/ping",
        None,
        {"pinged": True, "result": {}},
    ),
]

INSTALL = "88888888-8888-8888-8888-888888888888"
DEPLOY = "99999999-9999-9999-9999-999999999999"
CONN = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
CI_VERSION = "2025-09-17"
UB = f"/rest/tenants/{TENANT}/brokers/installs/{INSTALL}"
UBD = f"{UB}/deployments/{DEPLOY}"
UBC = f"{UBD}/connections/{CONN}"
UB_PARAMS = {"tenant_id": TENANT, "install_id": INSTALL, "deployment_id": DEPLOY}
CI_PATH = f"/rest/orgs/{ORG}/container_import/{OTHER}/policy"
IMPORT_POLICY = {
    "name": "nightly",
    "delete_images": False,
    "schedule_frequency_hours": 24,
    "import_policy": {"name": "tags", "type": "tag_regex", "policy": {"regex": "^v"}},
}

REST_CASES += [
    _rest_list_case(
        "snyk.list_sast_rule_extensions",
        {"group_id": GROUP, "limit": 5},
        f"/rest/groups/{GROUP}/sast/rule_extensions",
        {"limit": 5},
    ),
    _rest_one_case(
        "snyk.get_sast_rule_extension",
        {"group_id": GROUP, "rule_extension_id": OTHER},
        "GET",
        f"/rest/groups/{GROUP}/sast/rule_extensions/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_sast_rule_extension",
        {
            "group_id": GROUP,
            "fully_qualified_name": "lib.escape",
            "rule_keys": ["XSS"],
            "sanitizer_type": "flows_through",
            "status": "draft",
            "description": "escape helper",
        },
        "POST",
        f"/rest/groups/{GROUP}/sast/rule_extensions",
        {
            "data": {
                "type": "rule_extensions",
                "attributes": {
                    "description": "escape helper",
                    "status": "draft",
                    "signature": {"fully_qualified_name": "lib.escape"},
                    "configuration": {"rule_keys": ["XSS"], "type": "flows_through"},
                    "kind": "sast_sanitizer",
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_sast_rule_extension",
        {"group_id": GROUP, "rule_extension_id": OTHER, "status": "published"},
        "PATCH",
        f"/rest/groups/{GROUP}/sast/rule_extensions/{OTHER}",
        {
            "data": {
                "type": "rule_extensions",
                "id": OTHER,
                "attributes": {"status": "published"},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_sast_rule_extension",
        {"group_id": GROUP, "rule_extension_id": OTHER},
        f"/rest/groups/{GROUP}/sast/rule_extensions/{OTHER}",
        {"deleted": True, "rule_extension_id": OTHER},
    ),
    _rest_one_case(
        "snyk.create_sast_rule_extension_test",
        {
            "group_id": GROUP,
            "org_id": ORG,
            "project_id": PROJ,
            "fully_qualified_name": "lib.escape",
            "rule_keys": ["XSS"],
            "sanitizer_type": "if_true",
        },
        "POST",
        f"/rest/groups/{GROUP}/sast/rule_extensions/tests",
        {
            "data": {
                "type": "tests",
                "attributes": {
                    "org_id": ORG,
                    "project_id": PROJ,
                    "fully_qualified_name": "lib.escape",
                    "rule_keys": ["XSS"],
                    "type": "if_true_sanitizer",
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.get_sast_rule_extension_test",
        {"group_id": GROUP, "test_id": OTHER},
        "GET",
        f"/rest/groups/{GROUP}/sast/rule_extensions/tests/{OTHER}",
    ),
    _rest_one_case(
        "snyk.get_sast_rule_extension_test_results",
        {"group_id": GROUP, "test_id": OTHER},
        "GET",
        f"/rest/groups/{GROUP}/sast/rule_extensions/tests/{OTHER}/results",
    ),
    _rest_list_case(
        "snyk.list_secrets_rule_extensions",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/secrets/rule_extensions",
    ),
    _rest_one_case(
        "snyk.get_secrets_rule_extension",
        {"group_id": GROUP, "rule_extension_id": OTHER},
        "GET",
        f"/rest/groups/{GROUP}/secrets/rule_extensions/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_secrets_rule_extension",
        {
            "group_id": GROUP,
            "regex_pattern": "acme_[a-z0-9]{32}",
            "status": "published",
        },
        "POST",
        f"/rest/groups/{GROUP}/secrets/rule_extensions",
        {
            "data": {
                "type": "rule_extensions",
                "attributes": {
                    "status": "published",
                    "signature": {"regex_pattern": "acme_[a-z0-9]{32}"},
                    "kind": "secrets_regex",
                    "configuration": {"type": "addition"},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_secrets_rule_extension",
        {"group_id": GROUP, "rule_extension_id": OTHER, "description": "acme keys"},
        "PATCH",
        f"/rest/groups/{GROUP}/secrets/rule_extensions/{OTHER}",
        {
            "data": {
                "type": "rule_extensions",
                "id": OTHER,
                "attributes": {"description": "acme keys"},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_secrets_rule_extension",
        {"group_id": GROUP, "rule_extension_id": OTHER},
        f"/rest/groups/{GROUP}/secrets/rule_extensions/{OTHER}",
        {"deleted": True, "rule_extension_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_rule_extension_assignments",
        {
            "group_id": GROUP,
            "rule_extension_ids": [OTHER, ROLE],
            "org_id": ORG,
            "scope_group_id": GROUP,
        },
        f"/rest/groups/{GROUP}/rule_extensions/assignments",
        {"org_id": ORG, "group_id": GROUP, "rule_extension_id": f"{OTHER},{ROLE}"},
    ),
    (
        "snyk.create_rule_extension_assignments",
        {
            "group_id": GROUP,
            "assignments": [
                {"rule_extension_id": OTHER, "scope_type": "org", "scope_id": ORG}
            ],
        },
        None,
        "POST",
        f"/rest/groups/{GROUP}/rule_extensions/assignments",
        {"version": REST_VERSION},
        {
            "data": [
                {
                    "type": "assignments",
                    "relationships": {
                        "rule_extension": {
                            "data": {"id": OTHER, "type": "rule_extension"}
                        },
                        "scope": {"data": {"id": ORG, "type": "org"}},
                    },
                }
            ]
        },
        {"created": True, "count": 1},
    ),
    _rest_delete_case(
        "snyk.delete_rule_extension_assignments",
        {"group_id": GROUP, "assignment_ids": [OTHER, ROLE]},
        f"/rest/groups/{GROUP}/rule_extensions/assignments",
        {"deleted": True},
        {"id": f"{OTHER},{ROLE}"},
    ),
    _rest_list_case(
        "snyk.list_org_apps",
        {"org_id": ORG},
        f"/rest/orgs/{ORG}/apps/creations",
    ),
    _rest_one_case(
        "snyk.get_org_app",
        {"org_id": ORG, "app_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/apps/creations/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_org_app",
        {
            "org_id": ORG,
            "name": "ci-bot",
            "context": "tenant",
            "redirect_uris": ["https://example.com/cb"],
            "scopes": ["org.read"],
            "access_token_ttl_seconds": 3600,
        },
        "POST",
        f"/rest/orgs/{ORG}/apps/creations",
        {
            "data": {
                "type": "app",
                "attributes": {
                    "name": "ci-bot",
                    "context": "tenant",
                    "redirect_uris": ["https://example.com/cb"],
                    "scopes": ["org.read"],
                    "access_token_ttl_seconds": 3600,
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_org_app",
        {"org_id": ORG, "app_id": OTHER, "name": "renamed"},
        "PATCH",
        f"/rest/orgs/{ORG}/apps/creations/{OTHER}",
        {"data": {"type": "app", "attributes": {"name": "renamed"}}},
    ),
    _rest_delete_case(
        "snyk.delete_org_app",
        {"org_id": ORG, "app_id": OTHER},
        f"/rest/orgs/{ORG}/apps/creations/{OTHER}",
        {"deleted": True, "app_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_org_app_installs",
        {"org_id": ORG, "expand": ["app"]},
        f"/rest/orgs/{ORG}/apps/installs",
        {"expand": "app"},
    ),
    _rest_one_case(
        "snyk.install_org_app",
        {"org_id": ORG, "app_id": OTHER},
        "POST",
        f"/rest/orgs/{ORG}/apps/installs",
        {
            "data": {"type": "app_install"},
            "relationships": {"app": {"data": {"id": OTHER, "type": "app"}}},
        },
    ),
    _rest_delete_case(
        "snyk.delete_org_app_install",
        {"org_id": ORG, "install_id": INSTALL},
        f"/rest/orgs/{ORG}/apps/installs/{INSTALL}",
        {"deleted": True, "install_id": INSTALL},
    ),
    _rest_list_case(
        "snyk.list_group_app_installs",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/apps/installs",
    ),
    _rest_one_case(
        "snyk.install_group_app",
        {"group_id": GROUP, "app_id": OTHER},
        "POST",
        f"/rest/groups/{GROUP}/apps/installs",
        {
            "data": {"type": "app_install"},
            "relationships": {"app": {"data": {"id": OTHER, "type": "app"}}},
        },
    ),
    _rest_delete_case(
        "snyk.delete_group_app_install",
        {"group_id": GROUP, "install_id": INSTALL},
        f"/rest/groups/{GROUP}/apps/installs/{INSTALL}",
        {"deleted": True, "install_id": INSTALL},
    ),
    _rest_one_case(
        "snyk.get_org_opensource_broker",
        {"org_id": ORG},
        "GET",
        f"/rest/orgs/{ORG}/settings/opensource/broker",
    ),
    _rest_one_case(
        "snyk.enable_org_opensource_broker",
        {"org_id": ORG},
        "POST",
        f"/rest/orgs/{ORG}/settings/opensource/broker",
        {"data": {}},
    ),
    _rest_delete_case(
        "snyk.delete_org_opensource_broker",
        {"org_id": ORG},
        f"/rest/orgs/{ORG}/settings/opensource/broker",
        {"deleted": True, "org_id": ORG},
    ),
    _rest_one_case(
        "snyk.get_group_opensource_broker",
        {"group_id": GROUP},
        "GET",
        f"/rest/groups/{GROUP}/settings/opensource/broker",
    ),
    _rest_one_case(
        "snyk.enable_group_opensource_broker",
        {"group_id": GROUP},
        "POST",
        f"/rest/groups/{GROUP}/settings/opensource/broker",
        {"data": {}},
    ),
    _rest_delete_case(
        "snyk.delete_group_opensource_broker",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/settings/opensource/broker",
        {"deleted": True, "group_id": GROUP},
    ),
    _rest_one_case(
        "snyk.get_org_ecosystem_broker_settings",
        {"org_id": ORG, "ecosystem": "Golang"},
        "GET",
        f"/rest/orgs/{ORG}/settings/opensource/Golang/broker",
    ),
    _rest_one_case(
        "snyk.update_org_ecosystem_broker_settings",
        {
            "org_id": ORG,
            "ecosystem": "Golang",
            "integrations": [{"id": OTHER, "integration_type": "github"}],
        },
        "PATCH",
        f"/rest/orgs/{ORG}/settings/opensource/Golang/broker",
        {"data": {"integrations": [{"id": OTHER, "integration_type": "github"}]}},
    ),
    _rest_one_case(
        "snyk.get_org_private_registry_settings",
        {"org_id": ORG, "ecosystem": "Dotnet"},
        "GET",
        f"/rest/orgs/{ORG}/settings/opensource/Dotnet/private-registries",
    ),
    _rest_one_case(
        "snyk.update_org_private_registry_settings",
        {"org_id": ORG, "ecosystem": "Dotnet", "integrations": []},
        "PATCH",
        f"/rest/orgs/{ORG}/settings/opensource/Dotnet/private-registries",
        {"data": {"integrations": []}},
    ),
    _rest_list_case(
        "snyk.list_broker_deployments",
        {"tenant_id": TENANT},
        f"/rest/tenants/{TENANT}/brokers/deployments",
    ),
    _rest_list_case(
        "snyk.list_install_broker_deployments",
        {"tenant_id": TENANT, "install_id": INSTALL, "limit": 20},
        f"{UB}/deployments",
        {"limit": 20},
    ),
    _rest_one_case(
        "snyk.create_broker_deployment",
        {
            "tenant_id": TENANT,
            "install_id": INSTALL,
            "broker_app_installed_in_org_id": ORG,
        },
        "POST",
        f"{UB}/deployments",
        {
            "data": {
                "type": "broker_deployment",
                "attributes": {
                    "broker_app_installed_in_org_id": ORG,
                    "install_id": INSTALL,
                    "metadata": {},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_broker_deployment",
        {
            **UB_PARAMS,
            "broker_app_installed_in_org_id": ORG,
            "metadata": {"env": "prod"},
        },
        "PATCH",
        UBD,
        {
            "data": {
                "type": "broker_deployment",
                "id": DEPLOY,
                "attributes": {
                    "broker_app_installed_in_org_id": ORG,
                    "install_id": INSTALL,
                    "metadata": {"env": "prod"},
                },
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_broker_deployment",
        UB_PARAMS,
        UBD,
        {"deleted": True, "deployment_id": DEPLOY},
    ),
    _rest_list_case("snyk.list_broker_connections", UB_PARAMS, f"{UBD}/connections"),
    _rest_one_case(
        "snyk.get_broker_connection",
        {**UB_PARAMS, "connection_id": CONN},
        "GET",
        UBC,
    ),
    _rest_one_case(
        "snyk.create_broker_connection",
        {
            **UB_PARAMS,
            "name": "gh",
            "connection_type": "github",
            "configuration": {
                "broker_client_url": "https://b.example",
                "github_token": OTHER,
            },
        },
        "POST",
        f"{UBD}/connections",
        {
            "data": {
                "type": "broker_connection",
                "attributes": {
                    "deployment_id": DEPLOY,
                    "name": "gh",
                    "configuration": {
                        "type": "github",
                        "required": {
                            "broker_client_url": "https://b.example",
                            "github_token": OTHER,
                        },
                    },
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_broker_connection",
        {
            **UB_PARAMS,
            "connection_id": CONN,
            "name": "gh2",
            "connection_type": "gitlab",
        },
        "PATCH",
        UBC,
        {
            "data": {
                "type": "broker_connection",
                "id": CONN,
                "attributes": {
                    "deployment_id": DEPLOY,
                    "name": "gh2",
                    "configuration": {"type": "gitlab", "required": {}},
                },
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_broker_connection",
        {**UB_PARAMS, "connection_id": CONN},
        UBC,
        {"deleted": True, "connection_id": CONN},
    ),
    _rest_delete_case(
        "snyk.delete_broker_connections",
        UB_PARAMS,
        f"{UBD}/connections",
        {"deleted": True, "deployment_id": DEPLOY},
    ),
    _rest_list_case(
        "snyk.list_org_broker_connections",
        {"org_id": ORG},
        f"/rest/orgs/{ORG}/brokers/connections",
    ),
    _rest_list_case(
        "snyk.list_broker_connection_integrations",
        {"tenant_id": TENANT, "connection_id": CONN},
        f"/rest/tenants/{TENANT}/brokers/connections/{CONN}/integrations",
    ),
    _rest_one_case(
        "snyk.create_broker_connection_integration",
        {
            "tenant_id": TENANT,
            "connection_id": CONN,
            "org_id": ORG,
            "integration_type": "github",
            "integration_id": OTHER,
        },
        "POST",
        f"/rest/tenants/{TENANT}/brokers/connections/{CONN}/orgs/{ORG}/integration",
        {"data": {"type": "github", "integration_id": OTHER}},
    ),
    _rest_delete_case(
        "snyk.delete_broker_connection_integration",
        {
            "tenant_id": TENANT,
            "connection_id": CONN,
            "org_id": ORG,
            "integration_id": OTHER,
        },
        f"/rest/tenants/{TENANT}/brokers/connections/{CONN}/orgs/{ORG}/integrations/{OTHER}",
        {"deleted": True, "integration_id": OTHER},
    ),
    _rest_list_case(
        "snyk.list_broker_bulk_migration_orgs",
        {**UB_PARAMS, "connection_id": CONN},
        f"{UBC}/bulk_migration",
    ),
    _rest_one_case(
        "snyk.start_broker_bulk_migration",
        {**UB_PARAMS, "connection_id": CONN},
        "POST",
        f"{UBC}/bulk_migration",
        {"data": {"type": "broker_migration"}},
    ),
    _rest_list_case(
        "snyk.list_deployment_broker_contexts", UB_PARAMS, f"{UBD}/contexts"
    ),
    _rest_list_case(
        "snyk.list_connection_broker_contexts",
        {"tenant_id": TENANT, "install_id": INSTALL, "connection_id": CONN},
        f"{UB}/connections/{CONN}/contexts",
    ),
    _rest_one_case(
        "snyk.get_broker_context",
        {"tenant_id": TENANT, "install_id": INSTALL, "context_id": OTHER},
        "GET",
        f"{UB}/contexts/{OTHER}",
    ),
    _rest_one_case(
        "snyk.create_broker_context",
        {**UB_PARAMS, "connection_id": CONN, "context": {"url": "https://ghe.local"}},
        "POST",
        f"{UBD}/contexts",
        {
            "data": {
                "type": "broker_context",
                "attributes": {
                    "connection_id": CONN,
                    "context": {"url": "https://ghe.local"},
                },
            }
        },
    ),
    _rest_one_case(
        "snyk.update_broker_context",
        {
            "tenant_id": TENANT,
            "install_id": INSTALL,
            "context_id": OTHER,
            "context": {"url": "https://ghe2.local"},
        },
        "PATCH",
        f"{UB}/contexts/{OTHER}",
        {
            "data": {
                "type": "broker_context",
                "id": OTHER,
                "attributes": {"context": {"url": "https://ghe2.local"}},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_broker_context",
        {"tenant_id": TENANT, "install_id": INSTALL, "context_id": OTHER},
        f"{UB}/contexts/{OTHER}",
        {"deleted": True, "context_id": OTHER},
    ),
    _rest_one_case(
        "snyk.update_broker_context_integration",
        {
            "tenant_id": TENANT,
            "install_id": INSTALL,
            "context_id": OTHER,
            "integration_id": ROLE,
            "org_id": ORG,
        },
        "PATCH",
        f"{UB}/contexts/{OTHER}/integration",
        {
            "data": {
                "type": "broker_integration",
                "id": ROLE,
                "attributes": {"org_id": ORG},
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_broker_context_integration",
        {
            "tenant_id": TENANT,
            "install_id": INSTALL,
            "context_id": OTHER,
            "integration_id": ROLE,
        },
        f"{UB}/contexts/{OTHER}/integrations/{ROLE}",
        {"deleted": True, "integration_id": ROLE},
    ),
    _rest_list_case("snyk.list_broker_credentials", UB_PARAMS, f"{UBD}/credentials"),
    _rest_one_case(
        "snyk.get_broker_credential",
        {**UB_PARAMS, "credential_id": OTHER},
        "GET",
        f"{UBD}/credentials/{OTHER}",
    ),
    (
        "snyk.create_broker_credentials",
        {
            **UB_PARAMS,
            "credentials": [
                {"environment_variable_name": "GITHUB_TOKEN", "type": "github"}
            ],
        },
        {"data": [{"id": OTHER, "type": "deployment_credential"}]},
        "POST",
        f"{UBD}/credentials",
        {"version": REST_VERSION},
        {
            "data": {
                "type": "deployment_credential",
                "attributes": [
                    {
                        "deployment_id": DEPLOY,
                        "environment_variable_name": "GITHUB_TOKEN",
                        "type": "github",
                    }
                ],
            }
        },
        {"data": [{"id": OTHER, "type": "deployment_credential"}]},
    ),
    _rest_one_case(
        "snyk.update_broker_credential",
        {
            **UB_PARAMS,
            "credential_id": OTHER,
            "environment_variable_name": "GH_TOKEN",
            "type": "github",
            "comment": "rotated",
        },
        "PATCH",
        f"{UBD}/credentials/{OTHER}",
        {
            "data": {
                "type": "deployment_credential",
                "id": OTHER,
                "attributes": {
                    "deployment_id": DEPLOY,
                    "environment_variable_name": "GH_TOKEN",
                    "type": "github",
                    "comment": "rotated",
                },
            }
        },
    ),
    _rest_delete_case(
        "snyk.delete_broker_credential",
        {**UB_PARAMS, "credential_id": OTHER},
        f"{UBD}/credentials/{OTHER}",
        {"deleted": True, "credential_id": OTHER},
    ),
    _rest_one_case(
        "snyk.get_container_import_policy",
        {"org_id": ORG, "integration_id": OTHER},
        "GET",
        CI_PATH,
        version=CI_VERSION,
    ),
    _rest_one_case(
        "snyk.create_container_import_policy",
        {"org_id": ORG, "integration_id": OTHER, "policy": IMPORT_POLICY},
        "POST",
        CI_PATH,
        {
            "data": {
                "type": "container_registry_import_policy",
                "attributes": {"policy": IMPORT_POLICY},
            }
        },
        version=CI_VERSION,
    ),
    _rest_one_case(
        "snyk.update_container_import_policy",
        {"org_id": ORG, "integration_id": OTHER, "policy": IMPORT_POLICY},
        "PATCH",
        CI_PATH,
        {
            "data": {
                "type": "container_registry_import_policy",
                "attributes": {"policy": IMPORT_POLICY},
            }
        },
        version=CI_VERSION,
    ),
    (
        "snyk.delete_container_import_policy",
        {"org_id": ORG, "integration_id": OTHER},
        None,
        "DELETE",
        CI_PATH,
        {"version": CI_VERSION},
        None,
        {"deleted": True, "integration_id": OTHER},
    ),
    _rest_one_case(
        "snyk.create_container_import_dry_run",
        {"org_id": ORG, "integration_id": OTHER, "policy": IMPORT_POLICY},
        "POST",
        f"{CI_PATH}/dry_run",
        {
            "data": {
                "type": "container_registry_import_policy",
                "attributes": {"policy": IMPORT_POLICY},
            }
        },
        version=CI_VERSION,
    ),
    _rest_one_case(
        "snyk.get_container_import_dry_run",
        {"org_id": ORG, "integration_id": OTHER, "job_id": ROLE},
        "GET",
        f"{CI_PATH}/dry_run/{ROLE}",
        version=CI_VERSION,
    ),
]

V1_CASES += [
    _v1_case(
        "snyk.add_integration",
        {
            "org_id": ORG,
            "integration_type": "gitlab",
            "integration_credentials": {"token": "glpat", "url": "https://gl.local"},
        },
        "POST",
        f"/v1/org/{ORG}/integrations",
        {"id": OTHER},
        {"integration": {"id": OTHER}},
        {
            "type": "gitlab",
            "credentials": {"token": "glpat", "url": "https://gl.local"},
        },
    ),
    _v1_case(
        "snyk.update_integration",
        {
            "org_id": ORG,
            "integration_id": OTHER,
            "integration_type": "github",
            "broker_enabled": True,
        },
        "PUT",
        f"/v1/org/{ORG}/integrations/{OTHER}",
        {"id": OTHER, "brokerToken": "live-broker-token"},
        {"integration": {"id": OTHER}},
        {"type": "github", "broker": {"enabled": True}},
    ),
    _v1_case(
        "snyk.delete_integration_credentials",
        {"org_id": ORG, "integration_id": OTHER},
        "DELETE",
        f"/v1/org/{ORG}/integrations/{OTHER}/authentication",
        None,
        {"deleted": True, "integration_id": OTHER},
    ),
    _v1_case(
        "snyk.switch_integration_broker_token",
        {"org_id": ORG, "integration_id": OTHER},
        "POST",
        f"/v1/org/{ORG}/integrations/{OTHER}/authentication/switch-token",
        None,
        {"switched": True, "integration_id": OTHER},
    ),
    _v1_case(
        "snyk.clone_integration",
        {"org_id": ORG, "integration_id": OTHER, "destination_org_id": ROLE},
        "POST",
        f"/v1/org/{ORG}/integrations/{OTHER}/clone",
        {"newIntegrationId": "new-int"},
        {"newIntegrationId": "new-int"},
        {"destinationOrgPublicId": ROLE},
    ),
]

BETA = f"{REST_VERSION}~beta"
ASSETS_BETA = "2025-09-28~beta"


def _beta_list(cap, params, path, query=None, version=BETA):
    return _rest_list_case(cap, params, path, query, version=version)


def _beta_one(cap, params, method, path, body=None, query=None, version=BETA):
    return _rest_one_case(cap, params, method, path, body, query, version=version)


def _beta_none(cap, params, method, path, result, body=None, version=BETA):
    return (cap, params, None, method, path, {"version": version}, body, result)


def _inventory_cases(scope, scope_id):
    base = f"/rest/{scope}s/{scope_id}/inventory/assets"
    p = {f"{scope}_id": scope_id}
    return [
        _beta_list(
            f"snyk.list_{scope}_inventory_assets",
            {
                **p,
                "filter": "type==repositories",
                "fields": {"repositories": "name,url"},
                "meta_count": "with",
                "limit": 10,
            },
            base,
            {
                "limit": 10,
                "filter": "type==repositories",
                "meta_count": "with",
                "fields[repositories]": "name,url",
            },
        ),
        _beta_none(
            f"snyk.update_{scope}_inventory_assets",
            {
                **p,
                "assets": [
                    {
                        "asset_id": OTHER,
                        "asset_type": "repositories",
                        "add_labels": ["pci"],
                    }
                ],
            },
            "PATCH",
            base,
            {"updated": True, "count": 1},
            {
                "data": [
                    {
                        "type": "repositories",
                        "id": OTHER,
                        "attributes": {"labels": {"add": ["pci"]}},
                    }
                ]
            },
        ),
        _beta_list(
            f"snyk.list_{scope}_inventory_filters",
            {**p, "asset_types": "sboms"},
            f"{base}/filters",
            {"asset_types": "sboms"},
        ),
        _beta_list(
            f"snyk.list_{scope}_inventory_filter_values",
            {**p, "filter_id": ROLE, "q": "acme", "keys_only": True},
            f"{base}/filters/{ROLE}/values",
            {"q": "acme", "keys_only": "true"},
        ),
        _beta_list(
            f"snyk.list_{scope}_inventory_group_fields",
            p,
            f"{base}/groups",
        ),
        _beta_list(
            f"snyk.list_{scope}_inventory_group_values",
            {
                **p,
                "group_field_id": ROLE,
                "meta_fields": ["count", "risk_score"],
                "aggregate": {"risk_score": "max"},
            },
            f"{base}/groups/{ROLE}/values",
            {"meta_fields": "count,risk_score", "aggregate[risk_score]": "max"},
        ),
        _beta_one(
            f"snyk.lookup_{scope}_inventory_asset",
            {**p, "type": "repositories", "key": "https://github.com/acme/api"},
            "GET",
            f"{base}/lookup",
            query={"type": "repositories", "key": "https://github.com/acme/api"},
        ),
        _beta_one(
            f"snyk.create_{scope}_inventory_search",
            {**p, "filter": "type==sboms", "limit": 500},
            "POST",
            f"{base}/searches",
            {
                "data": {
                    "type": "searches",
                    "attributes": {"filter": "type==sboms", "limit": 100},
                }
            },
        ),
        _beta_list(
            f"snyk.get_{scope}_inventory_search_results",
            {**p, "search_id": ROLE, "sort": "-created_at"},
            f"{base}/searches/{ROLE}/results",
            {"sort": "-created_at"},
        ),
        _beta_one(
            f"snyk.get_{scope}_inventory_asset",
            {**p, "asset_id": OTHER},
            "GET",
            f"{base}/{OTHER}",
        ),
        _beta_one(
            f"snyk.update_{scope}_inventory_asset",
            {
                **p,
                "asset_id": OTHER,
                "asset_type": "container_images",
                "add_tags": {"team": "core"},
                "remove_tags": ["old"],
            },
            "PATCH",
            f"{base}/{OTHER}",
            {
                "data": {
                    "type": "container_images",
                    "attributes": {
                        "tags": {"add": {"team": "core"}, "remove": ["old"]}
                    },
                }
            },
        ),
        _beta_list(
            f"snyk.list_{scope}_inventory_asset_projects",
            {**p, "asset_id": OTHER, "canonical": "only"},
            f"{base}/{OTHER}/relationships/projects",
            {"canonical": "only"},
        ),
        _beta_list(
            f"snyk.list_{scope}_inventory_asset_targets",
            {**p, "asset_id": OTHER},
            f"{base}/{OTHER}/relationships/targets",
        ),
    ]


REST_CASES += [
    _beta_list(
        "snyk.list_self_access_requests",
        {"org_ids": [ORG]},
        "/rest/self/access_requests",
        {"org_id": ORG},
    ),
    _beta_one(
        "snyk.get_org_user",
        {"org_id": ORG, "user_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/users/{OTHER}",
    ),
    _beta_none(
        "snyk.update_group_user_role",
        {"group_id": GROUP, "user_id": OTHER, "role": "admin"},
        "PATCH",
        f"/rest/groups/{GROUP}/users/{OTHER}",
        {"updated": True, "user_id": OTHER},
        {
            "data": {
                "type": "user",
                "id": OTHER,
                "attributes": {"membership": {"role": "admin"}},
            }
        },
    ),
    _beta_list(
        "snyk.list_group_sso_connections",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/sso_connections",
    ),
    _beta_list(
        "snyk.list_group_sso_connection_users",
        {"group_id": GROUP, "sso_id": ROLE},
        f"/rest/groups/{GROUP}/sso_connections/{ROLE}/users",
    ),
    _beta_none(
        "snyk.delete_group_sso_connection_user",
        {"group_id": GROUP, "sso_id": ROLE, "user_id": OTHER},
        "DELETE",
        f"/rest/groups/{GROUP}/sso_connections/{ROLE}/users/{OTHER}",
        {"deleted": True, "user_id": OTHER},
    ),
    _beta_list(
        "snyk.list_tenant_roles",
        {"tenant_id": TENANT, "custom": True},
        f"/rest/tenants/{TENANT}/roles",
        {"custom": "true"},
    ),
    _beta_one(
        "snyk.get_tenant_role",
        {"tenant_id": TENANT, "role_id": ROLE, "has_users_assigned": False},
        "GET",
        f"/rest/tenants/{TENANT}/roles/{ROLE}",
        query={"has_users_assigned": "false"},
    ),
    _beta_one(
        "snyk.create_tenant_role",
        {
            "tenant_id": TENANT,
            "name": "auditor",
            "description": "read only",
            "permissions": ["tenant.read"],
        },
        "POST",
        f"/rest/tenants/{TENANT}/roles",
        {
            "data": {
                "type": "tenant_role",
                "attributes": {
                    "name": "auditor",
                    "description": "read only",
                    "permissions": ["tenant.read"],
                },
            }
        },
    ),
    _beta_one(
        "snyk.update_tenant_role",
        {"tenant_id": TENANT, "role_id": ROLE, "name": "auditors", "force": True},
        "PATCH",
        f"/rest/tenants/{TENANT}/roles/{ROLE}",
        {
            "data": {
                "type": "tenant_role",
                "id": ROLE,
                "attributes": {"name": "auditors"},
            }
        },
        {"force": "true"},
    ),
    _beta_none(
        "snyk.delete_tenant_role",
        {"tenant_id": TENANT, "role_id": ROLE},
        "DELETE",
        f"/rest/tenants/{TENANT}/roles/{ROLE}",
        {"deleted": True, "role_id": ROLE},
    ),
    _beta_list(
        "snyk.list_tenant_memberships",
        {"tenant_id": TENANT, "account_type": "service", "sort_order": "DESC"},
        f"/rest/tenants/{TENANT}/memberships",
        {"account_type": "service", "sort_order": "DESC"},
    ),
    _beta_none(
        "snyk.update_tenant_membership",
        {"tenant_id": TENANT, "membership_id": OTHER, "role_id": ROLE},
        "PATCH",
        f"/rest/tenants/{TENANT}/memberships/{OTHER}",
        {"updated": True, "membership_id": OTHER},
        {
            "data": {
                "type": "tenant_membership",
                "id": OTHER,
                "attributes": {},
                "relationships": {
                    "role": {"data": {"id": ROLE, "type": "tenant_role"}}
                },
            }
        },
    ),
    _beta_none(
        "snyk.delete_tenant_membership",
        {"tenant_id": TENANT, "membership_id": OTHER},
        "DELETE",
        f"/rest/tenants/{TENANT}/memberships/{OTHER}",
        {"deleted": True, "membership_id": OTHER},
    ),
    _beta_list(
        "snyk.list_group_policies",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/policies",
    ),
    _beta_one(
        "snyk.create_group_policy",
        {
            "group_id": GROUP,
            "name": "low noise",
            "action_type": "severity-override",
            "action": {"severity": "low", "reason": "internal only"},
            "conditions": [
                {"field": "cwe", "operator": "includes", "value": ["CWE-79"]}
            ],
        },
        "POST",
        f"/rest/groups/{GROUP}/policies",
        {
            "data": {
                "type": "policy",
                "attributes": {
                    "name": "low noise",
                    "action_type": "severity-override",
                    "action": {"data": {"severity": "low", "reason": "internal only"}},
                    "conditions_group": {
                        "logical_operator": "and",
                        "conditions": [
                            {
                                "field": "cwe",
                                "operator": "includes",
                                "value": ["CWE-79"],
                            }
                        ],
                    },
                },
            }
        },
    ),
    _beta_one(
        "snyk.update_group_policy",
        {"group_id": GROUP, "policy_id": OTHER, "name": "renamed"},
        "PATCH",
        f"/rest/groups/{GROUP}/policies/{OTHER}",
        {"data": {"type": "policy", "id": OTHER, "attributes": {"name": "renamed"}}},
    ),
    _beta_none(
        "snyk.delete_group_policy",
        {"group_id": GROUP, "policy_id": OTHER},
        "DELETE",
        f"/rest/groups/{GROUP}/policies/{OTHER}",
        {"deleted": True, "policy_id": OTHER},
    ),
    _beta_list(
        "snyk.list_policy_events",
        {"org_id": ORG, "policy_id": OTHER},
        f"/rest/orgs/{ORG}/policies/{OTHER}/events",
    ),
    _beta_one(
        "snyk.get_package",
        {"org_id": ORG, "ecosystem": "npm", "package_name": "@acme/ui"},
        "GET",
        f"/rest/orgs/{ORG}/ecosystems/npm/packages/%40acme%2Fui",
    ),
    _beta_one(
        "snyk.get_package_version",
        {
            "org_id": ORG,
            "ecosystem": "maven",
            "package_name": "org.acme:core",
            "package_version": "1.0.0",
        },
        "GET",
        f"/rest/orgs/{ORG}/ecosystems/maven/packages/org.acme%3Acore/versions/1.0.0",
    ),
    _beta_list(
        "snyk.list_org_language_settings",
        {"org_id": ORG},
        f"/rest/orgs/{ORG}/settings/open_source/languages",
    ),
    _beta_one(
        "snyk.update_org_language_settings",
        {
            "org_id": ORG,
            "language": "python",
            "package_managers": {"pip": {"python_version": "3.12"}},
        },
        "PATCH",
        f"/rest/orgs/{ORG}/settings/open_source/languages/python",
        {
            "data": {
                "type": "language_settings",
                "id": "python",
                "attributes": {"package_managers": {"pip": {"python_version": "3.12"}}},
            }
        },
    ),
    _beta_one(
        "snyk.get_org_opensource_settings",
        {"org_id": ORG},
        "GET",
        f"/rest/orgs/{ORG}/settings/opensource",
    ),
    _beta_one(
        "snyk.get_org_secrets_settings",
        {"org_id": ORG},
        "GET",
        f"/rest/orgs/{ORG}/settings/secrets",
    ),
    _beta_one(
        "snyk.update_org_secrets_settings",
        {"org_id": ORG, "secrets_enabled": True},
        "PATCH",
        f"/rest/orgs/{ORG}/settings/secrets",
        {
            "data": {
                "type": "secrets_settings",
                "id": ORG,
                "attributes": {"secrets_enabled": True},
            }
        },
    ),
    _beta_list(
        "snyk.list_risk_db_models",
        {
            "tenant_id": TENANT,
            "provider": ["openai", "meta"],
            "has_risk_assessment": True,
        },
        f"/rest/tenants/{TENANT}/risk_db/models",
        {"provider": "openai,meta", "has_risk_assessment": "true"},
    ),
    _beta_one(
        "snyk.get_risk_db_model",
        {"tenant_id": TENANT, "model_id": OTHER},
        "GET",
        f"/rest/tenants/{TENANT}/risk_db/models/{OTHER}",
    ),
    _beta_one(
        "snyk.create_ai_bom",
        {"org_id": ORG, "target_id": OTHER, "target_version": "main", "enriched": True},
        "POST",
        f"/rest/orgs/{ORG}/ai_boms",
        {
            "data": {
                "type": "ai_bom_scm_bundle",
                "attributes": {"target_id": OTHER, "target_version": "main"},
            }
        },
        {"enriched": "true"},
    ),
    _beta_one(
        "snyk.upload_ai_bom",
        {"org_id": ORG, "repo_name": "acme/api", "upload_revision_id": OTHER},
        "POST",
        f"/rest/orgs/{ORG}/ai_boms/upload",
        {
            "data": {
                "type": "ai_bom_file_upload",
                "attributes": {"upload_revision_id": OTHER, "repo_name": "acme/api"},
            }
        },
    ),
    _beta_one(
        "snyk.get_ai_bom_job",
        {"org_id": ORG, "job_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/ai_bom_jobs/{OTHER}",
    ),
    _beta_one(
        "snyk.get_ai_bom",
        {"org_id": ORG, "ai_bom_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/ai_boms/{OTHER}",
    ),
    _beta_list(
        "snyk.list_cloud_environments",
        {"org_id": ORG, "kind": "aws", "environment_ids": [OTHER, ROLE]},
        f"/rest/orgs/{ORG}/cloud/environments",
        {"kind": "aws", "id": f"{OTHER},{ROLE}"},
    ),
    _beta_one(
        "snyk.create_cloud_environment",
        {
            "org_id": ORG,
            "kind": "aws",
            "name": "prod",
            "options": {"role_arn": "arn:aws:iam::1:role/snyk"},
        },
        "POST",
        f"/rest/orgs/{ORG}/cloud/environments",
        {
            "data": {
                "type": "environment",
                "attributes": {
                    "kind": "aws",
                    "options": {"role_arn": "arn:aws:iam::1:role/snyk"},
                    "name": "prod",
                },
            }
        },
    ),
    _beta_one(
        "snyk.update_cloud_environment",
        {
            "org_id": ORG,
            "environment_id": OTHER,
            "options": {"role_arn": "arn:aws:iam::1:role/snyk2"},
        },
        "PATCH",
        f"/rest/orgs/{ORG}/cloud/environments/{OTHER}",
        {
            "data": {
                "type": "environment",
                "id": OTHER,
                "attributes": {"options": {"role_arn": "arn:aws:iam::1:role/snyk2"}},
            }
        },
    ),
    _beta_none(
        "snyk.delete_cloud_environment",
        {"org_id": ORG, "environment_id": OTHER},
        "DELETE",
        f"/rest/orgs/{ORG}/cloud/environments/{OTHER}",
        {"deleted": True, "environment_id": OTHER},
    ),
    _beta_one(
        "snyk.generate_cloud_permissions",
        {"org_id": ORG, "platform": "aws", "template_type": "tf"},
        "POST",
        f"/rest/orgs/{ORG}/cloud/permissions",
        {
            "data": {
                "type": "permissions",
                "attributes": {"platform": "aws", "type": "tf"},
            }
        },
    ),
    _beta_list(
        "snyk.list_cloud_resources",
        {"org_id": ORG, "platform": "aws", "removed": False},
        f"/rest/orgs/{ORG}/cloud/resources",
        {"platform": "aws", "removed": "false"},
    ),
    _beta_list(
        "snyk.list_cloud_scans", {"org_id": ORG}, f"/rest/orgs/{ORG}/cloud/scans"
    ),
    _beta_one(
        "snyk.create_cloud_scan",
        {"org_id": ORG, "environment_id": OTHER},
        "POST",
        f"/rest/orgs/{ORG}/cloud/scans",
        {
            "data": {
                "type": "scan",
                "attributes": {},
                "relationships": {
                    "environment": {"data": {"id": OTHER, "type": "environment"}}
                },
            }
        },
    ),
    _beta_one(
        "snyk.get_cloud_scan",
        {"org_id": ORG, "scan_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/cloud/scans/{OTHER}",
    ),
    _beta_one(
        "snyk.create_test",
        {
            "org_id": ORG,
            "resources": [
                {"type": "base", "resource": {"type": "snyk_ref", "id": OTHER}}
            ],
            "config": {"monitor": False},
        },
        "POST",
        f"/rest/orgs/{ORG}/tests",
        {
            "data": {
                "type": "tests",
                "attributes": {
                    "resources": [
                        {"type": "base", "resource": {"type": "snyk_ref", "id": OTHER}}
                    ],
                    "config": {"monitor": False},
                },
            }
        },
    ),
    _beta_one(
        "snyk.get_test_job",
        {"org_id": ORG, "job_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/test_jobs/{OTHER}",
    ),
    _beta_one(
        "snyk.get_test",
        {"org_id": ORG, "test_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/tests/{OTHER}",
    ),
    _beta_list(
        "snyk.list_test_findings",
        {"org_id": ORG, "test_id": OTHER, "limit": 50},
        f"/rest/orgs/{ORG}/tests/{OTHER}/findings",
        {"limit": 50},
    ),
    _beta_list(
        "snyk.list_test_component_findings",
        {"org_id": ORG, "test_id": OTHER, "component_id": "pkg/a"},
        f"/rest/orgs/{ORG}/tests/{OTHER}/components/pkg%2Fa/findings",
    ),
    _beta_one(
        "snyk.create_findings_document",
        {"org_id": ORG, "test_id": OTHER, "format": "sarif"},
        "POST",
        f"/rest/orgs/{ORG}/findings/documents",
        {
            "data": {
                "type": "findings_document_requests",
                "attributes": {"test_id": OTHER, "format": "sarif"},
            }
        },
    ),
    _beta_one(
        "snyk.get_findings_document_job",
        {"org_id": ORG, "job_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/document_jobs/{OTHER}",
    ),
    _beta_one(
        "snyk.create_sbom_test",
        {
            "org_id": ORG,
            "sbom": {"bomFormat": "CycloneDX"},
            "format": "cyclonedx1.4+json",
        },
        "POST",
        f"/rest/orgs/{ORG}/sbom_tests",
        {
            "data": {
                "type": "sbom_test",
                "attributes": {
                    "sbom": {"bomFormat": "CycloneDX"},
                    "format": "cyclonedx1.4+json",
                },
            }
        },
    ),
    _beta_one(
        "snyk.get_sbom_test",
        {"org_id": ORG, "job_id": OTHER},
        "GET",
        f"/rest/orgs/{ORG}/sbom_tests/{OTHER}",
    ),
    (
        "snyk.get_sbom_test_results",
        {"org_id": ORG, "job_id": OTHER, "limit": 5},
        {
            "data": {"id": OTHER, "attributes": {"summary": {}}},
            "included": [{"id": ROLE, "type": "vulnerabilities"}],
        },
        "GET",
        f"/rest/orgs/{ORG}/sbom_tests/{OTHER}/results",
        {"version": BETA, "limit": 10},
        None,
        {
            "data": {"id": OTHER, "attributes": {"summary": {}}},
            "included": [{"id": ROLE, "type": "vulnerabilities"}],
            "next_cursor": None,
        },
    ),
    _beta_one(
        "snyk.get_group_asset",
        {"group_id": GROUP, "asset_id": OTHER},
        "GET",
        f"/rest/groups/{GROUP}/assets/{OTHER}",
        version=ASSETS_BETA,
    ),
    _beta_one(
        "snyk.update_group_asset",
        {
            "group_id": GROUP,
            "asset_id": OTHER,
            "asset_type": "repository",
            "class": {"rank": 1},
            "remove_labels": ["old"],
        },
        "PATCH",
        f"/rest/groups/{GROUP}/assets/{OTHER}",
        {
            "data": {
                "type": "repository",
                "id": OTHER,
                "attributes": {"class": {"rank": 1}, "labels": {"remove": ["old"]}},
            }
        },
        version=ASSETS_BETA,
    ),
    _beta_list(
        "snyk.list_group_asset_related_assets",
        {"group_id": GROUP, "asset_id": OTHER, "type": "image"},
        f"/rest/groups/{GROUP}/assets/{OTHER}/relationships/assets",
        {"type": "image"},
        version=ASSETS_BETA,
    ),
    _beta_list(
        "snyk.list_group_asset_projects",
        {"group_id": GROUP, "asset_id": OTHER},
        f"/rest/groups/{GROUP}/assets/{OTHER}/relationships/projects",
        version=ASSETS_BETA,
    ),
    _beta_list(
        "snyk.list_org_repository_aliases",
        {"org_id": ORG, "url": "https://github.com/acme/api"},
        f"/rest/orgs/{ORG}/assets/repository/aliases",
        {"url": "https://github.com/acme/api"},
        version=ASSETS_BETA,
    ),
    _beta_none(
        "snyk.add_org_repository_aliases",
        {"org_id": ORG, "aliases": [{"url": "https://a", "new_url": "https://b"}]},
        "POST",
        f"/rest/orgs/{ORG}/assets/repository/aliases",
        {"count": 1},
        {
            "data": [
                {
                    "type": "asset_aliases",
                    "attributes": {"url": "https://a", "new_url": "https://b"},
                }
            ]
        },
        version=ASSETS_BETA,
    ),
    _beta_none(
        "snyk.remove_org_repository_aliases",
        {
            "org_id": ORG,
            "aliases": [{"id": OTHER, "url": "https://a", "new_url": "https://b"}],
        },
        "DELETE",
        f"/rest/orgs/{ORG}/assets/repository/aliases",
        {"count": 1},
        {
            "data": [
                {
                    "type": "asset_aliases",
                    "attributes": {"url": "https://a", "new_url": "https://b"},
                    "id": OTHER,
                }
            ]
        },
        version=ASSETS_BETA,
    ),
    _beta_list(
        "snyk.list_group_repository_aliases",
        {"group_id": GROUP},
        f"/rest/groups/{GROUP}/assets/repository/aliases",
        version=ASSETS_BETA,
    ),
    _beta_none(
        "snyk.add_group_repository_aliases",
        {"group_id": GROUP, "aliases": [{"url": "https://a", "new_url": "https://b"}]},
        "POST",
        f"/rest/groups/{GROUP}/assets/repository/aliases",
        {"count": 1},
        {
            "data": [
                {
                    "type": "asset_aliases",
                    "attributes": {"url": "https://a", "new_url": "https://b"},
                }
            ]
        },
        version=ASSETS_BETA,
    ),
    _beta_none(
        "snyk.remove_group_repository_aliases",
        {
            "group_id": GROUP,
            "aliases": [{"id": OTHER, "url": "https://a", "new_url": "https://b"}],
        },
        "DELETE",
        f"/rest/groups/{GROUP}/assets/repository/aliases",
        {"count": 1},
        {
            "data": [
                {
                    "type": "asset_aliases",
                    "attributes": {"url": "https://a", "new_url": "https://b"},
                    "id": OTHER,
                }
            ]
        },
        version=ASSETS_BETA,
    ),
    *_inventory_cases("org", ORG),
    *_inventory_cases("group", GROUP),
    *_inventory_cases("tenant", TENANT),
]


def _assert_call(mock_request, method, path, query, body):
    args, kwargs = mock_request.call_args
    assert args[0] == method
    assert args[1] == f"{BASE}{path}"
    if query is None:
        assert "params" not in kwargs
    else:
        assert kwargs["params"] == query
    if body is None:
        assert "json" not in kwargs
    else:
        assert kwargs["json"] == body
    assert kwargs["headers"]["Authorization"] == "token test-token"


class TestRestCoverage:
    @pytest.mark.parametrize(
        "cap,params,response,method,path,query,body,result",
        REST_CASES,
        ids=[c[0] for c in REST_CASES],
    )
    @patch("adapter.requests.Session.request")
    def test_capability(
        self, mock_request, cap, params, response, method, path, query, body, result
    ):
        mock_request.return_value = MockResponse(
            200 if response is not None else 204, response
        )
        out = _make_adapter().execute(cap, params, CREDS)
        _assert_call(mock_request, method, path, query, body)
        assert out == result
        if body is not None:
            _, kwargs = mock_request.call_args
            assert kwargs["headers"]["Content-Type"] == "application/vnd.api+json"


class TestV1Coverage:
    @pytest.mark.parametrize(
        "cap,params,response,method,path,query,body,result",
        V1_CASES,
        ids=[c[0] for c in V1_CASES],
    )
    @patch("adapter.requests.Session.request")
    def test_capability(
        self, mock_request, cap, params, response, method, path, query, body, result
    ):
        mock_request.return_value = MockResponse(
            200 if response is not None else 204, response
        )
        out = _make_adapter().execute(cap, params, CREDS)
        _assert_call(mock_request, method, path, query, body)
        assert out == result
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Accept"] == "application/json"


class TestCoverageIsComplete:
    def test_every_capability_has_a_handler_and_a_test(self):
        from capabilities import CAPABILITIES

        declared = {c["capability_id"] for c in CAPABILITIES}
        adapter = _make_adapter()
        for cap in declared:
            with pytest.raises(Exception) as exc:
                adapter.execute(cap, {}, {})
            assert "unknown capability" not in str(exc.value)
        tested = {c[0] for c in REST_CASES + V1_CASES} | {
            "snyk.list_org_service_accounts",
            "snyk.get_org_service_account",
            "snyk.create_org_service_account",
            "snyk.update_org_service_account",
            "snyk.list_group_service_accounts",
            "snyk.get_group_service_account",
            "snyk.create_group_service_account",
            "snyk.update_group_service_account",
            "snyk.list_org_audit_logs",
            "snyk.list_group_audit_logs",
            "snyk.import_targets",
            "snyk.test_public_package",
            "snyk.list_webhooks",
            "snyk.get_webhook",
            "snyk.create_webhook",
            "snyk.search_group_assets",
        }
        original = {
            "snyk.get_self",
            "snyk.list_orgs",
            "snyk.get_org",
            "snyk.list_projects",
            "snyk.get_project",
            "snyk.delete_project",
            "snyk.list_issues",
            "snyk.get_issue",
            "snyk.list_project_issues",
            "snyk.list_dep_graph",
            "snyk.list_ignores",
            "snyk.add_ignore",
            "snyk.delete_ignore",
            "snyk.list_targets",
        }
        assert declared - original - tested == set()

    def test_enum_sources_resolve(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)


# ------------------------------------------------------- Service accounts --

SA_RECORD = {
    "id": OTHER,
    "type": "service_account",
    "attributes": {
        "name": "ci",
        "auth_type": "api_key",
        "role_id": ROLE,
        "api_key": "live-key",
        "client_secret": "live-secret",
        "access_token": "live-token",
    },
}


class TestServiceAccounts:
    def _assert_scrubbed(self, record):
        assert record["attributes"]["name"] == "ci"
        for field in ("api_key", "client_secret", "access_token"):
            assert field not in record["attributes"]

    @patch("adapter.requests.Session.request")
    def test_list_org_scrubs_credentials(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [SA_RECORD], "links": {}}
        )
        out = _make_adapter().execute(
            "snyk.list_org_service_accounts", {"org_id": ORG}, CREDS
        )
        self._assert_scrubbed(out["data"][0])
        assert out["next_cursor"] is None
        args, _ = mock_request.call_args
        assert args[1] == f"{BASE}/rest/orgs/{ORG}/service_accounts"

    @patch("adapter.requests.Session.request")
    def test_create_org_scrubs_generated_key(self, mock_request):
        mock_request.return_value = MockResponse(201, {"data": SA_RECORD})
        out = _make_adapter().execute(
            "snyk.create_org_service_account",
            {"org_id": ORG, "name": "ci", "role_id": ROLE, "auth_type": "api_key"},
            CREDS,
        )
        self._assert_scrubbed(out["data"])
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {
            "data": {
                "type": "service_account",
                "attributes": {"name": "ci", "role_id": ROLE, "auth_type": "api_key"},
            }
        }

    @pytest.mark.parametrize(
        "cap,params,method,path",
        [
            (
                "snyk.get_org_service_account",
                {"org_id": ORG},
                "GET",
                f"/rest/orgs/{ORG}",
            ),
            (
                "snyk.update_org_service_account",
                {"org_id": ORG, "name": "ci"},
                "PATCH",
                f"/rest/orgs/{ORG}",
            ),
            (
                "snyk.get_group_service_account",
                {"group_id": GROUP},
                "GET",
                f"/rest/groups/{GROUP}",
            ),
            (
                "snyk.update_group_service_account",
                {"group_id": GROUP, "name": "ci"},
                "PATCH",
                f"/rest/groups/{GROUP}",
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_single_record_scrubbed(self, mock_request, cap, params, method, path):
        mock_request.return_value = MockResponse(200, {"data": SA_RECORD})
        out = _make_adapter().execute(
            cap, {**params, "service_account_id": OTHER}, CREDS
        )
        self._assert_scrubbed(out["data"])
        args, kwargs = mock_request.call_args
        assert args[0] == method
        assert args[1] == f"{BASE}{path}/service_accounts/{OTHER}"
        if method == "PATCH":
            assert kwargs["json"]["data"] == {
                "type": "service_account",
                "id": OTHER,
                "attributes": {"name": "ci"},
            }

    @patch("adapter.requests.Session.request")
    def test_group_list_and_create(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": [SA_RECORD]})
        out = _make_adapter().execute(
            "snyk.list_group_service_accounts", {"group_id": GROUP}, CREDS
        )
        self._assert_scrubbed(out["data"][0])
        mock_request.return_value = MockResponse(201, {"data": SA_RECORD})
        out = _make_adapter().execute(
            "snyk.create_group_service_account",
            {
                "group_id": GROUP,
                "name": "ci",
                "role_id": ROLE,
                "auth_type": "oauth_private_key_jwt",
                "jwks_url": "https://example.com/jwks",
            },
            CREDS,
        )
        self._assert_scrubbed(out["data"])
        args, kwargs = mock_request.call_args
        assert args[1] == f"{BASE}/rest/groups/{GROUP}/service_accounts"
        assert (
            kwargs["json"]["data"]["attributes"]["jwks_url"]
            == "https://example.com/jwks"
        )

    def test_create_requires_auth_type(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.create_org_service_account",
                {"org_id": ORG, "name": "ci", "role_id": ROLE},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------------- Audit logs --


class TestAuditLogs:
    @patch("adapter.requests.Session.request")
    def test_org_search_uses_cursor_link(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": {"items": [{"event": "org.project.add"}]},
                "links": {
                    "next": f"/rest/orgs/{ORG}/audit_logs/search?cursor=abc&version=2024-10-15"
                },
            },
        )
        out = _make_adapter().execute(
            "snyk.list_org_audit_logs",
            {
                "org_id": ORG,
                "size": 500,
                "events": ["org.project.add", "org.project.delete"],
                "exclude_events": ["org.user.login"],
                "project_id": PROJ,
            },
            CREDS,
        )
        assert out == {"data": [{"event": "org.project.add"}], "next_cursor": "abc"}
        args, kwargs = mock_request.call_args
        assert args[1] == f"{BASE}/rest/orgs/{ORG}/audit_logs/search"
        assert kwargs["params"]["size"] == 100
        assert kwargs["params"]["events"] == ["org.project.add", "org.project.delete"]
        assert kwargs["params"]["exclude_events"] == ["org.user.login"]
        assert kwargs["params"]["project_id"] == PROJ

    @patch("adapter.requests.Session.request")
    def test_group_search(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": {"items": []}})
        out = _make_adapter().execute(
            "snyk.list_group_audit_logs",
            {"group_id": GROUP, "from": "2026-01-01T00:00:00Z"},
            CREDS,
        )
        assert out == {"data": [], "next_cursor": None}
        args, kwargs = mock_request.call_args
        assert args[1] == f"{BASE}/rest/groups/{GROUP}/audit_logs/search"
        assert kwargs["params"]["from"] == "2026-01-01T00:00:00Z"

    def test_group_rejects_project_filter(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.list_group_audit_logs",
                {"group_id": GROUP, "project_id": PROJ},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --------------------------------------------------------------- Imports --


class TestImportTargets:
    @patch("adapter.requests.Session.request")
    def test_returns_job_id_from_location(self, mock_request):
        location = f"{BASE}/v1/org/{ORG}/integrations/{OTHER}/import/job-42"
        mock_request.return_value = MockResponse(201, headers={"Location": location})
        out = _make_adapter().execute(
            "snyk.import_targets",
            {
                "org_id": ORG,
                "integration_id": OTHER,
                "target": {"owner": "acme", "name": "web", "branch": "main"},
                "files": ["package.json"],
                "exclusion_globs": "test,fixtures",
            },
            CREDS,
        )
        assert out == {"accepted": True, "job_id": "job-42", "location": location}
        args, kwargs = mock_request.call_args
        assert args == ("POST", f"{BASE}/v1/org/{ORG}/integrations/{OTHER}/import")
        assert kwargs["json"] == {
            "target": {"owner": "acme", "name": "web", "branch": "main"},
            "files": [{"path": "package.json"}],
            "exclusionGlobs": "test,fixtures",
        }

    def test_requires_target(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.import_targets", {"org_id": ORG, "integration_id": OTHER}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------------ Package tests --


class TestPublicPackageTest:
    @pytest.mark.parametrize(
        "params,path,query",
        [
            (
                {"ecosystem": "npm", "name": "@scope/pkg", "version": "1.0.0"},
                "/v1/test/npm/%40scope%2Fpkg/1.0.0",
                None,
            ),
            (
                {
                    "ecosystem": "maven",
                    "group": "org.apache",
                    "name": "commons",
                    "version": "1.0",
                    "org_id": ORG,
                    "repository": "https://repo",
                },
                "/v1/test/maven/org.apache/commons/1.0",
                {"org": ORG, "repository": "https://repo"},
            ),
            (
                {
                    "ecosystem": "pip",
                    "name": "django",
                    "version": "3.2",
                    "repository": "x",
                },
                "/v1/test/pip/django/3.2",
                None,
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_builds_path(self, mock_request, params, path, query):
        mock_request.return_value = MockResponse(200, {"ok": True})
        out = _make_adapter().execute("snyk.test_public_package", params, CREDS)
        assert out == {"result": {"ok": True}}
        _assert_call(mock_request, "GET", path, query, None)

    def test_maven_requires_group(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.test_public_package",
                {"ecosystem": "maven", "name": "x", "version": "1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_unknown_ecosystem(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.test_public_package",
                {"ecosystem": "cargo", "name": "x", "version": "1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ---------------------------------------------------------------- Webhooks --


class TestWebhooks:
    @patch("adapter.requests.Session.request")
    def test_list_drops_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "results": [{"id": OTHER, "url": "https://h.io", "secret": "s"}],
                "total": 1,
            },
        )
        out = _make_adapter().execute("snyk.list_webhooks", {"org_id": ORG}, CREDS)
        assert out == {"webhooks": [{"id": OTHER, "url": "https://h.io"}], "total": 1}
        _assert_call(mock_request, "GET", f"/v1/org/{ORG}/webhooks", None, None)

    @patch("adapter.requests.Session.request")
    def test_get_drops_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": OTHER, "url": "https://h.io", "secret": "s"}
        )
        out = _make_adapter().execute(
            "snyk.get_webhook", {"org_id": ORG, "webhook_id": OTHER}, CREDS
        )
        assert out == {"webhook": {"id": OTHER, "url": "https://h.io"}}

    @patch("adapter.requests.Session.request")
    def test_create_sends_secret_but_never_returns_it(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": OTHER, "url": "https://h.io", "secret": "s"}
        )
        out = _make_adapter().execute(
            "snyk.create_webhook",
            {"org_id": ORG, "url": "https://h.io", "secret": "s"},
            CREDS,
        )
        assert out == {"webhook": {"id": OTHER, "url": "https://h.io"}}
        _assert_call(
            mock_request,
            "POST",
            f"/v1/org/{ORG}/webhooks",
            None,
            {"url": "https://h.io", "secret": "s"},
        )

    def test_create_requires_https(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.create_webhook",
                {"org_id": ORG, "url": "http://h.io", "secret": "s"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# -------------------------------------------------------- Input validation --


class TestValidation:
    @pytest.mark.parametrize("bad", ["..", ".", ""])
    def test_rejects_traversal_segments(self, bad):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("snyk.get_org", {"org_id": bad}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_escapes_slashes_in_ids(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": {}})
        _make_adapter().execute("snyk.get_org", {"org_id": "a/../../v1/x"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == f"{BASE}/rest/orgs/a%2F..%2F..%2Fv1%2Fx"

    def test_bulk_delete_caps_list(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.bulk_delete_projects",
                {"org_id": ORG, "project_ids": [PROJ] * 101},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_delete_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.bulk_delete_projects", {"org_id": ORG, "project_ids": []}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_project_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_project", {"org_id": ORG, "project_id": PROJ}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_policy_action_requires_ignore_type(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_policy",
                {"org_id": ORG, "policy_id": OTHER, "reason": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_reporting_requires_orgs(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.get_reporting_latest_project_counts", {"filters": {}}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_reporting_range_requires_dates(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.get_reporting_issue_counts", {"filters": {"orgs": [ORG]}}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_settings_must_be_object(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_org_notification_settings",
                {"org_id": ORG, "settings": {}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_group_iac_rejects_inherit(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_group_iac_settings",
                {"group_id": GROUP, "inherit_from_parent": "group"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_manifest_rejects_unknown_manager(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.test_manifest",
                {"package_manager": "cargo", "target_contents": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ----------------------------------------------------- Extended list filters --


class TestExtendedFilters:
    @patch("adapter.requests.Session.request")
    def test_list_orgs_group_filter(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        _make_adapter().execute(
            "snyk.list_orgs", {"group_id": GROUP, "is_personal": False}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["group_id"] == GROUP
        assert kwargs["params"]["is_personal"] == "false"

    @patch("adapter.requests.Session.request")
    def test_list_projects_target_filter(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        _make_adapter().execute(
            "snyk.list_projects",
            {
                "org_id": ORG,
                "target_id": f"{OTHER}, {ROLE}",
                "lifecycle": ["production", "sandbox"],
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["target_id"] == [OTHER, ROLE]
        assert kwargs["params"]["lifecycle"] == "production,sandbox"

    @patch("adapter.requests.Session.request")
    def test_list_issues_date_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        _make_adapter().execute(
            "snyk.list_issues",
            {"org_id": ORG, "created_after": "2026-01-01T00:00:00Z"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["created_after"] == "2026-01-01T00:00:00Z"

    @patch("adapter.requests.Session.request")
    def test_get_project_meta_flags(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": {"id": PROJ}})
        _make_adapter().execute(
            "snyk.get_project",
            {"org_id": ORG, "project_id": PROJ, "meta.latest_issue_counts": True},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["meta.latest_issue_counts"] == "true"

    @patch("adapter.requests.Session.request")
    def test_list_targets_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        _make_adapter().execute(
            "snyk.list_targets",
            {"org_id": ORG, "exclude_empty": True, "source_types": "github"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["exclude_empty"] == "true"
        assert kwargs["params"]["source_types"] == "github"


# ------------------------------------------- Apps, brokers, rule extensions --


class TestAppSecretsScrubbed:
    APP = {
        "id": OTHER,
        "type": "app",
        "attributes": {"name": "ci-bot", "client_id": ROLE, "client_secret": "live"},
    }

    @patch("adapter.requests.Session.request")
    def test_create_org_app_drops_client_secret(self, mock_request):
        mock_request.return_value = MockResponse(201, {"data": self.APP})
        out = _make_adapter().execute(
            "snyk.create_org_app",
            {
                "org_id": ORG,
                "name": "ci-bot",
                "context": "user",
                "redirect_uris": ["https://example.com/cb"],
                "scopes": ["org.read"],
            },
            CREDS,
        )
        assert out["data"]["attributes"] == {"name": "ci-bot", "client_id": ROLE}

    @patch("adapter.requests.Session.request")
    def test_list_org_apps_drops_client_secret(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": [self.APP]})
        out = _make_adapter().execute("snyk.list_org_apps", {"org_id": ORG}, CREDS)
        assert "client_secret" not in out["data"][0]["attributes"]

    @patch("adapter.requests.Session.request")
    def test_install_group_app_drops_client_secret(self, mock_request):
        mock_request.return_value = MockResponse(201, {"data": self.APP})
        out = _make_adapter().execute(
            "snyk.install_group_app", {"group_id": GROUP, "app_id": OTHER}, CREDS
        )
        assert "client_secret" not in out["data"]["attributes"]

    def test_update_org_app_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_org_app", {"org_id": ORG, "app_id": OTHER}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestBrokerConnectionSecretsScrubbed:
    RECORD = {
        "id": CONN,
        "type": "broker_connection",
        "attributes": {
            "name": "gh",
            "deployment_id": DEPLOY,
            "secrets": {"primary": {"encrypted": "x", "nonce": "n"}},
        },
    }

    @patch("adapter.requests.Session.request")
    def test_get_drops_secrets(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": self.RECORD})
        out = _make_adapter().execute(
            "snyk.get_broker_connection", {**UB_PARAMS, "connection_id": CONN}, CREDS
        )
        assert out["data"]["attributes"] == {"name": "gh", "deployment_id": DEPLOY}

    @patch("adapter.requests.Session.request")
    def test_list_drops_secrets(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": [self.RECORD]})
        out = _make_adapter().execute("snyk.list_broker_connections", UB_PARAMS, CREDS)
        assert "secrets" not in out["data"][0]["attributes"]

    @patch("adapter.requests.Session.request")
    def test_create_drops_secrets(self, mock_request):
        mock_request.return_value = MockResponse(201, {"data": self.RECORD})
        out = _make_adapter().execute(
            "snyk.create_broker_connection",
            {**UB_PARAMS, "name": "gh", "connection_type": "github"},
            CREDS,
        )
        assert "secrets" not in out["data"]["attributes"]


class TestIntegrationBrokerTokenScrubbed:
    @patch("adapter.requests.Session.request")
    def test_update_integration_drops_broker_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": OTHER, "brokerToken": "live"}
        )
        out = _make_adapter().execute(
            "snyk.update_integration",
            {
                "org_id": ORG,
                "integration_id": OTHER,
                "integration_type": "github",
                "integration_credentials": {"token": "ghp"},
            },
            CREDS,
        )
        assert out == {"integration": {"id": OTHER}}

    @patch("adapter.requests.Session.request")
    def test_add_brokered_integration_drops_broker_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": OTHER, "brokerToken": "live"}
        )
        out = _make_adapter().execute(
            "snyk.add_integration",
            {"org_id": ORG, "integration_type": "github", "broker_enabled": True},
            CREDS,
        )
        assert out == {"integration": {"id": OTHER}}
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == f"{BASE}/v1/org/{ORG}/integrations"
        assert kwargs["json"]["broker"] == {"enabled": True}

    def test_add_integration_needs_credentials_or_broker(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.add_integration",
                {"org_id": ORG, "integration_type": "github"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestPageSizeRules:
    @pytest.mark.parametrize(
        "cap,params,path,sent",
        [
            (
                "snyk.list_targets",
                {"org_id": ORG, "limit": 5},
                f"/rest/orgs/{ORG}/targets",
                5,
            ),
            (
                "snyk.list_broker_deployments",
                {"tenant_id": TENANT, "limit": 5},
                f"/rest/tenants/{TENANT}/brokers/deployments",
                5,
            ),
            (
                "snyk.list_org_inventory_assets",
                {"org_id": ORG, "limit": 5},
                f"/rest/orgs/{ORG}/inventory/assets",
                10,
            ),
            (
                "snyk.list_org_inventory_assets",
                {"org_id": ORG, "limit": 15},
                f"/rest/orgs/{ORG}/inventory/assets",
                15,
            ),
            (
                "snyk.list_group_repository_aliases",
                {"group_id": GROUP, "limit": 15},
                f"/rest/groups/{GROUP}/assets/repository/aliases",
                15,
            ),
            (
                "snyk.list_group_memberships",
                {"group_id": GROUP, "limit": 15},
                f"/rest/groups/{GROUP}/memberships",
                20,
            ),
            (
                "snyk.list_package_issues",
                {"org_id": ORG, "purl": "pkg:npm/lodash@4.17.20", "limit": 500},
                f"/rest/orgs/{ORG}/packages/pkg%3Anpm%2Flodash%404.17.20/issues",
                500,
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_limit_matches_endpoint_rule(self, mock_request, cap, params, path, sent):
        mock_request.return_value = MockResponse(200, {"data": []})
        _make_adapter().execute(cap, params, CREDS)
        args, kwargs = mock_request.call_args
        assert args[1] == f"{BASE}{path}"
        assert kwargs["params"]["limit"] == sent

    def test_rest_paging_schema_matches_grid(self):
        from capabilities import CAPABILITIES

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        grid = caps["snyk.list_group_memberships"]["parameter_schema"]["properties"]
        assert grid["limit"]["minimum"] == 10
        assert grid["limit"]["multipleOf"] == 10
        inventory = caps["snyk.list_org_inventory_assets"]["parameter_schema"]
        assert inventory["properties"]["limit"]["minimum"] == 10
        assert "multipleOf" not in inventory["properties"]["limit"]
        brokers = caps["snyk.list_broker_deployments"]["parameter_schema"]
        assert brokers["properties"]["limit"]["minimum"] == 1


class TestProjectNotificationSettings:
    @patch("adapter.requests.Session.request")
    def test_project_level_puts_new_issues_remediations(self, mock_request):
        settings = {"new-issues-remediations": {"enabled": True, "issueType": "vuln"}}
        mock_request.return_value = MockResponse(200, settings)
        out = _make_adapter().execute(
            "snyk.update_user_notification_settings",
            {"org_id": ORG, "project_id": PROJ, "settings": settings},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args == (
            "PUT",
            f"{BASE}/v1/user/me/notification-settings/org/{ORG}/project/{PROJ}",
        )
        assert kwargs["json"] == settings
        assert out == {"settings": settings}

    def test_project_level_rejects_org_only_types(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_user_notification_settings",
                {
                    "org_id": ORG,
                    "project_id": PROJ,
                    "settings": {"weekly-report": {"enabled": False}},
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestExportFilters:
    def test_org_export_rejects_orgs_filter(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.create_org_export",
                {"org_id": ORG, "dataset": "issues", "filters": {"orgs": [ORG]}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_only_group_export_schema_offers_orgs(self):
        from capabilities import CAPABILITIES

        caps = {c["capability_id"]: c for c in CAPABILITIES}

        def filters(cap):
            props = caps[cap]["parameter_schema"]["properties"]
            assert props["url_expiration_seconds"]["maximum"] == 3600
            return props["filters"]["properties"]

        assert "orgs" not in filters("snyk.create_org_export")
        assert "orgs" in filters("snyk.create_group_export")


class TestSchemaMatchesSpec:
    def _props(self, cap):
        from capabilities import CAPABILITIES

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        return caps[cap]["parameter_schema"]["properties"]

    def test_closed_value_sets_are_enums(self):
        projects = self._props("snyk.list_projects")
        assert projects["lifecycle"]["items"]["enum"] == [
            "production",
            "development",
            "sandbox",
        ]
        assert (
            "github"
            in self._props("snyk.list_targets")["source_types"]["items"]["enum"]
        )
        assert self._props("snyk.create_findings_document")["format"]["enum"] == [
            "sarif",
            "cyclonedx",
            "snyk_schema",
        ]
        cloud = self._props("snyk.list_cloud_environments")
        assert "aws" in cloud["kind"]["enum"]
        assert "error" in cloud["status"]["enum"]
        asset_class = self._props("snyk.update_group_asset")["class"]["properties"]
        assert asset_class["display_name"]["enum"] == ["A", "B", "C", "D"]

    def test_reporting_count_filters_match_endpoint(self):
        def fields(cap):
            return set(self._props(cap)["filters"]["properties"])

        project_fields = {"orgs", "languages", "projects"}
        assert fields("snyk.get_reporting_project_counts") == project_fields
        assert fields("snyk.get_reporting_latest_project_counts") == project_fields
        assert fields("snyk.get_reporting_test_counts") == {
            "orgs",
            "projects",
            "isPrivate",
            "issuesPrevented",
        }
        assert "severity" in fields("snyk.get_reporting_issue_counts")

    def test_minimums_match_spec(self):
        policy = self._props("snyk.create_container_import_policy")
        schedule = policy["policy"]["properties"]["schedule_frequency_hours"]
        assert schedule["minimum"] == 2
        search = self._props("snyk.create_org_inventory_search")
        assert search["limit"]["minimum"] == 10


class TestGroupAssetSearch:
    @patch("adapter.requests.Session.request")
    def test_posts_plain_json_without_paging(self, mock_request):
        mock_request.return_value = MockResponse(200, LIST_PAGE)
        query = {"attributes": {"attribute": "type"}}
        out = _make_adapter().execute(
            "snyk.search_group_assets",
            {"group_id": GROUP, "query": query},
            CREDS,
        )
        _assert_call(
            mock_request,
            "POST",
            f"/rest/groups/{GROUP}/assets/search",
            {"version": ASSETS_BETA},
            {"query": query},
        )
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Content-Type"] == "application/json"
        assert out == {"data": LIST_PAGE["data"]}

    @patch("adapter.requests.Session.request")
    def test_empty_query_sends_empty_body(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": []})
        out = _make_adapter().execute(
            "snyk.search_group_assets", {"group_id": GROUP}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {}
        assert out == {"data": []}


class TestRuleExtensionValidation:
    @patch("adapter.requests.Session.request")
    def test_create_sast_copy_from_sends_only_copy(self, mock_request):
        mock_request.return_value = MockResponse(201, ONE)
        _make_adapter().execute(
            "snyk.create_sast_rule_extension",
            {"group_id": GROUP, "copy_from": OTHER},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "data": {"type": "rule_extensions", "attributes": {"copy_from": OTHER}}
        }

    def test_create_sast_requires_signature_without_copy(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.create_sast_rule_extension", {"group_id": GROUP}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_assignments_needs_a_filter(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.delete_rule_extension_assignments", {"group_id": GROUP}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_assignments_caps_batch(self):
        item = {"rule_extension_id": OTHER, "scope_type": "org", "scope_id": ORG}
        with pytest.raises(ExecutionError):
            _make_adapter().execute(
                "snyk.create_rule_extension_assignments",
                {"group_id": GROUP, "assignments": [item] * 101},
                CREDS,
            )

    def test_ecosystem_must_be_known(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.get_org_ecosystem_broker_settings",
                {"org_id": ORG, "ecosystem": "../iac"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_import_policy_requires_name_and_rules(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.create_container_import_policy",
                {"org_id": ORG, "integration_id": OTHER, "policy": {"name": "x"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------------ Beta areas --


class TestBetaValidation:
    def test_ai_bom_needs_a_source(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute("snyk.create_ai_bom", {"org_id": ORG}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_upload_ai_bom_rejects_scm_target(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.upload_ai_bom",
                {"org_id": ORG, "repo_name": "acme/api", "target_id": OTHER},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_group_policy_requires_conditions(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.create_group_policy",
                {
                    "group_id": GROUP,
                    "name": "x",
                    "action_type": "ignore",
                    "action": {"ignore_type": "wont-fix"},
                    "conditions": [],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_inventory_update_needs_a_change(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.update_org_inventory_asset",
                {"org_id": ORG, "asset_id": OTHER, "asset_type": "sboms"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_inventory_bulk_update_caps_batch(self):
        asset = {"asset_id": OTHER, "asset_type": "sboms", "add_labels": ["x"]}
        with pytest.raises(ExecutionError):
            _make_adapter().execute(
                "snyk.update_tenant_inventory_assets",
                {"tenant_id": TENANT, "assets": [asset] * 101},
                CREDS,
            )

    def test_remove_aliases_requires_asset_id(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.remove_org_repository_aliases",
                {
                    "org_id": ORG,
                    "aliases": [{"url": "https://a", "new_url": "https://b"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_inventory_list_keeps_meta_count(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [], "meta": {"count": 7}, "links": {}}
        )
        out = _make_adapter().execute(
            "snyk.list_group_inventory_assets",
            {"group_id": GROUP, "meta_count": "only"},
            CREDS,
        )
        assert out == {"data": [], "next_cursor": None, "meta": {"count": 7}}

    def test_package_name_cannot_traverse(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "snyk.get_package",
                {"org_id": ORG, "ecosystem": "npm", "package_name": ".."},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
