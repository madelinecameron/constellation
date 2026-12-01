"""Tests for the Auth0 adapter."""

import time

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import Auth0Adapter


def _token_response(expires_in: int = 86400) -> FakeResponse:
    return FakeResponse(
        200,
        json_body={
            "access_token": "FAKE_TOKEN",
            "expires_in": expires_in,
            "token_type": "Bearer",
        },
    )


def _adapter_with(session) -> Auth0Adapter:
    adapter = Auth0Adapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="", session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(tenant: str = "acme.us.auth0.com") -> dict:
    return {
        "tenant_domain": tenant,
        "client_id": "client1",
        "client_secret": "secret1",
    }


class TestAuth:
    def test_missing_client_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_users",
                {},
                {"tenant_domain": "acme.us.auth0.com", "client_secret": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_client_secret(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_users",
                {},
                {"tenant_domain": "acme.us.auth0.com", "client_id": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_tenant_domain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_users",
                {},
                {"client_id": "x", "client_secret": "y"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_tenant_domain_must_be_bare_host(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_users",
                {},
                {
                    "tenant_domain": "https://acme.us.auth0.com",
                    "client_id": "x",
                    "client_secret": "y",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_token_endpoint_no_access_token(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_users", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_token_request_payload(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body=[]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("auth0.list_users", {}, _credentials())
        token_call = session.request.call_args_list[0]
        assert token_call.args[1] == "https://acme.us.auth0.com/oauth/token"
        body = token_call.kwargs["json"]
        assert body["grant_type"] == "client_credentials"
        assert body["client_id"] == "client1"
        assert body["client_secret"] == "secret1"
        assert body["audience"] == "https://acme.us.auth0.com/api/v2/"

    def test_token_cached_per_client_tenant(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body=[{"user_id": "auth0|1"}]),
                FakeResponse(200, json_body=[{"user_id": "auth0|2"}]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("auth0.list_users", {}, _credentials())
        adapter.execute("auth0.list_users", {}, _credentials())
        # 1 token + 2 data calls
        assert session.request.call_count == 3

    def test_token_refresh_when_expired(self):
        session = fake_session(
            [
                _token_response(expires_in=1),
                FakeResponse(200, json_body=[]),
                _token_response(expires_in=86400),
                FakeResponse(200, json_body=[]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("auth0.list_users", {}, _credentials())
        adapter._token_cache[("client1", "acme.us.auth0.com")] = (
            "FAKE_TOKEN",
            time.time() - 1,
        )
        adapter.execute("auth0.list_users", {}, _credentials())
        assert session.request.call_count == 4

    def test_tenant_routing(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body=[]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "auth0.list_users", {}, _credentials(tenant="other.eu.auth0.com")
        )
        token_call = session.request.call_args_list[0]
        data_call = session.request.call_args_list[1]
        assert token_call.args[1] == "https://other.eu.auth0.com/oauth/token"
        assert data_call.args[1].startswith("https://other.eu.auth0.com/api/v2/")

    def test_401_refreshes_token_and_retries_once(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401, json_body={"error": "invalid_token"}),
                _token_response(),
                FakeResponse(200, json_body=[{"user_id": "auth0|1"}]),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("auth0.list_users", {}, _credentials())
        assert result["users"] == [{"user_id": "auth0|1"}]
        assert session.request.call_count == 4

    def test_persistent_401_after_refresh_surfaces(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401),
                _token_response(),
                FakeResponse(401),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_users", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


class TestErrorMapping:
    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"message": "user not found"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_user",
                {"user_id": "auth0|missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestListUsers:
    def test_bare_array_response(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200, json_body=[{"user_id": "auth0|1"}, {"user_id": "auth0|2"}]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("auth0.list_users", {}, _credentials())
        assert len(result["users"]) == 2

    def test_envelope_response(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "users": [{"user_id": "auth0|1"}],
                        "total": 1,
                        "start": 0,
                        "limit": 50,
                        "length": 1,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_users",
            {"include_totals": True, "per_page": 50},
            _credentials(),
        )
        assert result["users"][0]["user_id"] == "auth0|1"
        assert result["total"] == 1
        assert result["limit"] == 50

    def test_q_includes_search_engine_and_per_page_clamp(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body=[]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "auth0.list_users",
            {
                "q": "email:*@acme.com",
                "per_page": 999,
                "connection": "Username-Password",
            },
            _credentials(),
        )
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["q"] == "email:*@acme.com"
        assert params["search_engine"] == "v3"
        assert params["per_page"] == "100"
        assert params["connection"] == "Username-Password"

    def test_fields_csv(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body=[]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "auth0.list_users",
            {"fields": ["user_id", "email"]},
            _credentials(),
        )
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["fields"] == "user_id,email"


class TestGetUser:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.get_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={"user_id": "auth0|abc", "email": "a@b.com"},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.get_user", {"user_id": "auth0|abc"}, _credentials()
        )
        assert result["user"]["email"] == "a@b.com"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/users/auth0|abc")
        assert data_call.kwargs["headers"]["Authorization"] == "Bearer FAKE_TOKEN"


class TestCreateUser:
    def test_requires_connection(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.create_user", {"email": "a@b.com"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    201,
                    json_body={"user_id": "auth0|new", "email": "new@acme.com"},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.create_user",
            {
                "connection": "Username-Password-Authentication",
                "email": "new@acme.com",
                "password": "P@ssw0rd!",
                "email_verified": False,
                "user_metadata": {"plan": "pro"},
                "app_metadata": {"role": "viewer"},
            },
            _credentials(),
        )
        assert result["user"]["user_id"] == "auth0|new"
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["connection"] == "Username-Password-Authentication"
        assert body["email"] == "new@acme.com"
        assert body["password"] == "P@ssw0rd!"
        assert body["email_verified"] is False
        assert body["user_metadata"] == {"plan": "pro"}
        assert body["app_metadata"] == {"role": "viewer"}

    def test_metadata_must_be_object(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_user",
                {
                    "connection": "Username-Password-Authentication",
                    "user_metadata": "not-a-dict",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_scrubs_password_from_response(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    201,
                    json_body={
                        "user_id": "auth0|new",
                        "email": "new@acme.com",
                        "password": "leaked",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.create_user",
            {
                "connection": "Username-Password-Authentication",
                "email": "new@acme.com",
            },
            _credentials(),
        )
        assert "password" not in result["user"]


class TestUpdateUser:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_requires_at_least_one_field(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_user",
                {"user_id": "auth0|1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={"user_id": "auth0|1", "email": "new@acme.com"},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.update_user",
            {
                "user_id": "auth0|1",
                "email": "new@acme.com",
                "app_metadata": {"role": "admin"},
            },
            _credentials(),
        )
        assert result["user"]["email"] == "new@acme.com"
        data_call = session.request.call_args_list[1]
        assert data_call.args[0] == "PATCH"
        body = data_call.kwargs["json"]
        assert body["email"] == "new@acme.com"
        assert body["app_metadata"] == {"role": "admin"}


class TestIdentityScrub:
    _USER = {
        "user_id": "auth0|abc",
        "identities": [
            {
                "connection": "google-oauth2",
                "provider": "google-oauth2",
                "user_id": "1078",
                "isSocial": True,
                "profileData": {"email": "user@gmail.com"},
                "access_token": "ya29.upstream",
                "access_token_secret": "upstream-secret",
                "refresh_token": "1//upstream-refresh",
            }
        ],
    }

    @pytest.mark.parametrize(
        "capability,params,body",
        [
            ("auth0.get_user", {"user_id": "auth0|abc"}, _USER),
            ("auth0.list_users", {}, [_USER]),
            ("auth0.list_role_users", {"role_id": "rol_1"}, [_USER]),
            ("auth0.update_user", {"user_id": "auth0|abc", "name": "A"}, _USER),
        ],
    )
    def test_drops_upstream_idp_tokens(self, capability, params, body):
        result, _ = _exec(capability, params, FakeResponse(200, json_body=body))
        user = result["user"] if "user" in result else result["users"][0]
        assert user["identities"] == [
            {
                "connection": "google-oauth2",
                "provider": "google-oauth2",
                "user_id": "1078",
                "isSocial": True,
                "profileData": {"email": "user@gmail.com"},
            }
        ]


class TestDeleteUser:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.delete_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.delete_user",
            {"user_id": "auth0|gone"},
            _credentials(),
        )
        assert result == {"deleted": True, "user_id": "auth0|gone"}
        data_call = session.request.call_args_list[1]
        assert data_call.args[0] == "DELETE"
        assert data_call.args[1].endswith("/api/v2/users/auth0|gone")


class TestListConnections:
    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "con_1", "strategy": "auth0"},
                        {"id": "con_2", "strategy": "google-oauth2"},
                    ],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_connections",
            {"strategy": ["auth0", "google-oauth2"], "per_page": 10},
            _credentials(),
        )
        assert len(result["connections"]) == 2
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["strategy"] == "auth0,google-oauth2"
        assert params["per_page"] == "10"


class TestListClients:
    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"client_id": "cl_1", "name": "Web App"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_clients",
            {"app_type": ["regular_web", "spa"], "is_first_party": True},
            _credentials(),
        )
        assert result["clients"][0]["client_id"] == "cl_1"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["app_type"] == "regular_web,spa"
        assert params["is_first_party"] == "true"


class TestListRoles:
    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"id": "rol_admin", "name": "admin"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_roles", {"name_filter": "ad"}, _credentials()
        )
        assert result["roles"][0]["id"] == "rol_admin"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["name_filter"] == "ad"


class TestAssignRolesToUser:
    def test_requires_roles_non_empty(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.assign_roles_to_user",
                {"user_id": "auth0|1", "roles": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_assign(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.assign_roles_to_user",
            {
                "user_id": "auth0|1",
                "roles": ["rol_a", "rol_b"],
            },
            _credentials(),
        )
        assert result["assigned"] is True
        assert result["roles"] == ["rol_a", "rol_b"]
        data_call = session.request.call_args_list[1]
        assert data_call.args[0] == "POST"
        assert data_call.args[1].endswith("/api/v2/users/auth0|1/roles")
        assert data_call.kwargs["json"] == {"roles": ["rol_a", "rol_b"]}


class TestRemoveUserRoles:
    def test_requires_roles_non_empty(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.remove_user_roles",
                {"user_id": "auth0|1", "roles": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.remove_user_roles",
            {
                "user_id": "auth0|1",
                "roles": ["rol_a"],
            },
            _credentials(),
        )
        assert result["removed"] is True
        data_call = session.request.call_args_list[1]
        assert data_call.args[0] == "DELETE"
        assert data_call.args[1].endswith("/api/v2/users/auth0|1/roles")
        assert data_call.kwargs["json"] == {"roles": ["rol_a"]}


class TestListClientsScrub:
    def test_scrubs_client_secret(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "client_id": "cl_1",
                            "name": "Web App",
                            "client_secret": "should-not-leak",
                            "signing_keys": [{"cert": "..."}],
                            "addons": {"firebase": {"private_key": "pk"}},
                        }
                    ],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("auth0.list_clients", {}, _credentials())
        assert "client_secret" not in result["clients"][0]
        assert "signing_keys" not in result["clients"][0]
        assert "addons" not in result["clients"][0]
        assert result["clients"][0]["client_id"] == "cl_1"


class TestListLogs:
    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"_id": "log_1", "type": "s"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_logs",
            {"q": "type:s", "take": 50, "from": "log_0"},
            _credentials(),
        )
        assert result["logs"][0]["_id"] == "log_1"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["q"] == "type:s"
        assert params["take"] == "50"
        assert params["from"] == "log_0"

    def test_take_clamped(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body=[]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("auth0.list_logs", {"take": 999}, _credentials())
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["take"] == "100"


class TestListUserRoles:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_user_roles", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"id": "rol_admin", "name": "admin"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_user_roles",
            {"user_id": "auth0|1", "per_page": 50},
            _credentials(),
        )
        assert result["roles"][0]["id"] == "rol_admin"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/users/auth0|1/roles")
        assert data_call.kwargs["params"]["per_page"] == "50"

    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"message": "not found"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_user_roles",
                {"user_id": "auth0|missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestListUserPermissions:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_user_permissions", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "permission_name": "read:foo",
                            "resource_server_identifier": "https://api/",
                        }
                    ],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_user_permissions",
            {"user_id": "auth0|1"},
            _credentials(),
        )
        assert result["permissions"][0]["permission_name"] == "read:foo"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/users/auth0|1/permissions")

    def test_401(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401),
                _token_response(),
                FakeResponse(401),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_user_permissions",
                {"user_id": "auth0|1"},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN


class TestListRoleUsers:
    def test_requires_role_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_role_users", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_scrubs_password(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "user_id": "auth0|1",
                            "email": "a@b.com",
                            "password": "leaked",
                        }
                    ],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_role_users",
            {"role_id": "rol_admin"},
            _credentials(),
        )
        assert "password" not in result["users"][0]
        assert result["users"][0]["email"] == "a@b.com"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/roles/rol_admin/users")

    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"message": "not found"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_role_users",
                {"role_id": "rol_missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestListRolePermissions:
    def test_requires_role_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_role_permissions", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "permission_name": "read:foo",
                            "resource_server_identifier": "https://api/",
                        }
                    ],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_role_permissions",
            {"role_id": "rol_admin"},
            _credentials(),
        )
        assert result["permissions"][0]["permission_name"] == "read:foo"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/roles/rol_admin/permissions")

    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"message": "not found"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_role_permissions",
                {"role_id": "rol_missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestListOrganizations:
    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"id": "org_1", "name": "acme"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_organizations",
            {"take": 25, "from": "org_0"},
            _credentials(),
        )
        assert result["organizations"][0]["id"] == "org_1"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["take"] == "25"
        assert params["from"] == "org_0"
        assert (
            session.request.call_args_list[1].args[1].endswith("/api/v2/organizations")
        )

    def test_401(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401),
                _token_response(),
                FakeResponse(401),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_organizations", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


class TestListUserOrganizations:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_user_organizations", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"id": "org_1", "name": "acme"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_user_organizations",
            {"user_id": "auth0|1"},
            _credentials(),
        )
        assert result["organizations"][0]["id"] == "org_1"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/users/auth0|1/organizations")

    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"message": "not found"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_user_organizations",
                {"user_id": "auth0|missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestListActions:
    def test_list(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "actions": [
                            {
                                "id": "act_1",
                                "name": "enrich-claims",
                                "secrets": [{"name": "API_KEY", "value": "shh"}],
                            }
                        ],
                        "total": 1,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_actions",
            {"triggerId": "post-login", "deployed": True, "per_page": 10},
            _credentials(),
        )
        assert result["actions"][0]["id"] == "act_1"
        # secrets dropped
        assert "secrets" not in result["actions"][0]
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["triggerId"] == "post-login"
        assert params["deployed"] == "true"
        assert params["per_page"] == "10"
        assert (
            session.request.call_args_list[1]
            .args[1]
            .endswith("/api/v2/actions/actions")
        )

    def test_401(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401),
                _token_response(),
                FakeResponse(401),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_actions", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


class TestListResourceServers:
    def test_list_scrubs_signing_secret(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "rs_1",
                            "identifier": "https://api.acme.com/",
                            "signing_secret": "should-not-leak",
                        }
                    ],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.list_resource_servers",
            {"identifiers": ["https://api.acme.com/"]},
            _credentials(),
        )
        assert result["resource_servers"][0]["id"] == "rs_1"
        assert "signing_secret" not in result["resource_servers"][0]
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["identifiers"] == "https://api.acme.com/"
        assert (
            session.request.call_args_list[1]
            .args[1]
            .endswith("/api/v2/resource-servers")
        )

    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"message": "not found"}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_resource_servers", {}, _credentials())
        assert exc.value.code == NOT_FOUND


class TestGetUserLogs:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.get_user_logs", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body=[{"_id": "log_x", "user_id": "auth0|1"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "auth0.get_user_logs",
            {"user_id": "auth0|1", "per_page": 25, "sort": "date:-1"},
            _credentials(),
        )
        assert result["logs"][0]["_id"] == "log_x"
        data_call = session.request.call_args_list[1]
        assert data_call.args[1].endswith("/api/v2/users/auth0|1/logs")
        params = data_call.kwargs["params"]
        assert params["per_page"] == "25"
        assert params["sort"] == "date:-1"


def _exec(capability: str, params: dict, *responses):
    session = fake_session([_token_response(), *responses])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    return result, session.request.call_args_list[1]


API = "https://acme.us.auth0.com/api/v2"


