"""Tests for the Neon adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, NeonAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> NeonAdapter:
    adapter = NeonAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "neon-key-test"}


def _last_call(session):
    return session.request.call_args


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_includes_bearer_auth_header(self):
        session = fake_session([FakeResponse(200, json_body={"projects": []})])
        adapter = _adapter_with(session)
        adapter.execute("neon.list_projects", {}, _credentials())
        headers = _last_call(session).kwargs["headers"]
        assert headers["Authorization"] == "Bearer neon-key-test"
        assert headers["Accept"] == "application/json"

    def test_uses_access_token_alias(self):
        session = fake_session([FakeResponse(200, json_body={"projects": []})])
        adapter = _adapter_with(session)
        adapter.execute("neon.list_projects", {}, {"access_token": "alt-token"})
        headers = _last_call(session).kwargs["headers"]
        assert headers["Authorization"] == "Bearer alt-token"

    def test_missing_credentials_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.list_projects", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad key"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.list_projects", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_429_retries_then_succeeds(self):
        session = fake_session(
            [
                FakeResponse(429, headers={"Retry-After": "0"}, json_body={}),
                FakeResponse(200, json_body={"projects": [{"id": "p1"}]}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_projects", {}, _credentials())
        assert out["projects"] == [{"id": "p1"}]
        assert session.request.call_count == 2

    def test_429_exhausts_retries_to_rate_limited(self):
        session = fake_session(
            [FakeResponse(429, headers={"Retry-After": "0"}, json_body={})] * 6
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.list_projects", {}, _credentials())
        assert exc.value.code == RATE_LIMITED

    def test_5xx_retries_then_succeeds(self):
        session = fake_session(
            [
                FakeResponse(503, json_body={}),
                FakeResponse(200, json_body={"projects": []}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_projects", {}, _credentials())
        assert out["projects"] == []
        assert session.request.call_count == 2

    def test_5xx_exhausts_retries_to_upstream_error(self):
        session = fake_session([FakeResponse(500, json_body={})] * 6)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.list_projects", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_path_segments_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"role": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.delete_role",
            {"project_id": "p1", "branch_id": "b1", "role_name": "a/b?c"},
            _credentials(),
        )
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/roles/a%2Fb%3Fc"
        )

    def test_dot_segment_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.get_project", {"project_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_non_json_response_maps_upstream(self):
        session = fake_session([FakeResponse(200, text="<html/>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.list_projects", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


# ---- projects --------------------------------------------------------------


class TestProjects:
    def test_list_projects(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "projects": [{"id": "p1", "name": "alpha"}],
                        "pagination": {"cursor": "next"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_projects",
            {"limit": 50, "search": "al", "recoverable": True},
            _credentials(),
        )
        assert out["projects"][0]["id"] == "p1"
        assert out["pagination"]["cursor"] == "next"
        params = _last_call(session).kwargs["params"]
        assert params["limit"] == 50
        assert params["search"] == "al"
        assert params["recoverable"] is True

    def test_get_project_requires_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.get_project", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_project_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"project": {"id": "p1"}})])
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_project", {"project_id": "p1"}, _credentials())
        assert out["project"]["id"] == "p1"

    def test_create_project_strips_role_passwords(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "project": {"id": "p1"},
                        "branch": {"id": "b1"},
                        "endpoints": [{"id": "e1"}],
                        "databases": [{"name": "neondb"}],
                        "roles": [{"name": "owner", "password": "SECRET"}],
                        "operations": [{"id": "op1"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_project",
            {"project": {"name": "demo"}},
            _credentials(),
        )
        assert out["project"]["id"] == "p1"
        assert out["roles"][0]["name"] == "owner"
        assert "password" not in out["roles"][0]
        assert out["operations"][0]["id"] == "op1"

    def test_delete_project_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"project": {"id": "p1"}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_project",
            {"project_id": "p1"},
            _credentials(),
        )
        assert out["project"]["id"] == "p1"
        assert _last_call(session).args[0] == "DELETE"


# ---- branches --------------------------------------------------------------


class TestBranches:
    def test_list_branches(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "branches": [{"id": "b1", "name": "main"}],
                        "pagination": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_branches",
            {"project_id": "p1", "search": "ma", "sort_by": "name"},
            _credentials(),
        )
        assert out["branches"][0]["id"] == "b1"
        assert _last_call(session).kwargs["params"] == {
            "search": "ma",
            "sort_by": "name",
        }

    def test_get_branch(self):
        session = fake_session([FakeResponse(200, json_body={"branch": {"id": "b1"}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_branch",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["branch"]["id"] == "b1"

    def test_create_branch_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "branch": {"id": "b2"},
                        "endpoints": [{"id": "e1"}],
                        "connection_uris": [{"connection_uri": "postgres://a:b@h/d"}],
                        "operations": [{"id": "op1"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_branch",
            {"project_id": "p1", "branch": {"name": "dev"}},
            _credentials(),
        )
        assert out["branch"]["id"] == "b2"
        assert "connection_uris" not in out
        assert out["operations"][0]["id"] == "op1"

    def test_update_branch(self):
        session = fake_session(
            [FakeResponse(200, json_body={"branch": {"id": "b1", "name": "new"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_branch",
            {"project_id": "p1", "branch_id": "b1", "branch": {"name": "new"}},
            _credentials(),
        )
        assert out["branch"]["name"] == "new"
        assert _last_call(session).args[0] == "PATCH"

    def test_delete_branch_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"branch": {"id": "b1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_branch",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["branch"]["id"] == "b1"

    def test_set_default_branch(self):
        session = fake_session(
            [FakeResponse(200, json_body={"branch": {"id": "b1", "default": True}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.set_default_branch",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["branch"]["default"] is True

    def test_set_branch_protected_requires_bool(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.set_branch_protected",
                {"project_id": "p1", "branch_id": "b1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_branch_protected_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"branch": {"id": "b1", "protected": True}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.set_branch_protected",
            {"project_id": "p1", "branch_id": "b1", "protected": True},
            _credentials(),
        )
        assert out["branch"]["protected"] is True
        body = _last_call(session).kwargs["json"]
        assert body == {"branch": {"protected": True}}

    def test_restore_branch_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"branch": {"id": "b1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.restore_branch",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "source_branch_id": "b0",
                "source_lsn": "0/1A234B0",
            },
            _credentials(),
        )
        assert out["branch"]["id"] == "b1"
        body = _last_call(session).kwargs["json"]
        assert body["source_branch_id"] == "b0"
        assert body["source_lsn"] == "0/1A234B0"


# ---- databases -------------------------------------------------------------


class TestDatabases:
    def test_list_databases(self):
        session = fake_session(
            [FakeResponse(200, json_body={"databases": [{"name": "neondb"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_databases",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["databases"][0]["name"] == "neondb"

    def test_create_database_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_database",
                {"project_id": "p1", "branch_id": "b1", "database": {"name": "x"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_database_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"database": {"name": "app"}, "operations": []},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_database",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "database": {"name": "app", "owner_name": "owner"},
            },
            _credentials(),
        )
        assert out["database"]["name"] == "app"

    def test_delete_database_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"database": {"name": "app"}, "operations": []}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_database",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "database_name": "app",
            },
            _credentials(),
        )
        assert out["database"]["name"] == "app"


# ---- roles -----------------------------------------------------------------


class TestRoles:
    def test_list_roles_scrubs_passwords(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "roles": [{"name": "owner", "password": "SECRET"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_roles",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["roles"][0]["name"] == "owner"
        assert "password" not in out["roles"][0]

    def test_create_role_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_role",
                {"project_id": "p1", "branch_id": "b1", "role": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_role_happy_path_scrubs_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "role": {"name": "app", "password": "SECRET"},
                        "operations": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_role",
            {"project_id": "p1", "branch_id": "b1", "role": {"name": "app"}},
            _credentials(),
        )
        assert out["role"]["name"] == "app"
        assert "password" not in out["role"]

    def test_reveal_role_password_passes_through(self):
        session = fake_session([FakeResponse(200, json_body={"password": "p@ss"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.reveal_role_password",
            {"project_id": "p1", "branch_id": "b1", "role_name": "owner"},
            _credentials(),
        )
        assert out["password"] == "p@ss"

    def test_reset_role_password_scrubs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "role": {"name": "owner", "password": "NEW"},
                        "operations": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.reset_role_password",
            {"project_id": "p1", "branch_id": "b1", "role_name": "owner"},
            _credentials(),
        )
        assert out["role"]["name"] == "owner"
        assert "password" not in out["role"]

    def test_delete_role_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"role": {"name": "owner"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_role",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "role_name": "owner",
            },
            _credentials(),
        )
        assert out["role"]["name"] == "owner"


# ---- endpoints -------------------------------------------------------------


class TestEndpoints:
    def test_list_endpoints(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoints": [{"id": "e1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_endpoints", {"project_id": "p1"}, _credentials()
        )
        assert out["endpoints"][0]["id"] == "e1"

    def test_start_endpoint(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "endpoint": {"id": "e1", "state": "active"},
                        "operations": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.start_endpoint",
            {"project_id": "p1", "endpoint_id": "e1"},
            _credentials(),
        )
        assert out["endpoint"]["state"] == "active"

    def test_suspend_endpoint(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "endpoint": {"id": "e1", "state": "idle"},
                        "operations": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.suspend_endpoint",
            {"project_id": "p1", "endpoint_id": "e1"},
            _credentials(),
        )
        assert out["endpoint"]["state"] == "idle"


# ---- connection URI --------------------------------------------------------


class TestConnectionURI:
    def test_get_connection_uri_passes_through(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "postgres://u:p@h/d"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_connection_uri",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "database_name": "neondb",
                "role_name": "owner",
                "pooled": True,
            },
            _credentials(),
        )
        assert out["uri"] == "postgres://u:p@h/d"
        params = _last_call(session).kwargs["params"]
        assert params["branch_id"] == "b1"
        assert params["database_name"] == "neondb"
        assert params["role_name"] == "owner"
        assert params["pooled"] is True

    def test_get_connection_uri_requires_branch_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.get_connection_uri",
                {"project_id": "p1", "database_name": "neondb", "role_name": "owner"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_connection_uri_accepts_endpoint_on_branch(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"endpoint": {"id": "e1", "branch_id": "b1"}}
                ),
                FakeResponse(200, json_body={"uri": "postgres://u:p@h/d"}),
            ]
        )
        out = _adapter_with(session).execute(
            "neon.get_connection_uri",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "endpoint_id": "e1",
                "database_name": "neondb",
                "role_name": "owner",
            },
            _credentials(),
        )
        assert out["uri"] == "postgres://u:p@h/d"
        assert _last_call(session).kwargs["params"]["endpoint_id"] == "e1"

    def test_get_connection_uri_rejects_endpoint_on_other_branch(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoint": {"id": "e2", "branch_id": "b2"}})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "neon.get_connection_uri",
                {
                    "project_id": "p1",
                    "branch_id": "b1",
                    "endpoint_id": "e2",
                    "database_name": "neondb",
                    "role_name": "owner",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1


# ---- operations ------------------------------------------------------------


class TestOperations:
    def test_list_operations(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "operations": [{"id": "op1"}],
                        "pagination": {"cursor": "c2"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_operations", {"project_id": "p1"}, _credentials()
        )
        assert out["operations"][0]["id"] == "op1"
        assert out["pagination"]["cursor"] == "c2"

    def test_get_operation(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"operation": {"id": "op1", "status": "finished"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_operation",
            {"project_id": "p1", "operation_id": "op1"},
            _credentials(),
        )
        assert out["operation"]["status"] == "finished"


# ---- identity --------------------------------------------------------------


class TestIdentity:
    def test_get_current_user_scrubs_auth_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "email": "u@example.com",
                        "auth_accounts": [
                            {"provider": "github", "access_token": "gh_x"}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_current_user", {}, _credentials())
        assert out["user"]["email"] == "u@example.com"
        assert "auth_accounts" not in out["user"]


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_issues_one_users_me_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u1", "email": "u@example.com"})]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["verified_capability_id"] == "neon.get_current_user"
        assert out["error_code"] == ""
        assert session.request.call_count == 1
        method, url = _last_call(session).args
        assert method == "GET"
        assert url == f"{API_BASE}/users/me"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad"})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_missing_credentials_fails_without_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify({})
        assert out["verified"] is False
        assert out["error_code"] == UPSTREAM_ERROR
        assert session.request.call_count == 0

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "neon.get_current_user"
        )
        assert not cap.get("destructive", False)


# ---- auth details, regions, api keys --------------------------------------


class TestAccount:
    def test_get_auth_details_drops_auth_data(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "account_id": "a1",
                        "auth_method": "api_key_user",
                        "auth_data": "opaque",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_auth_details", {}, _credentials())
        assert out["auth"] == {"account_id": "a1", "auth_method": "api_key_user"}
        assert _last_call(session).args == ("GET", f"{API_BASE}/auth")

    def test_list_user_organizations(self):
        session = fake_session(
            [FakeResponse(200, json_body={"organizations": [{"id": "org-1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_user_organizations", {}, _credentials())
        assert out["organizations"][0]["id"] == "org-1"
        assert _last_call(session).args[1] == f"{API_BASE}/users/me/organizations"

    def test_list_regions_passes_org_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"regions": [{"region_id": "aws-us-east-2"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_regions", {"org_id": "org-1"}, _credentials())
        assert out["regions"][0]["region_id"] == "aws-us-east-2"
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/regions")
        assert call.kwargs["params"] == {"org_id": "org-1"}

    def test_list_api_keys_wraps_array(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1, "name": "ci"}])])
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_api_keys", {}, _credentials())
        assert out["api_keys"] == [{"id": 1, "name": "ci"}]
        assert _last_call(session).args[1] == f"{API_BASE}/api_keys"

    def test_revoke_api_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "revoked": True})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.revoke_api_key", {"key_id": 7}, _credentials())
        assert out["api_key"]["revoked"] is True
        assert _last_call(session).args == ("DELETE", f"{API_BASE}/api_keys/7")


# ---- project settings, access, jwks, transfer, vpc -------------------------


class TestProjectManagement:
    def test_count_projects(self):
        session = fake_session([FakeResponse(200, json_body={"count": 3})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.count_projects", {"org_id": "org-1"}, _credentials()
        )
        assert out["count"] == 3
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/projects/count")
        assert call.kwargs["params"] == {"org_id": "org-1"}

    def test_list_shared_projects(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "projects": [{"id": "p9"}],
                        "pagination": {"cursor": "c"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_shared_projects", {"limit": 5}, _credentials())
        assert out["projects"][0]["id"] == "p9"
        assert out["pagination"]["cursor"] == "c"
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/projects/shared"
        assert call.kwargs["params"] == {"limit": 5}

    def test_update_project(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "project": {"id": "p1", "name": "new"},
                        "operations": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_project",
            {"project_id": "p1", "project": {"name": "new"}},
            _credentials(),
        )
        assert out["project"]["name"] == "new"
        call = _last_call(session)
        assert call.args == ("PATCH", f"{API_BASE}/projects/p1")
        assert call.kwargs["json"] == {"project": {"name": "new"}}

    def test_update_project_requires_object(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.update_project",
                {"project_id": "p1", "project": "nope"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_recover_project(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"project": {"id": "p1"}, "branches": [{"id": "b1"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.recover_project", {"project_id": "p1"}, _credentials()
        )
        assert out["branches"][0]["id"] == "b1"
        assert _last_call(session).args == ("POST", f"{API_BASE}/projects/p1/recover")

    def test_list_project_permissions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"project_permissions": [{"id": "perm1"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_project_permissions", {"project_id": "p1"}, _credentials()
        )
        assert out["project_permissions"][0]["id"] == "perm1"
        assert _last_call(session).args[1] == f"{API_BASE}/projects/p1/permissions"

    def test_grant_project_permission(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "perm1", "granted_to_email": "a@b.c"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.grant_project_permission",
            {"project_id": "p1", "email": "a@b.c"},
            _credentials(),
        )
        assert out["permission"]["id"] == "perm1"
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/permissions")
        assert call.kwargs["json"] == {"email": "a@b.c"}

    def test_revoke_project_permission(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "perm1", "revoked_at": "t"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.revoke_project_permission",
            {"project_id": "p1", "permission_id": "perm1"},
            _credentials(),
        )
        assert out["permission"]["revoked_at"] == "t"
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/projects/p1/permissions/perm1",
        )

    def test_list_project_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "project_members": [{"member_id": "m1"}],
                        "pagination": {"next": "x"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_project_members",
            {"project_id": "p1", "limit": 10},
            _credentials(),
        )
        assert out["project_members"][0]["member_id"] == "m1"
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/projects/p1/members"
        assert call.kwargs["params"] == {"limit": 10}

    def test_set_project_member_role(self):
        session = fake_session(
            [FakeResponse(200, json_body={"member_id": "m1", "project_role": "editor"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.set_project_member_role",
            {"project_id": "p1", "member_id": "m1", "role": "editor"},
            _credentials(),
        )
        assert out["project_member"]["project_role"] == "editor"
        call = _last_call(session)
        assert call.args == ("PUT", f"{API_BASE}/projects/p1/members/m1/role")
        assert call.kwargs["json"] == {"role": "editor"}
        assert call.kwargs["params"] == {}

    def test_remove_project_member_role(self):
        session = fake_session([FakeResponse(200, json_body={"member_id": "m1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.remove_project_member_role",
            {"project_id": "p1", "member_id": "m1", "confirm_self_lockout": True},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("DELETE", f"{API_BASE}/projects/p1/members/m1/role")
        assert call.kwargs["params"] == {"confirm_self_lockout": True}

    def test_get_project_advisors(self):
        session = fake_session(
            [FakeResponse(200, json_body={"issues": [{"name": "rls_disabled"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_project_advisors",
            {"project_id": "p1", "category": "SECURITY", "min_severity": "WARN"},
            _credentials(),
        )
        assert out["issues"][0]["name"] == "rls_disabled"
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/projects/p1/advisors"
        assert call.kwargs["params"] == {"category": "SECURITY", "min_severity": "WARN"}

    def test_list_preload_libraries(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"libraries": [{"library_name": "timescaledb"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_preload_libraries", {"project_id": "p1"}, _credentials()
        )
        assert out["libraries"][0]["library_name"] == "timescaledb"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/available_preload_libraries"
        )

    def test_list_jwks(self):
        session = fake_session([FakeResponse(200, json_body={"jwks": [{"id": "j1"}]})])
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_jwks", {"project_id": "p1"}, _credentials())
        assert out["jwks"][0]["id"] == "j1"
        assert _last_call(session).args[1] == f"{API_BASE}/projects/p1/jwks"

    def test_add_jwks(self):
        session = fake_session(
            [FakeResponse(201, json_body={"jwks": {"id": "j1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.add_jwks",
            {
                "project_id": "p1",
                "jwks_url": "https://auth.example.com/.well-known/jwks.json",
                "provider_name": "Clerk",
                "role_names": ["authenticated"],
            },
            _credentials(),
        )
        assert out["jwks"]["id"] == "j1"
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/jwks")
        assert call.kwargs["json"] == {
            "jwks_url": "https://auth.example.com/.well-known/jwks.json",
            "provider_name": "Clerk",
            "role_names": ["authenticated"],
        }

    def test_add_jwks_requires_url(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.add_jwks",
                {"project_id": "p1", "provider_name": "Clerk"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_jwks(self):
        session = fake_session([FakeResponse(200, json_body={"id": "j1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_jwks", {"project_id": "p1", "jwks_id": "j1"}, _credentials()
        )
        assert out["jwks"]["id"] == "j1"
        assert _last_call(session).args == ("DELETE", f"{API_BASE}/projects/p1/jwks/j1")

    def test_create_project_transfer_request(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "tr1", "project_id": "p1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_project_transfer_request",
            {"project_id": "p1", "ttl_seconds": 3600},
            _credentials(),
        )
        assert out["transfer_request"]["id"] == "tr1"
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/transfer_requests")
        assert call.kwargs["json"] == {"ttl_seconds": 3600}

    def test_accept_project_transfer_request(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.accept_project_transfer_request",
            {"project_id": "p1", "request_id": "tr1", "org_id": "org-2"},
            _credentials(),
        )
        assert out == {"accepted": True}
        call = _last_call(session)
        assert call.args == ("PUT", f"{API_BASE}/projects/p1/transfer_requests/tr1")
        assert call.kwargs["json"] == {"org_id": "org-2"}

    def test_list_project_vpc_endpoints(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"endpoints": [{"vpc_endpoint_id": "vpce-1"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_project_vpc_endpoints", {"project_id": "p1"}, _credentials()
        )
        assert out["vpc_endpoints"][0]["vpc_endpoint_id"] == "vpce-1"
        assert _last_call(session).args[1] == f"{API_BASE}/projects/p1/vpc_endpoints"

    def test_set_project_vpc_endpoint(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.set_project_vpc_endpoint",
            {"project_id": "p1", "vpc_endpoint_id": "vpce-1", "label": "prod"},
            _credentials(),
        )
        assert out == {"vpc_endpoint_id": "vpce-1", "label": "prod"}
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/vpc_endpoints/vpce-1")
        assert call.kwargs["json"] == {"label": "prod"}

    def test_delete_project_vpc_endpoint(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_project_vpc_endpoint",
            {"project_id": "p1", "vpc_endpoint_id": "vpce-1"},
            _credentials(),
        )
        assert out["deleted"] is True
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/projects/p1/vpc_endpoints/vpce-1",
        )


# ---- branch inspection, database/role detail, anonymization ----------------


class TestBranchDetails:
    def test_count_branches(self):
        session = fake_session([FakeResponse(200, json_body={"count": 4})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.count_branches", {"project_id": "p1", "search": "dev"}, _credentials()
        )
        assert out["count"] == 4
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/projects/p1/branches/count")
        assert call.kwargs["params"] == {"search": "dev"}

    def test_get_branch_schema(self):
        session = fake_session(
            [FakeResponse(200, json_body={"sql": "CREATE TABLE t ();"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_branch_schema",
            {"project_id": "p1", "branch_id": "b1", "db_name": "neondb", "lsn": "0/1"},
            _credentials(),
        )
        assert out == {"sql": "CREATE TABLE t ();"}
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/projects/p1/branches/b1/schema"
        assert call.kwargs["params"] == {"db_name": "neondb", "lsn": "0/1"}

    def test_get_branch_schema_requires_db_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.get_branch_schema",
                {"project_id": "p1", "branch_id": "b1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_compare_branch_schema(self):
        session = fake_session([FakeResponse(200, json_body={"diff": "+ col"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.compare_branch_schema",
            {
                "project_id": "p1",
                "branch_id": "b2",
                "db_name": "neondb",
                "base_branch_id": "b1",
            },
            _credentials(),
        )
        assert out["diff"] == "+ col"
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/projects/p1/branches/b2/compare_schema"
        assert call.kwargs["params"] == {"db_name": "neondb", "base_branch_id": "b1"}

    def test_list_branch_endpoints(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoints": [{"id": "e1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_branch_endpoints",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["endpoints"][0]["id"] == "e1"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/endpoints"
        )

    def test_finalize_branch_restore(self):
        session = fake_session(
            [FakeResponse(200, json_body={"operations": [{"id": "op1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.finalize_branch_restore",
            {"project_id": "p1", "branch_id": "b9", "name": "old-main"},
            _credentials(),
        )
        assert out["operations"][0]["id"] == "op1"
        call = _last_call(session)
        assert call.args == (
            "POST",
            f"{API_BASE}/projects/p1/branches/b9/finalize_restore",
        )
        assert call.kwargs["json"] == {"name": "old-main"}

    def test_get_branch_storage(self):
        session = fake_session(
            [FakeResponse(200, json_body={"enabled": True, "region": "us-east-2"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_branch_storage",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["storage"]["enabled"] is True
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/storage"
        )

    def test_get_database(self):
        session = fake_session(
            [FakeResponse(200, json_body={"database": {"name": "app"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_database",
            {"project_id": "p1", "branch_id": "b1", "database_name": "app"},
            _credentials(),
        )
        assert out["database"]["name"] == "app"
        assert _last_call(session).args == (
            "GET",
            f"{API_BASE}/projects/p1/branches/b1/databases/app",
        )

    def test_update_database(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"database": {"name": "app2"}, "operations": []}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_database",
            {
                "project_id": "p1",
                "branch_id": "b1",
                "database_name": "app",
                "database": {"name": "app2"},
            },
            _credentials(),
        )
        assert out["database"]["name"] == "app2"
        call = _last_call(session)
        assert call.args == (
            "PATCH",
            f"{API_BASE}/projects/p1/branches/b1/databases/app",
        )
        assert call.kwargs["json"] == {"database": {"name": "app2"}}

    def test_get_role_scrubs_password(self):
        session = fake_session(
            [FakeResponse(200, json_body={"role": {"name": "app", "password": "S"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_role",
            {"project_id": "p1", "branch_id": "b1", "role_name": "app"},
            _credentials(),
        )
        assert out["role"] == {"name": "app"}
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/roles/app"
        )

    def test_create_anonymized_branch_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "branch": {"id": "b5"},
                        "roles": [{"name": "owner", "password": "S"}],
                        "connection_uris": [{"connection_uri": "postgres://o:S@h/d"}],
                        "operations": [{"id": "op1"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        rules = [
            {
                "database_name": "neondb",
                "schema_name": "public",
                "table_name": "users",
                "column_name": "email",
                "masking_function": "anon.fake_email()",
            }
        ]
        out = adapter.execute(
            "neon.create_anonymized_branch",
            {"project_id": "p1", "masking_rules": rules, "start_anonymization": True},
            _credentials(),
        )
        assert out["branch"]["id"] == "b5"
        assert out["roles"] == [{"name": "owner"}]
        assert "connection_uris" not in out
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/branch_anonymized")
        assert call.kwargs["json"] == {
            "masking_rules": rules,
            "start_anonymization": True,
        }

    def test_start_anonymization(self):
        session = fake_session([FakeResponse(200, json_body={"state": "running"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.start_anonymization",
            {"project_id": "p1", "branch_id": "b5"},
            _credentials(),
        )
        assert out["status"]["state"] == "running"
        assert _last_call(session).args == (
            "POST",
            f"{API_BASE}/projects/p1/branches/b5/anonymize",
        )

    def test_get_anonymization_status(self):
        session = fake_session([FakeResponse(200, json_body={"state": "done"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_anonymization_status",
            {"project_id": "p1", "branch_id": "b5"},
            _credentials(),
        )
        assert out["status"]["state"] == "done"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b5/anonymized_status"
        )

    def test_get_masking_rules(self):
        session = fake_session(
            [FakeResponse(200, json_body={"masking_rules": [{"column_name": "email"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_masking_rules",
            {"project_id": "p1", "branch_id": "b5"},
            _credentials(),
        )
        assert out["masking_rules"][0]["column_name"] == "email"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b5/masking_rules"
        )

    def test_update_masking_rules(self):
        rules = [
            {
                "database_name": "neondb",
                "schema_name": "public",
                "table_name": "users",
                "column_name": "email",
            }
        ]
        session = fake_session([FakeResponse(200, json_body={"masking_rules": rules})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_masking_rules",
            {"project_id": "p1", "branch_id": "b5", "masking_rules": rules},
            _credentials(),
        )
        assert out["masking_rules"] == rules
        call = _last_call(session)
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"masking_rules": rules}

    def test_update_masking_rules_requires_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.update_masking_rules",
                {"project_id": "p1", "branch_id": "b5"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- endpoint lifecycle ----------------------------------------------------


class TestEndpointLifecycle:
    def test_get_endpoint(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoint": {"id": "e1", "host": "h"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_endpoint",
            {"project_id": "p1", "endpoint_id": "e1"},
            _credentials(),
        )
        assert out["endpoint"]["host"] == "h"
        assert _last_call(session).args == (
            "GET",
            f"{API_BASE}/projects/p1/endpoints/e1",
        )

    def test_create_endpoint(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"endpoint": {"id": "e2"}, "operations": [{"id": "op"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        endpoint = {
            "branch_id": "b1",
            "type": "read_only",
            "autoscaling_limit_max_cu": 1,
        }
        out = adapter.execute(
            "neon.create_endpoint",
            {"project_id": "p1", "endpoint": endpoint},
            _credentials(),
        )
        assert out["endpoint"]["id"] == "e2"
        assert out["operations"][0]["id"] == "op"
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/endpoints")
        assert call.kwargs["json"] == {"endpoint": endpoint}

    def test_create_endpoint_requires_branch_and_type(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_endpoint",
                {"project_id": "p1", "endpoint": {"branch_id": "b1"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_endpoint(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoint": {"id": "e1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.update_endpoint",
            {
                "project_id": "p1",
                "endpoint_id": "e1",
                "endpoint": {"suspend_timeout_seconds": 300},
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("PATCH", f"{API_BASE}/projects/p1/endpoints/e1")
        assert call.kwargs["json"] == {"endpoint": {"suspend_timeout_seconds": 300}}

    def test_delete_endpoint(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoint": {"id": "e1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_endpoint",
            {"project_id": "p1", "endpoint_id": "e1"},
            _credentials(),
        )
        assert out["endpoint"]["id"] == "e1"
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/projects/p1/endpoints/e1",
        )

    def test_restart_endpoint(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoint": {"id": "e1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.restart_endpoint",
            {"project_id": "p1", "endpoint_id": "e1"},
            _credentials(),
        )
        assert _last_call(session).args == (
            "POST",
            f"{API_BASE}/projects/p1/endpoints/e1/restart",
        )


# ---- snapshots -------------------------------------------------------------


class TestSnapshots:
    def test_list_snapshots(self):
        session = fake_session(
            [FakeResponse(200, json_body={"snapshots": [{"id": "s1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_snapshots", {"project_id": "p1"}, _credentials()
        )
        assert out["snapshots"][0]["id"] == "s1"
        assert _last_call(session).args[1] == f"{API_BASE}/projects/p1/snapshots"

    def test_create_snapshot_sends_query(self):
        session = fake_session(
            [FakeResponse(200, json_body={"snapshot": {"id": "s1"}, "operations": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_snapshot",
            {"project_id": "p1", "branch_id": "b1", "name": "pre-migrate"},
            _credentials(),
        )
        assert out["snapshot"]["id"] == "s1"
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/projects/p1/branches/b1/snapshot")
        assert call.kwargs["params"] == {"name": "pre-migrate"}

    def test_create_snapshot_rejects_lsn_and_timestamp(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_snapshot",
                {
                    "project_id": "p1",
                    "branch_id": "b1",
                    "lsn": "0/1",
                    "timestamp": "2026-01-01T00:00:00Z",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_snapshot(self):
        session = fake_session(
            [FakeResponse(200, json_body={"snapshot": {"id": "s1", "name": "x"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_snapshot",
            {"project_id": "p1", "snapshot_id": "s1", "name": "x"},
            _credentials(),
        )
        assert out["snapshot"]["name"] == "x"
        call = _last_call(session)
        assert call.args == ("PATCH", f"{API_BASE}/projects/p1/snapshots/s1")
        assert call.kwargs["json"] == {"snapshot": {"name": "x"}}

    def test_update_snapshot_requires_a_field(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.update_snapshot",
                {"project_id": "p1", "snapshot_id": "s1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_snapshot(self):
        session = fake_session(
            [FakeResponse(202, json_body={"operations": [{"id": "op1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_snapshot",
            {"project_id": "p1", "snapshot_id": "s1"},
            _credentials(),
        )
        assert out["operations"][0]["id"] == "op1"
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/projects/p1/snapshots/s1",
        )

    def test_restore_snapshot(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "branch": {"id": "b7"},
                        "endpoints": [],
                        "operations": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.restore_snapshot",
            {
                "project_id": "p1",
                "snapshot_id": "s1",
                "target_branch_id": "b1",
                "finalize_restore": True,
            },
            _credentials(),
        )
        assert out["branch"]["id"] == "b7"
        call = _last_call(session)
        assert call.args == (
            "POST",
            f"{API_BASE}/projects/p1/snapshots/s1/restore",
        )
        assert call.kwargs["json"] == {
            "target_branch_id": "b1",
            "finalize_restore": True,
        }

    def test_get_backup_schedule(self):
        session = fake_session(
            [FakeResponse(200, json_body={"schedule": [{"frequency": "daily"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_backup_schedule",
            {"project_id": "p1", "branch_id": "b1"},
            _credentials(),
        )
        assert out["schedule"][0]["frequency"] == "daily"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/backup_schedule"
        )

    def test_set_backup_schedule(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        schedule = [{"frequency": "daily", "hour": 3}]
        out = adapter.execute(
            "neon.set_backup_schedule",
            {"project_id": "p1", "branch_id": "b1", "schedule": schedule},
            _credentials(),
        )
        assert out["schedule"] == schedule
        call = _last_call(session)
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"schedule": schedule}

    def test_set_backup_schedule_requires_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.set_backup_schedule",
                {"project_id": "p1", "branch_id": "b1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- organizations ---------------------------------------------------------


class TestOrganizations:
    def test_get_organization(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "org-1", "plan": "scale"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_organization", {"org_id": "org-1"}, _credentials()
        )
        assert out["organization"]["plan"] == "scale"
        assert _last_call(session).args == ("GET", f"{API_BASE}/organizations/org-1")

    def test_list_org_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "members": [
                            {"member": {"id": "m1"}, "user": {"email": "a@b.c"}}
                        ],
                        "pagination": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_org_members",
            {"org_id": "org-1", "sort_by": "email"},
            _credentials(),
        )
        assert out["members"][0]["member"]["id"] == "m1"
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/organizations/org-1/members"
        assert call.kwargs["params"] == {"sort_by": "email"}

    def test_get_org_member(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "role": "admin"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_org_member",
            {"org_id": "org-1", "member_id": "m1"},
            _credentials(),
        )
        assert out["member"]["role"] == "admin"
        assert (
            _last_call(session).args[1] == f"{API_BASE}/organizations/org-1/members/m1"
        )

    def test_update_org_member(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "role": "member"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.update_org_member",
            {"org_id": "org-1", "member_id": "m1", "role": "member"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("PATCH", f"{API_BASE}/organizations/org-1/members/m1")
        assert call.kwargs["json"] == {"role": "member"}

    def test_remove_org_member(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.remove_org_member",
            {"org_id": "org-1", "member_id": "m1"},
            _credentials(),
        )
        assert out == {"member_id": "m1", "removed": True}
        assert _last_call(session).args[0] == "DELETE"

    def test_list_org_invitations(self):
        session = fake_session(
            [FakeResponse(200, json_body={"invitations": [{"email": "x@y.z"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_org_invitations", {"org_id": "org-1"}, _credentials()
        )
        assert out["invitations"][0]["email"] == "x@y.z"
        assert (
            _last_call(session).args[1] == f"{API_BASE}/organizations/org-1/invitations"
        )

    def test_create_org_invitations(self):
        invites = [{"email": "x@y.z", "role": "member"}]
        session = fake_session([FakeResponse(200, json_body={"invitations": invites})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_org_invitations",
            {"org_id": "org-1", "invitations": invites},
            _credentials(),
        )
        assert out["invitations"] == invites
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/organizations/org-1/invitations")
        assert call.kwargs["json"] == {"invitations": invites}

    def test_create_org_invitations_requires_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_org_invitations",
                {"org_id": "org-1", "invitations": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_org_api_keys(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 3, "name": "ci"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_org_api_keys", {"org_id": "org-1"}, _credentials()
        )
        assert out["api_keys"][0]["id"] == 3
        assert _last_call(session).args[1] == f"{API_BASE}/organizations/org-1/api_keys"

    def test_revoke_org_api_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 3, "revoked": True})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.revoke_org_api_key", {"org_id": "org-1", "key_id": 3}, _credentials()
        )
        assert out["api_key"]["revoked"] is True
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/organizations/org-1/api_keys/3",
        )

    def test_get_spending_limit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"spending_limit_cents": 500})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_spending_limit", {"org_id": "org-1"}, _credentials()
        )
        assert out["spending_limit_cents"] == 500
        assert _last_call(session).args[1] == (
            f"{API_BASE}/organizations/org-1/billing/spending_limit"
        )

    def test_set_spending_limit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"spending_limit_cents": 900})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.set_spending_limit",
            {"org_id": "org-1", "spending_limit_cents": 900},
            _credentials(),
        )
        assert out["spending_limit_cents"] == 900
        call = _last_call(session)
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"spending_limit_cents": 900}

    @pytest.mark.parametrize("cents", [-1, 0])
    def test_set_spending_limit_rejects_non_positive(self, cents):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.set_spending_limit",
                {"org_id": "org-1", "spending_limit_cents": cents},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "delete_spending_limit" in exc.value.message
        assert session.request.call_count == 0

    def test_delete_spending_limit(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_spending_limit", {"org_id": "org-1"}, _credentials()
        )
        assert out == {"removed": True}
        assert _last_call(session).args[0] == "DELETE"

    def test_transfer_projects(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.transfer_projects",
            {
                "source_org_id": "org-1",
                "destination_org_id": "org-2",
                "project_ids": ["p1", "p2"],
            },
            _credentials(),
        )
        assert out["transferred"] is True
        call = _last_call(session)
        assert call.args == (
            "POST",
            f"{API_BASE}/organizations/org-1/projects/transfer",
        )
        assert call.kwargs["json"] == {
            "destination_org_id": "org-2",
            "project_ids": ["p1", "p2"],
        }

    def test_list_org_vpc_endpoints_all_regions(self):
        session = fake_session(
            [FakeResponse(200, json_body={"endpoints": [{"vpc_endpoint_id": "v1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_org_vpc_endpoints", {"org_id": "org-1"}, _credentials()
        )
        assert out["vpc_endpoints"][0]["vpc_endpoint_id"] == "v1"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/organizations/org-1/vpc/vpc_endpoints"
        )

    def test_list_org_vpc_endpoints_one_region(self):
        session = fake_session([FakeResponse(200, json_body={"endpoints": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.list_org_vpc_endpoints",
            {"org_id": "org-1", "region_id": "aws-us-east-2"},
            _credentials(),
        )
        assert _last_call(session).args[1] == (
            f"{API_BASE}/organizations/org-1/vpc/region/aws-us-east-2/vpc_endpoints"
        )

    def test_get_org_vpc_endpoint(self):
        session = fake_session([FakeResponse(200, json_body={"state": "accepted"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_org_vpc_endpoint",
            {"org_id": "org-1", "region_id": "aws-us-east-2", "vpc_endpoint_id": "v1"},
            _credentials(),
        )
        assert out["vpc_endpoint"]["state"] == "accepted"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/organizations/org-1/vpc/region/aws-us-east-2/vpc_endpoints/v1"
        )

    def test_set_org_vpc_endpoint(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.set_org_vpc_endpoint",
            {
                "org_id": "org-1",
                "region_id": "aws-us-east-2",
                "vpc_endpoint_id": "v1",
                "label": "prod",
            },
            _credentials(),
        )
        assert out == {"vpc_endpoint_id": "v1", "label": "prod"}
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"label": "prod"}

    def test_delete_org_vpc_endpoint(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_org_vpc_endpoint",
            {"org_id": "org-1", "region_id": "aws-us-east-2", "vpc_endpoint_id": "v1"},
            _credentials(),
        )
        assert out["deleted"] is True
        assert _last_call(session).args[0] == "DELETE"

    def test_org_vpc_endpoint_requires_region(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.get_org_vpc_endpoint",
                {"org_id": "org-1", "vpc_endpoint_id": "v1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- consumption -----------------------------------------------------------


class TestConsumption:
    def test_get_project_consumption_joins_lists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "projects": [{"project_id": "p1"}],
                        "pagination": {"cursor": "n"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_project_consumption",
            {
                "from": "2026-10-01T00:00:00Z",
                "to": "2026-10-28T00:00:00Z",
                "granularity": "daily",
                "org_id": "org-1",
                "metrics": ["compute_unit_seconds", "root_branch_bytes_month"],
                "project_ids": ["p1", "p2"],
            },
            _credentials(),
        )
        assert out["projects"][0]["project_id"] == "p1"
        assert out["pagination"]["cursor"] == "n"
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/consumption_history/v2/projects")
        assert call.kwargs["params"] == {
            "from": "2026-10-01T00:00:00Z",
            "to": "2026-10-28T00:00:00Z",
            "granularity": "daily",
            "org_id": "org-1",
            "metrics": "compute_unit_seconds,root_branch_bytes_month",
            "project_ids": "p1,p2",
        }

    def test_get_project_consumption_requires_metrics(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.get_project_consumption",
                {
                    "from": "2026-10-01T00:00:00Z",
                    "to": "2026-10-28T00:00:00Z",
                    "granularity": "daily",
                    "org_id": "org-1",
                    "metrics": [],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_branch_consumption(self):
        session = fake_session(
            [FakeResponse(200, json_body={"branches": [{"branch_id": "b1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_branch_consumption",
            {
                "from": "2026-10-27T00:00:00Z",
                "to": "2026-10-28T00:00:00Z",
                "granularity": "hourly",
                "org_id": "org-1",
                "metrics": ["compute_unit_seconds"],
                "project_ids": ["p1"],
                "limit": 50,
            },
            _credentials(),
        )
        assert out["branches"][0]["branch_id"] == "b1"
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/consumption_history/v2/branches"
        assert call.kwargs["params"]["project_ids"] == "p1"
        assert call.kwargs["params"]["limit"] == 50

    def test_get_branch_consumption_requires_project_ids(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.get_branch_consumption",
                {
                    "from": "2026-10-27T00:00:00Z",
                    "to": "2026-10-28T00:00:00Z",
                    "granularity": "hourly",
                    "org_id": "org-1",
                    "metrics": ["compute_unit_seconds"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_legacy_project_consumption(self):
        session = fake_session([FakeResponse(200, json_body={"projects": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.get_legacy_project_consumption",
            {
                "from": "2026-09-01T00:00:00Z",
                "to": "2026-10-01T00:00:00Z",
                "granularity": "monthly",
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[1] == f"{API_BASE}/consumption_history/projects"
        assert call.kwargs["params"] == {
            "from": "2026-09-01T00:00:00Z",
            "to": "2026-10-01T00:00:00Z",
            "granularity": "monthly",
        }


# ---- data api, realtime, logs, ai gateway ----------------------------------


_DB = {"project_id": "p1", "branch_id": "b1", "database_name": "neondb"}
_BR = {"project_id": "p1", "branch_id": "b1"}


class TestBranchServices:
    def test_get_data_api(self):
        session = fake_session(
            [FakeResponse(200, json_body={"url": "https://x", "status": "ready"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_data_api", dict(_DB), _credentials())
        assert out["data_api"]["status"] == "ready"
        assert _last_call(session).args == (
            "GET",
            f"{API_BASE}/projects/p1/branches/b1/data-api/neondb",
        )

    def test_create_data_api(self):
        session = fake_session([FakeResponse(201, json_body={"url": "https://x"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_data_api",
            {**_DB, "auth_provider": "neon_auth", "settings": {"db_max_rows": 50}},
            _credentials(),
        )
        assert out == {"url": "https://x"}
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "auth_provider": "neon_auth",
            "settings": {"db_max_rows": 50},
        }

    def test_update_data_api(self):
        session = fake_session([FakeResponse(201, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_data_api",
            {**_DB, "settings": {"db_schemas": ["public"]}},
            _credentials(),
        )
        assert out == {"updated": True}
        call = _last_call(session)
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"settings": {"db_schemas": ["public"]}}

    def test_update_data_api_requires_settings(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.update_data_api", dict(_DB), _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete_data_api(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute("neon.delete_data_api", dict(_DB), _credentials())
        assert out == {"deleted": True}
        assert _last_call(session).args[0] == "DELETE"

    def test_get_realtime(self):
        session = fake_session([FakeResponse(200, json_body={"enabled": True})])
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_realtime", dict(_BR), _credentials())
        assert out["realtime"]["enabled"] is True
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/realtime"
        )

    def test_enable_realtime(self):
        session = fake_session([FakeResponse(202)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.enable_realtime",
            {**_BR, "allowed_origins": ["https://app.example.com"]},
            _credentials(),
        )
        assert out == {"accepted": True}
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"allowed_origins": ["https://app.example.com"]}

    def test_disable_realtime(self):
        session = fake_session([FakeResponse(202)])
        adapter = _adapter_with(session)
        adapter.execute("neon.disable_realtime", dict(_BR), _credentials())
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/projects/p1/branches/b1/realtime",
        )

    def test_reveal_realtime_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"secret": "s3cr3t", "pending": False})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.reveal_realtime_secret", dict(_BR), _credentials())
        assert out == {"secret": "s3cr3t", "pending": False}
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/realtime/secret"
        )

    def test_rotate_realtime_secret(self):
        session = fake_session([FakeResponse(202)])
        adapter = _adapter_with(session)
        adapter.execute("neon.rotate_realtime_secret", dict(_BR), _credentials())
        assert _last_call(session).args == (
            "POST",
            f"{API_BASE}/projects/p1/branches/b1/realtime/rotate_secret",
        )

    def test_list_log_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fields": ["service_name"]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_log_fields", dict(_BR), _credentials())
        assert out["fields"] == ["service_name"]
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/logs/fields"
        )

    def test_list_log_field_values(self):
        session = fake_session(
            [FakeResponse(200, json_body={"values": ["api"], "is_truncated": False})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_log_field_values",
            {**_BR, "field_name": "service_name", "since": "1h"},
            _credentials(),
        )
        assert out["values"] == ["api"]
        call = _last_call(session)
        assert call.args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/logs/fields/service_name/values"
        )
        assert call.kwargs["params"] == {"since": "1h"}

    def test_query_logs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "logs": [{"message": "boom"}],
                        "next_cursor": "c2",
                        "is_truncated": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.query_logs",
            {**_BR, "since": "30m", "minimum_severity": "error", "limit": 10},
            _credentials(),
        )
        assert out["logs"][0]["message"] == "boom"
        assert out["next_cursor"] == "c2"
        assert out["is_truncated"] is True
        call = _last_call(session)
        assert call.args == (
            "POST",
            f"{API_BASE}/projects/p1/branches/b1/logs/query",
        )
        assert call.kwargs["json"] == {
            "since": "30m",
            "minimum_severity": "error",
            "limit": 10,
        }

    def test_query_logs_rejects_since_with_start_time(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.query_logs",
                {**_BR, "since": "1h", "start_time": "2026-10-28T00:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_query_logs_ignores_logql(self):
        session = fake_session([FakeResponse(200, json_body={"logs": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.query_logs",
            {**_BR, "logql": '{service_name="x"}'},
            _credentials(),
        )
        assert "logql" not in _last_call(session).kwargs["json"]

    def test_get_ai_gateway(self):
        session = fake_session(
            [FakeResponse(200, json_body={"enabled": True, "base_url": "https://ai"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_ai_gateway", dict(_BR), _credentials())
        assert out["ai_gateway"]["base_url"] == "https://ai"
        assert _last_call(session).args[1] == (
            f"{API_BASE}/projects/p1/branches/b1/ai_gateway"
        )


# ---- branch credentials and object storage ---------------------------------


_BRANCH_URL = f"{API_BASE}/projects/p1/branches/b1"


class TestBranchStorage:
    def test_list_credentials(self):
        session = fake_session(
            [FakeResponse(200, json_body={"credentials": [{"token_id": "nak_1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_credentials", dict(_BR), _credentials())
        assert out["credentials"][0]["token_id"] == "nak_1"
        assert _last_call(session).args == ("GET", f"{_BRANCH_URL}/credentials")

    def test_create_credential_withholds_secrets(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "token_id": "nak_1",
                        "name": "ci",
                        "api_token": "tok-secret",
                        "s3_secret_access_key": "nsk_live_x",
                        "scopes": ["storage:read"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_credential",
            {**_BR, "scopes": ["storage:read"], "name": "ci"},
            _credentials(),
        )
        assert out["credential"]["token_id"] == "nak_1"
        assert "api_token" not in out["credential"]
        assert "s3_secret_access_key" not in out["credential"]
        call = _last_call(session)
        assert call.args == ("POST", f"{_BRANCH_URL}/credentials")
        assert call.kwargs["json"] == {
            "scopes": ["storage:read"],
            "principal_type": "user",
            "name": "ci",
        }

    def test_create_credential_rejects_empty_scopes(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_credential", {**_BR, "scopes": []}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_revoke_credential(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.revoke_credential", {**_BR, "token_id": "nak_1"}, _credentials()
        )
        assert out == {"revoked": True}
        assert _last_call(session).args == (
            "DELETE",
            f"{_BRANCH_URL}/credentials/nak_1",
        )

    def test_reveal_credential(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "token_id": "nak_1",
                        "api_token": "tok",
                        "s3_secret_access_key": "nsk",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.reveal_credential", {**_BR, "token_id": "nak_1"}, _credentials()
        )
        assert out == {
            "token_id": "nak_1",
            "api_token": "tok",
            "s3_secret_access_key": "nsk",
        }
        assert _last_call(session).args == (
            "POST",
            f"{_BRANCH_URL}/credentials/nak_1/reveal",
        )

    def test_rotate_credential_withholds_secrets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "token_id": "nak_1",
                        "api_token": "new",
                        "s3_secret_access_key": "new-s3",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.rotate_credential", {**_BR, "token_id": "nak_1"}, _credentials()
        )
        assert out == {"credential": {"token_id": "nak_1"}}
        assert _last_call(session).args == (
            "POST",
            f"{_BRANCH_URL}/credentials/nak_1/rotate",
        )

    def test_list_buckets(self):
        session = fake_session(
            [FakeResponse(200, json_body={"buckets": [{"name": "media"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_buckets", dict(_BR), _credentials())
        assert out["buckets"] == [{"name": "media"}]
        assert _last_call(session).args == ("GET", f"{_BRANCH_URL}/buckets")

    def test_create_bucket(self):
        session = fake_session(
            [FakeResponse(201, json_body={"bucket": {"name": "media"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_bucket",
            {**_BR, "name": "media", "access_level": "public_read"},
            _credentials(),
        )
        assert out["bucket"]["name"] == "media"
        call = _last_call(session)
        assert call.args == ("POST", f"{_BRANCH_URL}/buckets")
        assert call.kwargs["json"] == {"name": "media", "access_level": "public_read"}

    def test_delete_bucket(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_bucket", {**_BR, "bucket_name": "media"}, _credentials()
        )
        assert out == {"deleted": True}
        assert _last_call(session).args == ("DELETE", f"{_BRANCH_URL}/buckets/media")

    def test_list_bucket_objects(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "objects": [{"key": "a.png", "size": 3}],
                        "folders": ["img/"],
                        "prefix": "",
                        "next_cursor": "n2",
                        "is_truncated": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_bucket_objects",
            {**_BR, "bucket_name": "media", "delimiter": "/", "limit": 2},
            _credentials(),
        )
        assert out["objects"][0]["key"] == "a.png"
        assert out["folders"] == ["img/"]
        assert out["next_cursor"] == "n2"
        assert out["is_truncated"] is True
        call = _last_call(session)
        assert call.args == ("GET", f"{_BRANCH_URL}/buckets/media/objects")
        assert call.kwargs["params"] == {"delimiter": "/", "limit": 2}

    def test_delete_bucket_object_encodes_nested_key(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.delete_bucket_object",
            {**_BR, "bucket_name": "media", "object_key": "img/a b.png"},
            _credentials(),
        )
        assert _last_call(session).args == (
            "DELETE",
            f"{_BRANCH_URL}/buckets/media/objects/img%2Fa%20b.png",
        )

    def test_delete_bucket_object_rejects_dot_segment(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.delete_bucket_object",
                {**_BR, "bucket_name": "media", "object_key": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_bucket_objects_by_prefix(self):
        session = fake_session([FakeResponse(200, json_body={"deleted": 4})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_bucket_objects_by_prefix",
            {**_BR, "bucket_name": "media", "prefix": "tmp/"},
            _credentials(),
        )
        assert out == {"deleted": 4}
        call = _last_call(session)
        assert call.args == (
            "DELETE",
            f"{_BRANCH_URL}/buckets/media/objects-by-prefix",
        )
        assert call.kwargs["params"] == {"prefix": "tmp/"}

    def test_delete_bucket_objects_by_prefix_requires_folder(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.delete_bucket_objects_by_prefix",
                {**_BR, "bucket_name": "media", "prefix": "tmp"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_presign_bucket_object(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "url": "https://s3.example/x",
                        "method": "PUT",
                        "headers": {"Content-Type": "image/png"},
                        "expires_at": "2026-10-28T10:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.presign_bucket_object",
            {
                **_BR,
                "bucket_name": "media",
                "object_key": "a.png",
                "operation": "upload",
                "content_type": "image/png",
            },
            _credentials(),
        )
        assert out["method"] == "PUT"
        assert out["headers"] == {"Content-Type": "image/png"}
        call = _last_call(session)
        assert call.args == (
            "POST",
            f"{_BRANCH_URL}/buckets/media/objects/a.png/presign",
        )
        assert call.kwargs["json"] == {
            "operation": "upload",
            "content_type": "image/png",
        }


# ---- functions, triggers, custom domains ------------------------------------


_FN = {**_BR, "slug": "hello"}


class TestFunctions:
    def test_list_functions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "functions": [{"slug": "hello"}],
                        "pagination": {"next": "c2"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.list_functions", {**_BR, "limit": 5}, _credentials()
        )
        assert out["functions"] == [{"slug": "hello"}]
        assert out["pagination"] == {"next": "c2"}
        call = _last_call(session)
        assert call.args == ("GET", f"{_BRANCH_URL}/functions")
        assert call.kwargs["params"] == {"limit": 5}

    def test_get_function(self):
        session = fake_session(
            [FakeResponse(200, json_body={"function": {"slug": "hello"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.get_function", dict(_FN), _credentials())
        assert out["function"]["slug"] == "hello"
        assert _last_call(session).args == ("GET", f"{_BRANCH_URL}/functions/hello")

    def test_update_function(self):
        session = fake_session(
            [FakeResponse(200, json_body={"function": {"name": "Hi"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_function", {**_FN, "name": "Hi"}, _credentials()
        )
        assert out["function"]["name"] == "Hi"
        call = _last_call(session)
        assert call.args == ("PATCH", f"{_BRANCH_URL}/functions/hello")
        assert call.kwargs["json"] == {"name": "Hi"}

    def test_delete_function(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute("neon.delete_function", dict(_FN), _credentials())
        assert out == {"deleted": True}
        assert _last_call(session).args == (
            "DELETE",
            f"{_BRANCH_URL}/functions/hello",
        )

    def test_deploy_function_sends_multipart_config(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"deployment": {"id": 3, "status": "pending"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.deploy_function",
            {**_FN, "environment": {"API_URL": "https://x"}, "runtime": "nodejs24"},
            _credentials(),
        )
        assert out["deployment"]["id"] == 3
        call = _last_call(session)
        assert call.args == ("POST", f"{_BRANCH_URL}/functions/hello/deployments")
        assert call.kwargs["files"] == {
            "environment": (None, '{"API_URL": "https://x"}'),
            "runtime": (None, "nodejs24"),
        }
        assert "json" not in call.kwargs
        assert "Content-Type" not in call.kwargs["headers"]

    def test_deploy_function_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("neon.deploy_function", dict(_FN), _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_deploy_function_rejects_non_string_env(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.deploy_function",
                {**_FN, "environment": {"PORT": 8080}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_triggers(self):
        session = fake_session(
            [FakeResponse(200, json_body={"triggers": [{"trigger_id": "t1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_triggers", dict(_BR), _credentials())
        assert out["triggers"] == [{"trigger_id": "t1"}]
        assert _last_call(session).args == ("GET", f"{_BRANCH_URL}/triggers")

    def test_get_trigger(self):
        session = fake_session(
            [FakeResponse(200, json_body={"trigger": {"trigger_id": "t1"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.get_trigger", {**_BR, "trigger_id": "t1"}, _credentials()
        )
        assert out["trigger"]["trigger_id"] == "t1"
        assert _last_call(session).args == ("GET", f"{_BRANCH_URL}/triggers/t1")

    def test_create_schedule_trigger(self):
        session = fake_session(
            [FakeResponse(201, json_body={"trigger": {"trigger_id": "t1"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.create_trigger",
            {
                **_BR,
                "type": "schedule",
                "function_slug": "hello",
                "name": "nightly",
                "cron": "0 3 * * *",
            },
            _credentials(),
        )
        assert out["trigger"]["trigger_id"] == "t1"
        call = _last_call(session)
        assert call.args == ("POST", f"{_BRANCH_URL}/triggers")
        assert call.kwargs["json"] == {
            "type": "schedule",
            "function_slug": "hello",
            "name": "nightly",
            "schedule": {"cron": "0 3 * * *"},
        }

    def test_create_storage_trigger(self):
        session = fake_session([FakeResponse(201, json_body={"trigger": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "neon.create_trigger",
            {
                **_BR,
                "type": "storage_object_created",
                "function_slug": "hello",
                "name": "on-upload",
                "bucket_name": "media",
                "prefix": "in/",
                "enabled": False,
            },
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {
            "type": "storage_object_created",
            "function_slug": "hello",
            "name": "on-upload",
            "enabled": False,
            "storage_object_created": {"bucket_name": "media", "prefix": "in/"},
        }

    def test_create_trigger_rejects_mismatched_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_trigger",
                {
                    **_BR,
                    "type": "schedule",
                    "function_slug": "hello",
                    "name": "x",
                    "bucket_name": "media",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_schedule_trigger_requires_cron(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.create_trigger",
                {**_BR, "type": "schedule", "function_slug": "hello", "name": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_trigger(self):
        session = fake_session(
            [FakeResponse(200, json_body={"trigger": {"enabled": False}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.update_trigger",
            {**_BR, "trigger_id": "t1", "type": "schedule", "enabled": False},
            _credentials(),
        )
        assert out["trigger"]["enabled"] is False
        call = _last_call(session)
        assert call.args == ("PATCH", f"{_BRANCH_URL}/triggers/t1")
        assert call.kwargs["json"] == {"type": "schedule", "enabled": False}

    def test_update_trigger_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.update_trigger",
                {**_BR, "trigger_id": "t1", "type": "schedule"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_trigger(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_trigger", {**_BR, "trigger_id": "t1"}, _credentials()
        )
        assert out == {"deleted": True}
        assert _last_call(session).args == ("DELETE", f"{_BRANCH_URL}/triggers/t1")

    def test_list_custom_domains(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "custom_domains": [{"domain": "app.example.com"}],
                        "pagination": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("neon.list_custom_domains", dict(_BR), _credentials())
        assert out["custom_domains"][0]["domain"] == "app.example.com"
        assert _last_call(session).args == ("GET", f"{_BRANCH_URL}/custom-domains")

    def test_register_custom_domain(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "domain": "app.example.com",
                        "cname_target": "edge.neon.example",
                        "status": "pending",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.register_custom_domain",
            {**_BR, "domain": "app.example.com", "function_slug": "hello"},
            _credentials(),
        )
        assert out["custom_domain"]["cname_target"] == "edge.neon.example"
        call = _last_call(session)
        assert call.args == ("POST", f"{_BRANCH_URL}/custom-domains")
        assert call.kwargs["json"] == {
            "domain": "app.example.com",
            "entity_type": "function",
            "entity_id": "hello",
        }

    def test_delete_custom_domain(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "neon.delete_custom_domain",
            {**_BR, "domain": "app.example.com"},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _last_call(session).args == (
            "DELETE",
            f"{_BRANCH_URL}/custom-domains/app.example.com",
        )


# ---- neon auth --------------------------------------------------------------


_AUTH_URL = f"{_BRANCH_URL}/auth"


def _auth_call(capability, params, response):
    session = fake_session([response])
    adapter = _adapter_with(session)
    out = adapter.execute(capability, {**_BR, **params}, _credentials())
    return out, _last_call(session)


class TestNeonAuth:
    def test_get_neon_auth(self):
        out, call = _auth_call(
            "neon.get_neon_auth",
            {},
            FakeResponse(200, json_body={"auth_provider": "better_auth"}),
        )
        assert out == {"neon_auth": {"auth_provider": "better_auth"}}
        assert call.args == ("GET", _AUTH_URL)

    def test_enable_neon_auth_drops_server_key(self):
        out, call = _auth_call(
            "neon.enable_neon_auth",
            {"auth_provider": "better_auth", "database_name": "neondb"},
            FakeResponse(
                201,
                json_body={
                    "auth_provider": "better_auth",
                    "secret_server_key": "ssk",
                    "jwks_url": "https://j",
                },
            ),
        )
        assert out == {
            "neon_auth": {"auth_provider": "better_auth", "jwks_url": "https://j"}
        }
        assert call.args == ("POST", _AUTH_URL)
        assert call.kwargs["json"] == {
            "auth_provider": "better_auth",
            "database_name": "neondb",
        }

    def test_disable_neon_auth(self):
        out, call = _auth_call(
            "neon.disable_neon_auth", {"delete_data": True}, FakeResponse(200)
        )
        assert out == {"disabled": True}
        assert call.args == ("DELETE", _AUTH_URL)
        assert call.kwargs["json"] == {"delete_data": True}

    def test_list_neon_auth_domains(self):
        out, call = _auth_call(
            "neon.list_neon_auth_domains",
            {},
            FakeResponse(200, json_body={"domains": [{"domain": "https://a"}]}),
        )
        assert out["domains"] == [{"domain": "https://a"}]
        assert call.args == ("GET", f"{_AUTH_URL}/domains")

    def test_add_neon_auth_domain(self):
        out, call = _auth_call(
            "neon.add_neon_auth_domain",
            {"domain": "https://a", "auth_provider": "better_auth"},
            FakeResponse(201),
        )
        assert out == {"added": True}
        assert call.args == ("POST", f"{_AUTH_URL}/domains")
        assert call.kwargs["json"] == {
            "domain": "https://a",
            "auth_provider": "better_auth",
        }

    def test_delete_neon_auth_domains(self):
        out, call = _auth_call(
            "neon.delete_neon_auth_domains",
            {"domains": ["https://a"], "auth_provider": "better_auth"},
            FakeResponse(200),
        )
        assert out == {"deleted": True}
        assert call.args == ("DELETE", f"{_AUTH_URL}/domains")
        assert call.kwargs["json"] == {
            "auth_provider": "better_auth",
            "domains": [{"domain": "https://a"}],
        }

    def test_create_neon_auth_user(self):
        out, call = _auth_call(
            "neon.create_neon_auth_user",
            {"email": "a@example.com", "name": "A"},
            FakeResponse(201, json_body={"id": "u1"}),
        )
        assert out == {"id": "u1"}
        assert call.args == ("POST", f"{_AUTH_URL}/users")
        assert call.kwargs["json"] == {"email": "a@example.com", "name": "A"}

    def test_delete_neon_auth_user(self):
        out, call = _auth_call(
            "neon.delete_neon_auth_user", {"auth_user_id": "u1"}, FakeResponse(204)
        )
        assert out == {"deleted": True}
        assert call.args == ("DELETE", f"{_AUTH_URL}/users/u1")

    def test_set_neon_auth_user_roles(self):
        out, call = _auth_call(
            "neon.set_neon_auth_user_roles",
            {"auth_user_id": "u1", "roles": ["admin"]},
            FakeResponse(200, json_body={"id": "u1"}),
        )
        assert out == {"id": "u1"}
        assert call.args == ("PUT", f"{_AUTH_URL}/users/u1/role")
        assert call.kwargs["json"] == {"roles": ["admin"]}

    def test_list_neon_auth_oauth_providers_drops_secrets(self):
        out, call = _auth_call(
            "neon.list_neon_auth_oauth_providers",
            {},
            FakeResponse(
                200,
                json_body={
                    "providers": [
                        {"id": "google", "client_id": "c", "client_secret": "s"}
                    ]
                },
            ),
        )
        assert out == {"providers": [{"id": "google", "client_id": "c"}]}
        assert call.args == ("GET", f"{_AUTH_URL}/oauth_providers")

    def test_add_neon_auth_oauth_provider(self):
        out, call = _auth_call(
            "neon.add_neon_auth_oauth_provider",
            {"provider_id": "github", "client_id": "c", "client_secret": "s"},
            FakeResponse(
                200,
                json_body={"id": "github", "client_id": "c", "client_secret": "s"},
            ),
        )
        assert out == {"provider": {"id": "github", "client_id": "c"}}
        assert call.args == ("POST", f"{_AUTH_URL}/oauth_providers")
        assert call.kwargs["json"] == {
            "id": "github",
            "client_id": "c",
            "client_secret": "s",
        }

    def test_update_neon_auth_oauth_provider(self):
        out, call = _auth_call(
            "neon.update_neon_auth_oauth_provider",
            {"provider_id": "microsoft", "microsoft_tenant_id": "t"},
            FakeResponse(200, json_body={"id": "microsoft", "client_secret": "s"}),
        )
        assert out == {"provider": {"id": "microsoft"}}
        assert call.args == ("PATCH", f"{_AUTH_URL}/oauth_providers/microsoft")
        assert call.kwargs["json"] == {"microsoft_tenant_id": "t"}

    def test_update_neon_auth_oauth_provider_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.update_neon_auth_oauth_provider",
                {**_BR, "provider_id": "google"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_neon_auth_oauth_provider(self):
        out, call = _auth_call(
            "neon.delete_neon_auth_oauth_provider",
            {"provider_id": "google"},
            FakeResponse(200),
        )
        assert out == {"deleted": True}
        assert call.args == ("DELETE", f"{_AUTH_URL}/oauth_providers/google")

    def test_get_neon_auth_email_password(self):
        out, call = _auth_call(
            "neon.get_neon_auth_email_password",
            {},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert out == {"email_and_password": {"enabled": True}}
        assert call.args == ("GET", f"{_AUTH_URL}/email_and_password")

    def test_update_neon_auth_email_password(self):
        out, call = _auth_call(
            "neon.update_neon_auth_email_password",
            {"disable_sign_up": True, "email_verification_method": "otp"},
            FakeResponse(200, json_body={"disable_sign_up": True}),
        )
        assert out["email_and_password"]["disable_sign_up"] is True
        assert call.args == ("PATCH", f"{_AUTH_URL}/email_and_password")
        assert call.kwargs["json"] == {
            "disable_sign_up": True,
            "email_verification_method": "otp",
        }

    def test_get_neon_auth_email_provider_drops_password(self):
        out, call = _auth_call(
            "neon.get_neon_auth_email_provider",
            {},
            FakeResponse(
                200,
                json_body={"host": "smtp.example.com", "password": "pw", "port": 587},
            ),
        )
        assert out == {"email_provider": {"host": "smtp.example.com", "port": 587}}
        assert call.args == ("GET", f"{_AUTH_URL}/email_provider")

    def test_update_neon_auth_email_provider(self):
        out, call = _auth_call(
            "neon.update_neon_auth_email_provider",
            {
                "type": "standard",
                "host": "smtp.example.com",
                "port": 587,
                "username": "u",
                "password": "pw",
                "sender_email": "no-reply@example.com",
            },
            FakeResponse(200, json_body={"host": "smtp.example.com", "password": ""}),
        )
        assert out == {"email_provider": {"host": "smtp.example.com"}}
        assert call.args == ("PATCH", f"{_AUTH_URL}/email_provider")
        assert call.kwargs["json"]["type"] == "standard"
        assert call.kwargs["json"]["password"] == "pw"

    def test_test_neon_auth_email_provider(self):
        out, call = _auth_call(
            "neon.test_neon_auth_email_provider",
            {"recipient_email": "me@example.com"},
            FakeResponse(200, json_body={"success": False, "error_message": "auth"}),
        )
        assert out == {"success": False, "error_message": "auth"}
        assert call.args == ("POST", f"{_AUTH_URL}/email_provider/test")
        assert call.kwargs["json"] == {"recipient_email": "me@example.com"}

    def test_get_neon_auth_allow_localhost(self):
        out, call = _auth_call(
            "neon.get_neon_auth_allow_localhost",
            {},
            FakeResponse(200, json_body={"allow_localhost": True}),
        )
        assert out == {"allow_localhost": True}
        assert call.args == ("GET", f"{_AUTH_URL}/allow_localhost")

    def test_set_neon_auth_allow_localhost(self):
        out, call = _auth_call(
            "neon.set_neon_auth_allow_localhost",
            {"allow_localhost": False},
            FakeResponse(200, json_body={"allow_localhost": False}),
        )
        assert out == {"allow_localhost": False}
        assert call.args == ("PATCH", f"{_AUTH_URL}/allow_localhost")
        assert call.kwargs["json"] == {"allow_localhost": False}

    def test_get_neon_auth_plugins_drops_secrets(self):
        out, call = _auth_call(
            "neon.get_neon_auth_plugins",
            {},
            FakeResponse(
                200,
                json_body={
                    "magic_link": {"enabled": True},
                    "email_provider": {"host": "h", "password": "pw"},
                    "oauth_providers": [{"id": "google", "client_secret": "s"}],
                },
            ),
        )
        assert out == {
            "plugins": {
                "magic_link": {"enabled": True},
                "email_provider": {"host": "h"},
                "oauth_providers": [{"id": "google"}],
            }
        }
        assert call.args == ("GET", f"{_AUTH_URL}/plugins")

    def test_update_neon_auth_organization_plugin(self):
        out, call = _auth_call(
            "neon.update_neon_auth_organization_plugin",
            {"enabled": True, "creator_role": "owner"},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert out == {"organization": {"enabled": True}}
        assert call.args == ("PATCH", f"{_AUTH_URL}/plugins/organization")
        assert call.kwargs["json"] == {"enabled": True, "creator_role": "owner"}

    def test_update_neon_auth_organization_plugin_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "neon.update_neon_auth_organization_plugin",
                dict(_BR),
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_neon_auth_magic_link_plugin(self):
        out, call = _auth_call(
            "neon.update_neon_auth_magic_link_plugin",
            {"expires_in": 15},
            FakeResponse(200, json_body={"expires_in": 15}),
        )
        assert out == {"magic_link": {"expires_in": 15}}
        assert call.args == ("PATCH", f"{_AUTH_URL}/plugins/magic-link")

    def test_get_neon_auth_phone_number_plugin(self):
        out, call = _auth_call(
            "neon.get_neon_auth_phone_number_plugin",
            {},
            FakeResponse(200, json_body={"enabled": False}),
        )
        assert out == {"phone_number": {"enabled": False}}
        assert call.args == ("GET", f"{_AUTH_URL}/plugins/phone-number")

    def test_update_neon_auth_phone_number_plugin(self):
        out, call = _auth_call(
            "neon.update_neon_auth_phone_number_plugin",
            {"enabled": True, "otp_expires_in": 120},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert out == {"phone_number": {"enabled": True}}
        assert call.args == ("PATCH", f"{_AUTH_URL}/plugins/phone-number")
        assert call.kwargs["json"] == {"enabled": True, "otp_expires_in": 120}

    def test_get_neon_auth_oauth_provider_plugin(self):
        out, call = _auth_call(
            "neon.get_neon_auth_oauth_provider_plugin",
            {},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert out == {"oauth_provider": {"enabled": True}}
        assert call.args == ("GET", f"{_AUTH_URL}/plugins/oauth-provider")

    def test_update_neon_auth_oauth_provider_plugin_wraps_resources(self):
        out, call = _auth_call(
            "neon.update_neon_auth_oauth_provider_plugin",
            {
                "enabled": True,
                "mcp": {"resource": "https://mcp.example.com"},
                "resources": ["https://api.example.com"],
            },
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert out == {"oauth_provider": {"enabled": True}}
        assert call.args == ("PATCH", f"{_AUTH_URL}/plugins/oauth-provider")
        assert call.kwargs["json"] == {
            "enabled": True,
            "mcp": {"resource": "https://mcp.example.com"},
            "resources": [{"identifier": "https://api.example.com"}],
        }

    def test_list_neon_auth_oauth_clients(self):
        out, call = _auth_call(
            "neon.list_neon_auth_oauth_clients",
            {},
            FakeResponse(200, json_body={"clients": [{"client_id": "c1"}]}),
        )
        assert out == {"clients": [{"client_id": "c1"}]}
        assert call.args == ("GET", f"{_AUTH_URL}/oauth-provider/clients")

    def test_create_neon_auth_oauth_client_drops_secret(self):
        out, call = _auth_call(
            "neon.create_neon_auth_oauth_client",
            {
                "name": "CLI",
                "type": "confidential",
                "redirect_uris": ["https://app.example.com/cb"],
                "resources": ["https://api.example.com"],
            },
            FakeResponse(201, json_body={"client_id": "c1", "client_secret": "s"}),
        )
        assert out == {"client": {"client_id": "c1"}}
        assert call.args == ("POST", f"{_AUTH_URL}/oauth-provider/clients")
        assert call.kwargs["json"] == {
            "name": "CLI",
            "type": "confidential",
            "redirect_uris": ["https://app.example.com/cb"],
            "resources": ["https://api.example.com"],
        }

    def test_get_neon_auth_oauth_client(self):
        out, call = _auth_call(
            "neon.get_neon_auth_oauth_client",
            {"client_id": "c1"},
            FakeResponse(200, json_body={"client_id": "c1", "name": "CLI"}),
        )
        assert out == {"client": {"client_id": "c1", "name": "CLI"}}
        assert call.args == ("GET", f"{_AUTH_URL}/oauth-provider/clients/c1")

    def test_update_neon_auth_oauth_client(self):
        out, call = _auth_call(
            "neon.update_neon_auth_oauth_client",
            {"client_id": "c1", "disabled": True},
            FakeResponse(200, json_body={"client_id": "c1", "disabled": True}),
        )
        assert out["client"]["disabled"] is True
        assert call.args == ("PATCH", f"{_AUTH_URL}/oauth-provider/clients/c1")
        assert call.kwargs["json"] == {"disabled": True}

    def test_delete_neon_auth_oauth_client(self):
        out, call = _auth_call(
            "neon.delete_neon_auth_oauth_client", {"client_id": "c1"}, FakeResponse(204)
        )
        assert out == {"deleted": True}
        assert call.args == ("DELETE", f"{_AUTH_URL}/oauth-provider/clients/c1")

    def test_rotate_neon_auth_oauth_client_secret(self):
        out, call = _auth_call(
            "neon.rotate_neon_auth_oauth_client_secret",
            {"client_id": "c1"},
            FakeResponse(200, json_body={"client_id": "c1", "client_secret": "new"}),
        )
        assert out == {"client_id": "c1", "client_secret": "new"}
        assert call.args == (
            "POST",
            f"{_AUTH_URL}/oauth-provider/clients/c1/rotate_secret",
        )

    def test_get_neon_auth_webhooks(self):
        out, call = _auth_call(
            "neon.get_neon_auth_webhooks",
            {},
            FakeResponse(200, json_body={"enabled": False}),
        )
        assert out == {"webhooks": {"enabled": False}}
        assert call.args == ("GET", f"{_AUTH_URL}/webhooks")

    def test_set_neon_auth_webhooks(self):
        out, call = _auth_call(
            "neon.set_neon_auth_webhooks",
            {
                "enabled": True,
                "webhook_url": "https://hooks.example.com",
                "enabled_events": ["user.created"],
            },
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert out == {"webhooks": {"enabled": True}}
        assert call.args == ("PUT", f"{_AUTH_URL}/webhooks")
        assert call.kwargs["json"] == {
            "enabled": True,
            "webhook_url": "https://hooks.example.com",
            "enabled_events": ["user.created"],
        }