class TestPathSegments:
    def test_user_id_is_percent_encoded(self):
        _, call = _exec(
            "auth0.list_user_enrollments",
            {"user_id": "auth0|a/../../clients"},
            FakeResponse(200, json_body=[]),
        )
        assert call.args[1] == f"{API}/users/auth0|a%2F..%2F..%2Fclients/enrollments"

    def test_query_and_fragment_cannot_escape(self):
        _, call = _exec(
            "auth0.delete_user_sessions",
            {"user_id": "auth0|x?y#z"},
            FakeResponse(204),
        )
        assert call.args[1] == f"{API}/users/auth0|x%3Fy%23z/sessions"

    @pytest.mark.parametrize("bad", [".", "..", "  "])
    def test_dot_segments_are_rejected(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.delete_user_authentication_method",
                {"user_id": "auth0|u1", "authentication_method_id": bad},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_original_user_handlers_encode_user_id(self):
        result, call = _exec(
            "auth0.delete_user",
            {"user_id": "auth0|x/../../clients/cl_victim"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|x%2F..%2F..%2Fclients%2Fcl_victim"
        assert result["user_id"] == "auth0|x/../../clients/cl_victim"

    def test_original_role_handlers_encode_role_id(self):
        _, call = _exec(
            "auth0.list_role_users",
            {"role_id": "rol_1/../x"},
            FakeResponse(200, json_body=[]),
        )
        assert call.args[1] == f"{API}/roles/rol_1%2F..%2Fx/users"

    def test_original_user_handlers_reject_dot_segments(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.get_user", {"user_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestGetUsersByEmail:
    def test_requires_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.get_users_by_email", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_lookup_scrubs_password(self):
        result, call = _exec(
            "auth0.get_users_by_email",
            {"email": "a@acme.com", "fields": ["user_id", "email"]},
            FakeResponse(200, json_body=[{"user_id": "auth0|1", "password": "x"}]),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API}/users-by-email"
        assert call.kwargs["params"] == {
            "email": "a@acme.com",
            "fields": "user_id,email",
        }
        assert result == {"users": [{"user_id": "auth0|1"}]}


class TestUserPermissions:
    _PERMS = [
        {
            "resource_server_identifier": "https://api.acme.com/",
            "permission_name": "read:x",
        }
    ]

    def test_assign(self):
        result, call = _exec(
            "auth0.assign_user_permissions",
            {"user_id": "auth0|1", "permissions": self._PERMS},
            FakeResponse(201),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/users/auth0|1/permissions"
        assert call.kwargs["json"] == {"permissions": self._PERMS}
        assert result["assigned"] is True

    def test_remove(self):
        result, call = _exec(
            "auth0.remove_user_permissions",
            {"user_id": "auth0|1", "permissions": self._PERMS},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/permissions"
        assert call.kwargs["json"] == {"permissions": self._PERMS}
        assert result["removed"] is True

    @pytest.mark.parametrize(
        "permissions",
        [[], ["read:x"], [{"permission_name": "read:x"}], "read:x"],
    )
    def test_rejects_malformed_permissions(self, permissions):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.assign_user_permissions",
                {"user_id": "auth0|1", "permissions": permissions},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestUserMfa:
    def test_list_enrollments(self):
        result, call = _exec(
            "auth0.list_user_enrollments",
            {"user_id": "auth0|1"},
            FakeResponse(200, json_body=[{"id": "dev_1", "type": "totp"}]),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API}/users/auth0|1/enrollments"
        assert result == {"enrollments": [{"id": "dev_1", "type": "totp"}]}

    def test_list_authentication_methods_envelope(self):
        result, call = _exec(
            "auth0.list_user_authentication_methods",
            {"user_id": "auth0|1", "include_totals": True, "per_page": 500},
            FakeResponse(
                200,
                json_body={"authenticators": [{"id": "am_1"}], "total": 1},
            ),
        )
        assert call.args[1] == f"{API}/users/auth0|1/authentication-methods"
        assert call.kwargs["params"]["per_page"] == "100"
        assert result["authentication_methods"] == [{"id": "am_1"}]
        assert result["total"] == 1
        assert "authenticators" not in result

    def test_get_authentication_method(self):
        result, call = _exec(
            "auth0.get_user_authentication_method",
            {"user_id": "auth0|1", "authentication_method_id": "totp|dev_1"},
            FakeResponse(200, json_body={"id": "totp|dev_1", "type": "totp"}),
        )
        assert call.args[1] == f"{API}/users/auth0|1/authentication-methods/totp|dev_1"
        assert result == {"authentication_method": {"id": "totp|dev_1", "type": "totp"}}

    def test_list_and_get_drop_totp_secret(self):
        result, _ = _exec(
            "auth0.list_user_authentication_methods",
            {"user_id": "auth0|1"},
            FakeResponse(200, json_body=[{"id": "totp|dev_1", "totp_secret": "SEED"}]),
        )
        assert result["authentication_methods"] == [{"id": "totp|dev_1"}]
        result, _ = _exec(
            "auth0.get_user_authentication_method",
            {"user_id": "auth0|1", "authentication_method_id": "totp|dev_1"},
            FakeResponse(200, json_body={"id": "totp|dev_1", "totp_secret": "SEED"}),
        )
        assert result == {"authentication_method": {"id": "totp|dev_1"}}

    def test_delete_authentication_method(self):
        result, call = _exec(
            "auth0.delete_user_authentication_method",
            {"user_id": "auth0|1", "authentication_method_id": "am_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/authentication-methods/am_1"
        assert result["deleted"] is True

    def test_delete_all_authentication_methods(self):
        _, call = _exec(
            "auth0.delete_user_authentication_methods",
            {"user_id": "auth0|1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/authentication-methods"

    def test_delete_authenticators(self):
        _, call = _exec(
            "auth0.delete_user_authenticators",
            {"user_id": "auth0|1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/authenticators"

    def test_delete_multifactor_provider(self):
        result, call = _exec(
            "auth0.delete_user_multifactor_provider",
            {"user_id": "auth0|1", "provider": "duo"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/multifactor/duo"
        assert result["provider"] == "duo"

    def test_multifactor_provider_enum_enforced(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.delete_user_multifactor_provider",
                {"user_id": "auth0|1", "provider": "../../clients"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalidate_remember_browser(self):
        result, call = _exec(
            "auth0.invalidate_user_remember_browser",
            {"user_id": "auth0|1"},
            FakeResponse(204),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == (
            f"{API}/users/auth0|1/multifactor/actions/invalidate-remember-browser"
        )
        assert result["invalidated"] is True


class TestUserSessionsAndTokens:
    def test_list_sessions_checkpoint(self):
        result, call = _exec(
            "auth0.list_user_sessions",
            {"user_id": "auth0|1", "from": "cur_1", "take": 500},
            FakeResponse(200, json_body={"sessions": [{"id": "s1"}], "next": "cur_2"}),
        )
        assert call.args[1] == f"{API}/users/auth0|1/sessions"
        assert call.kwargs["params"] == {"from": "cur_1", "take": "100"}
        assert result["sessions"] == [{"id": "s1"}]
        assert result["next"] == "cur_2"

    def test_delete_sessions(self):
        _, call = _exec(
            "auth0.delete_user_sessions", {"user_id": "auth0|1"}, FakeResponse(202)
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/sessions"

    def test_list_refresh_tokens_renamed(self):
        result, call = _exec(
            "auth0.list_user_refresh_tokens",
            {"user_id": "auth0|1"},
            FakeResponse(200, json_body={"tokens": [{"id": "rt_1"}]}),
        )
        assert call.args[1] == f"{API}/users/auth0|1/refresh-tokens"
        assert result["refresh_tokens"] == [{"id": "rt_1"}]
        assert "tokens" not in result

    def test_delete_refresh_tokens(self):
        _, call = _exec(
            "auth0.delete_user_refresh_tokens",
            {"user_id": "auth0|1"},
            FakeResponse(202),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/users/auth0|1/refresh-tokens"

    def test_revoke_access(self):
        result, call = _exec(
            "auth0.revoke_user_access",
            {"user_id": "auth0|1", "session_id": "s1", "preserve_refresh_tokens": 1},
            FakeResponse(202),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/users/auth0|1/revoke-access"
        assert call.kwargs["json"] == {
            "session_id": "s1",
            "preserve_refresh_tokens": True,
        }
        assert result["revoked"] is True

    def test_clear_risk_assessments(self):
        _, call = _exec(
            "auth0.clear_user_risk_assessments",
            {
                "user_id": "auth0|1",
                "connection": "Username-Password-Authentication",
                "assessors": ["new-device"],
            },
            FakeResponse(204),
        )
        assert call.args[1] == f"{API}/users/auth0|1/risk-assessments/clear"
        assert call.kwargs["json"] == {
            "connection": "Username-Password-Authentication",
            "assessors": ["new-device"],
        }


class TestUserBlocks:
    def test_get_by_user(self):
        result, call = _exec(
            "auth0.get_user_blocks",
            {"user_id": "auth0|1", "consider_brute_force_enablement": True},
            FakeResponse(200, json_body={"blocked_for": [{"ip": "10.0.0.1"}]}),
        )
        assert call.args[1] == f"{API}/user-blocks/auth0|1"
        assert call.kwargs["params"] == {"consider_brute_force_enablement": "true"}
        assert result == {"blocked_for": [{"ip": "10.0.0.1"}]}

    def test_unblock_user(self):
        _, call = _exec("auth0.unblock_user", {"user_id": "auth0|1"}, FakeResponse(204))
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/user-blocks/auth0|1"

    def test_get_by_identifier(self):
        result, call = _exec(
            "auth0.get_user_blocks_by_identifier",
            {"identifier": "a@acme.com"},
            FakeResponse(200, json_body={"blocked_for": []}),
        )
        assert call.args[1] == f"{API}/user-blocks"
        assert call.kwargs["params"] == {"identifier": "a@acme.com"}
        assert result == {"blocked_for": []}

    def test_unblock_by_identifier(self):
        _, call = _exec(
            "auth0.unblock_user_by_identifier",
            {"identifier": "a@acme.com"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {"identifier": "a@acme.com"}


class TestIpBlocks:
    def test_blocked(self):
        result, call = _exec(
            "auth0.check_ip_blocked", {"ip": "10.0.0.1"}, FakeResponse(200)
        )
        assert call.args[1] == f"{API}/anomaly/blocks/ips/10.0.0.1"
        assert result == {"ip": "10.0.0.1", "blocked": True}

    def test_not_blocked_on_404(self):
        result, _ = _exec(
            "auth0.check_ip_blocked",
            {"ip": "2001:db8::1"},
            FakeResponse(404, json_body={"message": "not found"}),
        )
        assert result == {"ip": "2001:db8::1", "blocked": False}

    def test_auth_error_still_surfaces(self):
        session = fake_session(
            [_token_response(), FakeResponse(403), _token_response(), FakeResponse(403)]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.check_ip_blocked", {"ip": "10.0.0.1"}, _credentials()
            )
        assert exc.value.code == INVALID_TOKEN

    def test_rejects_non_ip(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.unblock_ip", {"ip": "../users"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_unblock(self):
        result, call = _exec("auth0.unblock_ip", {"ip": "10.0.0.1"}, FakeResponse(204))
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/anomaly/blocks/ips/10.0.0.1"
        assert result["unblocked"] is True


class TestRoles:
    _PERMS = [{"resource_server_identifier": "https://api/", "permission_name": "a"}]

    def test_get(self):
        result, call = _exec(
            "auth0.get_role",
            {"role_id": "rol_1"},
            FakeResponse(200, json_body={"id": "rol_1", "name": "admin"}),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API}/roles/rol_1"
        assert result == {"role": {"id": "rol_1", "name": "admin"}}

    def test_create(self):
        result, call = _exec(
            "auth0.create_role",
            {"name": "viewer", "description": "Read only"},
            FakeResponse(200, json_body={"id": "rol_2", "name": "viewer"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/roles"
        assert call.kwargs["json"] == {"name": "viewer", "description": "Read only"}
        assert result["role"]["id"] == "rol_2"

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_role", {"role_id": "rol_1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, call = _exec(
            "auth0.update_role",
            {"role_id": "rol_1", "description": "New"},
            FakeResponse(200, json_body={"id": "rol_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/roles/rol_1"
        assert call.kwargs["json"] == {"description": "New"}

    def test_delete(self):
        result, call = _exec(
            "auth0.delete_role", {"role_id": "rol_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/roles/rol_1"
        assert result == {"deleted": True, "role_id": "rol_1"}

    def test_add_permissions(self):
        _, call = _exec(
            "auth0.add_role_permissions",
            {"role_id": "rol_1", "permissions": self._PERMS},
            FakeResponse(201),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/roles/rol_1/permissions"
        assert call.kwargs["json"] == {"permissions": self._PERMS}

    def test_remove_permissions(self):
        _, call = _exec(
            "auth0.remove_role_permissions",
            {"role_id": "rol_1", "permissions": self._PERMS},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.kwargs["json"] == {"permissions": self._PERMS}

    def test_assign_users(self):
        result, call = _exec(
            "auth0.assign_role_users",
            {"role_id": "rol_1", "users": ["auth0|1", "auth0|2"]},
            FakeResponse(200),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/roles/rol_1/users"
        assert call.kwargs["json"] == {"users": ["auth0|1", "auth0|2"]}
        assert result["assigned"] is True

    def test_assign_users_requires_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.assign_role_users",
                {"role_id": "rol_1", "users": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestOrganizations:
    def test_get(self):
        result, call = _exec(
            "auth0.get_organization",
            {"organization_id": "org_1"},
            FakeResponse(200, json_body={"id": "org_1", "name": "acme"}),
        )
        assert call.args[1] == f"{API}/organizations/org_1"
        assert result == {"organization": {"id": "org_1", "name": "acme"}}

    def test_get_by_name(self):
        _, call = _exec(
            "auth0.get_organization_by_name",
            {"name": "acme"},
            FakeResponse(200, json_body={"id": "org_1"}),
        )
        assert call.args[1] == f"{API}/organizations/name/acme"

    def test_create(self):
        result, call = _exec(
            "auth0.create_organization",
            {
                "name": "acme",
                "display_name": "Acme",
                "metadata": {"tier": "gold"},
                "enabled_connections": [{"connection_id": "con_1"}],
            },
            FakeResponse(201, json_body={"id": "org_1"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/organizations"
        assert call.kwargs["json"] == {
            "name": "acme",
            "display_name": "Acme",
            "metadata": {"tier": "gold"},
            "enabled_connections": [{"connection_id": "con_1"}],
        }
        assert result["organization"]["id"] == "org_1"

    def test_create_rejects_non_object_branding(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_organization",
                {"name": "acme", "branding": "red"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, call = _exec(
            "auth0.update_organization",
            {"organization_id": "org_1", "display_name": "Acme Inc"},
            FakeResponse(200, json_body={"id": "org_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/organizations/org_1"
        assert call.kwargs["json"] == {"display_name": "Acme Inc"}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_organization",
                {"organization_id": "org_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        result, call = _exec(
            "auth0.delete_organization",
            {"organization_id": "org_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "organization_id": "org_1"}

    def test_list_members_checkpoint(self):
        result, call = _exec(
            "auth0.list_organization_members",
            {"organization_id": "org_1", "take": 50, "from": "abc"},
            FakeResponse(
                200, json_body={"members": [{"user_id": "auth0|1"}], "next": "def"}
            ),
        )
        assert call.args[1] == f"{API}/organizations/org_1/members"
        assert call.kwargs["params"] == {"take": "50", "from": "abc"}
        assert result["members"] == [{"user_id": "auth0|1"}]
        assert result["next"] == "def"

    def test_add_members(self):
        _, call = _exec(
            "auth0.add_organization_members",
            {"organization_id": "org_1", "members": ["auth0|1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/organizations/org_1/members"
        assert call.kwargs["json"] == {"members": ["auth0|1"]}

    def test_remove_members(self):
        _, call = _exec(
            "auth0.remove_organization_members",
            {"organization_id": "org_1", "members": ["auth0|1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.kwargs["json"] == {"members": ["auth0|1"]}

    def test_member_roles(self):
        result, call = _exec(
            "auth0.list_organization_member_roles",
            {"organization_id": "org_1", "user_id": "auth0|1"},
            FakeResponse(200, json_body=[{"id": "rol_1"}]),
        )
        assert call.args[1] == f"{API}/organizations/org_1/members/auth0|1/roles"
        assert result == {"roles": [{"id": "rol_1"}]}

    def test_assign_member_roles(self):
        result, call = _exec(
            "auth0.assign_organization_member_roles",
            {"organization_id": "org_1", "user_id": "auth0|1", "roles": ["rol_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/organizations/org_1/members/auth0|1/roles"
        assert call.kwargs["json"] == {"roles": ["rol_1"]}
        assert result["assigned"] is True

    def test_remove_member_roles(self):
        result, call = _exec(
            "auth0.remove_organization_member_roles",
            {"organization_id": "org_1", "user_id": "auth0|1", "roles": ["rol_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result["removed"] is True


class TestOrganizationInvitations:
    _INVITE = {
        "id": "uinv_1",
        "invitee": {"email": "a@acme.com"},
        "invitation_url": "https://acme.com/login?invitation=TICKET",
        "ticket_id": "tick_1",
    }

    def test_list_drops_invitation_url(self):
        result, call = _exec(
            "auth0.list_organization_invitations",
            {"organization_id": "org_1", "sort": "created_at:-1"},
            FakeResponse(200, json_body=[self._INVITE]),
        )
        assert call.args[1] == f"{API}/organizations/org_1/invitations"
        assert call.kwargs["params"] == {"sort": "created_at:-1"}
        assert "invitation_url" not in result["invitations"][0]
        assert result["invitations"][0]["id"] == "uinv_1"

    def test_get_drops_invitation_url(self):
        result, call = _exec(
            "auth0.get_organization_invitation",
            {"organization_id": "org_1", "invitation_id": "uinv_1"},
            FakeResponse(200, json_body=self._INVITE),
        )
        assert call.args[1] == f"{API}/organizations/org_1/invitations/uinv_1"
        assert "TICKET" not in str(result)

    def test_create(self):
        result, call = _exec(
            "auth0.create_organization_invitation",
            {
                "organization_id": "org_1",
                "inviter_name": "Ops",
                "invitee_email": "a@acme.com",
                "client_id": "cl_1",
                "roles": ["rol_1"],
                "ttl_sec": 9999999,
            },
            FakeResponse(200, json_body=self._INVITE),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/organizations/org_1/invitations"
        assert call.kwargs["json"] == {
            "inviter": {"name": "Ops"},
            "invitee": {"email": "a@acme.com"},
            "client_id": "cl_1",
            "send_invitation_email": True,
            "ttl_sec": 2592000,
            "roles": ["rol_1"],
        }
        assert "invitation_url" not in result["invitation"]

    def test_create_requires_client_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_organization_invitation",
                {
                    "organization_id": "org_1",
                    "inviter_name": "Ops",
                    "invitee_email": "a@acme.com",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        _, call = _exec(
            "auth0.delete_organization_invitation",
            {"organization_id": "org_1", "invitation_id": "uinv_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/organizations/org_1/invitations/uinv_1"


class TestOrganizationConnections:
    def test_list(self):
        result, call = _exec(
            "auth0.list_organization_connections",
            {"organization_id": "org_1", "per_page": 5},
            FakeResponse(200, json_body=[{"connection_id": "con_1"}]),
        )
        assert call.args[1] == f"{API}/organizations/org_1/enabled_connections"
        assert call.kwargs["params"] == {"per_page": "5"}
        assert result == {"enabled_connections": [{"connection_id": "con_1"}]}

    def test_get(self):
        result, call = _exec(
            "auth0.get_organization_connection",
            {"organization_id": "org_1", "connection_id": "con_1"},
            FakeResponse(200, json_body={"connection_id": "con_1"}),
        )
        assert call.args[1] == f"{API}/organizations/org_1/enabled_connections/con_1"
        assert result == {"enabled_connection": {"connection_id": "con_1"}}

    def test_add(self):
        _, call = _exec(
            "auth0.add_organization_connection",
            {
                "organization_id": "org_1",
                "connection_id": "con_1",
                "assign_membership_on_login": True,
            },
            FakeResponse(201, json_body={"connection_id": "con_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "connection_id": "con_1",
            "assign_membership_on_login": True,
        }

    def test_update(self):
        _, call = _exec(
            "auth0.update_organization_connection",
            {"organization_id": "org_1", "connection_id": "con_1", "show_as_button": 0},
            FakeResponse(200, json_body={"connection_id": "con_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"show_as_button": False}

    def test_update_requires_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_organization_connection",
                {"organization_id": "org_1", "connection_id": "con_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove(self):
        result, call = _exec(
            "auth0.remove_organization_connection",
            {"organization_id": "org_1", "connection_id": "con_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result["removed"] is True


_SECRET_CLIENT = {
    "client_id": "cl_1",
    "name": "App",
    "client_secret": "should-not-leak",
    "signing_keys": [{"cert": "should-not-leak"}],
    "addons": {"firebase": {"private_key": "should-not-leak"}},
    "callbacks": ["https://app/cb"],
}


class TestClients:
    def test_get_scrubs_secrets(self):
        result, call = _exec(
            "auth0.get_client",
            {"client_id": "cl_1", "fields": ["name", "callbacks"]},
            FakeResponse(200, json_body=_SECRET_CLIENT),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API}/clients/cl_1"
        assert call.kwargs["params"] == {"fields": "name,callbacks"}
        assert "should-not-leak" not in str(result)
        assert result["client"]["callbacks"] == ["https://app/cb"]

    def test_create(self):
        result, call = _exec(
            "auth0.create_client",
            {
                "name": "App",
                "app_type": "spa",
                "callbacks": ["https://app/cb"],
                "oidc_conformant": 1,
                "client_metadata": {"team": "web"},
            },
            FakeResponse(201, json_body=_SECRET_CLIENT),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/clients"
        assert call.kwargs["json"] == {
            "name": "App",
            "app_type": "spa",
            "callbacks": ["https://app/cb"],
            "oidc_conformant": True,
            "client_metadata": {"team": "web"},
        }
        assert "should-not-leak" not in str(result)

    def test_create_rejects_non_list_callbacks(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_client",
                {"name": "App", "callbacks": "https://app/cb"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, call = _exec(
            "auth0.update_client",
            {"client_id": "cl_1", "web_origins": ["https://app"]},
            FakeResponse(200, json_body=_SECRET_CLIENT),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/clients/cl_1"
        assert call.kwargs["json"] == {"web_origins": ["https://app"]}

    def test_create_links_agent(self):
        _, call = _exec(
            "auth0.create_client",
            {"name": "Bot", "agent_id": "agt_1"},
            FakeResponse(201, json_body=_SECRET_CLIENT),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/clients"
        assert call.kwargs["json"] == {"name": "Bot", "agent_id": "agt_1"}

    def test_update_links_and_unlinks_agent(self):
        result, call = _exec(
            "auth0.update_client",
            {"client_id": "cl_1", "agent_id": "agt_1"},
            FakeResponse(200, json_body=_SECRET_CLIENT),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"agent_id": "agt_1"}
        assert "should-not-leak" not in str(result)
        _, call = _exec(
            "auth0.update_client",
            {"client_id": "cl_1", "agent_id": None},
            FakeResponse(200, json_body=_SECRET_CLIENT),
        )
        assert call.args[1] == f"{API}/clients/cl_1"
        assert call.kwargs["json"] == {"agent_id": None}

    def test_update_rejects_non_string_agent_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_client",
                {"client_id": "cl_1", "agent_id": 5},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_client", {"client_id": "cl_1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        result, call = _exec(
            "auth0.delete_client", {"client_id": "cl_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "client_id": "cl_1"}

    def test_rotate_secret_does_not_return_new_secret(self):
        result, call = _exec(
            "auth0.rotate_client_secret",
            {"client_id": "cl_1"},
            FakeResponse(200, json_body=_SECRET_CLIENT),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/clients/cl_1/rotate-secret"
        assert result["rotated"] is True
        assert "should-not-leak" not in str(result)


class TestClientCredentials:
    def test_list(self):
        result, call = _exec(
            "auth0.list_client_credentials",
            {"client_id": "cl_1"},
            FakeResponse(200, json_body=[{"id": "cred_1"}]),
        )
        assert call.args[1] == f"{API}/clients/cl_1/credentials"
        assert result == {"credentials": [{"id": "cred_1"}]}

    def test_get(self):
        _, call = _exec(
            "auth0.get_client_credential",
            {"client_id": "cl_1", "credential_id": "cred_1"},
            FakeResponse(200, json_body={"id": "cred_1"}),
        )
        assert call.args[1] == f"{API}/clients/cl_1/credentials/cred_1"

    def test_create(self):
        _, call = _exec(
            "auth0.create_client_credential",
            {
                "client_id": "cl_1",
                "credential_type": "public_key",
                "pem": "-----BEGIN PUBLIC KEY-----",
                "alg": "RS256",
            },
            FakeResponse(201, json_body={"id": "cred_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "credential_type": "public_key",
            "pem": "-----BEGIN PUBLIC KEY-----",
            "alg": "RS256",
        }

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_client_credential",
                {"client_id": "cl_1", "credential_type": "client_secret"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_can_clear_expiry(self):
        _, call = _exec(
            "auth0.update_client_credential",
            {"client_id": "cl_1", "credential_id": "cred_1", "expires_at": None},
            FakeResponse(201, json_body={"id": "cred_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"expires_at": None}

    def test_update_requires_expires_at_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_client_credential",
                {"client_id": "cl_1", "credential_id": "cred_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        _, call = _exec(
            "auth0.delete_client_credential",
            {"client_id": "cl_1", "credential_id": "cred_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/clients/cl_1/credentials/cred_1"


class TestClientGrants:
    def test_list_filters(self):
        result, call = _exec(
            "auth0.list_client_grants",
            {"audience": "https://api/", "allow_any_organization": False, "take": 10},
            FakeResponse(
                200, json_body={"client_grants": [{"id": "cgr_1"}], "next": "n"}
            ),
        )
        assert call.args[1] == f"{API}/client-grants"
        assert call.kwargs["params"] == {
            "take": "10",
            "audience": "https://api/",
            "allow_any_organization": "false",
        }
        assert result["client_grants"] == [{"id": "cgr_1"}]
        assert result["next"] == "n"

    def test_get(self):
        result, call = _exec(
            "auth0.get_client_grant",
            {"client_grant_id": "cgr_1"},
            FakeResponse(200, json_body={"id": "cgr_1"}),
        )
        assert call.args[1] == f"{API}/client-grants/cgr_1"
        assert result == {"client_grant": {"id": "cgr_1"}}

    def test_create(self):
        _, call = _exec(
            "auth0.create_client_grant",
            {"client_id": "cl_1", "audience": "https://api/", "scope": ["read:x"]},
            FakeResponse(201, json_body={"id": "cgr_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "client_id": "cl_1",
            "audience": "https://api/",
            "scope": ["read:x"],
        }

    def test_update(self):
        _, call = _exec(
            "auth0.update_client_grant",
            {"client_grant_id": "cgr_1", "scope": ["read:x", "write:x"]},
            FakeResponse(200, json_body={"id": "cgr_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"scope": ["read:x", "write:x"]}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_client_grant",
                {"client_grant_id": "cgr_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        _, call = _exec(
            "auth0.delete_client_grant", {"client_grant_id": "cgr_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/client-grants/cgr_1"

    def test_list_organizations(self):
        result, call = _exec(
            "auth0.list_client_grant_organizations",
            {"client_grant_id": "cgr_1"},
            FakeResponse(200, json_body=[{"id": "org_1"}]),
        )
        assert call.args[1] == f"{API}/client-grants/cgr_1/organizations"
        assert result == {"organizations": [{"id": "org_1"}]}


class TestResourceServers:
    _RS = {
        "id": "rs_1",
        "identifier": "https://api/",
        "signing_secret": "should-not-leak",
    }

    def test_get_scrubs_signing_secret(self):
        result, call = _exec(
            "auth0.get_resource_server",
            {"resource_server_id": "rs_1"},
            FakeResponse(200, json_body=self._RS),
        )
        assert call.args[1] == f"{API}/resource-servers/rs_1"
        assert result == {
            "resource_server": {"id": "rs_1", "identifier": "https://api/"}
        }

    def test_identifier_url_is_encoded(self):
        _, call = _exec(
            "auth0.get_resource_server",
            {"resource_server_id": "https://api.acme.com/"},
            FakeResponse(200, json_body=self._RS),
        )
        assert call.args[1] == f"{API}/resource-servers/https%3A%2F%2Fapi.acme.com%2F"

    def test_create(self):
        result, call = _exec(
            "auth0.create_resource_server",
            {
                "identifier": "https://api/",
                "name": "API",
                "scopes": [{"value": "read:x"}],
                "token_lifetime": 99999999,
                "enforce_policies": True,
            },
            FakeResponse(201, json_body=self._RS),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/resource-servers"
        assert call.kwargs["json"] == {
            "identifier": "https://api/",
            "name": "API",
            "scopes": [{"value": "read:x"}],
            "enforce_policies": True,
            "token_lifetime": 2592000,
        }
        assert "signing_secret" not in result["resource_server"]

    def test_update(self):
        _, call = _exec(
            "auth0.update_resource_server",
            {"resource_server_id": "rs_1", "token_dialect": "access_token_authz"},
            FakeResponse(200, json_body=self._RS),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"token_dialect": "access_token_authz"}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_resource_server",
                {"resource_server_id": "rs_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        _, call = _exec(
            "auth0.delete_resource_server",
            {"resource_server_id": "rs_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/resource-servers/rs_1"


class TestLogsAndStats:
    def test_get_log(self):
        result, call = _exec(
            "auth0.get_log",
            {"log_id": "9001"},
            FakeResponse(200, json_body={"log_id": "9001", "type": "s"}),
        )
        assert call.args[1] == f"{API}/logs/9001"
        assert result == {"log": {"log_id": "9001", "type": "s"}}

    def test_active_users(self):
        result, call = _exec(
            "auth0.get_active_users_count", {}, FakeResponse(200, json_body=42)
        )
        assert call.args[1] == f"{API}/stats/active-users"
        assert result == {"active_users": 42}

    def test_daily_stats(self):
        result, call = _exec(
            "auth0.get_daily_stats",
            {"from": "20260101", "to": "20260131"},
            FakeResponse(200, json_body=[{"date": "2026-01-01", "logins": 3}]),
        )
        assert call.args[1] == f"{API}/stats/daily"
        assert call.kwargs["params"] == {"from": "20260101", "to": "20260131"}
        assert result == {"days": [{"date": "2026-01-01", "logins": 3}]}

    def test_daily_stats_rejects_bad_date(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_daily_stats", {"from": "2026-01-01"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestGrantsAndDevices:
    def test_list_grants(self):
        result, call = _exec(
            "auth0.list_grants",
            {"user_id": "auth0|1", "per_page": 10},
            FakeResponse(200, json_body=[{"id": "g1"}]),
        )
        assert call.args[1] == f"{API}/grants"
        assert call.kwargs["params"] == {"per_page": "10", "user_id": "auth0|1"}
        assert result == {"grants": [{"id": "g1"}]}

    def test_delete_grant(self):
        _, call = _exec("auth0.delete_grant", {"grant_id": "g1"}, FakeResponse(204))
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/grants/g1"

    def test_delete_user_grants(self):
        result, call = _exec(
            "auth0.delete_user_grants", {"user_id": "auth0|1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/grants"
        assert call.kwargs["params"] == {"user_id": "auth0|1"}
        assert result["deleted"] is True

    def test_list_device_credentials(self):
        result, call = _exec(
            "auth0.list_device_credentials",
            {"user_id": "auth0|1", "type": "refresh_token", "include_totals": True},
            FakeResponse(
                200, json_body={"device_credentials": [{"id": "dcr_1"}], "total": 1}
            ),
        )
        assert call.args[1] == f"{API}/device-credentials"
        assert call.kwargs["params"] == {
            "include_totals": "true",
            "user_id": "auth0|1",
            "type": "refresh_token",
        }
        assert result["device_credentials"] == [{"id": "dcr_1"}]

    def test_delete_device_credential(self):
        _, call = _exec(
            "auth0.delete_device_credential",
            {"device_credential_id": "dcr_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/device-credentials/dcr_1"


class TestSessionsAndRefreshTokens:
    def test_get_session(self):
        result, call = _exec(
            "auth0.get_session",
            {"session_id": "s1"},
            FakeResponse(200, json_body={"id": "s1", "user_id": "auth0|1"}),
        )
        assert call.args[1] == f"{API}/sessions/s1"
        assert result["session"]["id"] == "s1"

    def test_delete_session(self):
        _, call = _exec("auth0.delete_session", {"session_id": "s1"}, FakeResponse(204))
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/sessions/s1"

    def test_revoke_session(self):
        _, call = _exec("auth0.revoke_session", {"session_id": "s1"}, FakeResponse(202))
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/sessions/s1/revoke"

    def test_list_refresh_tokens(self):
        result, call = _exec(
            "auth0.list_refresh_tokens",
            {"user_id": "auth0|1", "client_id": "cl_1", "take": 5},
            FakeResponse(
                200, json_body={"refresh_tokens": [{"id": "rt_1"}], "next": "n2"}
            ),
        )
        assert call.args[1] == f"{API}/refresh-tokens"
        assert call.kwargs["params"] == {
            "user_id": "auth0|1",
            "client_id": "cl_1",
            "take": "5",
        }
        assert result["refresh_tokens"] == [{"id": "rt_1"}]
        assert result["next"] == "n2"

    def test_list_refresh_tokens_requires_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.list_refresh_tokens", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_refresh_token(self):
        _, call = _exec(
            "auth0.get_refresh_token",
            {"refresh_token_id": "rt_1"},
            FakeResponse(200, json_body={"id": "rt_1"}),
        )
        assert call.args[1] == f"{API}/refresh-tokens/rt_1"

    def test_delete_refresh_token(self):
        _, call = _exec(
            "auth0.delete_refresh_token",
            {"refresh_token_id": "rt_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"

    def test_revoke_refresh_tokens(self):
        result, call = _exec(
            "auth0.revoke_refresh_tokens",
            {"ids": ["rt_1", "rt_2"]},
            FakeResponse(202),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/refresh-tokens/revoke"
        assert call.kwargs["json"] == {"ids": ["rt_1", "rt_2"]}
        assert result["revoked"] is True

    def test_revoke_refresh_tokens_requires_selector(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.revoke_refresh_tokens", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestJobs:
    def test_get_job(self):
        result, call = _exec(
            "auth0.get_job",
            {"job_id": "job_1"},
            FakeResponse(200, json_body={"id": "job_1", "status": "completed"}),
        )
        assert call.args[1] == f"{API}/jobs/job_1"
        assert result["job"]["status"] == "completed"

    def test_job_errors_list(self):
        result, call = _exec(
            "auth0.list_job_errors",
            {"job_id": "job_1"},
            FakeResponse(200, json_body=[{"errors": [{"code": "X"}]}]),
        )
        assert call.args[1] == f"{API}/jobs/job_1/errors"
        assert result == {"errors": [{"errors": [{"code": "X"}]}]}

    def test_job_errors_none(self):
        result, _ = _exec(
            "auth0.list_job_errors", {"job_id": "job_1"}, FakeResponse(204)
        )
        assert result == {"errors": [], "job": None}

    def test_create_users_export(self):
        result, call = _exec(
            "auth0.create_users_export",
            {
                "connection_id": "con_1",
                "format": "csv",
                "limit": 0,
                "fields": [{"name": "email", "export_as": "Email"}],
            },
            FakeResponse(200, json_body={"id": "job_1", "status": "pending"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/jobs/users-exports"
        assert call.kwargs["json"] == {
            "connection_id": "con_1",
            "format": "csv",
            "limit": 1,
            "fields": [{"name": "email", "export_as": "Email"}],
        }
        assert result["job"]["id"] == "job_1"

    def test_create_users_export_rejects_nameless_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_users_export",
                {"fields": [{"export_as": "Email"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_verification_email(self):
        _, call = _exec(
            "auth0.send_verification_email",
            {"user_id": "auth0|1", "client_id": "cl_1"},
            FakeResponse(201, json_body={"id": "job_2", "type": "verification_email"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/jobs/verification-email"
        assert call.kwargs["json"] == {"user_id": "auth0|1", "client_id": "cl_1"}


_ACTION = {
    "id": "act_1",
    "name": "enrich",
    "code": "exports.onExecutePostLogin = async () => {}",
    "secrets": [{"name": "API_KEY", "value": "should-not-leak", "updated_at": "t"}],
}


class TestActions:
    def test_get_scrubs_secret_values(self):
        result, call = _exec(
            "auth0.get_action",
            {"action_id": "act_1"},
            FakeResponse(200, json_body=_ACTION),
        )
        assert call.args[1] == f"{API}/actions/actions/act_1"
        assert result["action"]["secrets"] == [{"name": "API_KEY", "updated_at": "t"}]
        assert "should-not-leak" not in str(result)

    def test_create(self):
        triggers = [{"id": "post-login", "version": "v3"}]
        result, call = _exec(
            "auth0.create_action",
            {
                "name": "enrich",
                "supported_triggers": triggers,
                "code": "x",
                "runtime": "node22",
                "secrets": [{"name": "API_KEY", "value": "v"}],
                "deploy": True,
            },
            FakeResponse(201, json_body=_ACTION),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/actions/actions"
        assert call.kwargs["json"] == {
            "name": "enrich",
            "supported_triggers": triggers,
            "code": "x",
            "runtime": "node22",
            "secrets": [{"name": "API_KEY", "value": "v"}],
            "deploy": True,
        }
        assert "should-not-leak" not in str(result)

    def test_create_requires_triggers(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.create_action", {"name": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, call = _exec(
            "auth0.update_action",
            {"action_id": "act_1", "code": "y"},
            FakeResponse(200, json_body=_ACTION),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"code": "y"}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_action", {"action_id": "act_1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_force(self):
        _, call = _exec(
            "auth0.delete_action",
            {"action_id": "act_1", "force": True},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {"force": "true"}

    def test_deploy(self):
        result, call = _exec(
            "auth0.deploy_action",
            {"action_id": "act_1"},
            FakeResponse(202, json_body={"id": "ver_1", "secrets": _ACTION["secrets"]}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/actions/actions/act_1/deploy"
        assert "should-not-leak" not in str(result)

    def test_test_action(self):
        result, call = _exec(
            "auth0.test_action",
            {"action_id": "act_1", "payload": {"event": {}}},
            FakeResponse(200, json_body={"payload": {"logs": "ok"}}),
        )
        assert call.args[1] == f"{API}/actions/actions/act_1/test"
        assert call.kwargs["json"] == {"payload": {"event": {}}}
        assert result == {"result": {"logs": "ok"}}

    def test_list_versions(self):
        result, call = _exec(
            "auth0.list_action_versions",
            {"action_id": "act_1", "per_page": 5, "include_totals": True},
            FakeResponse(
                200,
                json_body={
                    "versions": [{"id": "ver_1", "secrets": _ACTION["secrets"]}],
                    "total": 1,
                    "page": 0,
                    "per_page": 5,
                },
            ),
        )
        assert call.args[1] == f"{API}/actions/actions/act_1/versions"
        assert call.kwargs["params"] == {"per_page": "5"}
        assert result["total"] == 1
        assert "should-not-leak" not in str(result)

    def test_get_version(self):
        _, call = _exec(
            "auth0.get_action_version",
            {"action_id": "act_1", "version_id": "ver_1"},
            FakeResponse(200, json_body={"id": "ver_1"}),
        )
        assert call.args[1] == f"{API}/actions/actions/act_1/versions/ver_1"

    def test_deploy_version(self):
        _, call = _exec(
            "auth0.deploy_action_version",
            {"action_id": "act_1", "version_id": "ver_1", "update_draft": True},
            FakeResponse(202, json_body={"id": "ver_1"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/actions/actions/act_1/versions/ver_1/deploy"
        assert call.kwargs["json"] == {"update_draft": True}

    def test_get_execution(self):
        result, call = _exec(
            "auth0.get_action_execution",
            {"execution_id": "exe_1"},
            FakeResponse(200, json_body={"id": "exe_1", "status": "final"}),
        )
        assert call.args[1] == f"{API}/actions/executions/exe_1"
        assert result["execution"]["status"] == "final"

    def test_list_triggers(self):
        result, call = _exec(
            "auth0.list_action_triggers",
            {},
            FakeResponse(200, json_body={"triggers": [{"id": "post-login"}]}),
        )
        assert call.args[1] == f"{API}/actions/triggers"
        assert result == {"triggers": [{"id": "post-login"}]}

    def test_list_bindings(self):
        result, call = _exec(
            "auth0.list_trigger_bindings",
            {"trigger_id": "post-login"},
            FakeResponse(200, json_body={"bindings": [{"id": "b1"}], "total": 1}),
        )
        assert call.args[1] == f"{API}/actions/triggers/post-login/bindings"
        assert result["bindings"] == [{"id": "b1"}]

    def test_update_bindings(self):
        result, call = _exec(
            "auth0.update_trigger_bindings",
            {
                "trigger_id": "post-login",
                "bindings": [
                    {"ref": {"type": "action_name", "value": "enrich"}, "extra": 1}
                ],
            },
            FakeResponse(200, json_body={"bindings": [{"id": "b1"}]}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "bindings": [{"ref": {"type": "action_name", "value": "enrich"}}]
        }
        assert result == {"bindings": [{"id": "b1"}]}

    def test_update_bindings_rejects_bad_ref(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_trigger_bindings",
                {"trigger_id": "post-login", "bindings": [{"ref": {"type": "url"}}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_bindings_requires_bindings(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_trigger_bindings",
                {"trigger_id": "post-login"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestAttackProtection:
    def test_get_setting(self):
        result, call = _exec(
            "auth0.get_attack_protection_setting",
            {"feature": "bot-detection"},
            FakeResponse(200, json_body={"bot_detection_level": "medium"}),
        )
        assert call.args[1] == f"{API}/attack-protection/bot-detection"
        assert result == {
            "feature": "bot-detection",
            "settings": {"bot_detection_level": "medium"},
        }

    def test_get_rejects_unknown_feature(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_attack_protection_setting",
                {"feature": "captcha"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_brute_force(self):
        _, call = _exec(
            "auth0.update_brute_force_protection",
            {"enabled": True, "shields": ["block"], "max_attempts": 500},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/attack-protection/brute-force-protection"
        assert call.kwargs["json"] == {
            "enabled": True,
            "shields": ["block"],
            "max_attempts": 100,
        }

    def test_update_suspicious_ip(self):
        _, call = _exec(
            "auth0.update_suspicious_ip_throttling",
            {"allowlist": ["10.0.0.0/8"]},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{API}/attack-protection/suspicious-ip-throttling"
        assert call.kwargs["json"] == {"allowlist": ["10.0.0.0/8"]}

    def test_update_breached_password(self):
        _, call = _exec(
            "auth0.update_breached_password_detection",
            {"method": "standard", "shields": ["admin_notification"]},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{API}/attack-protection/breached-password-detection"
        assert call.kwargs["json"] == {
            "shields": ["admin_notification"],
            "method": "standard",
        }

    def test_update_bot_detection(self):
        _, call = _exec(
            "auth0.update_bot_detection",
            {"bot_detection_level": "high", "monitoring_mode_enabled": False},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{API}/attack-protection/bot-detection"
        assert call.kwargs["json"] == {
            "bot_detection_level": "high",
            "monitoring_mode_enabled": False,
        }

    def test_update_requires_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_bot_detection", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestGroups:
    def test_list_groups(self):
        result, call = _exec(
            "auth0.list_groups",
            {"connection_id": "con_1", "search": "eng", "take": 500, "from": "c1"},
            FakeResponse(200, json_body={"groups": [{"id": "grp_1"}], "next": "c2"}),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API}/groups"
        assert call.kwargs["params"] == {
            "from": "c1",
            "take": "100",
            "connection_id": "con_1",
            "search": "eng",
        }
        assert result["groups"] == [{"id": "grp_1"}]
        assert result["next"] == "c2"

    def test_get_and_delete_group(self):
        result, call = _exec(
            "auth0.get_group",
            {"group_id": "grp/1"},
            FakeResponse(200, json_body={"id": "grp_1"}),
        )
        assert call.args[1] == f"{API}/groups/grp%2F1"
        assert result == {"group": {"id": "grp_1"}}
        result, call = _exec(
            "auth0.delete_group", {"group_id": "grp_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "group_id": "grp_1"}

    def test_list_group_members(self):
        result, call = _exec(
            "auth0.list_group_members",
            {"group_id": "grp_1", "fields": ["user_id"], "include_fields": True},
            FakeResponse(200, json_body={"members": [{"user_id": "u1"}]}),
        )
        assert call.args[1] == f"{API}/groups/grp_1/members"
        assert call.kwargs["params"] == {"fields": "user_id", "include_fields": "true"}
        assert result["members"] == [{"user_id": "u1"}]

    def test_group_roles(self):
        result, call = _exec(
            "auth0.list_group_roles",
            {"group_id": "grp_1"},
            FakeResponse(200, json_body={"roles": [{"id": "rol_1"}]}),
        )
        assert call.args[1] == f"{API}/groups/grp_1/roles"
        assert result["roles"] == [{"id": "rol_1"}]
        result, call = _exec(
            "auth0.assign_group_roles",
            {"group_id": "grp_1", "roles": ["rol_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"roles": ["rol_1"]}
        assert result["assigned"] is True
        _, call = _exec(
            "auth0.remove_group_roles",
            {"group_id": "grp_1", "roles": ["rol_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API}/groups/grp_1/roles"

    def test_assign_group_roles_requires_roles(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.assign_group_roles",
                {"group_id": "grp_1", "roles": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_role_groups(self):
        result, call = _exec(
            "auth0.list_role_groups",
            {"role_id": "rol_1", "take": 10},
            FakeResponse(200, json_body={"groups": [{"id": "grp_1"}]}),
        )
        assert call.args[1] == f"{API}/roles/rol_1/groups"
        assert call.kwargs["params"] == {"take": "10"}
        assert result["groups"] == [{"id": "grp_1"}]
        _, call = _exec(
            "auth0.assign_role_groups",
            {"role_id": "rol_1", "groups": ["grp_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"groups": ["grp_1"]}
        result, call = _exec(
            "auth0.remove_role_groups",
            {"role_id": "rol_1", "groups": ["grp_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"removed": True, "role_id": "rol_1", "groups": ["grp_1"]}


class TestUserEffectiveAccess:
    def test_list_user_groups(self):
        result, call = _exec(
            "auth0.list_user_groups",
            {"user_id": "auth0|u1", "per_page": 5},
            FakeResponse(200, json_body=[{"id": "grp_1"}]),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/groups"
        assert call.kwargs["params"] == {"per_page": "5"}
        assert result == {"groups": [{"id": "grp_1"}]}

    def test_effective_roles_and_sources(self):
        result, call = _exec(
            "auth0.list_user_effective_roles",
            {"user_id": "auth0|u1"},
            FakeResponse(200, json_body={"roles": [{"id": "rol_1"}], "next": None}),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/effective-roles"
        assert result["roles"] == [{"id": "rol_1"}]
        _, call = _exec(
            "auth0.list_user_role_source_groups",
            {"user_id": "auth0|u1", "role_id": "rol_1"},
            FakeResponse(200, json_body={"groups": []}),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/effective-roles/sources/groups"
        assert call.kwargs["params"] == {"role_id": "rol_1"}

    def test_effective_permissions(self):
        result, call = _exec(
            "auth0.list_user_effective_permissions",
            {"user_id": "auth0|u1", "resource_server_identifier": "https://api"},
            FakeResponse(200, json_body={"permissions": [{"permission_name": "r"}]}),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/effective-permissions"
        assert call.kwargs["params"] == {"resource_server_identifier": "https://api"}
        assert result["permissions"] == [{"permission_name": "r"}]
        _, call = _exec(
            "auth0.list_user_permission_source_roles",
            {
                "user_id": "auth0|u1",
                "resource_server_identifier": "https://api",
                "permission_name": "read:x",
            },
            FakeResponse(200, json_body={"roles": []}),
        )
        assert call.args[1] == (
            f"{API}/users/auth0|u1/effective-permissions/sources/effective-roles"
        )
        assert call.kwargs["params"] == {
            "resource_server_identifier": "https://api",
            "permission_name": "read:x",
        }

    def test_effective_permissions_requires_api(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_user_effective_permissions",
                {"user_id": "auth0|u1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_connected_accounts_caps_take(self):
        result, call = _exec(
            "auth0.list_user_connected_accounts",
            {"user_id": "auth0|u1", "take": 50},
            FakeResponse(200, json_body={"connected_accounts": [{"id": "ca_1"}]}),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/connected-accounts"
        assert call.kwargs["params"] == {"take": "20"}
        assert result["connected_accounts"] == [{"id": "ca_1"}]

    def test_consent_signing_keys(self):
        result, call = _exec(
            "auth0.list_user_consent_signing_keys",
            {"user_id": "auth0|u1"},
            FakeResponse(200, json_body=[{"kid": "k1"}]),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/consent-signing-keys"
        assert result == {"keys": [{"kid": "k1"}]}
        result, call = _exec(
            "auth0.get_user_consent_signing_key",
            {"user_id": "auth0|u1", "kid": "k1"},
            FakeResponse(200, json_body={"kid": "k1"}),
        )
        assert call.args[1] == f"{API}/users/auth0|u1/consent-signing-keys/k1"
        assert result == {"key": {"kid": "k1"}}
        result, call = _exec(
            "auth0.delete_user_consent_signing_key",
            {"user_id": "auth0|u1", "kid": "k1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "user_id": "auth0|u1", "kid": "k1"}


class TestUserAuthenticationMethodWrites:
    def test_create_scrubs_totp_secret(self):
        result, call = _exec(
            "auth0.create_user_authentication_method",
            {"user_id": "auth0|u1", "type": "totp", "totp_secret": "JBSWY3DP"},
            FakeResponse(
                201,
                json_body={
                    "id": "totp|1",
                    "type": "totp",
                    "totp_secret": "JBSWY3DP",
                    "authentication_methods": [{"id": "x", "totp_secret": "S"}],
                },
            ),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/users/auth0|u1/authentication-methods"
        assert call.kwargs["json"] == {"type": "totp", "totp_secret": "JBSWY3DP"}
        assert result == {
            "authentication_method": {
                "id": "totp|1",
                "type": "totp",
                "authentication_methods": [{"id": "x"}],
            }
        }

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_user_authentication_method",
                {"user_id": "auth0|u1", "type": "push"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        result, call = _exec(
            "auth0.update_user_authentication_method",
            {
                "user_id": "auth0|u1",
                "authentication_method_id": "phone|1",
                "preferred_authentication_method": "voice",
            },
            FakeResponse(200, json_body={"id": "phone|1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/users/auth0|u1/authentication-methods/phone|1"
        assert call.kwargs["json"] == {"preferred_authentication_method": "voice"}
        assert result == {"authentication_method": {"id": "phone|1"}}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_user_authentication_method",
                {"user_id": "auth0|u1", "authentication_method_id": "phone|1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_replace(self):
        result, call = _exec(
            "auth0.replace_user_authentication_methods",
            {
                "user_id": "auth0|u1",
                "authentication_methods": [
                    {"type": "email", "email": "a@b.co", "bogus": 1}
                ],
            },
            FakeResponse(200, json_body=[{"id": "email|1", "totp_secret": "S"}]),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == [{"type": "email", "email": "a@b.co"}]
        assert result == {"authentication_methods": [{"id": "email|1"}]}

    def test_replace_rejects_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.replace_user_authentication_methods",
                {"user_id": "auth0|u1", "authentication_methods": [{"type": "x"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestMetadataUpdates:
    def test_update_session(self):
        result, call = _exec(
            "auth0.update_session",
            {"session_id": "s1", "session_metadata": {"device": "kiosk"}},
            FakeResponse(200, json_body={"id": "s1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/sessions/s1"
        assert call.kwargs["json"] == {"session_metadata": {"device": "kiosk"}}
        assert result == {"session": {"id": "s1"}}

    def test_update_refresh_token_clears(self):
        _, call = _exec(
            "auth0.update_refresh_token",
            {"refresh_token_id": "rt1", "refresh_token_metadata": None},
            FakeResponse(200, json_body={"id": "rt1"}),
        )
        assert call.args[1] == f"{API}/refresh-tokens/rt1"
        assert call.kwargs["json"] == {"refresh_token_metadata": None}

    def test_metadata_must_be_strings(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_session",
                {"session_id": "s1", "session_metadata": {"n": 1}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_metadata_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_session", {"session_id": "s1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestSearch:
    def test_search_clients_scrubs(self):
        result, call = _exec(
            "auth0.search_clients",
            {"q": 'name eq "App"', "parser": "scim", "sort": "name", "take": 5},
            FakeResponse(
                200,
                json_body={
                    "clients": [{"client_id": "c1", "client_secret": "S"}],
                    "next": "n1",
                },
            ),
        )
        assert call.args[1] == f"{API}/clients/search"
        assert call.kwargs["params"] == {
            "take": "5",
            "q": 'name eq "App"',
            "parser": "scim",
            "sort": "name",
        }
        assert result["clients"] == [{"client_id": "c1"}]
        assert result["next"] == "n1"

    def test_search_client_grants(self):
        result, call = _exec(
            "auth0.search_client_grants",
            {"q": "audience:x", "parser": "lucene"},
            FakeResponse(200, json_body={"client_grants": [{"id": "cgr_1"}]}),
        )
        assert call.args[1] == f"{API}/client-grants/search"
        assert result["client_grants"] == [{"id": "cgr_1"}]

    def test_search_resource_servers_scrubs(self):
        result, call = _exec(
            "auth0.search_resource_servers",
            {"sort": "identifier"},
            FakeResponse(
                200,
                json_body={"resource_servers": [{"id": "rs1", "signing_secret": "S"}]},
            ),
        )
        assert call.args[1] == f"{API}/resource-servers/search"
        assert result["resource_servers"] == [{"id": "rs1"}]

    def test_search_rejects_bad_sort(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.search_clients", {"sort": "client_secret"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


ORG = f"{API}/organizations/org_1"


class TestOrganizationClientsAndGrants:
    def test_search_organizations(self):
        result, call = _exec(
            "auth0.search_organizations",
            {"q": "name:acme*", "parser": "lucene", "sort": "display_name"},
            FakeResponse(200, json_body={"organizations": [{"id": "org_1"}]}),
        )
        assert call.args[1] == f"{API}/organizations/search"
        assert call.kwargs["params"] == {
            "q": "name:acme*",
            "parser": "lucene",
            "sort": "display_name",
        }
        assert result["organizations"] == [{"id": "org_1"}]

    def test_list_client_grants(self):
        result, call = _exec(
            "auth0.list_organization_client_grants",
            {"organization_id": "org_1", "grant_ids": ["cgr_1"], "audience": "a"},
            FakeResponse(200, json_body=[{"id": "cgr_1"}]),
        )
        assert call.args[1] == f"{ORG}/client-grants"
        assert call.kwargs["params"] == {"audience": "a", "grant_ids": ["cgr_1"]}
        assert result == {"client_grants": [{"id": "cgr_1"}]}

    def test_add_and_remove_client_grant(self):
        result, call = _exec(
            "auth0.add_organization_client_grant",
            {"organization_id": "org_1", "client_grant_id": "cgr_1"},
            FakeResponse(201, json_body={"id": "cgr_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"grant_id": "cgr_1"}
        assert result == {"client_grant": {"id": "cgr_1"}}
        _, call = _exec(
            "auth0.remove_organization_client_grant",
            {"organization_id": "org_1", "client_grant_id": "cgr_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{ORG}/client-grants/cgr_1"

    def test_list_and_get_clients(self):
        result, call = _exec(
            "auth0.list_organization_clients",
            {"organization_id": "org_1", "take": 5},
            FakeResponse(200, json_body={"clients": [{"client_id": "c1"}]}),
        )
        assert call.args[1] == f"{ORG}/clients"
        assert call.kwargs["params"] == {"take": "5"}
        assert result["clients"] == [{"client_id": "c1"}]
        result, call = _exec(
            "auth0.get_organization_client",
            {"organization_id": "org_1", "client_id": "c1"},
            FakeResponse(200, json_body={"client_id": "c1"}),
        )
        assert call.args[1] == f"{ORG}/clients/c1"
        assert result == {"organization_client": {"client_id": "c1"}}

    def test_add_clients(self):
        result, call = _exec(
            "auth0.add_organization_clients",
            {"organization_id": "org_1", "clients": [{"client_id": "c1"}]},
            FakeResponse(201, json_body=[{"client_id": "c1"}]),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "clients": [{"client_id": "c1", "use_for_member_access": False}]
        }
        assert result == {"organization_clients": [{"client_id": "c1"}]}

    def test_add_clients_needs_client_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.add_organization_clients",
                {"organization_id": "org_1", "clients": [{}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_remove_clients(self):
        _, call = _exec(
            "auth0.update_organization_client",
            {"organization_id": "org_1", "client_id": "c1", "use_for_member_access": 1},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"use_for_member_access": True}
        result, call = _exec(
            "auth0.remove_organization_clients",
            {"organization_id": "org_1", "clients": ["c1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{ORG}/clients"
        assert call.kwargs["json"] == {"clients": ["c1"]}
        assert result["removed"] is True


class TestOrganizationConnectionConfigs:
    def test_list(self):
        result, call = _exec(
            "auth0.list_organization_connection_configs",
            {"organization_id": "org_1", "is_enabled": False},
            FakeResponse(200, json_body=[{"connection_id": "con_1"}]),
        )
        assert call.args[1] == f"{ORG}/connections"
        assert call.kwargs["params"] == {"is_enabled": "false"}
        assert result == {"connections": [{"connection_id": "con_1"}]}

    def test_get(self):
        result, call = _exec(
            "auth0.get_organization_connection_config",
            {"organization_id": "org_1", "connection_id": "con_1"},
            FakeResponse(200, json_body={"connection_id": "con_1"}),
        )
        assert call.args[1] == f"{ORG}/connections/con_1"
        assert result == {"connection": {"connection_id": "con_1"}}

    def test_add(self):
        _, call = _exec(
            "auth0.add_organization_connection_config",
            {
                "organization_id": "org_1",
                "connection_id": "con_1",
                "organization_connection_name": "Acme SSO",
                "organization_access_level": "readonly",
                "is_enabled": True,
            },
            FakeResponse(201, json_body={}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "connection_id": "con_1",
            "is_enabled": True,
            "organization_connection_name": "Acme SSO",
            "organization_access_level": "readonly",
        }

    def test_add_rejects_bad_access_level(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.add_organization_connection_config",
                {
                    "organization_id": "org_1",
                    "connection_id": "con_1",
                    "organization_access_level": "admin",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_organization_connection_config",
                {"organization_id": "org_1", "connection_id": "con_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        _, call = _exec(
            "auth0.update_organization_connection_config",
            {"organization_id": "org_1", "connection_id": "con_1", "show_as_button": 0},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"show_as_button": False}
        result, call = _exec(
            "auth0.delete_organization_connection_config",
            {"organization_id": "org_1", "connection_id": "con_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{ORG}/connections/con_1"
        assert result["deleted"] is True


class TestOrganizationDiscoveryDomains:
    def test_list(self):
        result, call = _exec(
            "auth0.list_organization_discovery_domains",
            {"organization_id": "org_1", "from": "x"},
            FakeResponse(200, json_body={"domains": [{"id": "dd_1"}], "next": "y"}),
        )
        assert call.args[1] == f"{ORG}/discovery-domains"
        assert call.kwargs["params"] == {"from": "x"}
        assert result["domains"] == [{"id": "dd_1"}]
        assert result["next"] == "y"

    def test_get_by_id_and_name(self):
        result, call = _exec(
            "auth0.get_organization_discovery_domain",
            {"organization_id": "org_1", "discovery_domain_id": "dd_1"},
            FakeResponse(200, json_body={"id": "dd_1"}),
        )
        assert call.args[1] == f"{ORG}/discovery-domains/dd_1"
        assert result == {"discovery_domain": {"id": "dd_1"}}
        _, call = _exec(
            "auth0.get_organization_discovery_domain_by_name",
            {"organization_id": "org_1", "domain": "acme.com/../x"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{ORG}/discovery-domains/name/acme.com%2F..%2Fx"

    def test_create(self):
        _, call = _exec(
            "auth0.create_organization_discovery_domain",
            {
                "organization_id": "org_1",
                "domain": "acme.com",
                "use_for_organization_discovery": True,
            },
            FakeResponse(201, json_body={"id": "dd_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "domain": "acme.com",
            "use_for_organization_discovery": True,
        }

    def test_update_rejects_bad_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_organization_discovery_domain",
                {
                    "organization_id": "org_1",
                    "discovery_domain_id": "dd_1",
                    "status": "approved",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        _, call = _exec(
            "auth0.update_organization_discovery_domain",
            {
                "organization_id": "org_1",
                "discovery_domain_id": "dd_1",
                "status": "verified",
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"status": "verified"}
        result, call = _exec(
            "auth0.delete_organization_discovery_domain",
            {"organization_id": "org_1", "discovery_domain_id": "dd_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result["discovery_domain_id"] == "dd_1"


class TestOrganizationRolesAndGroups:
    def test_member_effective_roles(self):
        result, call = _exec(
            "auth0.list_organization_member_effective_roles",
            {"organization_id": "org_1", "user_id": "auth0|u1"},
            FakeResponse(200, json_body={"roles": [{"id": "rol_1"}]}),
        )
        assert call.args[1] == f"{ORG}/members/auth0|u1/effective-roles"
        assert result["roles"] == [{"id": "rol_1"}]

    def test_member_role_source_groups(self):
        _, call = _exec(
            "auth0.list_organization_member_role_source_groups",
            {"organization_id": "org_1", "user_id": "auth0|u1", "role_id": "rol_1"},
            FakeResponse(200, json_body={"groups": []}),
        )
        assert call.args[1] == (
            f"{ORG}/members/auth0|u1/effective-roles/sources/groups"
        )
        assert call.kwargs["params"] == {"role_id": "rol_1"}

    def test_role_members(self):
        result, call = _exec(
            "auth0.list_organization_role_members",
            {"organization_id": "org_1", "role_id": "rol_1", "fields": ["email"]},
            FakeResponse(200, json_body={"members": [{"user_id": "u1"}]}),
        )
        assert call.args[1] == f"{ORG}/roles/rol_1/members"
        assert call.kwargs["params"] == {"fields": "email"}
        assert result["members"] == [{"user_id": "u1"}]

    def test_groups_and_group_roles(self):
        result, call = _exec(
            "auth0.list_organization_groups",
            {"organization_id": "org_1"},
            FakeResponse(200, json_body={"groups": [{"id": "grp_1"}]}),
        )
        assert call.args[1] == f"{ORG}/groups"
        assert result["groups"] == [{"id": "grp_1"}]
        _, call = _exec(
            "auth0.list_organization_group_roles",
            {"organization_id": "org_1", "group_id": "grp_1"},
            FakeResponse(200, json_body={"roles": []}),
        )
        assert call.args[1] == f"{ORG}/groups/grp_1/roles"
        _, call = _exec(
            "auth0.assign_organization_group_roles",
            {"organization_id": "org_1", "group_id": "grp_1", "roles": ["rol_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"roles": ["rol_1"]}
        result, call = _exec(
            "auth0.remove_organization_group_roles",
            {"organization_id": "org_1", "group_id": "grp_1", "roles": ["rol_1"]},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result["removed"] is True

    def test_role_groups(self):
        _, call = _exec(
            "auth0.list_organization_role_groups",
            {"organization_id": "org_1", "role_id": "rol_1", "take": 3},
            FakeResponse(200, json_body={"groups": []}),
        )
        assert call.args[1] == f"{ORG}/roles/rol_1/groups"
        assert call.kwargs["params"] == {"take": "3"}


CONN = f"{API}/connections/con_1"


class TestConnectionLifecycle:
    def test_delete_connection(self):
        result, call = _exec(
            "auth0.delete_connection", {"connection_id": "con_1"}, FakeResponse(202)
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == CONN
        assert result == {"deleted": True, "connection_id": "con_1"}

    def test_status_online(self):
        result, call = _exec(
            "auth0.get_connection_status",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{CONN}/status"
        assert result == {"connection_id": "con_1", "online": True}

    def test_status_offline_on_404(self):
        result, _ = _exec(
            "auth0.get_connection_status",
            {"connection_id": "con_1"},
            FakeResponse(404, json_body={"message": "connector offline"}),
        )
        assert result["online"] is False

    def test_connection_clients(self):
        result, call = _exec(
            "auth0.list_connection_clients",
            {"connection_id": "con_1", "take": 2},
            FakeResponse(200, json_body={"clients": [{"client_id": "c1"}]}),
        )
        assert call.args[1] == f"{CONN}/clients"
        assert call.kwargs["params"] == {"take": "2"}
        assert result["clients"] == [{"client_id": "c1"}]
        _, call = _exec(
            "auth0.update_connection_clients",
            {
                "connection_id": "con_1",
                "clients": [{"client_id": "c1", "status": False}],
            },
            FakeResponse(204),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == [{"client_id": "c1", "status": False}]

    def test_update_clients_needs_boolean_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_connection_clients",
                {"connection_id": "con_1", "clients": [{"client_id": "c1"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_user_by_email(self):
        _, call = _exec(
            "auth0.delete_connection_user_by_email",
            {"connection_id": "con_1", "email": "a@b.co"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{CONN}/users"
        assert call.kwargs["params"] == {"email": "a@b.co"}

    def test_keys(self):
        result, call = _exec(
            "auth0.list_connection_keys",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body=[{"kid": "k1", "cert": "PEM"}]),
        )
        assert call.args[1] == f"{CONN}/keys"
        assert result == {"keys": [{"kid": "k1", "cert": "PEM"}]}
        _, call = _exec(
            "auth0.create_connection_keys",
            {"connection_id": "con_1", "signing_alg": "ES256"},
            FakeResponse(201, json_body=[]),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"signing_alg": "ES256"}
        result, call = _exec(
            "auth0.rotate_connection_keys",
            {"connection_id": "con_1"},
            FakeResponse(201, json_body={"kid": "k2"}),
        )
        assert call.args[1] == f"{CONN}/keys/rotate"
        assert call.kwargs["json"] == {}
        assert result == {"rotated": True, "key": {"kid": "k2"}}

    def test_keys_reject_unknown_alg(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_connection_keys",
                {"connection_id": "con_1", "signing_alg": "HS256"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestScim:
    def test_list_configurations(self):
        result, call = _exec(
            "auth0.list_scim_configurations",
            {"take": 10},
            FakeResponse(
                200, json_body={"scim_configurations": [{"connection_id": "c"}]}
            ),
        )
        assert call.args[1] == f"{API}/connections-scim-configurations"
        assert result["scim_configurations"] == [{"connection_id": "c"}]

    def test_get_create_update_delete(self):
        result, call = _exec(
            "auth0.get_scim_configuration",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body={"strategy": "samlp"}),
        )
        assert call.args[1] == f"{CONN}/scim-configuration"
        assert result == {"scim_configuration": {"strategy": "samlp"}}
        _, call = _exec(
            "auth0.create_scim_configuration",
            {
                "connection_id": "con_1",
                "user_id_attribute": "externalId",
                "mapping": [{"auth0": "email", "scim": "userName", "x": 1}],
            },
            FakeResponse(201, json_body={}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "user_id_attribute": "externalId",
            "mapping": [{"auth0": "email", "scim": "userName"}],
        }
        _, call = _exec(
            "auth0.update_scim_configuration",
            {
                "connection_id": "con_1",
                "user_id_attribute": "externalId",
                "mapping": [{"auth0": "email", "scim": "userName"}],
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        result, call = _exec(
            "auth0.delete_scim_configuration",
            {"connection_id": "con_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result["deleted"] is True

    def test_update_requires_mapping(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_scim_configuration",
                {"connection_id": "con_1", "user_id_attribute": "externalId"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_default_mapping(self):
        result, call = _exec(
            "auth0.get_scim_default_mapping",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body={"mapping": [{"auth0": "a", "scim": "b"}]}),
        )
        assert call.args[1] == f"{CONN}/scim-configuration/default-mapping"
        assert result == {"mapping": [{"auth0": "a", "scim": "b"}]}

    def test_tokens_scrubbed_and_deleted(self):
        result, call = _exec(
            "auth0.list_scim_tokens",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body=[{"token_id": "t1", "token": "SECRET"}]),
        )
        assert call.args[1] == f"{CONN}/scim-configuration/tokens"
        assert result == {"tokens": [{"token_id": "t1"}]}
        _, call = _exec(
            "auth0.delete_scim_token",
            {"connection_id": "con_1", "token_id": "t1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{CONN}/scim-configuration/tokens/t1"


class TestDirectoryProvisioning:
    def test_list_all(self):
        result, call = _exec(
            "auth0.list_directory_provisionings",
            {},
            FakeResponse(200, json_body={"directory_provisionings": [{"a": 1}]}),
        )
        assert call.args[1] == f"{API}/connections-directory-provisionings"
        assert result["directory_provisionings"] == [{"a": 1}]

    def test_crud(self):
        result, call = _exec(
            "auth0.get_directory_provisioning",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body={"synchronize_groups": "off"}),
        )
        assert call.args[1] == f"{CONN}/directory-provisioning"
        assert result == {"directory_provisioning": {"synchronize_groups": "off"}}
        _, call = _exec(
            "auth0.create_directory_provisioning",
            {
                "connection_id": "con_1",
                "synchronize_automatically": True,
                "mapping": [{"auth0": "email", "idp": "primaryEmail"}],
            },
            FakeResponse(201, json_body={}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "mapping": [{"auth0": "email", "idp": "primaryEmail"}],
            "synchronize_automatically": True,
        }
        _, call = _exec(
            "auth0.update_directory_provisioning",
            {"connection_id": "con_1", "synchronize_groups": "selected"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"synchronize_groups": "selected"}
        _, call = _exec(
            "auth0.delete_directory_provisioning",
            {"connection_id": "con_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"

    def test_update_rejects_bad_group_mode(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_directory_provisioning",
                {"connection_id": "con_1", "synchronize_groups": "some"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_directory_provisioning",
                {"connection_id": "con_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_default_mapping(self):
        result, call = _exec(
            "auth0.get_directory_provisioning_default_mapping",
            {"connection_id": "con_1"},
            FakeResponse(200, json_body={"mapping": []}),
        )
        assert call.args[1] == f"{CONN}/directory-provisioning/default-mapping"
        assert result == {"mapping": []}

    def test_synchronized_groups(self):
        result, call = _exec(
            "auth0.list_synchronized_groups",
            {"connection_id": "con_1", "q": "eng"},
            FakeResponse(200, json_body={"groups": [{"id": "g1"}], "next": None}),
        )
        assert call.args[1] == f"{CONN}/directory-provisioning/synchronized-groups"
        assert call.kwargs["params"] == {"q": "eng"}
        assert result["groups"] == [{"id": "g1"}]
        for capability, method in (
            ("auth0.add_synchronized_groups", "POST"),
            ("auth0.replace_synchronized_groups", "PUT"),
            ("auth0.remove_synchronized_groups", "DELETE"),
        ):
            result, call = _exec(
                capability,
                {"connection_id": "con_1", "groups": [{"id": "g1", "name": "Eng"}]},
                FakeResponse(204),
            )
            assert call.args[0] == method
            assert call.kwargs["json"] == {"groups": [{"id": "g1", "name": "Eng"}]}
            assert result["groups"] == ["g1"]

    def test_synchronized_groups_need_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.add_synchronized_groups",
                {"connection_id": "con_1", "groups": [{"name": "Eng"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_start_synchronization(self):
        result, call = _exec(
            "auth0.start_directory_synchronization",
            {"connection_id": "con_1"},
            FakeResponse(201, json_body={"synchronization_id": "s1"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{CONN}/directory-provisioning/synchronizations"
        assert result == {"synchronization": {"synchronization_id": "s1"}}


class TestSigningKeys:
    def test_list_and_get(self):
        result, call = _exec(
            "auth0.list_signing_keys",
            {},
            FakeResponse(200, json_body=[{"kid": "k1", "current": True}]),
        )
        assert call.args[1] == f"{API}/keys/signing"
        assert result == {"keys": [{"kid": "k1", "current": True}]}
        result, call = _exec(
            "auth0.get_signing_key",
            {"kid": "k1"},
            FakeResponse(200, json_body={"kid": "k1"}),
        )
        assert call.args[1] == f"{API}/keys/signing/k1"
        assert result == {"key": {"kid": "k1"}}

    def test_rotate_and_revoke(self):
        result, call = _exec(
            "auth0.rotate_signing_key", {}, FakeResponse(201, json_body={"kid": "k2"})
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/keys/signing/rotate"
        assert result == {"rotated": True, "key": {"kid": "k2"}}
        result, call = _exec(
            "auth0.revoke_signing_key",
            {"kid": "k1"},
            FakeResponse(200, json_body={"kid": "k1"}),
        )
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API}/keys/signing/k1/revoke"
        assert result["revoked"] is True

    def test_custom_signing_keys(self):
        result, call = _exec(
            "auth0.get_custom_signing_keys",
            {},
            FakeResponse(200, json_body={"keys": [{"kid": "c1"}]}),
        )
        assert call.args[1] == f"{API}/keys/custom-signing"
        assert result == {"keys": [{"kid": "c1"}]}
        _, call = _exec(
            "auth0.set_custom_signing_keys",
            {"keys": [{"kty": "RSA", "n": "abc", "e": "AQAB", "extra": 1}]},
            FakeResponse(200, json_body={"keys": []}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "keys": [{"kty": "RSA", "n": "abc", "e": "AQAB"}]
        }
        result, call = _exec("auth0.delete_custom_signing_keys", {}, FakeResponse(204))
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True}

    def test_custom_signing_keys_reject_private_jwk(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.set_custom_signing_keys",
                {"keys": [{"kty": "EC", "crv": "P-256", "x": "a", "y": "b", "d": "s"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestEncryptionKeys:
    def test_list_and_get(self):
        result, call = _exec(
            "auth0.list_encryption_keys",
            {"include_totals": True},
            FakeResponse(200, json_body={"keys": [{"kid": "e1"}], "total": 1}),
        )
        assert call.args[1] == f"{API}/keys/encryption"
        assert call.kwargs["params"] == {"include_totals": "true"}
        assert result["keys"] == [{"kid": "e1"}]
        assert result["total"] == 1
        result, call = _exec(
            "auth0.get_encryption_key",
            {"kid": "e1"},
            FakeResponse(200, json_body={"kid": "e1"}),
        )
        assert call.args[1] == f"{API}/keys/encryption/e1"

    def test_create_import_wrap_delete_rekey(self):
        _, call = _exec(
            "auth0.create_encryption_key",
            {"type": "customer-provided-root-key"},
            FakeResponse(201, json_body={"kid": "e2"}),
        )
        assert call.kwargs["json"] == {"type": "customer-provided-root-key"}
        result, call = _exec(
            "auth0.create_encryption_wrapping_key",
            {"kid": "e2"},
            FakeResponse(201, json_body={"public_key": "PEM", "algorithm": "CKM"}),
        )
        assert call.args[1] == f"{API}/keys/encryption/e2/wrapping-key"
        assert result == {"wrapping_key": {"public_key": "PEM", "algorithm": "CKM"}}
        _, call = _exec(
            "auth0.import_encryption_key",
            {"kid": "e2", "wrapped_key": "b64"},
            FakeResponse(201, json_body={"kid": "e2"}),
        )
        assert call.args[1] == f"{API}/keys/encryption/e2"
        assert call.kwargs["json"] == {"wrapped_key": "b64"}
        result, call = _exec(
            "auth0.delete_encryption_key", {"kid": "e2"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "kid": "e2"}
        result, call = _exec("auth0.rekey_encryption_keys", {}, FakeResponse(204))
        assert call.args[1] == f"{API}/keys/encryption/rekey"
        assert result == {"rekeyed": True}

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_encryption_key", {"type": "aes"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestNetworkAclKeys:
    def test_list_get_delete(self):
        result, call = _exec(
            "auth0.list_network_acl_keys",
            {},
            FakeResponse(200, json_body={"keys": [{"id": "nk1"}]}),
        )
        assert call.args[1] == f"{API}/keys/network-acls"
        assert result == {"keys": [{"id": "nk1"}]}
        _, call = _exec(
            "auth0.get_network_acl_key",
            {"network_acl_key_id": "nk1"},
            FakeResponse(200, json_body={"id": "nk1"}),
        )
        assert call.args[1] == f"{API}/keys/network-acls/nk1"
        result, call = _exec(
            "auth0.delete_network_acl_key",
            {"network_acl_key_id": "nk1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result["deleted"] is True

    def test_create_scrubs_value(self):
        result, call = _exec(
            "auth0.create_network_acl_key",
            {"name": "edge", "value": "c2VjcmV0"},
            FakeResponse(201, json_body={"id": "nk1", "value": "c2VjcmV0"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "edge",
            "alg": "hmac-sha256",
            "value": "c2VjcmV0",
        }
        assert result == {"key": {"id": "nk1"}}


class TestNetworkAcls:
    RULE = {
        "action": {"block": True},
        "match": {"ipv4_cidrs": ["1.2.3.0/24"]},
        "scope": "tenant",
    }

    def test_list_and_get(self):
        result, call = _exec(
            "auth0.list_network_acls",
            {"per_page": 10},
            FakeResponse(200, json_body=[{"id": "acl1"}]),
        )
        assert call.args[1] == f"{API}/network-acls"
        assert call.kwargs["params"] == {"per_page": "10"}
        assert result == {"network_acls": [{"id": "acl1"}]}
        result, call = _exec(
            "auth0.get_network_acl",
            {"network_acl_id": "acl1"},
            FakeResponse(200, json_body={"id": "acl1"}),
        )
        assert call.args[1] == f"{API}/network-acls/acl1"
        assert result == {"network_acl": {"id": "acl1"}}

    def test_create_and_replace(self):
        params = {
            "description": "block bad",
            "active": True,
            "priority": 5,
            "rule": self.RULE,
        }
        _, call = _exec(
            "auth0.create_network_acl", params, FakeResponse(201, json_body={})
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == params
        _, call = _exec(
            "auth0.replace_network_acl",
            {"network_acl_id": "acl1", **params},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API}/network-acls/acl1"

    def test_create_requires_rule(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_network_acl",
                {"description": "x", "active": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rule_needs_scope(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_network_acl",
                {"network_acl_id": "acl1", "rule": {"action": {"log": True}}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        _, call = _exec(
            "auth0.update_network_acl",
            {"network_acl_id": "acl1", "active": False},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"active": False}
        result, call = _exec(
            "auth0.delete_network_acl", {"network_acl_id": "acl1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "network_acl_id": "acl1"}


class TestLogStreams:
    def test_list_scrubs_sink(self):
        result, call = _exec(
            "auth0.list_log_streams",
            {},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": "lst_1",
                        "type": "datadog",
                        "sink": {"datadogApiKey": "K", "datadogRegion": "us"},
                    }
                ],
            ),
        )
        assert call.args[1] == f"{API}/log-streams"
        assert result == {
            "log_streams": [
                {"id": "lst_1", "type": "datadog", "sink": {"datadogRegion": "us"}}
            ]
        }

    def test_get_scrubs_http_auth(self):
        result, call = _exec(
            "auth0.get_log_stream",
            {"log_stream_id": "lst_1"},
            FakeResponse(
                200,
                json_body={
                    "id": "lst_1",
                    "sink": {
                        "httpEndpoint": "https://x",
                        "httpAuthorization": "Bearer s",
                        "httpCustomHeaders": [{"header": "X-Key", "value": "s"}],
                    },
                },
            ),
        )
        assert call.args[1] == f"{API}/log-streams/lst_1"
        assert result["log_stream"]["sink"] == {"httpEndpoint": "https://x"}

    def test_create(self):
        result, call = _exec(
            "auth0.create_log_stream",
            {
                "type": "http",
                "name": "siem",
                "sink": {"httpEndpoint": "https://x", "httpAuthorization": "s"},
                "filters": [{"type": "category", "name": "auth.login.fail"}],
            },
            FakeResponse(
                200, json_body={"id": "lst_2", "sink": {"httpAuthorization": "s"}}
            ),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "type": "http",
            "name": "siem",
            "filters": [{"type": "category", "name": "auth.login.fail"}],
            "sink": {"httpEndpoint": "https://x", "httpAuthorization": "s"},
        }
        assert result == {"log_stream": {"id": "lst_2", "sink": {}}}

    def test_create_requires_sink(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.create_log_stream", {"type": "http"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_log_stream", {"type": "kafka", "sink": {}}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        _, call = _exec(
            "auth0.update_log_stream",
            {"log_stream_id": "lst_1", "status": "paused"},
            FakeResponse(200, json_body={"id": "lst_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"status": "paused"}
        result, call = _exec(
            "auth0.delete_log_stream", {"log_stream_id": "lst_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "log_stream_id": "lst_1"}

    def test_update_rejects_bad_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_log_stream",
                {"log_stream_id": "lst_1", "status": "off"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCustomDomains:
    def test_list_scrubs(self):
        result, call = _exec(
            "auth0.list_custom_domains",
            {"q": "domain:login.acme.com", "sort": "domain:1", "take": 5},
            FakeResponse(
                200,
                json_body={
                    "custom_domains": [
                        {"custom_domain_id": "cd_1", "cname_api_key": "K"}
                    ],
                    "next": "n",
                },
            ),
        )
        assert call.args[1] == f"{API}/custom-domains"
        assert call.kwargs["params"] == {
            "take": "5",
            "q": "domain:login.acme.com",
            "sort": "domain:1",
        }
        assert result["custom_domains"] == [{"custom_domain_id": "cd_1"}]
        assert result["next"] == "n"

    def test_get_and_default(self):
        result, call = _exec(
            "auth0.get_custom_domain",
            {"custom_domain_id": "cd_1"},
            FakeResponse(200, json_body={"domain": "a", "cname_api_key": "K"}),
        )
        assert call.args[1] == f"{API}/custom-domains/cd_1"
        assert result == {"custom_domain": {"domain": "a"}}
        _, call = _exec(
            "auth0.get_default_custom_domain",
            {},
            FakeResponse(200, json_body={"domain": "a"}),
        )
        assert call.args[1] == f"{API}/custom-domains/default"

    def test_create(self):
        _, call = _exec(
            "auth0.create_custom_domain",
            {
                "domain": "login.acme.com",
                "type": "auth0_managed_certs",
                "custom_client_ip_header": "cf-connecting-ip",
            },
            FakeResponse(201, json_body={}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "domain": "login.acme.com",
            "type": "auth0_managed_certs",
            "custom_client_ip_header": "cf-connecting-ip",
        }

    def test_create_rejects_bad_header(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_custom_domain",
                {
                    "domain": "a",
                    "type": "self_managed_certs",
                    "custom_client_ip_header": "x-real-ip",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_clears_rp_id(self):
        _, call = _exec(
            "auth0.update_custom_domain",
            {"custom_domain_id": "cd_1", "relying_party_identifier": None},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"relying_party_identifier": None}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_custom_domain",
                {"custom_domain_id": "cd_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_default_delete_test_verify(self):
        _, call = _exec(
            "auth0.set_default_custom_domain",
            {"domain": "login.acme.com"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/custom-domains/default"
        assert call.kwargs["json"] == {"domain": "login.acme.com"}
        _, call = _exec(
            "auth0.delete_custom_domain",
            {"custom_domain_id": "cd_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        result, call = _exec(
            "auth0.test_custom_domain",
            {"custom_domain_id": "cd_1"},
            FakeResponse(200, json_body={"success": True}),
        )
        assert call.args[1] == f"{API}/custom-domains/cd_1/test"
        assert result == {"result": {"success": True}}
        result, call = _exec(
            "auth0.verify_custom_domain",
            {"custom_domain_id": "cd_1"},
            FakeResponse(200, json_body={"status": "ready", "cname_api_key": "K"}),
        )
        assert call.args[1] == f"{API}/custom-domains/cd_1/verify"
        assert result == {"custom_domain": {"status": "ready"}}


class TestEmailProvider:
    def test_get_scrubs_credentials(self):
        result, call = _exec(
            "auth0.get_email_provider",
            {"fields": ["name", "credentials"]},
            FakeResponse(
                200, json_body={"name": "sendgrid", "credentials": {"api_key": "K"}}
            ),
        )
        assert call.args[1] == f"{API}/emails/provider"
        assert call.kwargs["params"] == {"fields": "name,credentials"}
        assert result == {"email_provider": {"name": "sendgrid"}}

    def test_configure(self):
        result, call = _exec(
            "auth0.configure_email_provider",
            {"name": "smtp", "credentials": {"smtp_pass": "P"}, "enabled": True},
            FakeResponse(
                201, json_body={"name": "smtp", "credentials": {"smtp_pass": "P"}}
            ),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "smtp",
            "enabled": True,
            "credentials": {"smtp_pass": "P"},
        }
        assert result == {"email_provider": {"name": "smtp"}}

    def test_configure_rejects_unknown_provider(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.configure_email_provider",
                {"name": "postfix", "credentials": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        _, call = _exec(
            "auth0.update_email_provider",
            {"default_from_address": "no-reply@acme.com"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"default_from_address": "no-reply@acme.com"}
        result, call = _exec("auth0.delete_email_provider", {}, FakeResponse(204))
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True}


class TestEmailTemplates:
    FULL = {
        "body": "<p>Hi</p>",
        "from": "a@b.co",
        "subject": "Verify",
        "syntax": "liquid",
        "enabled": True,
    }

    def test_get(self):
        result, call = _exec(
            "auth0.get_email_template",
            {"template_name": "verify_email"},
            FakeResponse(200, json_body={"template": "verify_email"}),
        )
        assert call.args[1] == f"{API}/email-templates/verify_email"
        assert result == {"email_template": {"template": "verify_email"}}

    def test_create_and_replace(self):
        _, call = _exec(
            "auth0.create_email_template",
            {"template_name": "welcome_email", **self.FULL},
            FakeResponse(201, json_body={}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/email-templates"
        assert call.kwargs["json"] == {"template": "welcome_email", **self.FULL}
        _, call = _exec(
            "auth0.replace_email_template",
            {"template_name": "welcome_email", **self.FULL, "urlLifetimeInSeconds": 60},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"]["urlLifetimeInSeconds"] == 60

    def test_create_requires_full_template(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_email_template",
                {"template_name": "welcome_email", "body": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, call = _exec(
            "auth0.update_email_template",
            {"template_name": "reset_email", "enabled": False, "resultUrl": None},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API}/email-templates/reset_email"
        assert call.kwargs["json"] == {"resultUrl": None, "enabled": False}

    def test_rejects_unknown_template(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_email_template", {"template_name": "../x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestTenantSettings:
    def test_get(self):
        result, call = _exec(
            "auth0.get_tenant_settings",
            {"fields": ["friendly_name"], "include_fields": True},
            FakeResponse(200, json_body={"friendly_name": "Acme"}),
        )
        assert call.args[1] == f"{API}/tenants/settings"
        assert call.kwargs["params"] == {
            "fields": "friendly_name",
            "include_fields": "true",
        }
        assert result == {"settings": {"friendly_name": "Acme"}}

    def test_update(self):
        _, call = _exec(
            "auth0.update_tenant_settings",
            {
                "friendly_name": "Acme",
                "session_lifetime": 0,
                "enabled_locales": ["en"],
                "flags": {"enable_client_connections": False},
                "pushed_authorization_requests_supported": True,
                "unknown_setting": 1,
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "friendly_name": "Acme",
            "enabled_locales": ["en"],
            "pushed_authorization_requests_supported": True,
            "flags": {"enable_client_connections": False},
            "session_lifetime": 1,
        }

    def test_update_requires_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_tenant_settings", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestPrompts:
    def test_settings(self):
        result, call = _exec(
            "auth0.get_prompt_settings",
            {},
            FakeResponse(200, json_body={"universal_login_experience": "new"}),
        )
        assert call.args[1] == f"{API}/prompts"
        assert result == {"settings": {"universal_login_experience": "new"}}
        _, call = _exec(
            "auth0.update_prompt_settings",
            {"identifier_first": True},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"identifier_first": True}

    def test_custom_text(self):
        result, call = _exec(
            "auth0.get_prompt_custom_text",
            {"prompt": "login", "language": "pt-BR"},
            FakeResponse(200, json_body={"login": {"title": "Oi"}}),
        )
        assert call.args[1] == f"{API}/prompts/login/custom-text/pt-BR"
        assert result["custom_text"] == {"login": {"title": "Oi"}}
        result, call = _exec(
            "auth0.set_prompt_custom_text",
            {
                "prompt": "login",
                "language": "en",
                "custom_text": {"login": {"title": "Hi"}},
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"login": {"title": "Hi"}}
        assert result == {"updated": True, "prompt": "login", "language": "en"}

    def test_prompt_name_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_prompt_custom_text",
                {"prompt": "login/../x", "language": "en"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_partials(self):
        result, call = _exec(
            "auth0.get_prompt_partials",
            {"prompt": "signup"},
            FakeResponse(200, json_body={"signup": {}}),
        )
        assert call.args[1] == f"{API}/prompts/signup/partials"
        assert result == {"prompt": "signup", "partials": {"signup": {}}}
        _, call = _exec(
            "auth0.set_prompt_partials",
            {"prompt": "signup", "partials": {"signup": {"form-content-end": "<b/>"}}},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"signup": {"form-content-end": "<b/>"}}

    def test_renderings(self):
        result, call = _exec(
            "auth0.list_prompt_renderings",
            {"prompt": "login-id", "rendering_mode": "advanced", "per_page": 10},
            FakeResponse(200, json_body=[{"prompt": "login-id"}]),
        )
        assert call.args[1] == f"{API}/prompts/rendering"
        assert call.kwargs["params"] == {
            "per_page": "10",
            "prompt": "login-id",
            "rendering_mode": "advanced",
        }
        assert result == {"configs": [{"prompt": "login-id"}]}
        result, call = _exec(
            "auth0.update_prompt_renderings",
            {
                "configs": [
                    {
                        "prompt": "login-id",
                        "screen": "login-id",
                        "rendering_mode": "standard",
                    }
                ]
            },
            FakeResponse(200, json_body={"configs": [{"screen": "login-id"}]}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "configs": [
                {
                    "prompt": "login-id",
                    "screen": "login-id",
                    "rendering_mode": "standard",
                }
            ]
        }
        assert result == {"configs": [{"screen": "login-id"}]}

    def test_screen_rendering(self):
        result, call = _exec(
            "auth0.get_prompt_screen_rendering",
            {"prompt": "login-id", "screen": "login-id"},
            FakeResponse(200, json_body={"rendering_mode": "standard"}),
        )
        assert call.args[1] == f"{API}/prompts/login-id/screen/login-id/rendering"
        assert result == {"rendering": {"rendering_mode": "standard"}}
        _, call = _exec(
            "auth0.update_prompt_screen_rendering",
            {
                "prompt": "login-id",
                "screen": "login-id",
                "rendering_mode": "advanced",
                "head_tags": [{"tag": "script"}],
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "rendering_mode": "advanced",
            "head_tags": [{"tag": "script"}],
        }

    def test_screen_rendering_rejects_bad_mode(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_prompt_screen_rendering",
                {"prompt": "login", "screen": "login", "rendering_mode": "custom"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRiskAndProtectionSettings:
    def test_risk_assessment(self):
        result, call = _exec(
            "auth0.get_risk_assessment_settings",
            {},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert call.args[1] == f"{API}/risk-assessments/settings"
        assert result == {"settings": {"enabled": True}}
        _, call = _exec(
            "auth0.update_risk_assessment_settings",
            {"enabled": False},
            FakeResponse(200, json_body={"enabled": False}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"enabled": False}

    def test_new_device(self):
        _, call = _exec(
            "auth0.get_new_device_assessment",
            {},
            FakeResponse(200, json_body={"remember_for": 30}),
        )
        assert call.args[1] == f"{API}/risk-assessments/settings/new-device"
        _, call = _exec(
            "auth0.update_new_device_assessment",
            {"remember_for": 900},
            FakeResponse(200, json_body={}),
        )
        assert call.kwargs["json"] == {"remember_for": 365}

    def test_captcha_scrubs_secrets(self):
        result, call = _exec(
            "auth0.get_captcha_settings",
            {},
            FakeResponse(
                200,
                json_body={
                    "active_provider_id": "hcaptcha",
                    "hcaptcha": {"site_key": "pub", "secret": "S"},
                    "recaptcha_enterprise": {"site_key": "p", "api_key": "K"},
                },
            ),
        )
        assert call.args[1] == f"{API}/attack-protection/captcha"
        assert result == {
            "settings": {
                "active_provider_id": "hcaptcha",
                "hcaptcha": {"site_key": "pub"},
                "recaptcha_enterprise": {"site_key": "p"},
            }
        }

    def test_update_captcha(self):
        _, call = _exec(
            "auth0.update_captcha_settings",
            {
                "active_provider_id": "hcaptcha",
                "hcaptcha": {"site_key": "a", "secret": "b"},
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "active_provider_id": "hcaptcha",
            "hcaptcha": {"site_key": "a", "secret": "b"},
        }

    def test_update_captcha_rejects_unknown_provider(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_captcha_settings",
                {"active_provider_id": "turnstile"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_phone_provider_protection(self):
        result, call = _exec(
            "auth0.get_phone_provider_protection",
            {},
            FakeResponse(200, json_body={"type": "default"}),
        )
        assert call.args[1] == f"{API}/attack-protection/phone-provider-protection"
        assert result == {"settings": {"type": "default"}}
        _, call = _exec(
            "auth0.update_phone_provider_protection",
            {"type": "exponential"},
            FakeResponse(200, json_body={}),
        )
        assert call.kwargs["json"] == {"type": "exponential"}


GF = f"{API}/guardian/factors"


class TestGuardianCore:
    def test_enrollment(self):
        result, call = _exec(
            "auth0.get_guardian_enrollment",
            {"enrollment_id": "dev_1"},
            FakeResponse(200, json_body={"id": "dev_1"}),
        )
        assert call.args[1] == f"{API}/guardian/enrollments/dev_1"
        assert result == {"enrollment": {"id": "dev_1"}}
        result, call = _exec(
            "auth0.delete_guardian_enrollment",
            {"enrollment_id": "dev_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "enrollment_id": "dev_1"}

    def test_ticket_drops_url(self):
        result, call = _exec(
            "auth0.create_guardian_enrollment_ticket",
            {"user_id": "auth0|u1", "send_mail": True, "factor": "otp"},
            FakeResponse(200, json_body={"ticket_id": "t1", "ticket_url": "https://x"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/guardian/enrollments/ticket"
        assert call.kwargs["json"] == {
            "user_id": "auth0|u1",
            "send_mail": True,
            "factor": "otp",
        }
        assert result == {"ticket": {"ticket_id": "t1"}}

    def test_ticket_rejects_bad_factor(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_guardian_enrollment_ticket",
                {"user_id": "auth0|u1", "factor": "sms"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_factors(self):
        result, call = _exec(
            "auth0.list_guardian_factors",
            {},
            FakeResponse(200, json_body=[{"name": "otp", "enabled": True}]),
        )
        assert call.args[1] == GF
        assert result == {"factors": [{"name": "otp", "enabled": True}]}
        result, call = _exec(
            "auth0.set_guardian_factor",
            {"factor": "webauthn-roaming", "enabled": True},
            FakeResponse(200, json_body={"enabled": True}),
        )
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{GF}/webauthn-roaming"
        assert result == {"factor": "webauthn-roaming", "settings": {"enabled": True}}

    def test_set_factor_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.set_guardian_factor",
                {"factor": "../policies", "enabled": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_policies(self):
        result, call = _exec(
            "auth0.get_mfa_policies",
            {},
            FakeResponse(200, json_body=["all-applications"]),
        )
        assert call.args[1] == f"{API}/guardian/policies"
        assert result == {"policies": ["all-applications"]}
        _, call = _exec(
            "auth0.set_mfa_policies", {"policies": []}, FakeResponse(200, json_body=[])
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == []

    def test_policies_reject_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.set_mfa_policies", {"policies": ["never"]}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_settings(self):
        _, call = _exec(
            "auth0.get_guardian_settings", {}, FakeResponse(200, json_body={})
        )
        assert call.args[1] == f"{API}/guardian/settings"
        _, call = _exec(
            "auth0.set_guardian_settings",
            {
                "display_remember_me_checkbox": True,
                "remember_me_default_value": False,
                "mfa_session_inactivity_timeout": 10,
                "mfa_session_overall_timeout": 86400,
            },
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "display_remember_me_checkbox": True,
            "remember_me_default_value": False,
            "mfa_session_inactivity_timeout": 3600,
            "mfa_session_overall_timeout": 86400,
        }


class TestGuardianFactorConfig:
    def test_duo_scrubs_skey(self):
        result, call = _exec(
            "auth0.get_duo_settings",
            {},
            FakeResponse(200, json_body={"ikey": "I", "skey": "S", "host": "h"}),
        )
        assert call.args[1] == f"{GF}/duo/settings"
        assert result == {"settings": {"ikey": "I", "host": "h"}}
        result, call = _exec(
            "auth0.update_duo_settings",
            {"skey": "S2"},
            FakeResponse(200, json_body={"ikey": "I", "skey": "S2"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"skey": "S2"}
        assert result == {"settings": {"ikey": "I"}}
        _, call = _exec(
            "auth0.set_duo_settings",
            {"ikey": "I", "skey": "S", "host": "h"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"

    def test_duo_requires_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_duo_settings", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_otp_settings(self):
        for capability, path in (
            ("auth0.set_email_factor_settings", "email/settings"),
            ("auth0.set_phone_factor_settings", "phone/settings"),
        ):
            _, call = _exec(
                capability,
                {"otp_length": 12, "otp_expiration_time": 300},
                FakeResponse(200, json_body={}),
            )
            assert call.args[0] == "PUT"
            assert call.args[1] == f"{GF}/{path}"
            assert call.kwargs["json"] == {"otp_length": 10, "otp_expiration_time": 300}
        for capability, path in (
            ("auth0.get_email_factor_settings", "email/settings"),
            ("auth0.get_phone_factor_settings", "phone/settings"),
            ("auth0.get_phone_message_types", "phone/message-types"),
            ("auth0.get_phone_selected_provider", "phone/selected-provider"),
            ("auth0.get_phone_templates", "phone/templates"),
            ("auth0.get_push_selected_provider", "push-notification/selected-provider"),
        ):
            result, call = _exec(capability, {}, FakeResponse(200, json_body={"a": 1}))
            assert call.args[1] == f"{GF}/{path}"
            assert result == {"settings": {"a": 1}}

    def test_phone_writes(self):
        _, call = _exec(
            "auth0.set_phone_message_types",
            {"message_types": ["sms", "voice"]},
            FakeResponse(200, json_body={}),
        )
        assert call.kwargs["json"] == {"message_types": ["sms", "voice"]}
        _, call = _exec(
            "auth0.set_phone_selected_provider",
            {"provider": "twilio"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{GF}/phone/selected-provider"
        assert call.kwargs["json"] == {"provider": "twilio"}
        _, call = _exec(
            "auth0.set_phone_templates",
            {"enrollment_message": "e {{code}}", "verification_message": "v {{code}}"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{GF}/phone/templates"

    def test_message_types_reject_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.set_phone_message_types",
                {"message_types": ["fax"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_twilio_scrubs_token(self):
        result, call = _exec(
            "auth0.get_phone_twilio_provider",
            {},
            FakeResponse(200, json_body={"sid": "AC1", "auth_token": "T"}),
        )
        assert call.args[1] == f"{GF}/phone/providers/twilio"
        assert result == {"settings": {"sid": "AC1"}}
        result, call = _exec(
            "auth0.set_phone_twilio_provider",
            {"sid": "AC1", "auth_token": "T", "from": "+15550100"},
            FakeResponse(200, json_body={"sid": "AC1", "auth_token": "T"}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "from": "+15550100",
            "auth_token": "T",
            "sid": "AC1",
        }
        assert result == {"settings": {"sid": "AC1"}}

    def test_push_selected_provider(self):
        _, call = _exec(
            "auth0.set_push_selected_provider",
            {"provider": "sns"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"provider": "sns"}

    def test_apns(self):
        result, call = _exec(
            "auth0.get_push_apns_provider",
            {},
            FakeResponse(200, json_body={"bundle_id": "com.acme", "p12": "X"}),
        )
        assert call.args[1] == f"{GF}/push-notification/providers/apns"
        assert result == {"settings": {"bundle_id": "com.acme"}}
        for capability, method in (
            ("auth0.set_push_apns_provider", "PUT"),
            ("auth0.update_push_apns_provider", "PATCH"),
        ):
            _, call = _exec(
                capability,
                {"bundle_id": "com.acme", "sandbox": True},
                FakeResponse(200, json_body={}),
            )
            assert call.args[0] == method
            assert call.kwargs["json"] == {"bundle_id": "com.acme", "sandbox": True}

    def test_sns(self):
        result, _ = _exec(
            "auth0.get_push_sns_provider",
            {},
            FakeResponse(
                200, json_body={"aws_access_key_id": "A", "aws_secret_access_key": "S"}
            ),
        )
        assert result == {"settings": {"aws_access_key_id": "A"}}
        for capability, method in (
            ("auth0.set_push_sns_provider", "PUT"),
            ("auth0.update_push_sns_provider", "PATCH"),
        ):
            _, call = _exec(
                capability, {"aws_region": "us-east-1"}, FakeResponse(200, json_body={})
            )
            assert call.args[0] == method
            assert call.args[1] == f"{GF}/push-notification/providers/sns"
            assert call.kwargs["json"] == {"aws_region": "us-east-1"}

    def test_fcm(self):
        for capability, method, provider, key in (
            ("auth0.set_push_fcm_provider", "PUT", "fcm", "server_key"),
            ("auth0.update_push_fcm_provider", "PATCH", "fcm", "server_key"),
            ("auth0.set_push_fcmv1_provider", "PUT", "fcmv1", "server_credentials"),
            (
                "auth0.update_push_fcmv1_provider",
                "PATCH",
                "fcmv1",
                "server_credentials",
            ),
        ):
            result, call = _exec(
                capability, {key: "K"}, FakeResponse(200, json_body={key: "K"})
            )
            assert call.args[0] == method
            assert call.args[1] == f"{GF}/push-notification/providers/{provider}"
            assert call.kwargs["json"] == {key: "K"}
            assert result == {"settings": {}}

    def test_fcm_clear_with_null(self):
        _, call = _exec(
            "auth0.update_push_fcm_provider",
            {"server_key": None},
            FakeResponse(200, json_body={}),
        )
        assert call.kwargs["json"] == {"server_key": None}


MOD = f"{API}/actions/modules"


class TestActionModules:
    def test_list_scrubs_secret_values(self):
        result, call = _exec(
            "auth0.list_action_modules",
            {"page": 1, "per_page": 500},
            FakeResponse(
                200,
                json_body={
                    "modules": [
                        {
                            "id": "m1",
                            "secrets": [{"name": "K", "value": "v", "updated_at": "t"}],
                        }
                    ],
                    "total": 1,
                    "page": 1,
                    "per_page": 100,
                },
            ),
        )
        assert call.args[1] == MOD
        assert call.kwargs["params"] == {"page": "1", "per_page": "100"}
        assert result["modules"] == [
            {"id": "m1", "secrets": [{"name": "K", "updated_at": "t"}]}
        ]
        assert result["total"] == 1

    def test_get_scrubs_latest_version(self):
        result, call = _exec(
            "auth0.get_action_module",
            {"module_id": "m/1"},
            FakeResponse(
                200,
                json_body={
                    "id": "m1",
                    "latest_version": {
                        "id": "v1",
                        "secrets": [{"name": "K", "value": "v"}],
                    },
                },
            ),
        )
        assert call.args[1] == f"{MOD}/m%2F1"
        assert result == {
            "module": {
                "id": "m1",
                "latest_version": {"id": "v1", "secrets": [{"name": "K"}]},
            }
        }

    def test_create_and_update(self):
        _, call = _exec(
            "auth0.create_action_module",
            {
                "name": "utils",
                "code": "module.exports = {}",
                "secrets": [{"name": "K", "value": "v"}],
                "publish": True,
                "ignored": 1,
            },
            FakeResponse(201, json_body={"id": "m1"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == MOD
        assert call.kwargs["json"] == {
            "name": "utils",
            "code": "module.exports = {}",
            "secrets": [{"name": "K", "value": "v"}],
            "publish": True,
        }
        _, call = _exec(
            "auth0.update_action_module",
            {"module_id": "m1", "code": "x"},
            FakeResponse(200, json_body={"id": "m1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{MOD}/m1"
        assert call.kwargs["json"] == {"code": "x"}

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_action_module", {"module_id": "m1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        result, call = _exec(
            "auth0.delete_action_module", {"module_id": "m1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{MOD}/m1"
        assert result == {"deleted": True, "module_id": "m1"}

    def test_actions_and_versions(self):
        result, call = _exec(
            "auth0.list_action_module_actions",
            {"module_id": "m1"},
            FakeResponse(200, json_body={"actions": [{"action_id": "a1"}], "total": 1}),
        )
        assert call.args[1] == f"{MOD}/m1/actions"
        assert result["actions"] == [{"action_id": "a1"}]
        result, call = _exec(
            "auth0.list_action_module_versions",
            {"module_id": "m1", "page": 0},
            FakeResponse(200, json_body={"versions": [{"id": "v1"}]}),
        )
        assert call.args[1] == f"{MOD}/m1/versions"
        assert call.kwargs["params"] == {"page": "0"}
        assert result["versions"] == [{"id": "v1"}]
        result, call = _exec(
            "auth0.get_action_module_version",
            {"module_id": "m1", "module_version_id": "v1"},
            FakeResponse(
                200, json_body={"id": "v1", "secrets": [{"name": "K", "value": "x"}]}
            ),
        )
        assert call.args[1] == f"{MOD}/m1/versions/v1"
        assert result == {"version": {"id": "v1", "secrets": [{"name": "K"}]}}

    def test_publish_and_rollback(self):
        result, call = _exec(
            "auth0.publish_action_module",
            {"module_id": "m1"},
            FakeResponse(200, json_body={"id": "v2", "version_number": 2}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{MOD}/m1/versions"
        assert result == {"version": {"id": "v2", "version_number": 2}}
        _, call = _exec(
            "auth0.rollback_action_module",
            {"module_id": "m1", "module_version_id": "v1"},
            FakeResponse(200, json_body={"id": "m1"}),
        )
        assert call.args[1] == f"{MOD}/m1/rollback"
        assert call.kwargs["json"] == {"module_version_id": "v1"}


ES = f"{API}/event-streams"


class TestEventStreams:
    def test_list_renames_key_and_scrubs_auth(self):
        result, call = _exec(
            "auth0.list_event_streams",
            {"take": 10, "from": "c1"},
            FakeResponse(
                200,
                json_body={
                    "eventStreams": [
                        {
                            "id": "est_1",
                            "destination": {
                                "type": "webhook",
                                "configuration": {
                                    "webhook_endpoint": "https://hook",
                                    "webhook_authorization": {
                                        "method": "bearer",
                                        "token": "should-not-leak",
                                    },
                                },
                            },
                        }
                    ],
                    "next": "c2",
                },
            ),
        )
        assert call.args[1] == ES
        assert call.kwargs["params"] == {"from": "c1", "take": "10"}
        assert "should-not-leak" not in str(result)
        stream = result["event_streams"][0]
        assert stream["destination"]["configuration"] == {
            "webhook_endpoint": "https://hook",
            "webhook_authorization": {"method": "bearer"},
        }
        assert result["next"] == "c2"

    def test_get_keeps_non_webhook_destination(self):
        body = {
            "id": "est_1",
            "destination": {"type": "action", "configuration": {"action_id": "a1"}},
        }
        result, call = _exec(
            "auth0.get_event_stream",
            {"event_stream_id": "est_1"},
            FakeResponse(200, json_body=body),
        )
        assert call.args[1] == f"{ES}/est_1"
        assert result == {"event_stream": body}

    def test_create_wraps_subscriptions(self):
        _, call = _exec(
            "auth0.create_event_stream",
            {
                "name": "hooks",
                "subscriptions": ["user.created", "user.deleted"],
                "destination": {
                    "type": "webhook",
                    "configuration": {
                        "webhook_endpoint": "https://hook",
                        "webhook_authorization": {
                            "method": "basic",
                            "username": "u",
                            "password": "p",
                        },
                    },
                    "extra": 1,
                },
            },
            FakeResponse(201, json_body={"id": "est_1"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == ES
        assert call.kwargs["json"] == {
            "name": "hooks",
            "subscriptions": [
                {"event_type": "user.created"},
                {"event_type": "user.deleted"},
            ],
            "destination": {
                "type": "webhook",
                "configuration": {
                    "webhook_endpoint": "https://hook",
                    "webhook_authorization": {
                        "method": "basic",
                        "username": "u",
                        "password": "p",
                    },
                },
            },
        }

    def test_create_rejects_bad_destination(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_event_stream",
                {"destination": {"type": "smtp", "configuration": {}}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete(self):
        _, call = _exec(
            "auth0.update_event_stream",
            {"event_stream_id": "est_1", "status": "disabled"},
            FakeResponse(200, json_body={"id": "est_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{ES}/est_1"
        assert call.kwargs["json"] == {"status": "disabled"}
        result, call = _exec(
            "auth0.delete_event_stream", {"event_stream_id": "est_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "event_stream_id": "est_1"}

    def test_update_rejects_bad_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_event_stream",
                {"event_stream_id": "est_1", "status": "paused"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_deliveries(self):
        result, call = _exec(
            "auth0.list_event_deliveries",
            {
                "event_stream_id": "est_1",
                "statuses": ["failed"],
                "event_types": ["user.created", "user.updated"],
                "date_from": "2026-01-01T00:00:00Z",
            },
            FakeResponse(200, json_body={"deliveries": [{"id": "evt_1"}], "next": "n"}),
        )
        assert call.args[1] == f"{ES}/est_1/deliveries"
        assert call.kwargs["params"] == {
            "statuses": "failed",
            "event_types": "user.created,user.updated",
            "date_from": "2026-01-01T00:00:00Z",
        }
        assert result["deliveries"] == [{"id": "evt_1"}]
        assert result["next"] == "n"
        result, call = _exec(
            "auth0.get_event_delivery",
            {"event_stream_id": "est_1", "event_id": "evt_1"},
            FakeResponse(200, json_body={"id": "evt_1", "status": "failed"}),
        )
        assert call.args[1] == f"{ES}/est_1/deliveries/evt_1"
        assert result == {"delivery": {"id": "evt_1", "status": "failed"}}

    def test_redeliver(self):
        _, call = _exec(
            "auth0.redeliver_events",
            {"event_stream_id": "est_1", "event_types": ["user.created"]},
            FakeResponse(202, json_body={"statuses": ["failed"]}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{ES}/est_1/redeliver"
        assert call.kwargs["json"] == {
            "statuses": ["failed"],
            "event_types": ["user.created"],
        }
        result, call = _exec(
            "auth0.redeliver_event",
            {"event_stream_id": "est_1", "event_id": "evt_1"},
            FakeResponse(202),
        )
        assert call.args[1] == f"{ES}/est_1/redeliver/evt_1"
        assert result == {"queued": True, "event_id": "evt_1"}

    def test_test_event(self):
        result, call = _exec(
            "auth0.test_event_stream",
            {"event_stream_id": "est_1", "event_type": "user.created"},
            FakeResponse(202, json_body={"id": "evt_t", "status": "pending"}),
        )
        assert call.args[1] == f"{ES}/est_1/test"
        assert call.kwargs["json"] == {"event_type": "user.created"}
        assert result == {"delivery": {"id": "evt_t", "status": "pending"}}


BR = f"{API}/branding"

_THEME = {
    "borders": {"buttons_style": "rounded"},
    "colors": {"primary_button": "#000000"},
    "fonts": {"font_url": ""},
    "page_background": {"page_layout": "center"},
    "widget": {"logo_position": "center"},
}


class TestBrandingSettings:
    def test_get_and_update(self):
        result, call = _exec(
            "auth0.get_branding_settings",
            {},
            FakeResponse(200, json_body={"logo_url": "x"}),
        )
        assert call.args[1] == BR
        assert result == {"branding": {"logo_url": "x"}}
        _, call = _exec(
            "auth0.update_branding_settings",
            {"colors": {"primary": "#123456"}, "favicon_url": None},
            FakeResponse(200, json_body={}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "colors": {"primary": "#123456"},
            "favicon_url": None,
        }

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_branding_settings", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_universal_login_template(self):
        result, call = _exec(
            "auth0.get_universal_login_template",
            {},
            FakeResponse(200, json_body={"body": "<html></html>"}),
        )
        assert call.args[1] == f"{BR}/templates/universal-login"
        assert result == {"template": "<html></html>"}
        result, call = _exec(
            "auth0.set_universal_login_template",
            {"template": "<html>{%- auth0:widget -%}</html>"},
            FakeResponse(204),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"template": "<html>{%- auth0:widget -%}</html>"}
        assert result == {"updated": True}
        result, call = _exec(
            "auth0.delete_universal_login_template", {}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True}


class TestBrandingThemes:
    def test_default_and_get(self):
        result, call = _exec(
            "auth0.get_default_branding_theme",
            {},
            FakeResponse(200, json_body={"themeId": "t1"}),
        )
        assert call.args[1] == f"{BR}/themes/default"
        assert result == {"theme": {"themeId": "t1"}}
        _, call = _exec(
            "auth0.get_branding_theme",
            {"theme_id": "t1"},
            FakeResponse(200, json_body={}),
        )
        assert call.args[1] == f"{BR}/themes/t1"

    def test_create_update_delete(self):
        _, call = _exec(
            "auth0.create_branding_theme",
            {**_THEME, "displayName": "Main", "other": 1},
            FakeResponse(200, json_body={"themeId": "t1"}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{BR}/themes"
        assert call.kwargs["json"] == {**_THEME, "displayName": "Main"}
        _, call = _exec(
            "auth0.update_branding_theme",
            {"theme_id": "t1", **_THEME},
            FakeResponse(200, json_body={"themeId": "t1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{BR}/themes/t1"
        result, call = _exec(
            "auth0.delete_branding_theme", {"theme_id": "t1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "theme_id": "t1"}

    def test_theme_requires_sections(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_branding_theme", {"colors": {}}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestBrandingPhoneProviders:
    def test_list_and_get_drop_credentials(self):
        result, call = _exec(
            "auth0.list_branding_phone_providers",
            {"disabled": False},
            FakeResponse(
                200,
                json_body={
                    "providers": [
                        {
                            "id": "pro_1",
                            "name": "twilio",
                            "credentials": {"auth_token": "s"},
                        }
                    ]
                },
            ),
        )
        assert call.args[1] == f"{BR}/phone/providers"
        assert call.kwargs["params"] == {"disabled": "false"}
        assert result == {"providers": [{"id": "pro_1", "name": "twilio"}]}
        result, call = _exec(
            "auth0.get_branding_phone_provider",
            {"provider_id": "pro_1"},
            FakeResponse(
                200, json_body={"id": "pro_1", "credentials": {"auth_token": "s"}}
            ),
        )
        assert call.args[1] == f"{BR}/phone/providers/pro_1"
        assert result == {"provider": {"id": "pro_1"}}

    def test_create_update_delete(self):
        result, call = _exec(
            "auth0.create_branding_phone_provider",
            {
                "name": "twilio",
                "configuration": {"sid": "AC1", "delivery_methods": ["text"]},
                "credentials": {"auth_token": "tok"},
            },
            FakeResponse(
                201, json_body={"id": "pro_1", "credentials": {"auth_token": "tok"}}
            ),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "twilio",
            "configuration": {"sid": "AC1", "delivery_methods": ["text"]},
            "credentials": {"auth_token": "tok"},
        }
        assert result == {"provider": {"id": "pro_1"}}
        _, call = _exec(
            "auth0.update_branding_phone_provider",
            {"provider_id": "pro_1", "disabled": True},
            FakeResponse(200, json_body={"id": "pro_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"disabled": True}
        result, call = _exec(
            "auth0.delete_branding_phone_provider",
            {"provider_id": "pro_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "provider_id": "pro_1"}

    def test_create_rejects_unknown_provider(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_branding_phone_provider",
                {"name": "vonage", "credentials": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_try_provider(self):
        result, call = _exec(
            "auth0.test_branding_phone_provider",
            {"provider_id": "pro_1", "to": "+15555550100", "delivery_method": "voice"},
            FakeResponse(202, json_body={"code": 0, "message": "ok"}),
        )
        assert call.args[1] == f"{BR}/phone/providers/pro_1/try"
        assert call.kwargs["json"] == {"to": "+15555550100", "delivery_method": "voice"}
        assert result == {"result": {"code": 0, "message": "ok"}}


class TestBrandingPhoneTemplates:
    def test_list_get(self):
        result, call = _exec(
            "auth0.list_branding_phone_templates",
            {},
            FakeResponse(200, json_body={"templates": [{"id": "tem_1"}]}),
        )
        assert call.args[1] == f"{BR}/phone/templates"
        assert call.kwargs["params"] is None
        assert result == {"templates": [{"id": "tem_1"}]}
        _, call = _exec(
            "auth0.get_branding_phone_template",
            {"template_id": "tem_1"},
            FakeResponse(200, json_body={"id": "tem_1"}),
        )
        assert call.args[1] == f"{BR}/phone/templates/tem_1"

    def test_create_update_reset_delete(self):
        content = {"body": {"text": "Code {{code}}"}}
        _, call = _exec(
            "auth0.create_branding_phone_template",
            {"type": "otp_verify", "content": content},
            FakeResponse(201, json_body={"id": "tem_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"type": "otp_verify", "content": content}
        _, call = _exec(
            "auth0.update_branding_phone_template",
            {"template_id": "tem_1", "disabled": True},
            FakeResponse(200, json_body={"id": "tem_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"disabled": True}
        _, call = _exec(
            "auth0.reset_branding_phone_template",
            {"template_id": "tem_1"},
            FakeResponse(200, json_body={"id": "tem_1"}),
        )
        assert call.args[1] == f"{BR}/phone/templates/tem_1/reset"
        assert call.kwargs["json"] == {}
        result, call = _exec(
            "auth0.delete_branding_phone_template",
            {"template_id": "tem_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "template_id": "tem_1"}

    def test_create_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_branding_phone_template",
                {"type": "promo"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_try_template(self):
        _, call = _exec(
            "auth0.test_branding_phone_template",
            {"template_id": "tem_1", "to": "+15555550100"},
            FakeResponse(202, json_body={"message": "sent"}),
        )
        assert call.args[1] == f"{BR}/phone/templates/tem_1/try"
        assert call.kwargs["json"] == {"to": "+15555550100"}

    def test_try_rejects_bad_method(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.test_branding_phone_template",
                {"template_id": "tem_1", "to": "+1", "delivery_method": "fax"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


FL = f"{API}/flows"


class TestFlows:
    def test_list_scrubs_http_step_secrets(self):
        flow = {
            "id": "af_1",
            "actions": [
                {
                    "id": "s1",
                    "type": "HTTP",
                    "action": "SEND_REQUEST",
                    "params": {
                        "url": "https://x",
                        "basic": {"username": "u", "password": "should-not-leak"},
                        "headers": {"Authorization": "should-not-leak", "X-Id": "1"},
                    },
                },
                {"id": "s2", "type": "AUTH0", "action": "UPDATE_USER"},
            ],
        }
        result, call = _exec(
            "auth0.list_flows",
            {"per_page": 5, "hydrate": ["form_count"], "synchronous": True},
            FakeResponse(200, json_body=[flow]),
        )
        assert call.args[1] == FL
        assert call.kwargs["params"] == {
            "per_page": "5",
            "hydrate": ["form_count"],
            "synchronous": "true",
        }
        assert "should-not-leak" not in str(result)
        step = result["flows"][0]["actions"][0]["params"]
        assert step == {
            "url": "https://x",
            "basic": {"username": "u"},
            "headers": {"X-Id": "1"},
        }
        assert result["flows"][0]["actions"][1] == flow["actions"][1]

    def test_hydrate_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_flow",
                {"flow_id": "af_1", "hydrate": ["secrets"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_create_update_delete(self):
        result, call = _exec(
            "auth0.get_flow",
            {"flow_id": "af_1", "hydrate": ["forms"]},
            FakeResponse(200, json_body={"id": "af_1"}),
        )
        assert call.args[1] == f"{FL}/af_1"
        assert call.kwargs["params"] == {"hydrate": ["forms"]}
        assert result == {"flow": {"id": "af_1"}}
        actions = [{"id": "s1", "type": "FLOW", "action": "DO_NOTHING"}]
        _, call = _exec(
            "auth0.create_flow",
            {"name": "Signup", "actions": actions},
            FakeResponse(201, json_body={"id": "af_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"name": "Signup", "actions": actions}
        _, call = _exec(
            "auth0.update_flow",
            {"flow_id": "af_1", "name": "New"},
            FakeResponse(200, json_body={"id": "af_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"name": "New"}
        result, call = _exec(
            "auth0.delete_flow", {"flow_id": "af_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "flow_id": "af_1"}

    def test_executions(self):
        result, call = _exec(
            "auth0.list_flow_executions",
            {"flow_id": "af_1", "take": 20},
            FakeResponse(200, json_body={"executions": [{"id": "afe_1"}], "next": "n"}),
        )
        assert call.args[1] == f"{FL}/af_1/executions"
        assert call.kwargs["params"] == {"take": "20"}
        assert result["executions"] == [{"id": "afe_1"}]
        assert result["next"] == "n"
        _, call = _exec(
            "auth0.get_flow_execution",
            {"flow_id": "af_1", "execution_id": "afe_1", "hydrate": ["debug"]},
            FakeResponse(200, json_body={"id": "afe_1"}),
        )
        assert call.args[1] == f"{FL}/af_1/executions/afe_1"
        assert call.kwargs["params"] == {"hydrate": ["debug"]}
        result, call = _exec(
            "auth0.delete_flow_execution",
            {"flow_id": "af_1", "execution_id": "afe_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "execution_id": "afe_1"}


class TestFlowVaultConnections:
    def test_list_and_get_drop_setup(self):
        result, call = _exec(
            "auth0.list_flow_vault_connections",
            {"include_totals": True},
            FakeResponse(
                200,
                json_body={
                    "connections": [{"id": "ac_1", "setup": {"api_key": "s"}}],
                    "total": 1,
                },
            ),
        )
        assert call.args[1] == f"{FL}/vault/connections"
        assert result["connections"] == [{"id": "ac_1"}]
        assert result["total"] == 1
        result, call = _exec(
            "auth0.get_flow_vault_connection",
            {"vault_connection_id": "ac_1"},
            FakeResponse(200, json_body={"id": "ac_1", "setup": {"api_key": "s"}}),
        )
        assert call.args[1] == f"{FL}/vault/connections/ac_1"
        assert result == {"connection": {"id": "ac_1"}}

    def test_create_update_delete(self):
        _, call = _exec(
            "auth0.create_flow_vault_connection",
            {
                "name": "Slack",
                "app_id": "SLACK",
                "setup": {"type": "WEBHOOK", "url": "https://h"},
            },
            FakeResponse(201, json_body={"id": "ac_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Slack",
            "app_id": "SLACK",
            "setup": {"type": "WEBHOOK", "url": "https://h"},
        }
        _, call = _exec(
            "auth0.update_flow_vault_connection",
            {"vault_connection_id": "ac_1", "name": "Ops"},
            FakeResponse(200, json_body={"id": "ac_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"name": "Ops"}
        result, call = _exec(
            "auth0.delete_flow_vault_connection",
            {"vault_connection_id": "ac_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "vault_connection_id": "ac_1"}

    def test_create_rejects_unknown_app(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_flow_vault_connection",
                {"name": "x", "app_id": "MYSPACE"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestForms:
    def test_list_get(self):
        result, call = _exec(
            "auth0.list_forms",
            {"hydrate": ["flow_count", "links"]},
            FakeResponse(200, json_body=[{"id": "ap_1"}]),
        )
        assert call.args[1] == f"{API}/forms"
        assert call.kwargs["params"] == {"hydrate": ["flow_count", "links"]}
        assert result == {"forms": [{"id": "ap_1"}]}
        result, call = _exec(
            "auth0.get_form",
            {"form_id": "ap_1"},
            FakeResponse(200, json_body={"id": "ap_1"}),
        )
        assert call.args[1] == f"{API}/forms/ap_1"
        assert call.kwargs["params"] is None
        assert result == {"form": {"id": "ap_1"}}

    def test_create_update_delete(self):
        _, call = _exec(
            "auth0.create_form",
            {
                "name": "Profile",
                "nodes": [{"id": "step_1"}],
                "style": {"css": ""},
                "x": 1,
            },
            FakeResponse(201, json_body={"id": "ap_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Profile",
            "nodes": [{"id": "step_1"}],
            "style": {"css": ""},
        }
        _, call = _exec(
            "auth0.update_form",
            {"form_id": "ap_1", "languages": {"primary": "en"}},
            FakeResponse(200, json_body={"id": "ap_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"languages": {"primary": "en"}}
        result, call = _exec(
            "auth0.delete_form", {"form_id": "ap_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "form_id": "ap_1"}

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_form", {"form_id": "ap_1"}, _credentials())
        assert exc.value.code == BAD_REQUEST


_POLICY = {"external_metadata_type": "cimd", "external_metadata_created_by": "client"}


class TestClientProfiles:
    def test_list_get(self):
        result, call = _exec(
            "auth0.list_client_profiles",
            {"take": 5},
            FakeResponse(
                200, json_body={"client_profiles": [{"id": "cp_1"}], "next": "n"}
            ),
        )
        assert call.args[1] == f"{API}/client-profiles"
        assert call.kwargs["params"] == {"take": "5"}
        assert result["client_profiles"] == [{"id": "cp_1"}]
        assert result["next"] == "n"
        result, call = _exec(
            "auth0.get_client_profile",
            {"client_profile_id": "cp_1"},
            FakeResponse(200, json_body={"id": "cp_1"}),
        )
        assert call.args[1] == f"{API}/client-profiles/cp_1"
        assert result == {"client_profile": {"id": "cp_1"}}

    def test_create_update_delete(self):
        config = {"organization_usage": {"default_value": "deny"}}
        _, call = _exec(
            "auth0.create_client_profile",
            {"name": "CIMD", "client_configuration": config, "apply_policy": _POLICY},
            FakeResponse(201, json_body={"id": "cp_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "CIMD",
            "client_configuration": config,
            "apply_policy": _POLICY,
        }
        _, call = _exec(
            "auth0.update_client_profile",
            {"client_profile_id": "cp_1", "description": None},
            FakeResponse(200, json_body={"id": "cp_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"description": None}
        result, call = _exec(
            "auth0.delete_client_profile",
            {"client_profile_id": "cp_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "client_profile_id": "cp_1"}

    def test_create_requires_objects(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_client_profile",
                {"name": "x", "client_configuration": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCimdClients:
    def test_preview(self):
        result, call = _exec(
            "auth0.preview_cimd_client",
            {"external_client_id": "https://app.example/cimd.json"},
            FakeResponse(200, json_body={"validation": {"valid": True}}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API}/clients/cimd/preview"
        assert call.kwargs["json"] == {
            "external_client_id": "https://app.example/cimd.json"
        }
        assert result == {"preview": {"validation": {"valid": True}}}

    def test_register_scrubs_secret(self):
        result, call = _exec(
            "auth0.register_cimd_client",
            {"external_client_id": "https://app.example/cimd.json"},
            FakeResponse(201, json_body={"client_id": "c1", "client_secret": "s"}),
        )
        assert call.args[1] == f"{API}/clients/cimd/register"
        assert result == {"client": {"client_id": "c1"}}

    def test_rejects_non_https(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.preview_cimd_client",
                {"external_client_id": "http://169.254.169.254/"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestConnectionProfiles:
    def test_list_clamps_take(self):
        _, call = _exec(
            "auth0.list_connection_profiles",
            {"take": 50},
            FakeResponse(200, json_body={"connection_profiles": []}),
        )
        assert call.args[1] == f"{API}/connection-profiles"
        assert call.kwargs["params"] == {"take": "10"}

    def test_crud(self):
        result, call = _exec(
            "auth0.get_connection_profile",
            {"connection_profile_id": "cop_1"},
            FakeResponse(200, json_body={"id": "cop_1"}),
        )
        assert call.args[1] == f"{API}/connection-profiles/cop_1"
        assert result == {"connection_profile": {"id": "cop_1"}}
        _, call = _exec(
            "auth0.create_connection_profile",
            {
                "name": "Enterprise",
                "enabled_features": ["scim"],
                "organization": {"show_as_button": "optional"},
            },
            FakeResponse(201, json_body={"id": "cop_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Enterprise",
            "enabled_features": ["scim"],
            "organization": {"show_as_button": "optional"},
        }
        _, call = _exec(
            "auth0.update_connection_profile",
            {
                "connection_profile_id": "cop_1",
                "connection_name_prefix_template": "{org_name}",
            },
            FakeResponse(200, json_body={"id": "cop_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"connection_name_prefix_template": "{org_name}"}
        result, call = _exec(
            "auth0.delete_connection_profile",
            {"connection_profile_id": "cop_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "connection_profile_id": "cop_1"}

    def test_templates(self):
        result, call = _exec(
            "auth0.list_connection_profile_templates",
            {},
            FakeResponse(
                200, json_body={"connection_profile_templates": [{"id": "t1"}]}
            ),
        )
        assert call.args[1] == f"{API}/connection-profiles/templates"
        assert result["connection_profile_templates"] == [{"id": "t1"}]
        result, call = _exec(
            "auth0.get_connection_profile_template",
            {"template_id": "t1"},
            FakeResponse(200, json_body={"id": "t1"}),
        )
        assert call.args[1] == f"{API}/connection-profiles/templates/t1"
        assert result == {"template": {"id": "t1"}}


class TestUserAttributeProfiles:
    def test_crud(self):
        result, call = _exec(
            "auth0.list_user_attribute_profiles",
            {},
            FakeResponse(200, json_body={"user_attribute_profiles": [{"id": "uap_1"}]}),
        )
        assert call.args[1] == f"{API}/user-attribute-profiles"
        assert result["user_attribute_profiles"] == [{"id": "uap_1"}]
        _, call = _exec(
            "auth0.get_user_attribute_profile",
            {"user_attribute_profile_id": "uap_1"},
            FakeResponse(200, json_body={"id": "uap_1"}),
        )
        assert call.args[1] == f"{API}/user-attribute-profiles/uap_1"
        attrs = {"email": {"oidc_mapping": "email", "required": True}}
        _, call = _exec(
            "auth0.create_user_attribute_profile",
            {"name": "Default", "user_attributes": attrs},
            FakeResponse(201, json_body={"id": "uap_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"name": "Default", "user_attributes": attrs}
        _, call = _exec(
            "auth0.update_user_attribute_profile",
            {"user_attribute_profile_id": "uap_1", "name": "New"},
            FakeResponse(200, json_body={"id": "uap_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"name": "New"}
        result, call = _exec(
            "auth0.delete_user_attribute_profile",
            {"user_attribute_profile_id": "uap_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "user_attribute_profile_id": "uap_1"}

    def test_templates(self):
        result, call = _exec(
            "auth0.list_user_attribute_profile_templates",
            {},
            FakeResponse(
                200, json_body={"user_attribute_profile_templates": [{"id": "t1"}]}
            ),
        )
        assert call.args[1] == f"{API}/user-attribute-profiles/templates"
        assert result["user_attribute_profile_templates"] == [{"id": "t1"}]
        _, call = _exec(
            "auth0.get_user_attribute_profile_template",
            {"template_id": "t1"},
            FakeResponse(200, json_body={"id": "t1"}),
        )
        assert call.args[1] == f"{API}/user-attribute-profiles/templates/t1"


class TestTokenExchangeProfiles:
    def test_crud(self):
        result, call = _exec(
            "auth0.list_token_exchange_profiles",
            {"from": "c1"},
            FakeResponse(200, json_body={"token_exchange_profiles": [{"id": "tep_1"}]}),
        )
        assert call.args[1] == f"{API}/token-exchange-profiles"
        assert call.kwargs["params"] == {"from": "c1"}
        assert result["token_exchange_profiles"] == [{"id": "tep_1"}]
        _, call = _exec(
            "auth0.get_token_exchange_profile",
            {"token_exchange_profile_id": "tep_1"},
            FakeResponse(200, json_body={"id": "tep_1"}),
        )
        assert call.args[1] == f"{API}/token-exchange-profiles/tep_1"
        _, call = _exec(
            "auth0.create_token_exchange_profile",
            {
                "name": "Legacy",
                "subject_token_type": "urn:acme:legacy",
                "action_id": "a1",
            },
            FakeResponse(201, json_body={"id": "tep_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Legacy",
            "subject_token_type": "urn:acme:legacy",
            "action_id": "a1",
            "type": "custom_authentication",
        }
        result, call = _exec(
            "auth0.update_token_exchange_profile",
            {"token_exchange_profile_id": "tep_1", "name": "New"},
            FakeResponse(204),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"name": "New"}
        assert result == {"updated": True, "token_exchange_profile_id": "tep_1"}
        result, call = _exec(
            "auth0.delete_token_exchange_profile",
            {"token_exchange_profile_id": "tep_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "token_exchange_profile_id": "tep_1"}


class TestSelfServiceProfiles:
    def test_list_get(self):
        result, call = _exec(
            "auth0.list_self_service_profiles",
            {"include_totals": True},
            FakeResponse(
                200, json_body={"self_service_profiles": [{"id": "ssp_1"}], "total": 1}
            ),
        )
        assert call.args[1] == f"{API}/self-service-profiles"
        assert call.kwargs["params"] == {"include_totals": "true"}
        assert result["self_service_profiles"] == [{"id": "ssp_1"}]
        assert result["total"] == 1
        result, call = _exec(
            "auth0.get_self_service_profile",
            {"profile_id": "ssp_1"},
            FakeResponse(200, json_body={"id": "ssp_1"}),
        )
        assert call.args[1] == f"{API}/self-service-profiles/ssp_1"
        assert result == {"self_service_profile": {"id": "ssp_1"}}

    def test_create_update_delete(self):
        _, call = _exec(
            "auth0.create_self_service_profile",
            {
                "name": "SSO",
                "allowed_strategies": ["okta"],
                "branding": {"logo_url": "https://l"},
            },
            FakeResponse(201, json_body={"id": "ssp_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "SSO",
            "branding": {"logo_url": "https://l"},
            "allowed_strategies": ["okta"],
        }
        _, call = _exec(
            "auth0.update_self_service_profile",
            {"profile_id": "ssp_1", "user_attribute_profile_id": None},
            FakeResponse(200, json_body={"id": "ssp_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"user_attribute_profile_id": None}
        result, call = _exec(
            "auth0.delete_self_service_profile",
            {"profile_id": "ssp_1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "profile_id": "ssp_1"}

    def test_custom_text(self):
        result, call = _exec(
            "auth0.get_self_service_custom_text",
            {"profile_id": "ssp_1", "language": "en", "page": "get-started"},
            FakeResponse(200, json_body={"introduction": "Hi"}),
        )
        assert (
            call.args[1]
            == f"{API}/self-service-profiles/ssp_1/custom-text/en/get-started"
        )
        assert result == {"texts": {"introduction": "Hi"}}
        _, call = _exec(
            "auth0.set_self_service_custom_text",
            {
                "profile_id": "ssp_1",
                "language": "en",
                "page": "get-started",
                "texts": {"introduction": "Welcome"},
            },
            FakeResponse(200, json_body={"introduction": "Welcome"}),
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"introduction": "Welcome"}

    def test_custom_text_rejects_other_pages(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.get_self_service_custom_text",
                {"profile_id": "ssp_1", "language": "en", "page": "../../clients"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_revoke_ticket(self):
        result, call = _exec(
            "auth0.revoke_sso_ticket",
            {"profile_id": "ssp_1", "ticket_id": "tkt_1"},
            FakeResponse(202),
        )
        assert call.args[0] == "POST"
        assert (
            call.args[1] == f"{API}/self-service-profiles/ssp_1/sso-ticket/tkt_1/revoke"
        )
        assert result == {"revoked": True, "ticket_id": "tkt_1"}


XP = f"{API}/experimentation"


class TestExperiments:
    def test_list_filters(self):
        result, call = _exec(
            "auth0.list_experiments",
            {"take": 500, "status": "active", "feature_flag_id": "flg_1"},
            FakeResponse(
                200, json_body={"experiments": [{"id": "exp_1"}], "next": "n"}
            ),
        )
        assert call.args[1] == f"{XP}/experiments"
        assert call.kwargs["params"] == {
            "take": "50",
            "status": "active",
            "feature_flag_id": "flg_1",
        }
        assert result["experiments"] == [{"id": "exp_1"}]
        assert result["next"] == "n"

    def test_list_rejects_bad_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.list_experiments", {"status": "live"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_update_delete(self):
        allocations = [{"variation_id": "var_1", "weight": 50, "is_control": True}]
        _, call = _exec(
            "auth0.create_experiment",
            {
                "name": "New login",
                "feature_flag_id": "flg_1",
                "authentication_flow": "authentication",
                "allocation_strategy": "percentage",
                "allocations": allocations,
            },
            FakeResponse(201, json_body={"id": "exp_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "New login",
            "feature_flag_id": "flg_1",
            "authentication_flow": "authentication",
            "allocation_strategy": "percentage",
            "allocations": allocations,
        }
        result, call = _exec(
            "auth0.update_experiment",
            {"experiment_id": "exp_1", "status": "paused"},
            FakeResponse(200, json_body={"id": "exp_1", "status": "paused"}),
        )
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{XP}/experiments/exp_1"
        assert call.kwargs["json"] == {"status": "paused"}
        assert result == {"experiment": {"id": "exp_1", "status": "paused"}}
        result, call = _exec(
            "auth0.get_experiment",
            {"experiment_id": "exp_1"},
            FakeResponse(200, json_body={"id": "exp_1", "status": "live"}),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{XP}/experiments/exp_1"
        assert result == {"experiment": {"id": "exp_1", "status": "live"}}
        result, call = _exec(
            "auth0.delete_experiment", {"experiment_id": "exp_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "experiment_id": "exp_1"}

    def test_update_rejects_draft_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_experiment",
                {"experiment_id": "exp_1", "status": "draft"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_ramp_and_validate(self):
        result, call = _exec(
            "auth0.advance_experiment_ramp",
            {"experiment_id": "exp_1", "target_level": 25},
            FakeResponse(201, json_body={"from_level": 10, "to_level": 25}),
        )
        assert call.args[1] == f"{XP}/experiments/exp_1/advance-ramp"
        assert call.kwargs["json"] == {"target_level": 25}
        assert result == {"ramp": {"from_level": 10, "to_level": 25}}
        result, call = _exec(
            "auth0.validate_experiment",
            {"experiment_id": "exp_1"},
            FakeResponse(200, json_body={"is_valid": False, "errors": ["x"]}),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{XP}/experiments/exp_1/validate"
        assert result == {"validation": {"is_valid": False, "errors": ["x"]}}


class TestFeatureFlags:
    def test_flags(self):
        result, call = _exec(
            "auth0.list_feature_flags",
            {"type": "self"},
            FakeResponse(200, json_body={"feature_flags": [{"id": "flg_1"}]}),
        )
        assert call.args[1] == f"{XP}/feature-flags"
        assert call.kwargs["params"] == {"type": "self"}
        assert result["feature_flags"] == [{"id": "flg_1"}]
        _, call = _exec(
            "auth0.get_feature_flag",
            {"feature_flag_id": "flg_1"},
            FakeResponse(200, json_body={"id": "flg_1"}),
        )
        assert call.args[1] == f"{XP}/feature-flags/flg_1"
        _, call = _exec(
            "auth0.create_feature_flag",
            {"name": "Theme", "parameters": {"color": {"type": "string"}}},
            FakeResponse(201, json_body={"id": "flg_1"}),
        )
        assert call.kwargs["json"] == {
            "name": "Theme",
            "parameters": {"color": {"type": "string"}},
        }
        _, call = _exec(
            "auth0.update_feature_flag",
            {"feature_flag_id": "flg_1", "status": "archived"},
            FakeResponse(200, json_body={"id": "flg_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"status": "archived"}
        result, call = _exec(
            "auth0.delete_feature_flag", {"feature_flag_id": "flg_1"}, FakeResponse(204)
        )
        assert result == {"deleted": True, "feature_flag_id": "flg_1"}

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.update_feature_flag",
                {"feature_flag_id": "flg_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_variations(self):
        result, call = _exec(
            "auth0.list_feature_flag_variations",
            {"feature_flag_id": "flg_1"},
            FakeResponse(200, json_body={"variations": [{"id": "var_1"}]}),
        )
        assert call.args[1] == f"{XP}/feature-flags/flg_1/variations"
        assert result == {"variations": [{"id": "var_1"}]}
        _, call = _exec(
            "auth0.get_feature_flag_variation",
            {"feature_flag_id": "flg_1", "variation_id": "var_1"},
            FakeResponse(200, json_body={"id": "var_1"}),
        )
        assert call.args[1] == f"{XP}/feature-flags/flg_1/variations/var_1"
        _, call = _exec(
            "auth0.create_feature_flag_variation",
            {
                "feature_flag_id": "flg_1",
                "name": "Blue",
                "overrides": {"color": "blue"},
            },
            FakeResponse(201, json_body={"id": "var_2"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"name": "Blue", "overrides": {"color": "blue"}}
        _, call = _exec(
            "auth0.update_feature_flag_variation",
            {"feature_flag_id": "flg_1", "variation_id": "var_2", "overrides": None},
            FakeResponse(200, json_body={"id": "var_2"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"overrides": None}
        result, call = _exec(
            "auth0.delete_feature_flag_variation",
            {"feature_flag_id": "flg_1", "variation_id": "var_2"},
            FakeResponse(204),
        )
        assert call.args[1] == f"{XP}/feature-flags/flg_1/variations/var_2"
        assert result == {"deleted": True, "variation_id": "var_2"}


class TestExperimentSegments:
    def test_segments(self):
        result, call = _exec(
            "auth0.list_experiment_segments",
            {"status": "active"},
            FakeResponse(200, json_body={"segments": [{"id": "seg_1"}]}),
        )
        assert call.args[1] == f"{XP}/segments"
        assert result["segments"] == [{"id": "seg_1"}]
        _, call = _exec(
            "auth0.get_experiment_segment",
            {"segment_id": "seg_1"},
            FakeResponse(200, json_body={"id": "seg_1"}),
        )
        assert call.args[1] == f"{XP}/segments/seg_1"
        rules = [{"match": {"client_id": ["c1"]}}]
        _, call = _exec(
            "auth0.create_experiment_segment",
            {"name": "Beta apps", "rules": rules},
            FakeResponse(201, json_body={"id": "seg_1"}),
        )
        assert call.kwargs["json"] == {"name": "Beta apps", "rules": rules}
        _, call = _exec(
            "auth0.update_experiment_segment",
            {"segment_id": "seg_1", "status": "archived"},
            FakeResponse(200, json_body={"id": "seg_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"status": "archived"}
        result, call = _exec(
            "auth0.delete_experiment_segment",
            {"segment_id": "seg_1"},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "segment_id": "seg_1"}

    def test_create_requires_rules(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "auth0.create_experiment_segment",
                {"name": "x", "rules": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestAgents:
    def test_crud(self):
        result, call = _exec(
            "auth0.list_agents",
            {"take": 2},
            FakeResponse(
                200, json_body={"agents": [{"agent_id": "agt_1"}], "next": "n"}
            ),
        )
        assert call.args[1] == f"{API}/agents"
        assert call.kwargs["params"] == {"take": "2"}
        assert result["agents"] == [{"agent_id": "agt_1"}]
        assert result["next"] == "n"
        result, call = _exec(
            "auth0.get_agent",
            {"agent_id": "agt_1"},
            FakeResponse(200, json_body={"name": "Bot"}),
        )
        assert call.args[1] == f"{API}/agents/agt_1"
        assert result == {"agent": {"name": "Bot"}}
        _, call = _exec(
            "auth0.create_agent",
            {"name": "Bot", "client_id": "c1", "metadata": {"team": "ops"}},
            FakeResponse(201, json_body={"agent_id": "agt_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Bot",
            "client_id": "c1",
            "metadata": {"team": "ops"},
        }
        _, call = _exec(
            "auth0.update_agent",
            {"agent_id": "agt_1", "metadata": None},
            FakeResponse(200, json_body={"agent_id": "agt_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"metadata": None}
        result, call = _exec(
            "auth0.delete_agent", {"agent_id": "agt_1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "agent_id": "agt_1"}

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("auth0.update_agent", {"agent_id": "agt_1"}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestPortals:
    _CLIENT = {
        "token_endpoint_auth_method": "client_secret_post",
        "client_id": "c1",
        "client_secret": "s",
    }

    def test_list_and_get_drop_secret(self):
        result, call = _exec(
            "auth0.list_portals",
            {},
            FakeResponse(
                200,
                json_body={"portals": [{"id": "p1", "client": dict(self._CLIENT)}]},
            ),
        )
        assert call.args[1] == f"{API}/portals"
        assert result["portals"][0]["client"] == {
            "token_endpoint_auth_method": "client_secret_post",
            "client_id": "c1",
        }
        result, call = _exec(
            "auth0.get_portal",
            {"portal_id": "p1"},
            FakeResponse(200, json_body={"id": "p1", "client": dict(self._CLIENT)}),
        )
        assert call.args[1] == f"{API}/portals/p1"
        assert "client_secret" not in result["portal"]["client"]

    def test_create_update_delete(self):
        _, call = _exec(
            "auth0.create_portal",
            {
                "name": "Admin",
                "slug": "admin",
                "client": self._CLIENT,
                "custom_code": None,
            },
            FakeResponse(201, json_body={"id": "p1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Admin",
            "slug": "admin",
            "client": self._CLIENT,
            "custom_code": None,
        }
        _, call = _exec(
            "auth0.update_portal",
            {"portal_id": "p1", "name": "Ops"},
            FakeResponse(200, json_body={"id": "p1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"name": "Ops"}
        result, call = _exec(
            "auth0.delete_portal", {"portal_id": "p1"}, FakeResponse(204)
        )
        assert call.args[0] == "DELETE"
        assert result == {"deleted": True, "portal_id": "p1"}


class TestRateLimitPolicies:
    def test_list_get(self):
        result, call = _exec(
            "auth0.list_rate_limit_policies",
            {"consumer": "client", "consumer_selector": "c1"},
            FakeResponse(200, json_body={"rate_limit_policies": [{"id": "rlp_1"}]}),
        )
        assert call.args[1] == f"{API}/rate-limit-policies"
        assert call.kwargs["params"] == {
            "consumer": "client",
            "consumer_selector": "c1",
        }
        assert result["rate_limit_policies"] == [{"id": "rlp_1"}]
        _, call = _exec(
            "auth0.get_rate_limit_policy",
            {"rate_limit_policy_id": "rlp_1"},
            FakeResponse(200, json_body={"id": "rlp_1"}),
        )
        assert call.args[1] == f"{API}/rate-limit-policies/rlp_1"

    def test_create_update_delete(self):
        _, call = _exec(
            "auth0.create_rate_limit_policy",
            {
                "resource": "oauth_authentication_api",
                "consumer": "client",
                "consumer_selector": "c1",
                "configuration": {
                    "action": "block",
                    "limit": 50000,
                    "redirect_uri": "x",
                },
            },
            FakeResponse(201, json_body={"id": "rlp_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "resource": "oauth_authentication_api",
            "consumer": "client",
            "consumer_selector": "c1",
            "configuration": {"action": "block", "limit": 10000},
        }
        _, call = _exec(
            "auth0.update_rate_limit_policy",
            {
                "rate_limit_policy_id": "rlp_1",
                "configuration": {
                    "action": "redirect",
                    "limit": 5,
                    "redirect_uri": "https://busy",
                },
            },
            FakeResponse(200, json_body={"id": "rlp_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "configuration": {
                "action": "redirect",
                "limit": 5,
                "redirect_uri": "https://busy",
            }
        }
        result, call = _exec(
            "auth0.delete_rate_limit_policy",
            {"rate_limit_policy_id": "rlp_1"},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "rate_limit_policy_id": "rlp_1"}

    def test_configuration_validation(self):
        adapter = _adapter_with(fake_session([]))
        for config in (
            {"action": "throttle"},
            {"action": "log"},
            {"action": "redirect", "limit": 1, "redirect_uri": "http://x"},
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "auth0.update_rate_limit_policy",
                    {"rate_limit_policy_id": "rlp_1", "configuration": config},
                    _credentials(),
                )
            assert exc.value.code == BAD_REQUEST


class TestSupplementalSignals:
    def test_get_and_update(self):
        result, call = _exec(
            "auth0.get_supplemental_signals",
            {},
            FakeResponse(200, json_body={"akamai_enabled": False}),
        )
        assert call.args[1] == f"{API}/supplemental-signals"
        assert result == {"settings": {"akamai_enabled": False}}
        _, call = _exec(
            "auth0.update_supplemental_signals",
            {"akamai_enabled": True},
            FakeResponse(200, json_body={"akamai_enabled": True}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"akamai_enabled": True}


class TestVcTemplates:
    def test_crud(self):
        base = f"{API}/verifiable-credentials/verification/templates"
        result, call = _exec(
            "auth0.list_vc_templates",
            {},
            FakeResponse(200, json_body={"templates": [{"id": "vct_1"}]}),
        )
        assert call.args[1] == base
        assert result["templates"] == [{"id": "vct_1"}]
        _, call = _exec(
            "auth0.get_vc_template",
            {"template_id": "vct_1"},
            FakeResponse(200, json_body={"id": "vct_1"}),
        )
        assert call.args[1] == f"{base}/vct_1"
        presentation = {
            "org.iso.18013.5.1.mDL": {"org.iso.18013.5.1": {"age_in_years": True}}
        }
        _, call = _exec(
            "auth0.create_vc_template",
            {
                "name": "Age",
                "type": "mdl",
                "dialect": "simplified/1.0",
                "presentation": presentation,
                "well_known_trusted_issuers": "aamva",
            },
            FakeResponse(201, json_body={"id": "vct_1"}),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Age",
            "type": "mdl",
            "dialect": "simplified/1.0",
            "well_known_trusted_issuers": "aamva",
            "presentation": presentation,
        }
        _, call = _exec(
            "auth0.update_vc_template",
            {"template_id": "vct_1", "name": "Adult", "version": 2},
            FakeResponse(200, json_body={"id": "vct_1"}),
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"name": "Adult", "version": 2}
        result, call = _exec(
            "auth0.delete_vc_template", {"template_id": "vct_1"}, FakeResponse(204)
        )
        assert result == {"deleted": True, "template_id": "vct_1"}


class TestCapabilityDeclarations:
    def test_every_capability_has_handler_and_scope(self):
        from capabilities import (
            CAPABILITIES,
            _READ_CAPABILITY_IDS,
            _WRITE_CAPABILITY_IDS,
        )

        adapter = Auth0Adapter()
        declared = {c["capability_id"] for c in CAPABILITIES}
        assert len(declared) == len(CAPABILITIES)
        assert declared == set(_READ_CAPABILITY_IDS) | set(_WRITE_CAPABILITY_IDS)
        for cap in CAPABILITIES:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in exc.value.message
            scope = "write" if cap["capability_id"] in _WRITE_CAPABILITY_IDS else "read"
            assert cap["required_scopes"] == [scope]
            if scope == "write":
                assert cap["effect"] != "read", cap["capability_id"]
            else:
                assert cap["effect"] != "destructive", cap["capability_id"]


class TestVerify:
    def test_verify_lists_one_client(self):
        session = fake_session(
            [_token_response(), FakeResponse(200, json_body=[{"client_id": "c1"}])]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "auth0.list_clients"
        calls = session.request.call_args_list
        assert len(calls) == 2
        assert calls[0].args[1] == "https://acme.us.auth0.com/oauth/token"
        assert calls[1].args[0] == "GET"
        assert calls[1].args[1] == "https://acme.us.auth0.com/api/v2/clients"
        assert calls[1].kwargs["params"] == {"per_page": "1"}

    def test_verify_token_401_has_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": "access_denied"})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert len(session.request.call_args_list) == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "auth0.list_clients"
        )
        assert not cap.get("destructive")
