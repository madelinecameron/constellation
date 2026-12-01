"""Tests for the Okta adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import OktaAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> OktaAdapter:
    adapter = OktaAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _ssws_creds() -> dict:
    return {"api_token": "TOK", "domain": "acme.okta.com"}


def _oauth_creds() -> dict:
    return {"access_token": "BEAR", "domain": "acme.okta.com"}


class TestAuth:
    def test_missing_domain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_users", {}, {"api_token": "TOK"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_users", {}, {"domain": "acme.okta.com"})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.nonexistent", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_ssws_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("okta.list_users", {}, _ssws_creds())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "SSWS TOK"

    def test_oauth_bearer_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("okta.list_users", {}, _oauth_creds())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer BEAR"


class TestVerify:
    def test_verify_probes_get_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        result = _adapter_with(session).verify(_ssws_creds())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "okta.get_me"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == (
            "GET",
            "https://acme.okta.com/api/v1/users/me",
        )

    def test_verify_401_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"errorCode": "E0000011"})])
        result = _adapter_with(session).verify(_ssws_creds())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "okta.get_me")
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"errorCode": "E0000011"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_users", {}, _ssws_creds())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.get_user", {"user_id": "missing"}, _ssws_creds())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        # Four 429s: initial + 3 retries
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_users", {}, _ssws_creds())
        assert exc.value.code == RATE_LIMITED


class TestUsers:
    def test_list_with_filter_and_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "u1", "profile": {"login": "a@b.com"}}],
                    headers={
                        "Link": '<https://acme.okta.com/api/v1/users?after=cursor123&limit=50>; rel="next"'
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_users",
            {"filter": 'status eq "ACTIVE"', "limit": 25},
            _ssws_creds(),
        )
        assert result["users"][0]["id"] == "u1"
        assert result["next_after"] == "cursor123"
        params = session.request.call_args.kwargs["params"]
        assert params["filter"] == 'status eq "ACTIVE"'
        assert params["limit"] == "25"

    def test_list_no_next(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute("okta.list_users", {}, _ssws_creds())
        assert result["next_after"] is None

    def test_get_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u1", "status": "ACTIVE"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("okta.get_user", {"user_id": "u1"}, _ssws_creds())
        assert result["user"]["id"] == "u1"

    def test_get_user_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.get_user", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_create_user_requires_profile(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.create_user", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_create_user_requires_profile_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.create_user",
                {"profile": {"firstName": "A"}},
                _ssws_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "new1", "status": "ACTIVE"})]
        )
        adapter = _adapter_with(session)
        profile = {
            "firstName": "Ada",
            "lastName": "Lovelace",
            "email": "ada@example.com",
            "login": "ada@example.com",
        }
        result = adapter.execute(
            "okta.create_user",
            {
                "profile": profile,
                "groupIds": ["g1"],
                "activate": False,
            },
            _ssws_creds(),
        )
        assert result["user"]["id"] == "new1"
        call = session.request.call_args
        assert call.kwargs["params"] == {"activate": "false"}
        body = call.kwargs["json"]
        assert body["profile"] == profile
        assert body["groupIds"] == ["g1"]

    def test_create_user_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "new1",
                        "status": "PROVISIONED",
                        "credentials": {
                            "password": {"hash": "..."},
                            "recovery_question": {"question": "?"},
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        profile = {
            "firstName": "Ada",
            "lastName": "Lovelace",
            "email": "ada@example.com",
            "login": "ada@example.com",
        }
        result = adapter.execute(
            "okta.create_user",
            {"profile": profile},
            _ssws_creds(),
        )
        assert "credentials" not in result["user"]
        assert result["user"]["id"] == "new1"

    def test_deactivate_user(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.deactivate_user",
            {"user_id": "u1", "sendEmail": True},
            _ssws_creds(),
        )
        assert result["user_id"] == "u1"
        assert result["status"] == "DEPROVISIONED"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert "/users/u1/lifecycle/deactivate" in call.args[1]
        assert call.kwargs["params"] == {"sendEmail": "true"}

    def test_activate_user(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.activate_user",
            {"user_id": "u1"},
            _ssws_creds(),
        )
        assert result["status"] == "ACTIVE"
        call = session.request.call_args
        assert "/users/u1/lifecycle/activate" in call.args[1]
        assert call.kwargs["params"] == {"sendEmail": "false"}

    def test_suspend_user(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.suspend_user",
            {"user_id": "u1"},
            _ssws_creds(),
        )
        assert result["status"] == "SUSPENDED"
        call = session.request.call_args
        assert "/users/u1/lifecycle/suspend" in call.args[1]

    def test_unsuspend_user(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.unsuspend_user",
            {"user_id": "u1"},
            _ssws_creds(),
        )
        assert result["status"] == "ACTIVE"
        call = session.request.call_args
        assert "/users/u1/lifecycle/unsuspend" in call.args[1]


class TestGroups:
    def test_list_groups(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "g1", "profile": {"name": "Engineering"}}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("okta.list_groups", {"q": "eng"}, _ssws_creds())
        assert result["groups"][0]["id"] == "g1"
        params = session.request.call_args.kwargs["params"]
        assert params["q"] == "eng"

    def test_list_group_members(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "u1"}, {"id": "u2"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_group_members", {"group_id": "g1"}, _ssws_creds()
        )
        assert len(result["users"]) == 2

    def test_add_user_to_group(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.add_user_to_group",
            {"group_id": "g1", "user_id": "u1"},
            _ssws_creds(),
        )
        assert result["http_status"] == 204
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert "/groups/g1/users/u1" in call.args[1]

    def test_remove_user_from_group(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.remove_user_from_group",
            {"group_id": "g1", "user_id": "u1"},
            _ssws_creds(),
        )
        assert result["http_status"] == 204
        call = session.request.call_args
        assert call.args[0] == "DELETE"

    def test_membership_requires_both_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "okta.add_user_to_group",
                {"group_id": "g1"},
                _ssws_creds(),
            )
        with pytest.raises(ExecutionError):
            adapter.execute(
                "okta.remove_user_from_group",
                {"user_id": "u1"},
                _ssws_creds(),
            )


class TestApplications:
    def test_list_applications(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "app1", "label": "Salesforce"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_applications",
            {"filter": 'status eq "ACTIVE"'},
            _ssws_creds(),
        )
        assert result["applications"][0]["id"] == "app1"

    def test_list_user_applications(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"appAssignmentId": "ulnk1", "label": "Salesforce"}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_user_applications", {"user_id": "u1"}, _ssws_creds()
        )
        assert result["applications"][0]["label"] == "Salesforce"
        call = session.request.call_args
        assert "/users/u1/appLinks" in call.args[1]


class TestGetApplication:
    def test_requires_app_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.get_application", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "app1",
                        "label": "Salesforce",
                        "credentials": {
                            "oauthClient": {"client_secret": "shh"},
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.get_application", {"app_id": "app1"}, _ssws_creds()
        )
        assert result["application"]["id"] == "app1"
        assert "credentials" not in result["application"]
        assert "/apps/app1" in session.request.call_args.args[1]

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.get_application", {"app_id": "missing"}, _ssws_creds()
            )
        assert exc.value.code == NOT_FOUND


class TestListApplicationUsers:
    def test_requires_app_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_application_users", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "u1",
                            "credentials": {
                                "userName": "u",
                                "password": {"value": "p"},
                            },
                            "profile": {"login": "u@b.com"},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_application_users",
            {"app_id": "app1", "q": "u", "limit": 100},
            _ssws_creds(),
        )
        assert result["users"][0]["id"] == "u1"
        assert "credentials" not in result["users"][0]
        call = session.request.call_args
        assert "/apps/app1/users" in call.args[1]
        assert call.kwargs["params"]["q"] == "u"
        assert call.kwargs["params"]["limit"] == "100"

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.list_application_users",
                {"app_id": "missing"},
                _ssws_creds(),
            )
        assert exc.value.code == NOT_FOUND


class TestListApplicationGroups:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "g1", "priority": 0}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_application_groups",
            {"app_id": "app1"},
            _ssws_creds(),
        )
        assert result["groups"][0]["id"] == "g1"
        assert "/apps/app1/groups" in session.request.call_args.args[1]

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.list_application_groups",
                {"app_id": "missing"},
                _ssws_creds(),
            )
        assert exc.value.code == NOT_FOUND


class TestListUserGroups:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_user_groups", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "g1", "profile": {"name": "Engineering"}}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_user_groups", {"user_id": "u1"}, _ssws_creds()
        )
        assert result["groups"][0]["id"] == "g1"
        assert "/users/u1/groups" in session.request.call_args.args[1]

    def test_401(self):
        session = fake_session([FakeResponse(401, json_body={"errorCode": "E0000011"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_user_groups", {"user_id": "u1"}, _ssws_creds())
        assert exc.value.code == INVALID_TOKEN


class TestGetGroup:
    def test_requires_group_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.get_group", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "g1", "profile": {"name": "Engineering"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("okta.get_group", {"group_id": "g1"}, _ssws_creds())
        assert result["group"]["id"] == "g1"
        assert "/groups/g1" in session.request.call_args.args[1]

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.get_group", {"group_id": "g_x"}, _ssws_creds())
        assert exc.value.code == NOT_FOUND


class TestListUserRoles:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_user_roles", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "role1", "type": "SUPER_ADMIN", "status": "ACTIVE"}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_user_roles", {"user_id": "u1"}, _ssws_creds()
        )
        assert result["roles"][0]["type"] == "SUPER_ADMIN"
        assert "/users/u1/roles" in session.request.call_args.args[1]

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.list_user_roles", {"user_id": "missing"}, _ssws_creds()
            )
        assert exc.value.code == NOT_FOUND


class TestListUserFactors:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_user_factors", {}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list_scrubs_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "f1",
                            "factorType": "token:software:totp",
                            "profile": {
                                "credentialId": "u@b.com",
                                "sharedSecret": "shh-totp",
                                "answer": "shh-answer",
                            },
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_user_factors", {"user_id": "u1"}, _ssws_creds()
        )
        factor = result["factors"][0]
        assert factor["id"] == "f1"
        assert "sharedSecret" not in factor["profile"]
        assert "answer" not in factor["profile"]
        assert factor["profile"]["credentialId"] == "u@b.com"
        assert "/users/u1/factors" in session.request.call_args.args[1]

    def test_401(self):
        session = fake_session([FakeResponse(401, json_body={"errorCode": "E0000011"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_user_factors", {"user_id": "u1"}, _ssws_creds())
        assert exc.value.code == INVALID_TOKEN


class TestListLogs:
    def test_list_with_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"uuid": "evt1", "eventType": "user.session.start"}],
                    headers={
                        "Link": '<https://acme.okta.com/api/v1/logs?after=cur2&limit=50>; rel="next"'
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_logs",
            {
                "filter": 'eventType eq "user.session.start"',
                "since": "2026-01-01T00:00:00Z",
                "sortOrder": "DESCENDING",
                "limit": 100,
            },
            _ssws_creds(),
        )
        assert result["events"][0]["uuid"] == "evt1"
        assert result["next_after"] == "cur2"
        params = session.request.call_args.kwargs["params"]
        assert params["filter"] == 'eventType eq "user.session.start"'
        assert params["since"] == "2026-01-01T00:00:00Z"
        assert params["sortOrder"] == "DESCENDING"
        assert "/logs" in session.request.call_args.args[1]

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"errorCode": "E0000007"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_logs", {}, _ssws_creds())
        assert exc.value.code == NOT_FOUND


class TestListAuthorizationServers:
    def test_list_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "as1",
                            "name": "default",
                            "audiences": ["api://default"],
                            "credentials": {"signing": {"kid": "secret-kid"}},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_authorization_servers", {"q": "def"}, _ssws_creds()
        )
        srv = result["authorization_servers"][0]
        assert srv["id"] == "as1"
        assert "credentials" not in srv
        params = session.request.call_args.kwargs["params"]
        assert params["q"] == "def"
        assert "/authorizationServers" in session.request.call_args.args[1]

    def test_401(self):
        session = fake_session([FakeResponse(401, json_body={"errorCode": "E0000011"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.list_authorization_servers", {}, _ssws_creds())
        assert exc.value.code == INVALID_TOKEN


BASE = "https://acme.okta.com/api/v1"

# (capability, params, response, method, path, query, result_key, result_value)
_SIMPLE_CALLS = [
    (
        "okta.get_me",
        {},
        (200, {"id": "u0"}),
        "GET",
        "/users/me",
        None,
        "user",
        {"id": "u0"},
    ),
    (
        "okta.delete_user",
        {"user_id": "u1", "sendEmail": True},
        (204, None),
        "DELETE",
        "/users/u1",
        {"sendEmail": "true"},
        "http_status",
        204,
    ),
    (
        "okta.reactivate_user",
        {"user_id": "u1"},
        (200, {"activationToken": "secret-token"}),
        "POST",
        "/users/u1/lifecycle/reactivate",
        {"sendEmail": "false"},
        "status",
        "PROVISIONED",
    ),
    (
        "okta.unlock_user",
        {"user_id": "u1"},
        (200, {}),
        "POST",
        "/users/u1/lifecycle/unlock",
        None,
        "status",
        "ACTIVE",
    ),
    (
        "okta.reset_user_factors",
        {"user_id": "u1"},
        (200, {}),
        "POST",
        "/users/u1/lifecycle/reset_factors",
        None,
        "lifecycle",
        "reset_factors",
    ),
    (
        "okta.expire_user_password",
        {"user_id": "u1"},
        (200, {"id": "u1"}),
        "POST",
        "/users/u1/lifecycle/expire_password",
        None,
        "status",
        "PASSWORD_EXPIRED",
    ),
    (
        "okta.reset_user_password",
        {"user_id": "u1", "revokeSessions": True},
        (200, {"resetPasswordUrl": "https://acme.okta.com/reset/secret"}),
        "POST",
        "/users/u1/lifecycle/reset_password",
        {"sendEmail": "true", "revokeSessions": "true"},
        "status",
        "RECOVERY",
    ),
    (
        "okta.send_forgot_password_email",
        {"user_id": "u1"},
        (200, {}),
        "POST",
        "/users/u1/credentials/forgot_password",
        {"sendEmail": "true"},
        "http_status",
        200,
    ),
    (
        "okta.list_user_blocks",
        {"user_id": "u1"},
        (200, [{"type": "DEVICE_BASED", "appliesTo": "ANY_DEVICES"}]),
        "GET",
        "/users/u1/blocks",
        None,
        "blocks",
        [{"type": "DEVICE_BASED", "appliesTo": "ANY_DEVICES"}],
    ),
    (
        "okta.revoke_user_sessions",
        {"user_id": "u1", "oauthTokens": True},
        (204, None),
        "DELETE",
        "/users/u1/sessions",
        {"oauthTokens": "true", "forgetDevices": "true"},
        "revoked",
        True,
    ),
    (
        "okta.list_user_devices",
        {"user_id": "u1"},
        (200, [{"device": {"id": "d1"}}]),
        "GET",
        "/users/u1/devices",
        None,
        "devices",
        [{"device": {"id": "d1"}}],
    ),
    (
        "okta.list_user_grants",
        {"user_id": "u1", "scope_id": "scp1"},
        (200, [{"id": "gr1"}]),
        "GET",
        "/users/u1/grants",
        {"limit": "50", "scopeId": "scp1"},
        "grants",
        [{"id": "gr1"}],
    ),
    (
        "okta.get_user_grant",
        {"user_id": "u1", "grant_id": "gr1"},
        (200, {"id": "gr1"}),
        "GET",
        "/users/u1/grants/gr1",
        None,
        "grant",
        {"id": "gr1"},
    ),
    (
        "okta.revoke_user_grant",
        {"user_id": "u1", "grant_id": "gr1"},
        (204, None),
        "DELETE",
        "/users/u1/grants/gr1",
        None,
        "grant_id",
        "gr1",
    ),
    (
        "okta.revoke_user_grants",
        {"user_id": "u1"},
        (204, None),
        "DELETE",
        "/users/u1/grants",
        None,
        "revoked",
        True,
    ),
    (
        "okta.list_user_clients",
        {"user_id": "u1"},
        (200, [{"client_id": "c1", "client_name": "CLI"}]),
        "GET",
        "/users/u1/clients",
        None,
        "clients",
        [{"client_id": "c1", "client_name": "CLI"}],
    ),
    (
        "okta.list_user_client_grants",
        {"user_id": "u1", "client_id": "c1", "limit": 10},
        (200, [{"id": "gr1"}]),
        "GET",
        "/users/u1/clients/c1/grants",
        {"limit": "10"},
        "grants",
        [{"id": "gr1"}],
    ),
    (
        "okta.revoke_user_client_grants",
        {"user_id": "u1", "client_id": "c1"},
        (204, None),
        "DELETE",
        "/users/u1/clients/c1/grants",
        None,
        "client_id",
        "c1",
    ),
    (
        "okta.list_user_client_tokens",
        {"user_id": "u1", "client_id": "c1"},
        (200, [{"id": "t1", "status": "ACTIVE"}]),
        "GET",
        "/users/u1/clients/c1/tokens",
        {"limit": "50"},
        "tokens",
        [{"id": "t1", "status": "ACTIVE"}],
    ),
    (
        "okta.revoke_user_client_tokens",
        {"user_id": "u1", "client_id": "c1"},
        (204, None),
        "DELETE",
        "/users/u1/clients/c1/tokens",
        None,
        "http_status",
        204,
    ),
    (
        "okta.revoke_user_client_token",
        {"user_id": "u1", "client_id": "c1", "token_id": "t1"},
        (204, None),
        "DELETE",
        "/users/u1/clients/c1/tokens/t1",
        None,
        "token_id",
        "t1",
    ),
    (
        "okta.list_user_linked_objects",
        {"user_id": "u1", "relationship_name": "manager"},
        (200, [{"_links": {"self": {"href": "x"}}}]),
        "GET",
        "/users/u1/linkedObjects/manager",
        None,
        "linked_objects",
        [{"_links": {"self": {"href": "x"}}}],
    ),
    (
        "okta.set_user_linked_object",
        {
            "user_id": "u1",
            "primary_relationship_name": "manager",
            "primary_user_id": "u2",
        },
        (204, None),
        "PUT",
        "/users/u1/linkedObjects/manager/u2",
        None,
        "primary_user_id",
        "u2",
    ),
    (
        "okta.delete_user_linked_object",
        {"user_id": "u1", "relationship_name": "manager"},
        (204, None),
        "DELETE",
        "/users/u1/linkedObjects/manager",
        None,
        "http_status",
        204,
    ),
    (
        "okta.get_user_role",
        {"user_id": "u1", "role_assignment_id": "ra1"},
        (200, {"id": "ra1", "type": "USER_ADMIN"}),
        "GET",
        "/users/u1/roles/ra1",
        None,
        "role",
        {"id": "ra1", "type": "USER_ADMIN"},
    ),
    (
        "okta.unassign_user_role",
        {"user_id": "u1", "role_assignment_id": "ra1"},
        (204, None),
        "DELETE",
        "/users/u1/roles/ra1",
        None,
        "role_assignment_id",
        "ra1",
    ),
    (
        "okta.delete_user_factor",
        {"user_id": "u1", "factor_id": "f1", "removeRecoveryEnrollment": True},
        (204, None),
        "DELETE",
        "/users/u1/factors/f1",
        {"removeRecoveryEnrollment": "true"},
        "factor_id",
        "f1",
    ),
    (
        "okta.delete_group",
        {"group_id": "g1"},
        (204, None),
        "DELETE",
        "/groups/g1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_group_owners",
        {"group_id": "g1", "filter": 'type eq "USER"'},
        (200, [{"id": "u1", "type": "USER"}]),
        "GET",
        "/groups/g1/owners",
        {"limit": "50", "filter": 'type eq "USER"'},
        "owners",
        [{"id": "u1", "type": "USER"}],
    ),
    (
        "okta.remove_group_owner",
        {"group_id": "g1", "owner_id": "u1"},
        (204, None),
        "DELETE",
        "/groups/g1/owners/u1",
        None,
        "owner_id",
        "u1",
    ),
    (
        "okta.list_group_roles",
        {"group_id": "g1"},
        (200, [{"id": "ra1"}]),
        "GET",
        "/groups/g1/roles",
        None,
        "roles",
        [{"id": "ra1"}],
    ),
    (
        "okta.unassign_group_role",
        {"group_id": "g1", "role_assignment_id": "ra1"},
        (204, None),
        "DELETE",
        "/groups/g1/roles/ra1",
        None,
        "role_assignment_id",
        "ra1",
    ),
    (
        "okta.list_group_rules",
        {"search": "sales", "expand_group_names": True},
        (200, [{"id": "r1", "name": "Sales"}]),
        "GET",
        "/groups/rules",
        {"limit": "50", "search": "sales", "expand": "groupIdToGroupNameMap"},
        "rules",
        [{"id": "r1", "name": "Sales"}],
    ),
    (
        "okta.get_group_rule",
        {"rule_id": "r1"},
        (200, {"id": "r1"}),
        "GET",
        "/groups/rules/r1",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.delete_group_rule",
        {"rule_id": "r1", "removeUsers": True},
        (202, None),
        "DELETE",
        "/groups/rules/r1",
        {"removeUsers": "true"},
        "http_status",
        202,
    ),
    (
        "okta.activate_group_rule",
        {"rule_id": "r1"},
        (204, None),
        "POST",
        "/groups/rules/r1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_group_rule",
        {"rule_id": "r1"},
        (204, None),
        "POST",
        "/groups/rules/r1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.delete_application",
        {"app_id": "app1"},
        (204, None),
        "DELETE",
        "/apps/app1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_application",
        {"app_id": "app1"},
        (200, {}),
        "POST",
        "/apps/app1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_application",
        {"app_id": "app1"},
        (200, {}),
        "POST",
        "/apps/app1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.unassign_user_from_application",
        {"app_id": "app1", "user_id": "u1"},
        (204, None),
        "DELETE",
        "/apps/app1/users/u1",
        {"sendEmail": "false"},
        "user_id",
        "u1",
    ),
    (
        "okta.get_application_group",
        {"app_id": "app1", "group_id": "g1"},
        (200, {"id": "g1", "priority": 0}),
        "GET",
        "/apps/app1/groups/g1",
        None,
        "assignment",
        {"id": "g1", "priority": 0},
    ),
    (
        "okta.unassign_group_from_application",
        {"app_id": "app1", "group_id": "g1"},
        (204, None),
        "DELETE",
        "/apps/app1/groups/g1",
        None,
        "group_id",
        "g1",
    ),
    (
        "okta.list_application_grants",
        {"app_id": "app1"},
        (200, [{"id": "oag1", "scopeId": "okta.users.read"}]),
        "GET",
        "/apps/app1/grants",
        None,
        "grants",
        [{"id": "oag1", "scopeId": "okta.users.read"}],
    ),
    (
        "okta.list_application_tokens",
        {"app_id": "app1"},
        (200, [{"id": "t1"}]),
        "GET",
        "/apps/app1/tokens",
        {"limit": "50"},
        "tokens",
        [{"id": "t1"}],
    ),
    (
        "okta.revoke_application_tokens",
        {"app_id": "app1"},
        (204, None),
        "DELETE",
        "/apps/app1/tokens",
        None,
        "revoked",
        True,
    ),
    (
        "okta.get_session",
        {"session_id": "102abc"},
        (200, {"id": "102abc", "status": "ACTIVE"}),
        "GET",
        "/sessions/102abc",
        None,
        "session",
        {"id": "102abc", "status": "ACTIVE"},
    ),
    (
        "okta.refresh_session",
        {"session_id": "102abc"},
        (200, {"id": "102abc"}),
        "POST",
        "/sessions/102abc/lifecycle/refresh",
        None,
        "session",
        {"id": "102abc"},
    ),
    (
        "okta.revoke_session",
        {"session_id": "102abc"},
        (204, None),
        "DELETE",
        "/sessions/102abc",
        None,
        "revoked",
        True,
    ),
    (
        "okta.list_trusted_origins",
        {"q": "example"},
        (200, [{"id": "to1", "name": "App"}]),
        "GET",
        "/trustedOrigins",
        {"limit": "50", "q": "example"},
        "trusted_origins",
        [{"id": "to1", "name": "App"}],
    ),
    (
        "okta.get_trusted_origin",
        {"trusted_origin_id": "to1"},
        (200, {"id": "to1"}),
        "GET",
        "/trustedOrigins/to1",
        None,
        "trusted_origin",
        {"id": "to1"},
    ),
    (
        "okta.delete_trusted_origin",
        {"trusted_origin_id": "to1"},
        (204, None),
        "DELETE",
        "/trustedOrigins/to1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_trusted_origin",
        {"trusted_origin_id": "to1"},
        (200, {}),
        "POST",
        "/trustedOrigins/to1/lifecycle/activate",
        None,
        "trusted_origin_id",
        "to1",
    ),
    (
        "okta.deactivate_trusted_origin",
        {"trusted_origin_id": "to1"},
        (200, {}),
        "POST",
        "/trustedOrigins/to1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_network_zones",
        {"filter": 'usage eq "BLOCKLIST"'},
        (200, [{"id": "z1", "name": "Office"}]),
        "GET",
        "/zones",
        {"limit": "50", "filter": 'usage eq "BLOCKLIST"'},
        "zones",
        [{"id": "z1", "name": "Office"}],
    ),
    (
        "okta.get_network_zone",
        {"zone_id": "z1"},
        (200, {"id": "z1"}),
        "GET",
        "/zones/z1",
        None,
        "zone",
        {"id": "z1"},
    ),
    (
        "okta.delete_network_zone",
        {"zone_id": "z1"},
        (204, None),
        "DELETE",
        "/zones/z1",
        None,
        "zone_id",
        "z1",
    ),
    (
        "okta.activate_network_zone",
        {"zone_id": "z1"},
        (200, {}),
        "POST",
        "/zones/z1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_network_zone",
        {"zone_id": "z1"},
        (200, {}),
        "POST",
        "/zones/z1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.delete_event_hook",
        {"event_hook_id": "eh1"},
        (204, None),
        "DELETE",
        "/eventHooks/eh1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_event_hook",
        {"event_hook_id": "eh1"},
        (200, {}),
        "POST",
        "/eventHooks/eh1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_event_hook",
        {"event_hook_id": "eh1"},
        (200, {}),
        "POST",
        "/eventHooks/eh1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_api_tokens",
        {},
        (200, [{"id": "tok1", "name": "ci"}]),
        "GET",
        "/api-tokens",
        None,
        "api_tokens",
        [{"id": "tok1", "name": "ci"}],
    ),
    (
        "okta.get_api_token",
        {"api_token_id": "tok1"},
        (200, {"id": "tok1"}),
        "GET",
        "/api-tokens/tok1",
        None,
        "api_token",
        {"id": "tok1"},
    ),
    (
        "okta.revoke_api_token",
        {"api_token_id": "tok1"},
        (204, None),
        "DELETE",
        "/api-tokens/tok1",
        None,
        "revoked",
        True,
    ),
    (
        "okta.list_policies",
        {"type": "OKTA_SIGN_ON"},
        (200, [{"id": "r1"}]),
        "GET",
        "/policies",
        {"limit": "50", "type": "OKTA_SIGN_ON"},
        "policies",
        [{"id": "r1"}],
    ),
    (
        "okta.get_policy",
        {"policy_id": "policy1"},
        (200, {"id": "r1"}),
        "GET",
        "/policies/policy1",
        None,
        "policy",
        {"id": "r1"},
    ),
    (
        "okta.create_policy",
        {"type": "OKTA_SIGN_ON", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/policies",
        None,
        "policy",
        {"id": "r1"},
    ),
    (
        "okta.delete_policy",
        {"policy_id": "policy1"},
        (204, None),
        "DELETE",
        "/policies/policy1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_policy",
        {"policy_id": "policy1"},
        (200, {}),
        "POST",
        "/policies/policy1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_policy",
        {"policy_id": "policy1"},
        (200, {}),
        "POST",
        "/policies/policy1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.clone_policy",
        {"policy_id": "policy1"},
        (200, {"id": "r1"}),
        "POST",
        "/policies/policy1/clone",
        None,
        "policy",
        {"id": "r1"},
    ),
    (
        "okta.simulate_policy",
        {"appInstance": "appInstance-value"},
        (200, {"id": "r1"}),
        "POST",
        "/policies/simulate",
        None,
        "simulation",
        {"id": "r1"},
    ),
    (
        "okta.list_policy_mappings",
        {"policy_id": "policy1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/policies/policy1/mappings",
        None,
        "mappings",
        [{"id": "r1"}],
    ),
    (
        "okta.get_policy_mapping",
        {"policy_id": "policy1", "policy_mapping_id": "policymapping1"},
        (200, {"id": "r1"}),
        "GET",
        "/policies/policy1/mappings/policymapping1",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.map_resource_to_policy",
        {
            "policy_id": "policy1",
            "resourceType": "ACCESS_POLICY",
            "resourceId": "resourceId-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/policies/policy1/mappings",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.delete_policy_mapping",
        {"policy_id": "policy1", "policy_mapping_id": "policymapping1"},
        (204, None),
        "DELETE",
        "/policies/policy1/mappings/policymapping1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_policy_rules",
        {"policy_id": "policy1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/policies/policy1/rules",
        None,
        "rules",
        [{"id": "r1"}],
    ),
    (
        "okta.get_policy_rule",
        {"policy_id": "policy1", "policy_rule_id": "policyrule1"},
        (200, {"id": "r1"}),
        "GET",
        "/policies/policy1/rules/policyrule1",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.create_policy_rule",
        {"policy_id": "policy1", "type": "type-value", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/policies/policy1/rules",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.delete_policy_rule",
        {"policy_id": "policy1", "policy_rule_id": "policyrule1"},
        (204, None),
        "DELETE",
        "/policies/policy1/rules/policyrule1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_policy_rule",
        {"policy_id": "policy1", "policy_rule_id": "policyrule1"},
        (200, {}),
        "POST",
        "/policies/policy1/rules/policyrule1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_policy_rule",
        {"policy_id": "policy1", "policy_rule_id": "policyrule1"},
        (200, {}),
        "POST",
        "/policies/policy1/rules/policyrule1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.get_authorization_server",
        {"auth_server_id": "authserver1"},
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1",
        None,
        "authorization_server",
        {"id": "r1"},
    ),
    (
        "okta.create_authorization_server",
        {"name": "name-value", "audiences": ["v1"]},
        (200, {"id": "r1"}),
        "POST",
        "/authorizationServers",
        None,
        "authorization_server",
        {"id": "r1"},
    ),
    (
        "okta.delete_authorization_server",
        {"auth_server_id": "authserver1"},
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_authorization_server",
        {"auth_server_id": "authserver1"},
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_authorization_server",
        {"auth_server_id": "authserver1"},
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_associated_authorization_servers",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/associatedServers",
        {"limit": "50"},
        "authorization_servers",
        [{"id": "r1"}],
    ),
    (
        "okta.associate_authorization_servers",
        {"auth_server_id": "authserver1", "trusted": ["v1"]},
        (200, [{"id": "r1"}]),
        "POST",
        "/authorizationServers/authserver1/associatedServers",
        None,
        "authorization_servers",
        [{"id": "r1"}],
    ),
    (
        "okta.delete_associated_authorization_server",
        {"auth_server_id": "authserver1", "associated_server_id": "associatedserver1"},
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/associatedServers/associatedserver1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_authorization_server_claims",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/claims",
        None,
        "claims",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authorization_server_claim",
        {"auth_server_id": "authserver1", "claim_id": "claim1"},
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/claims/claim1",
        None,
        "claim",
        {"id": "r1"},
    ),
    (
        "okta.create_authorization_server_claim",
        {
            "auth_server_id": "authserver1",
            "name": "name-value",
            "claimType": "IDENTITY",
            "valueType": "EXPRESSION",
            "value": "value-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/authorizationServers/authserver1/claims",
        None,
        "claim",
        {"id": "r1"},
    ),
    (
        "okta.delete_authorization_server_claim",
        {"auth_server_id": "authserver1", "claim_id": "claim1"},
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/claims/claim1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_authorization_server_clients",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/clients",
        None,
        "clients",
        [{"id": "r1"}],
    ),
    (
        "okta.list_authorization_server_client_tokens",
        {"auth_server_id": "authserver1", "auth_server_client_id": "authserverclient1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/clients/authserverclient1/tokens",
        {"limit": "50"},
        "tokens",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authorization_server_client_token",
        {
            "auth_server_id": "authserver1",
            "auth_server_client_id": "authserverclient1",
            "auth_server_token_id": "authservertoken1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/clients/authserverclient1/tokens/authservertoken1",
        None,
        "token",
        {"id": "r1"},
    ),
    (
        "okta.revoke_authorization_server_client_tokens",
        {"auth_server_id": "authserver1", "auth_server_client_id": "authserverclient1"},
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/clients/authserverclient1/tokens",
        None,
        "deleted",
        True,
    ),
    (
        "okta.revoke_authorization_server_client_token",
        {
            "auth_server_id": "authserver1",
            "auth_server_client_id": "authserverclient1",
            "auth_server_token_id": "authservertoken1",
        },
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/clients/authserverclient1/tokens/authservertoken1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_authorization_server_keys",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/credentials/keys",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authorization_server_key",
        {"auth_server_id": "authserver1", "auth_server_key_id": "authserverkey1"},
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/credentials/keys/authserverkey1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.rotate_authorization_server_keys",
        {"auth_server_id": "authserver1", "use": "sig"},
        (200, [{"id": "r1"}]),
        "POST",
        "/authorizationServers/authserver1/credentials/lifecycle/keyRotate",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.list_authorization_server_policies",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/policies",
        None,
        "policies",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authorization_server_policy",
        {"auth_server_id": "authserver1", "auth_server_policy_id": "authserverpolicy1"},
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/policies/authserverpolicy1",
        None,
        "policy",
        {"id": "r1"},
    ),
    (
        "okta.create_authorization_server_policy",
        {
            "auth_server_id": "authserver1",
            "type": "OAUTH_AUTHORIZATION_POLICY",
            "name": "name-value",
            "description": "description-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/authorizationServers/authserver1/policies",
        None,
        "policy",
        {"id": "r1"},
    ),
    (
        "okta.delete_authorization_server_policy",
        {"auth_server_id": "authserver1", "auth_server_policy_id": "authserverpolicy1"},
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/policies/authserverpolicy1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_authorization_server_policy",
        {"auth_server_id": "authserver1", "auth_server_policy_id": "authserverpolicy1"},
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/policies/authserverpolicy1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_authorization_server_policy",
        {"auth_server_id": "authserver1", "auth_server_policy_id": "authserverpolicy1"},
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/policies/authserverpolicy1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_authorization_server_policy_rules",
        {"auth_server_id": "authserver1", "auth_server_policy_id": "authserverpolicy1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules",
        None,
        "rules",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "auth_server_rule_id": "authserverrule1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules/authserverrule1",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.create_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "type": "RESOURCE_ACCESS",
            "name": "name-value",
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "POST",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.delete_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "auth_server_rule_id": "authserverrule1",
        },
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules/authserverrule1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "auth_server_rule_id": "authserverrule1",
        },
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules/authserverrule1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "auth_server_rule_id": "authserverrule1",
        },
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules/authserverrule1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_authorization_server_scopes",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/scopes",
        {"limit": "50"},
        "scopes",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authorization_server_scope",
        {"auth_server_id": "authserver1", "scope_id": "scope1"},
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/scopes/scope1",
        None,
        "scope",
        {"id": "r1"},
    ),
    (
        "okta.create_authorization_server_scope",
        {"auth_server_id": "authserver1", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/authorizationServers/authserver1/scopes",
        None,
        "scope",
        {"id": "r1"},
    ),
    (
        "okta.delete_authorization_server_scope",
        {"auth_server_id": "authserver1", "scope_id": "scope1"},
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/scopes/scope1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_resource_server_keys",
        {"auth_server_id": "authserver1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authorizationServers/authserver1/resourceservercredentials/keys",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.get_resource_server_key",
        {
            "auth_server_id": "authserver1",
            "resource_server_key_id": "resourceserverkey1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/authorizationServers/authserver1/resourceservercredentials/keys/resourceserverkey1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.add_resource_server_key",
        {"auth_server_id": "authserver1", "kty": "RSA", "e": "e-value", "n": "n-value"},
        (200, {"id": "r1"}),
        "POST",
        "/authorizationServers/authserver1/resourceservercredentials/keys",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.delete_resource_server_key",
        {
            "auth_server_id": "authserver1",
            "resource_server_key_id": "resourceserverkey1",
        },
        (204, None),
        "DELETE",
        "/authorizationServers/authserver1/resourceservercredentials/keys/resourceserverkey1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_resource_server_key",
        {
            "auth_server_id": "authserver1",
            "resource_server_key_id": "resourceserverkey1",
        },
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/resourceservercredentials/keys/resourceserverkey1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_resource_server_key",
        {
            "auth_server_id": "authserver1",
            "resource_server_key_id": "resourceserverkey1",
        },
        (200, {}),
        "POST",
        "/authorizationServers/authserver1/resourceservercredentials/keys/resourceserverkey1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_identity_providers",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/idps",
        {"limit": "50"},
        "identity_providers",
        [{"id": "r1"}],
    ),
    (
        "okta.get_identity_provider",
        {"idp_id": "idp1"},
        (200, {"id": "r1"}),
        "GET",
        "/idps/idp1",
        None,
        "identity_provider",
        {"id": "r1"},
    ),
    (
        "okta.create_identity_provider",
        {"type": "type-value", "name": "name-value", "protocol": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/idps",
        None,
        "identity_provider",
        {"id": "r1"},
    ),
    (
        "okta.delete_identity_provider",
        {"idp_id": "idp1"},
        (204, None),
        "DELETE",
        "/idps/idp1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_identity_provider",
        {"idp_id": "idp1"},
        (200, {}),
        "POST",
        "/idps/idp1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_identity_provider",
        {"idp_id": "idp1"},
        (200, {}),
        "POST",
        "/idps/idp1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_identity_provider_keys",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/idps/credentials/keys",
        {"limit": "50"},
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.get_identity_provider_key",
        {"idp_key_id": "idpkey1"},
        (200, {"id": "r1"}),
        "GET",
        "/idps/credentials/keys/idpkey1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.create_identity_provider_key",
        {"x5c": ["v1"]},
        (200, {"id": "r1"}),
        "POST",
        "/idps/credentials/keys",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.replace_identity_provider_key",
        {"idp_key_id": "idpkey1", "x5c": ["v1"]},
        (200, {"id": "r1"}),
        "PUT",
        "/idps/credentials/keys/idpkey1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.delete_identity_provider_key",
        {"idp_key_id": "idpkey1"},
        (204, None),
        "DELETE",
        "/idps/credentials/keys/idpkey1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_identity_provider_csrs",
        {"idp_id": "idp1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/idps/idp1/credentials/csrs",
        None,
        "csrs",
        [{"id": "r1"}],
    ),
    (
        "okta.get_identity_provider_csr",
        {"idp_id": "idp1", "idp_csr_id": "idpcsr1"},
        (200, {"id": "r1"}),
        "GET",
        "/idps/idp1/credentials/csrs/idpcsr1",
        None,
        "csr",
        {"id": "r1"},
    ),
    (
        "okta.generate_identity_provider_csr",
        {"idp_id": "idp1", "subject": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/idps/idp1/credentials/csrs",
        None,
        "csr",
        {"id": "r1"},
    ),
    (
        "okta.revoke_identity_provider_csr",
        {"idp_id": "idp1", "idp_csr_id": "idpcsr1"},
        (204, None),
        "DELETE",
        "/idps/idp1/credentials/csrs/idpcsr1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_identity_provider_signing_keys",
        {"idp_id": "idp1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/idps/idp1/credentials/keys",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.list_active_identity_provider_signing_keys",
        {"idp_id": "idp1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/idps/idp1/credentials/keys/active",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.get_identity_provider_signing_key",
        {"idp_id": "idp1", "idp_signing_key_id": "idpsigningkey1"},
        (200, {"id": "r1"}),
        "GET",
        "/idps/idp1/credentials/keys/idpsigningkey1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.generate_identity_provider_signing_key",
        {"idp_id": "idp1", "validityYears": 2},
        (200, {"id": "r1"}),
        "POST",
        "/idps/idp1/credentials/keys/generate",
        {"validityYears": "2"},
        "key",
        {"id": "r1"},
    ),
    (
        "okta.clone_identity_provider_signing_key",
        {
            "idp_id": "idp1",
            "idp_signing_key_id": "idpsigningkey1",
            "targetIdpId": "targetIdpId-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/idps/idp1/credentials/keys/idpsigningkey1/clone",
        {"targetIdpId": "targetIdpId-value"},
        "key",
        {"id": "r1"},
    ),
    (
        "okta.list_identity_provider_users",
        {"idp_id": "idp1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/idps/idp1/users",
        {"limit": "50"},
        "users",
        [{"id": "r1"}],
    ),
    (
        "okta.get_identity_provider_user",
        {"idp_id": "idp1", "idp_user_id": "idpuser1"},
        (200, {"id": "r1"}),
        "GET",
        "/idps/idp1/users/idpuser1",
        None,
        "user",
        {"id": "r1"},
    ),
    (
        "okta.link_identity_provider_user",
        {"idp_id": "idp1", "user_id": "user1", "externalId": "externalId-value"},
        (200, {"id": "r1"}),
        "POST",
        "/idps/idp1/users/user1",
        None,
        "user",
        {"id": "r1"},
    ),
    (
        "okta.unlink_identity_provider_user",
        {"idp_id": "idp1", "idp_user_id": "idpuser1"},
        (204, None),
        "DELETE",
        "/idps/idp1/users/idpuser1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_user_identity_providers",
        {"user_id": "user1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/users/user1/idps",
        None,
        "identity_providers",
        [{"id": "r1"}],
    ),
    (
        "okta.list_authenticators",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/authenticators",
        None,
        "authenticators",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authenticator",
        {"authenticator_id": "authenticator1"},
        (200, {"id": "r1"}),
        "GET",
        "/authenticators/authenticator1",
        None,
        "authenticator",
        {"id": "r1"},
    ),
    (
        "okta.create_authenticator",
        {"key": "key-value", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/authenticators",
        None,
        "authenticator",
        {"id": "r1"},
    ),
    (
        "okta.activate_authenticator",
        {"authenticator_id": "authenticator1"},
        (200, {}),
        "POST",
        "/authenticators/authenticator1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_authenticator",
        {"authenticator_id": "authenticator1"},
        (200, {}),
        "POST",
        "/authenticators/authenticator1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_authenticator_methods",
        {"authenticator_id": "authenticator1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authenticators/authenticator1/methods",
        None,
        "methods",
        [{"id": "r1"}],
    ),
    (
        "okta.get_authenticator_method",
        {"authenticator_id": "authenticator1", "method_type": "method_type-value"},
        (200, {"id": "r1"}),
        "GET",
        "/authenticators/authenticator1/methods/method_type-value",
        None,
        "method",
        {"id": "r1"},
    ),
    (
        "okta.activate_authenticator_method",
        {"authenticator_id": "authenticator1", "method_type": "method_type-value"},
        (200, {}),
        "POST",
        "/authenticators/authenticator1/methods/method_type-value/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_authenticator_method",
        {"authenticator_id": "authenticator1", "method_type": "method_type-value"},
        (200, {}),
        "POST",
        "/authenticators/authenticator1/methods/method_type-value/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.verify_webauthn_rp_id_domain",
        {"authenticator_id": "authenticator1", "method_type": "webauthn"},
        (204, None),
        "POST",
        "/authenticators/authenticator1/methods/webauthn/verify-rp-id-domain",
        None,
        "http_status",
        204,
    ),
    (
        "okta.list_webauthn_aaguids",
        {"authenticator_id": "authenticator1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/authenticators/authenticator1/aaguids",
        None,
        "aaguids",
        [{"id": "r1"}],
    ),
    (
        "okta.get_webauthn_aaguid",
        {"authenticator_id": "authenticator1", "aaguid": "aaguid-value"},
        (200, {"id": "r1"}),
        "GET",
        "/authenticators/authenticator1/aaguids/aaguid-value",
        None,
        "aaguid",
        {"id": "r1"},
    ),
    (
        "okta.create_webauthn_aaguid",
        {"authenticator_id": "authenticator1", "aaguid": "aaguid-value"},
        (200, {"id": "r1"}),
        "POST",
        "/authenticators/authenticator1/aaguids",
        None,
        "aaguid",
        {"id": "r1"},
    ),
    (
        "okta.replace_webauthn_aaguid",
        {"authenticator_id": "authenticator1", "aaguid": "aaguid-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/authenticators/authenticator1/aaguids/aaguid-value",
        None,
        "aaguid",
        {"id": "r1"},
    ),
    (
        "okta.update_webauthn_aaguid",
        {
            "authenticator_id": "authenticator1",
            "aaguid": "aaguid-value",
            "name": "name-value",
        },
        (200, {"id": "r1"}),
        "PATCH",
        "/authenticators/authenticator1/aaguids/aaguid-value",
        None,
        "aaguid",
        {"id": "r1"},
    ),
    (
        "okta.delete_webauthn_aaguid",
        {"authenticator_id": "authenticator1", "aaguid": "aaguid-value"},
        (204, None),
        "DELETE",
        "/authenticators/authenticator1/aaguids/aaguid-value",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_devices",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/devices",
        {"limit": "50"},
        "devices",
        [{"id": "r1"}],
    ),
    (
        "okta.get_device",
        {"device_id": "device1"},
        (200, {"id": "r1"}),
        "GET",
        "/devices/device1",
        None,
        "device",
        {"id": "r1"},
    ),
    (
        "okta.delete_device",
        {"device_id": "device1"},
        (204, None),
        "DELETE",
        "/devices/device1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_device",
        {"device_id": "device1"},
        (200, {}),
        "POST",
        "/devices/device1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_device",
        {"device_id": "device1"},
        (200, {}),
        "POST",
        "/devices/device1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.suspend_device",
        {"device_id": "device1"},
        (200, {}),
        "POST",
        "/devices/device1/lifecycle/suspend",
        None,
        "lifecycle",
        "suspend",
    ),
    (
        "okta.unsuspend_device",
        {"device_id": "device1"},
        (200, {}),
        "POST",
        "/devices/device1/lifecycle/unsuspend",
        None,
        "lifecycle",
        "unsuspend",
    ),
    (
        "okta.list_device_users",
        {"device_id": "device1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/devices/device1/users",
        None,
        "users",
        [{"id": "r1"}],
    ),
    (
        "okta.list_device_assurance_policies",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/device-assurances",
        None,
        "device_assurances",
        [{"id": "r1"}],
    ),
    (
        "okta.get_device_assurance_policy",
        {"device_assurance_id": "deviceassurance1"},
        (200, {"id": "r1"}),
        "GET",
        "/device-assurances/deviceassurance1",
        None,
        "device_assurance",
        {"id": "r1"},
    ),
    (
        "okta.create_device_assurance_policy",
        {"name": "name-value", "platform": "ANDROID"},
        (200, {"id": "r1"}),
        "POST",
        "/device-assurances",
        None,
        "device_assurance",
        {"id": "r1"},
    ),
    (
        "okta.delete_device_assurance_policy",
        {"device_assurance_id": "deviceassurance1"},
        (204, None),
        "DELETE",
        "/device-assurances/deviceassurance1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_device_integrations",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/device-integrations",
        None,
        "device_integrations",
        [{"id": "r1"}],
    ),
    (
        "okta.get_device_integration",
        {"device_integration_id": "deviceintegration1"},
        (200, {"id": "r1"}),
        "GET",
        "/device-integrations/deviceintegration1",
        None,
        "device_integration",
        {"id": "r1"},
    ),
    (
        "okta.activate_device_integration",
        {"device_integration_id": "deviceintegration1"},
        (200, {}),
        "POST",
        "/device-integrations/deviceintegration1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_device_integration",
        {"device_integration_id": "deviceintegration1"},
        (200, {}),
        "POST",
        "/device-integrations/deviceintegration1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_user_types",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/meta/types/user",
        None,
        "user_types",
        [{"id": "r1"}],
    ),
    (
        "okta.get_user_type",
        {"user_type_id": "usertype1"},
        (200, {"id": "r1"}),
        "GET",
        "/meta/types/user/usertype1",
        None,
        "user_type",
        {"id": "r1"},
    ),
    (
        "okta.create_user_type",
        {"name": "name-value", "displayName": "displayName-value"},
        (200, {"id": "r1"}),
        "POST",
        "/meta/types/user",
        None,
        "user_type",
        {"id": "r1"},
    ),
    (
        "okta.update_user_type",
        {"user_type_id": "usertype1", "displayName": "displayName-value"},
        (200, {"id": "r1"}),
        "POST",
        "/meta/types/user/usertype1",
        None,
        "user_type",
        {"id": "r1"},
    ),
    (
        "okta.replace_user_type",
        {
            "user_type_id": "usertype1",
            "name": "name-value",
            "displayName": "displayName-value",
            "description": "description-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/meta/types/user/usertype1",
        None,
        "user_type",
        {"id": "r1"},
    ),
    (
        "okta.delete_user_type",
        {"user_type_id": "usertype1"},
        (204, None),
        "DELETE",
        "/meta/types/user/usertype1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_user_schema",
        {"schema_id": "schema1"},
        (200, {"id": "r1"}),
        "GET",
        "/meta/schemas/user/schema1",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.update_user_schema",
        {"schema_id": "schema1", "definitions": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/meta/schemas/user/schema1",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.get_group_schema",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/meta/schemas/group/default",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.update_group_schema",
        {"definitions": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/meta/schemas/group/default",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.get_application_user_schema",
        {"app_id": "app1"},
        (200, {"id": "r1"}),
        "GET",
        "/meta/schemas/apps/app1/default",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.update_application_user_schema",
        {"app_id": "app1", "definitions": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/meta/schemas/apps/app1/default",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.list_log_stream_schemas",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/meta/schemas/logStream",
        None,
        "schemas",
        [{"id": "r1"}],
    ),
    (
        "okta.get_log_stream_schema",
        {"log_stream_type": "aws_eventbridge"},
        (200, {"id": "r1"}),
        "GET",
        "/meta/schemas/logStream/aws_eventbridge",
        None,
        "schema",
        {"id": "r1"},
    ),
    (
        "okta.list_ui_schemas",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/meta/uischemas",
        None,
        "ui_schemas",
        [{"id": "r1"}],
    ),
    (
        "okta.get_ui_schema",
        {"ui_schema_id": "uischema1"},
        (200, {"id": "r1"}),
        "GET",
        "/meta/uischemas/uischema1",
        None,
        "ui_schema",
        {"id": "r1"},
    ),
    (
        "okta.create_ui_schema",
        {"uiSchema": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/meta/uischemas",
        None,
        "ui_schema",
        {"id": "r1"},
    ),
    (
        "okta.replace_ui_schema",
        {"ui_schema_id": "uischema1", "uiSchema": {"k": "v"}},
        (200, {"id": "r1"}),
        "PUT",
        "/meta/uischemas/uischema1",
        None,
        "ui_schema",
        {"id": "r1"},
    ),
    (
        "okta.delete_ui_schema",
        {"ui_schema_id": "uischema1"},
        (204, None),
        "DELETE",
        "/meta/uischemas/uischema1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_profile_mappings",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/mappings",
        {"limit": "50"},
        "mappings",
        [{"id": "r1"}],
    ),
    (
        "okta.get_profile_mapping",
        {"profile_mapping_id": "profilemapping1"},
        (200, {"id": "r1"}),
        "GET",
        "/mappings/profilemapping1",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.update_profile_mapping",
        {"profile_mapping_id": "profilemapping1", "properties": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/mappings/profilemapping1",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.list_linked_object_definitions",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/meta/schemas/user/linkedObjects",
        None,
        "linked_objects",
        [{"id": "r1"}],
    ),
    (
        "okta.get_linked_object_definition",
        {"linked_object_name": "x1"},
        (200, {"id": "r1"}),
        "GET",
        "/meta/schemas/user/linkedObjects/x1",
        None,
        "linked_object",
        {"id": "r1"},
    ),
    (
        "okta.create_linked_object_definition",
        {"primary": {"k": "v"}, "associated": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/meta/schemas/user/linkedObjects",
        None,
        "linked_object",
        {"id": "r1"},
    ),
    (
        "okta.delete_linked_object_definition",
        {"linked_object_name": "x1"},
        (204, None),
        "DELETE",
        "/meta/schemas/user/linkedObjects/x1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_inline_hooks",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/inlineHooks",
        None,
        "inline_hooks",
        [{"id": "r1"}],
    ),
    (
        "okta.get_inline_hook",
        {"inline_hook_id": "inlinehook1"},
        (200, {"id": "r1"}),
        "GET",
        "/inlineHooks/inlinehook1",
        None,
        "inline_hook",
        {"id": "r1"},
    ),
    (
        "okta.create_inline_hook",
        {
            "name": "name-value",
            "type": "type-value",
            "version": "version-value",
            "channel": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "POST",
        "/inlineHooks",
        None,
        "inline_hook",
        {"id": "r1"},
    ),
    (
        "okta.update_inline_hook",
        {"inline_hook_id": "inlinehook1", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/inlineHooks/inlinehook1",
        None,
        "inline_hook",
        {"id": "r1"},
    ),
    (
        "okta.replace_inline_hook",
        {
            "inline_hook_id": "inlinehook1",
            "name": "name-value",
            "type": "type-value",
            "version": "version-value",
            "channel": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/inlineHooks/inlinehook1",
        None,
        "inline_hook",
        {"id": "r1"},
    ),
    (
        "okta.delete_inline_hook",
        {"inline_hook_id": "inlinehook1"},
        (204, None),
        "DELETE",
        "/inlineHooks/inlinehook1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_inline_hook",
        {"inline_hook_id": "inlinehook1"},
        (200, {}),
        "POST",
        "/inlineHooks/inlinehook1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_inline_hook",
        {"inline_hook_id": "inlinehook1"},
        (200, {}),
        "POST",
        "/inlineHooks/inlinehook1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.execute_inline_hook",
        {"inline_hook_id": "inlinehook1", "payload": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/inlineHooks/inlinehook1/execute",
        None,
        "result",
        {"id": "r1"},
    ),
    (
        "okta.list_log_streams",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/logStreams",
        {"limit": "50"},
        "log_streams",
        [{"id": "r1"}],
    ),
    (
        "okta.get_log_stream",
        {"log_stream_id": "logstream1"},
        (200, {"id": "r1"}),
        "GET",
        "/logStreams/logstream1",
        None,
        "log_stream",
        {"id": "r1"},
    ),
    (
        "okta.create_log_stream",
        {"type": "aws_eventbridge", "name": "name-value", "settings": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/logStreams",
        None,
        "log_stream",
        {"id": "r1"},
    ),
    (
        "okta.replace_log_stream",
        {
            "log_stream_id": "logstream1",
            "type": "aws_eventbridge",
            "name": "name-value",
            "settings": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/logStreams/logstream1",
        None,
        "log_stream",
        {"id": "r1"},
    ),
    (
        "okta.delete_log_stream",
        {"log_stream_id": "logstream1"},
        (204, None),
        "DELETE",
        "/logStreams/logstream1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_log_stream",
        {"log_stream_id": "logstream1"},
        (200, {}),
        "POST",
        "/logStreams/logstream1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_log_stream",
        {"log_stream_id": "logstream1"},
        (200, {}),
        "POST",
        "/logStreams/logstream1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_hook_keys",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/hook-keys",
        None,
        "hook_keys",
        [{"id": "r1"}],
    ),
    (
        "okta.get_hook_key",
        {"hook_key_id": "hookkey1"},
        (200, {"id": "r1"}),
        "GET",
        "/hook-keys/hookkey1",
        None,
        "hook_key",
        {"id": "r1"},
    ),
    (
        "okta.get_hook_public_key",
        {"key_id": "key1"},
        (200, {"id": "r1"}),
        "GET",
        "/hook-keys/public/key1",
        None,
        "public_key",
        {"id": "r1"},
    ),
    (
        "okta.create_hook_key",
        {"name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/hook-keys",
        None,
        "hook_key",
        {"id": "r1"},
    ),
    (
        "okta.replace_hook_key",
        {"hook_key_id": "hookkey1", "name": "name-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/hook-keys/hookkey1",
        None,
        "hook_key",
        {"id": "r1"},
    ),
    (
        "okta.delete_hook_key",
        {"hook_key_id": "hookkey1"},
        (204, None),
        "DELETE",
        "/hook-keys/hookkey1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_custom_roles",
        {},
        (200, {"roles": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/iam/roles",
        None,
        "roles",
        [{"id": "r1"}],
    ),
    (
        "okta.get_custom_role",
        {"custom_role_id": "customrole1"},
        (200, {"id": "r1"}),
        "GET",
        "/iam/roles/customrole1",
        None,
        "role",
        {"id": "r1"},
    ),
    (
        "okta.create_custom_role",
        {
            "label": "label-value",
            "description": "description-value",
            "permissions": ["v1"],
        },
        (200, {"id": "r1"}),
        "POST",
        "/iam/roles",
        None,
        "role",
        {"id": "r1"},
    ),
    (
        "okta.replace_custom_role",
        {
            "custom_role_id": "customrole1",
            "label": "label-value",
            "description": "description-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/iam/roles/customrole1",
        None,
        "role",
        {"id": "r1"},
    ),
    (
        "okta.delete_custom_role",
        {"custom_role_id": "customrole1"},
        (204, None),
        "DELETE",
        "/iam/roles/customrole1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_custom_role_permissions",
        {"custom_role_id": "customrole1"},
        (200, {"permissions": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/iam/roles/customrole1/permissions",
        None,
        "permissions",
        [{"id": "r1"}],
    ),
    (
        "okta.get_custom_role_permission",
        {"custom_role_id": "customrole1", "permission_type": "permission_type-value"},
        (200, {"id": "r1"}),
        "GET",
        "/iam/roles/customrole1/permissions/permission_type-value",
        None,
        "permission",
        {"id": "r1"},
    ),
    (
        "okta.create_custom_role_permission",
        {"custom_role_id": "customrole1", "permission_type": "permission_type-value"},
        (204, None),
        "POST",
        "/iam/roles/customrole1/permissions/permission_type-value",
        None,
        "http_status",
        204,
    ),
    (
        "okta.replace_custom_role_permission",
        {"custom_role_id": "customrole1", "permission_type": "permission_type-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/iam/roles/customrole1/permissions/permission_type-value",
        None,
        "permission",
        {"id": "r1"},
    ),
    (
        "okta.delete_custom_role_permission",
        {"custom_role_id": "customrole1", "permission_type": "permission_type-value"},
        (204, None),
        "DELETE",
        "/iam/roles/customrole1/permissions/permission_type-value",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_resource_sets",
        {},
        (200, {"resource-sets": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/iam/resource-sets",
        None,
        "resource_sets",
        [{"id": "r1"}],
    ),
    (
        "okta.get_resource_set",
        {"resource_set_id": "resourceset1"},
        (200, {"id": "r1"}),
        "GET",
        "/iam/resource-sets/resourceset1",
        None,
        "resource_set",
        {"id": "r1"},
    ),
    (
        "okta.create_resource_set",
        {
            "label": "label-value",
            "description": "description-value",
            "resources": ["v1"],
        },
        (200, {"id": "r1"}),
        "POST",
        "/iam/resource-sets",
        None,
        "resource_set",
        {"id": "r1"},
    ),
    (
        "okta.replace_resource_set",
        {
            "resource_set_id": "resourceset1",
            "label": "label-value",
            "description": "description-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/iam/resource-sets/resourceset1",
        None,
        "resource_set",
        {"id": "r1"},
    ),
    (
        "okta.delete_resource_set",
        {"resource_set_id": "resourceset1"},
        (204, None),
        "DELETE",
        "/iam/resource-sets/resourceset1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_resource_set_resources",
        {"resource_set_id": "resourceset1"},
        (200, {"resources": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/iam/resource-sets/resourceset1/resources",
        None,
        "resources",
        [{"id": "r1"}],
    ),
    (
        "okta.get_resource_set_resource",
        {"resource_set_id": "resourceset1", "resource_id": "resource1"},
        (200, {"id": "r1"}),
        "GET",
        "/iam/resource-sets/resourceset1/resources/resource1",
        None,
        "resource",
        {"id": "r1"},
    ),
    (
        "okta.add_resource_set_resource",
        {
            "resource_set_id": "resourceset1",
            "resourceOrnOrUrl": "resourceOrnOrUrl-value",
            "conditions": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "POST",
        "/iam/resource-sets/resourceset1/resources",
        None,
        "resource",
        {"id": "r1"},
    ),
    (
        "okta.add_resource_set_resources",
        {"resource_set_id": "resourceset1", "additions": ["v1"]},
        (200, {"id": "r1"}),
        "PATCH",
        "/iam/resource-sets/resourceset1/resources",
        None,
        "resource_set",
        {"id": "r1"},
    ),
    (
        "okta.replace_resource_set_resource",
        {
            "resource_set_id": "resourceset1",
            "resource_id": "resource1",
            "conditions": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/iam/resource-sets/resourceset1/resources/resource1",
        None,
        "resource",
        {"id": "r1"},
    ),
    (
        "okta.delete_resource_set_resource",
        {"resource_set_id": "resourceset1", "resource_id": "resource1"},
        (204, None),
        "DELETE",
        "/iam/resource-sets/resourceset1/resources/resource1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_resource_set_bindings",
        {"resource_set_id": "resourceset1"},
        (200, {"roles": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/iam/resource-sets/resourceset1/bindings",
        None,
        "roles",
        [{"id": "r1"}],
    ),
    (
        "okta.get_resource_set_binding",
        {"resource_set_id": "resourceset1", "binding_role_id": "bindingrole1"},
        (200, {"id": "r1"}),
        "GET",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1",
        None,
        "binding",
        {"id": "r1"},
    ),
    (
        "okta.create_resource_set_binding",
        {"resource_set_id": "resourceset1", "role": "role-value", "members": ["v1"]},
        (200, {"id": "r1"}),
        "POST",
        "/iam/resource-sets/resourceset1/bindings",
        None,
        "binding",
        {"id": "r1"},
    ),
    (
        "okta.delete_resource_set_binding",
        {"resource_set_id": "resourceset1", "binding_role_id": "bindingrole1"},
        (204, None),
        "DELETE",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_resource_set_binding_members",
        {"resource_set_id": "resourceset1", "binding_role_id": "bindingrole1"},
        (200, {"members": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1/members",
        None,
        "members",
        [{"id": "r1"}],
    ),
    (
        "okta.get_resource_set_binding_member",
        {
            "resource_set_id": "resourceset1",
            "binding_role_id": "bindingrole1",
            "member_id": "member1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1/members/member1",
        None,
        "member",
        {"id": "r1"},
    ),
    (
        "okta.add_resource_set_binding_members",
        {
            "resource_set_id": "resourceset1",
            "binding_role_id": "bindingrole1",
            "additions": ["v1"],
        },
        (200, {"id": "r1"}),
        "PATCH",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1/members",
        None,
        "binding",
        {"id": "r1"},
    ),
    (
        "okta.delete_resource_set_binding_member",
        {
            "resource_set_id": "resourceset1",
            "binding_role_id": "bindingrole1",
            "member_id": "member1",
        },
        (204, None),
        "DELETE",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1/members/member1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_features",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/features",
        None,
        "features",
        [{"id": "r1"}],
    ),
    (
        "okta.get_feature",
        {"feature_id": "feature1"},
        (200, {"id": "r1"}),
        "GET",
        "/features/feature1",
        None,
        "feature",
        {"id": "r1"},
    ),
    (
        "okta.list_feature_dependencies",
        {"feature_id": "feature1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/features/feature1/dependencies",
        None,
        "features",
        [{"id": "r1"}],
    ),
    (
        "okta.list_feature_dependents",
        {"feature_id": "feature1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/features/feature1/dependents",
        None,
        "features",
        [{"id": "r1"}],
    ),
    (
        "okta.update_feature_lifecycle",
        {"feature_id": "feature1", "lifecycle": "ENABLE"},
        (200, {"id": "r1"}),
        "POST",
        "/features/feature1/ENABLE",
        None,
        "feature",
        {"id": "r1"},
    ),
    (
        "okta.list_behavior_rules",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/behaviors",
        None,
        "behaviors",
        [{"id": "r1"}],
    ),
    (
        "okta.get_behavior_rule",
        {"behavior_id": "behavior1"},
        (200, {"id": "r1"}),
        "GET",
        "/behaviors/behavior1",
        None,
        "behavior",
        {"id": "r1"},
    ),
    (
        "okta.create_behavior_rule",
        {"name": "name-value", "type": "ANOMALOUS_LOCATION"},
        (200, {"id": "r1"}),
        "POST",
        "/behaviors",
        None,
        "behavior",
        {"id": "r1"},
    ),
    (
        "okta.delete_behavior_rule",
        {"behavior_id": "behavior1"},
        (204, None),
        "DELETE",
        "/behaviors/behavior1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_behavior_rule",
        {"behavior_id": "behavior1"},
        (200, {}),
        "POST",
        "/behaviors/behavior1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_behavior_rule",
        {"behavior_id": "behavior1"},
        (200, {}),
        "POST",
        "/behaviors/behavior1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.get_threat_insight_configuration",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/threats/configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
    (
        "okta.update_threat_insight_configuration",
        {"action": "none"},
        (200, {"id": "r1"}),
        "POST",
        "/threats/configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,response,method,path,query,result_key,result_value",
    _SIMPLE_CALLS,
    ids=[c[0] for c in _SIMPLE_CALLS],
)
def test_simple_calls(
    capability, params, response, method, path, query, result_key, result_value
):
    status, body = response
    session = fake_session([FakeResponse(status, json_body=body)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _ssws_creds())
    call = session.request.call_args
    assert call.args[0] == method
    assert call.args[1] == f"{BASE}{path}"
    assert call.kwargs.get("params") == query
    assert result[result_key] == result_value
    assert "secret" not in str(result)


_ID_CALLS = [c for c in _SIMPLE_CALLS if any(k.endswith("_id") for k in c[1])]


@pytest.mark.parametrize(
    "capability,params",
    [(c[0], c[1]) for c in _ID_CALLS],
    ids=[c[0] for c in _ID_CALLS],
)
def test_simple_calls_require_ids(capability, params):
    adapter = _adapter_with(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, {}, _ssws_creds())
    assert exc.value.code == BAD_REQUEST


class TestPathSegments:
    def test_ids_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("okta.get_user", {"user_id": "a/../../apps"}, _ssws_creds())
        assert session.request.call_args.args[1] == f"{BASE}/users/a%2F..%2F..%2Fapps"

    @pytest.mark.parametrize("bad", [".", ".."])
    def test_dot_segments_rejected(self, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.get_group", {"group_id": bad}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestUserWrites:
    def test_update_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "u1", "credentials": {"password": {}}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.update_user",
            {"user_id": "u1", "profile": {"title": "CTO"}, "strict": True},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/users/u1")
        assert call.kwargs["json"] == {"profile": {"title": "CTO"}}
        assert call.kwargs["params"] == {"strict": "true"}
        assert "credentials" not in result["user"]

    def test_update_user_requires_profile(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.update_user", {"user_id": "u1"}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_me_scrubs_credentials(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u0", "credentials": {"x": 1}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("okta.get_me", {}, _ssws_creds())
        assert result["user"] == {"id": "u0"}

    def test_get_user_factor_scrubs_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "f1", "profile": {"sharedSecret": "seed"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.get_user_factor", {"user_id": "u1", "factor_id": "f1"}, _ssws_creds()
        )
        assert result["factor"] == {"id": "f1", "profile": {}}
        assert session.request.call_args.args[1] == f"{BASE}/users/u1/factors/f1"

    def test_list_supported_factors(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"factorType": "push", "provider": "OKTA"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_supported_factors", {"user_id": "u1"}, _ssws_creds()
        )
        assert result["factors"][0]["factorType"] == "push"
        assert session.request.call_args.args[1] == f"{BASE}/users/u1/factors/catalog"


class TestRoleAssignment:
    def test_assign_standard_role_to_user(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "ra1", "type": "HELP_DESK_ADMIN"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.assign_user_role",
            {"user_id": "u1", "type": "HELP_DESK_ADMIN", "disableNotifications": True},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/users/u1/roles")
        assert call.kwargs["json"] == {"type": "HELP_DESK_ADMIN"}
        assert call.kwargs["params"] == {"disableNotifications": "true"}
        assert result["role"]["id"] == "ra1"

    def test_assign_custom_role_to_group(self):
        session = fake_session([FakeResponse(201, json_body={"id": "ra2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.assign_group_role",
            {"group_id": "g1", "type": "CUSTOM", "role": "cr1", "resource_set": "rs1"},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/groups/g1/roles")
        assert call.kwargs["json"] == {
            "type": "CUSTOM",
            "role": "cr1",
            "resource-set": "rs1",
        }
        assert call.kwargs["params"] is None

    def test_custom_role_requires_resource_set(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.assign_user_role",
                {"user_id": "u1", "type": "CUSTOM", "role": "cr1"},
                _ssws_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_role_type_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.assign_user_role",
                {"user_id": "u1", "type": "GOD_MODE"},
                _ssws_creds(),
            )
        assert exc.value.code == BAD_REQUEST


class TestGroupWrites:
    def test_create_group(self):
        session = fake_session([FakeResponse(200, json_body={"id": "g9"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.create_group",
            {"name": "Contractors", "description": "External staff"},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/groups")
        assert call.kwargs["json"] == {
            "profile": {"name": "Contractors", "description": "External staff"}
        }
        assert result["group"]["id"] == "g9"

    def test_update_group_keeps_other_profile_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "g1",
                        "profile": {"name": "Eng", "description": "old", "cost": "42"},
                    },
                ),
                FakeResponse(200, json_body={"id": "g1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.update_group", {"group_id": "g1", "description": "new"}, _ssws_creds()
        )
        put = session.request.call_args_list[1]
        assert put.args[:2] == ("PUT", f"{BASE}/groups/g1")
        assert put.kwargs["json"] == {
            "profile": {"name": "Eng", "description": "new", "cost": "42"}
        }

    def test_list_group_applications_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "app1", "credentials": {"oauthClient": {}}}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.list_group_applications", {"group_id": "g1"}, _ssws_creds()
        )
        assert result["applications"] == [{"id": "app1"}]
        assert session.request.call_args.args[1] == f"{BASE}/groups/g1/apps"

    def test_assign_group_owner(self):
        session = fake_session([FakeResponse(201, json_body={"id": "g2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.assign_group_owner",
            {"group_id": "g1", "owner_id": "g2", "owner_type": "GROUP"},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/groups/g1/owners")
        assert call.kwargs["json"] == {"id": "g2", "type": "GROUP"}

    def test_assign_group_owner_rejects_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "okta.assign_group_owner",
                {"group_id": "g1", "owner_id": "x", "owner_type": "APP"},
                _ssws_creds(),
            )


class TestGroupRules:
    def test_create_group_rule(self):
        session = fake_session([FakeResponse(200, json_body={"id": "r1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.create_group_rule",
            {
                "name": "Sales",
                "expression": 'user.department=="Sales"',
                "group_ids": ["g1"],
                "exclude_user_ids": ["u9"],
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/groups/rules")
        assert call.kwargs["json"] == {
            "type": "group_rule",
            "name": "Sales",
            "conditions": {
                "expression": {
                    "type": "urn:okta:expression:1.0",
                    "value": 'user.department=="Sales"',
                },
                "people": {"users": {"exclude": ["u9"]}},
            },
            "actions": {"assignUserToGroups": {"groupIds": ["g1"]}},
        }
        assert result["rule"]["id"] == "r1"

    def test_update_group_rule(self):
        session = fake_session([FakeResponse(200, json_body={"id": "r1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.update_group_rule",
            {"rule_id": "r1", "name": "S", "expression": "true", "group_ids": ["g1"]},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("PUT", f"{BASE}/groups/rules/r1")
        assert call.kwargs["json"]["id"] == "r1"
        assert "people" not in call.kwargs["json"]["conditions"]

    def test_group_rule_requires_group_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "okta.create_group_rule",
                {"name": "S", "expression": "true", "group_ids": []},
                _ssws_creds(),
            )
        assert exc.value.code == BAD_REQUEST


class TestApplicationWrites:
    def test_create_application_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "app9",
                        "credentials": {"oauthClient": {"client_secret": "shh"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.create_application",
            {
                "label": "Wiki",
                "signOnMode": "BOOKMARK",
                "name": "bookmark",
                "settings": {"app": {"url": "https://wiki.example.com"}},
                "activate": False,
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/apps")
        assert call.kwargs["params"] == {"activate": "false"}
        assert call.kwargs["json"] == {
            "label": "Wiki",
            "signOnMode": "BOOKMARK",
            "name": "bookmark",
            "settings": {"app": {"url": "https://wiki.example.com"}},
        }
        assert result["application"] == {"id": "app9"}

    def test_update_application_merges_and_drops_read_only(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "app1",
                        "name": "bookmark",
                        "label": "Old",
                        "signOnMode": "BOOKMARK",
                        "status": "ACTIVE",
                        "_links": {},
                        "settings": {"app": {"url": "https://a"}},
                    },
                ),
                FakeResponse(
                    200,
                    json_body={"id": "app1", "label": "New", "credentials": {"x": 1}},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.update_application",
            {"app_id": "app1", "label": "New"},
            _ssws_creds(),
        )
        get, put = session.request.call_args_list
        assert get.args[:2] == ("GET", f"{BASE}/apps/app1")
        assert put.args[:2] == ("PUT", f"{BASE}/apps/app1")
        assert put.kwargs["json"] == {
            "name": "bookmark",
            "label": "New",
            "signOnMode": "BOOKMARK",
            "settings": {"app": {"url": "https://a"}},
        }
        assert result["application"] == {"id": "app1", "label": "New"}

    def test_update_application_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("okta.update_application", {"app_id": "a"}, _ssws_creds())
        assert exc.value.code == BAD_REQUEST

    def test_assign_user_to_application_scrubs_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "u1", "credentials": {"password": {"value": "p"}}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.assign_user_to_application",
            {
                "app_id": "app1",
                "user_id": "u1",
                "credentials": {"userName": "ada", "password": {"value": "p"}},
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/apps/app1/users")
        assert call.kwargs["json"] == {
            "id": "u1",
            "scope": "USER",
            "credentials": {"userName": "ada", "password": {"value": "p"}},
        }
        assert result["assignment"] == {"id": "u1"}

    def test_get_application_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "u1", "credentials": {"userName": "a"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.get_application_user",
            {"app_id": "app1", "user_id": "u1"},
            _ssws_creds(),
        )
        assert result["assignment"] == {"id": "u1"}
        assert session.request.call_args.args[1] == f"{BASE}/apps/app1/users/u1"

    def test_update_application_user(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.update_application_user",
            {"app_id": "app1", "user_id": "u1", "profile": {"role": "editor"}},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/apps/app1/users/u1")
        assert call.kwargs["json"] == {"profile": {"role": "editor"}}

    def test_update_application_user_requires_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "okta.update_application_user",
                {"app_id": "app1", "user_id": "u1"},
                _ssws_creds(),
            )

    def test_assign_group_to_application(self):
        session = fake_session([FakeResponse(200, json_body={"id": "g1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.assign_group_to_application",
            {"app_id": "app1", "group_id": "g1", "priority": 2},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("PUT", f"{BASE}/apps/app1/groups/g1")
        assert call.kwargs["json"] == {"priority": 2}
        assert result["assignment"]["id"] == "g1"


class TestSecurityConfig:
    def test_create_trusted_origin(self):
        session = fake_session([FakeResponse(200, json_body={"id": "to1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.create_trusted_origin",
            {"name": "App", "origin": "https://app.example.com", "scopes": ["CORS"]},
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/trustedOrigins")
        assert call.kwargs["json"] == {
            "name": "App",
            "origin": "https://app.example.com",
            "scopes": [{"type": "CORS"}],
        }

    def test_update_trusted_origin(self):
        session = fake_session([FakeResponse(200, json_body={"id": "to1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.update_trusted_origin",
            {
                "trusted_origin_id": "to1",
                "name": "App",
                "origin": "https://app.example.com",
                "scopes": ["REDIRECT"],
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("PUT", f"{BASE}/trustedOrigins/to1")
        assert call.kwargs["json"]["scopes"] == [{"type": "REDIRECT"}]

    def test_trusted_origin_requires_scopes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "okta.create_trusted_origin",
                {"name": "App", "origin": "https://a"},
                _ssws_creds(),
            )

    def test_create_network_zone(self):
        session = fake_session([FakeResponse(200, json_body={"id": "z1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.create_network_zone",
            {
                "type": "IP",
                "name": "Office",
                "usage": "POLICY",
                "gateways": [{"type": "CIDR", "value": "10.0.0.0/8"}],
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/zones")
        assert call.kwargs["json"] == {
            "type": "IP",
            "name": "Office",
            "usage": "POLICY",
            "gateways": [{"type": "CIDR", "value": "10.0.0.0/8"}],
        }
        assert result["zone"]["id"] == "z1"

    def test_update_network_zone_merges(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "z1",
                        "type": "IP",
                        "name": "Office",
                        "created": "x",
                        "gateways": [{"type": "CIDR", "value": "10.0.0.0/8"}],
                    },
                ),
                FakeResponse(200, json_body={"id": "z1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.update_network_zone",
            {"zone_id": "z1", "name": "HQ"},
            _ssws_creds(),
        )
        put = session.request.call_args_list[1]
        assert put.args[:2] == ("PUT", f"{BASE}/zones/z1")
        assert put.kwargs["json"] == {
            "type": "IP",
            "name": "HQ",
            "gateways": [{"type": "CIDR", "value": "10.0.0.0/8"}],
        }

    def test_create_event_hook(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "eh1",
                        "channel": {
                            "config": {
                                "uri": "https://hooks.example.com",
                                "authScheme": {
                                    "type": "HEADER",
                                    "key": "Authorization",
                                    "value": "shh",
                                },
                                "headers": [{"key": "X-Api-Key", "value": "shh2"}],
                            }
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "okta.create_event_hook",
            {
                "name": "Audit",
                "event_types": ["user.lifecycle.create"],
                "uri": "https://hooks.example.com",
                "auth_header_key": "Authorization",
                "auth_header_value": "shh",
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("POST", f"{BASE}/eventHooks")
        assert call.kwargs["json"] == {
            "name": "Audit",
            "events": {"type": "EVENT_TYPE", "items": ["user.lifecycle.create"]},
            "channel": {
                "type": "HTTP",
                "version": "1.0.0",
                "config": {
                    "uri": "https://hooks.example.com",
                    "authScheme": {
                        "type": "HEADER",
                        "key": "Authorization",
                        "value": "shh",
                    },
                },
            },
        }
        config = result["event_hook"]["channel"]["config"]
        assert config["authScheme"] == {"type": "HEADER", "key": "Authorization"}
        assert config["headers"] == [{"key": "X-Api-Key"}]
        assert "shh" not in str(result)

    def test_event_hook_auth_key_requires_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "okta.create_event_hook",
                {
                    "name": "Audit",
                    "event_types": ["user.lifecycle.create"],
                    "uri": "https://hooks.example.com",
                    "auth_header_key": "Authorization",
                },
                _ssws_creds(),
            )

    def test_update_event_hook(self):
        session = fake_session([FakeResponse(200, json_body={"id": "eh1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "okta.update_event_hook",
            {
                "event_hook_id": "eh1",
                "name": "Audit",
                "event_types": ["group.user_membership.add"],
                "uri": "https://hooks.example.com",
            },
            _ssws_creds(),
        )
        call = session.request.call_args
        assert call.args[:2] == ("PUT", f"{BASE}/eventHooks/eh1")
        assert call.kwargs["json"]["events"]["items"] == ["group.user_membership.add"]

    def test_list_and_get_event_hooks_scrub(self):
        hook = {
            "id": "eh1",
            "channel": {"config": {"authScheme": {"key": "A", "value": "shh"}}},
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=[hook]),
                FakeResponse(200, json_body=hook),
                FakeResponse(200, json_body=hook),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("okta.list_event_hooks", {}, _ssws_creds())
        got = adapter.execute(
            "okta.get_event_hook", {"event_hook_id": "eh1"}, _ssws_creds()
        )
        verified = adapter.execute(
            "okta.verify_event_hook", {"event_hook_id": "eh1"}, _ssws_creds()
        )
        assert "shh" not in str(listed) + str(got) + str(verified)
        calls = session.request.call_args_list
        assert calls[0].args[1] == f"{BASE}/eventHooks"
        assert calls[1].args[1] == f"{BASE}/eventHooks/eh1"
        assert calls[2].args[:2] == ("POST", f"{BASE}/eventHooks/eh1/lifecycle/verify")


# (capability, params, method, path, json body)
_BODY_CALLS = [
    (
        "okta.create_policy",
        {
            "type": "OKTA_SIGN_ON",
            "name": "name-value",
            "description": "description-value",
        },
        "POST",
        "/policies",
        {
            "type": "OKTA_SIGN_ON",
            "name": "name-value",
            "description": "description-value",
        },
    ),
    (
        "okta.simulate_policy",
        {"appInstance": "appInstance-value", "policyTypes": ["v1"]},
        "POST",
        "/policies/simulate",
        {"appInstance": "appInstance-value", "policyTypes": ["v1"]},
    ),
    (
        "okta.map_resource_to_policy",
        {
            "policy_id": "policy1",
            "resourceType": "ACCESS_POLICY",
            "resourceId": "resourceId-value",
        },
        "POST",
        "/policies/policy1/mappings",
        {"resourceType": "ACCESS_POLICY", "resourceId": "resourceId-value"},
    ),
    (
        "okta.create_policy_rule",
        {
            "policy_id": "policy1",
            "type": "type-value",
            "name": "name-value",
            "priority": 2,
        },
        "POST",
        "/policies/policy1/rules",
        {"type": "type-value", "name": "name-value", "priority": 2},
    ),
    (
        "okta.create_authorization_server",
        {"name": "name-value", "audiences": ["v1"], "description": "description-value"},
        "POST",
        "/authorizationServers",
        {"name": "name-value", "description": "description-value", "audiences": ["v1"]},
    ),
    (
        "okta.associate_authorization_servers",
        {"auth_server_id": "authserver1", "trusted": ["v1"]},
        "POST",
        "/authorizationServers/authserver1/associatedServers",
        {"trusted": ["v1"]},
    ),
    (
        "okta.create_authorization_server_claim",
        {
            "auth_server_id": "authserver1",
            "name": "name-value",
            "claimType": "IDENTITY",
            "valueType": "EXPRESSION",
            "value": "value-value",
            "status": "ACTIVE",
        },
        "POST",
        "/authorizationServers/authserver1/claims",
        {
            "name": "name-value",
            "status": "ACTIVE",
            "claimType": "IDENTITY",
            "valueType": "EXPRESSION",
            "value": "value-value",
        },
    ),
    (
        "okta.rotate_authorization_server_keys",
        {"auth_server_id": "authserver1", "use": "sig"},
        "POST",
        "/authorizationServers/authserver1/credentials/lifecycle/keyRotate",
        {"use": "sig"},
    ),
    (
        "okta.create_authorization_server_policy",
        {
            "auth_server_id": "authserver1",
            "type": "OAUTH_AUTHORIZATION_POLICY",
            "name": "name-value",
            "description": "description-value",
            "priority": 2,
        },
        "POST",
        "/authorizationServers/authserver1/policies",
        {
            "type": "OAUTH_AUTHORIZATION_POLICY",
            "name": "name-value",
            "description": "description-value",
            "priority": 2,
        },
    ),
    (
        "okta.create_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "type": "RESOURCE_ACCESS",
            "name": "name-value",
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
            "priority": 2,
        },
        "POST",
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules",
        {
            "type": "RESOURCE_ACCESS",
            "name": "name-value",
            "priority": 2,
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
        },
    ),
    (
        "okta.create_authorization_server_scope",
        {
            "auth_server_id": "authserver1",
            "name": "name-value",
            "displayName": "displayName-value",
        },
        "POST",
        "/authorizationServers/authserver1/scopes",
        {"name": "name-value", "displayName": "displayName-value"},
    ),
    (
        "okta.add_resource_server_key",
        {
            "auth_server_id": "authserver1",
            "kty": "RSA",
            "e": "e-value",
            "n": "n-value",
            "kid": "kid-value",
        },
        "POST",
        "/authorizationServers/authserver1/resourceservercredentials/keys",
        {"kid": "kid-value", "kty": "RSA", "e": "e-value", "n": "n-value"},
    ),
    (
        "okta.create_identity_provider",
        {
            "type": "type-value",
            "name": "name-value",
            "protocol": {"k": "v"},
            "policy": {"k": "v"},
        },
        "POST",
        "/idps",
        {
            "type": "type-value",
            "name": "name-value",
            "protocol": {"k": "v"},
            "policy": {"k": "v"},
        },
    ),
    (
        "okta.create_identity_provider_key",
        {"x5c": ["v1"]},
        "POST",
        "/idps/credentials/keys",
        {"x5c": ["v1"]},
    ),
    (
        "okta.replace_identity_provider_key",
        {"idp_key_id": "idpkey1", "x5c": ["v1"]},
        "PUT",
        "/idps/credentials/keys/idpkey1",
        {"x5c": ["v1"]},
    ),
    (
        "okta.generate_identity_provider_csr",
        {"idp_id": "idp1", "subject": {"k": "v"}, "subjectAltNames": {"k": "v"}},
        "POST",
        "/idps/idp1/credentials/csrs",
        {"subject": {"k": "v"}, "subjectAltNames": {"k": "v"}},
    ),
    (
        "okta.link_identity_provider_user",
        {"idp_id": "idp1", "user_id": "user1", "externalId": "externalId-value"},
        "POST",
        "/idps/idp1/users/user1",
        {"externalId": "externalId-value"},
    ),
    (
        "okta.create_authenticator",
        {"key": "key-value", "name": "name-value", "settings": {"k": "v"}},
        "POST",
        "/authenticators",
        {"key": "key-value", "name": "name-value", "settings": {"k": "v"}},
    ),
    (
        "okta.create_webauthn_aaguid",
        {
            "authenticator_id": "authenticator1",
            "aaguid": "aaguid-value",
            "name": "name-value",
        },
        "POST",
        "/authenticators/authenticator1/aaguids",
        {"aaguid": "aaguid-value", "name": "name-value"},
    ),
    (
        "okta.replace_webauthn_aaguid",
        {
            "authenticator_id": "authenticator1",
            "aaguid": "aaguid-value",
            "name": "name-value",
        },
        "PUT",
        "/authenticators/authenticator1/aaguids/aaguid-value",
        {"name": "name-value"},
    ),
    (
        "okta.update_webauthn_aaguid",
        {
            "authenticator_id": "authenticator1",
            "aaguid": "aaguid-value",
            "name": "name-value",
        },
        "PATCH",
        "/authenticators/authenticator1/aaguids/aaguid-value",
        {"name": "name-value"},
    ),
    (
        "okta.create_device_assurance_policy",
        {"name": "name-value", "platform": "ANDROID", "osVersion": {"k": "v"}},
        "POST",
        "/device-assurances",
        {"name": "name-value", "platform": "ANDROID", "osVersion": {"k": "v"}},
    ),
    (
        "okta.create_user_type",
        {
            "name": "name-value",
            "displayName": "displayName-value",
            "description": "description-value",
        },
        "POST",
        "/meta/types/user",
        {
            "name": "name-value",
            "displayName": "displayName-value",
            "description": "description-value",
        },
    ),
    (
        "okta.update_user_type",
        {"user_type_id": "usertype1", "displayName": "displayName-value"},
        "POST",
        "/meta/types/user/usertype1",
        {"displayName": "displayName-value"},
    ),
    (
        "okta.replace_user_type",
        {
            "user_type_id": "usertype1",
            "name": "name-value",
            "displayName": "displayName-value",
            "description": "description-value",
        },
        "PUT",
        "/meta/types/user/usertype1",
        {
            "name": "name-value",
            "displayName": "displayName-value",
            "description": "description-value",
        },
    ),
    (
        "okta.update_user_schema",
        {"schema_id": "schema1", "definitions": {"k": "v"}},
        "POST",
        "/meta/schemas/user/schema1",
        {"definitions": {"k": "v"}},
    ),
    (
        "okta.update_group_schema",
        {"definitions": {"k": "v"}},
        "POST",
        "/meta/schemas/group/default",
        {"definitions": {"k": "v"}},
    ),
    (
        "okta.update_application_user_schema",
        {"app_id": "app1", "definitions": {"k": "v"}},
        "POST",
        "/meta/schemas/apps/app1/default",
        {"definitions": {"k": "v"}},
    ),
    (
        "okta.create_ui_schema",
        {"uiSchema": {"k": "v"}},
        "POST",
        "/meta/uischemas",
        {"uiSchema": {"k": "v"}},
    ),
    (
        "okta.replace_ui_schema",
        {"ui_schema_id": "uischema1", "uiSchema": {"k": "v"}},
        "PUT",
        "/meta/uischemas/uischema1",
        {"uiSchema": {"k": "v"}},
    ),
    (
        "okta.update_profile_mapping",
        {"profile_mapping_id": "profilemapping1", "properties": {"k": "v"}},
        "POST",
        "/mappings/profilemapping1",
        {"properties": {"k": "v"}},
    ),
    (
        "okta.create_linked_object_definition",
        {"primary": {"k": "v"}, "associated": {"k": "v"}},
        "POST",
        "/meta/schemas/user/linkedObjects",
        {"primary": {"k": "v"}, "associated": {"k": "v"}},
    ),
    (
        "okta.create_inline_hook",
        {
            "name": "name-value",
            "type": "type-value",
            "version": "version-value",
            "channel": {"k": "v"},
        },
        "POST",
        "/inlineHooks",
        {
            "name": "name-value",
            "type": "type-value",
            "version": "version-value",
            "channel": {"k": "v"},
        },
    ),
    (
        "okta.update_inline_hook",
        {"inline_hook_id": "inlinehook1", "name": "name-value"},
        "POST",
        "/inlineHooks/inlinehook1",
        {"name": "name-value"},
    ),
    (
        "okta.replace_inline_hook",
        {
            "inline_hook_id": "inlinehook1",
            "name": "name-value",
            "type": "type-value",
            "version": "version-value",
            "channel": {"k": "v"},
        },
        "PUT",
        "/inlineHooks/inlinehook1",
        {
            "name": "name-value",
            "type": "type-value",
            "version": "version-value",
            "channel": {"k": "v"},
        },
    ),
    (
        "okta.execute_inline_hook",
        {"inline_hook_id": "inlinehook1", "payload": {"k": "v"}},
        "POST",
        "/inlineHooks/inlinehook1/execute",
        {"k": "v"},
    ),
    (
        "okta.create_log_stream",
        {"type": "aws_eventbridge", "name": "name-value", "settings": {"k": "v"}},
        "POST",
        "/logStreams",
        {"type": "aws_eventbridge", "name": "name-value", "settings": {"k": "v"}},
    ),
    (
        "okta.replace_log_stream",
        {
            "log_stream_id": "logstream1",
            "type": "aws_eventbridge",
            "name": "name-value",
            "settings": {"k": "v"},
        },
        "PUT",
        "/logStreams/logstream1",
        {"type": "aws_eventbridge", "name": "name-value", "settings": {"k": "v"}},
    ),
    (
        "okta.create_hook_key",
        {"name": "name-value"},
        "POST",
        "/hook-keys",
        {"name": "name-value"},
    ),
    (
        "okta.replace_hook_key",
        {"hook_key_id": "hookkey1", "name": "name-value"},
        "PUT",
        "/hook-keys/hookkey1",
        {"name": "name-value"},
    ),
    (
        "okta.create_custom_role",
        {
            "label": "label-value",
            "description": "description-value",
            "permissions": ["v1"],
        },
        "POST",
        "/iam/roles",
        {
            "label": "label-value",
            "description": "description-value",
            "permissions": ["v1"],
        },
    ),
    (
        "okta.replace_custom_role",
        {
            "custom_role_id": "customrole1",
            "label": "label-value",
            "description": "description-value",
        },
        "PUT",
        "/iam/roles/customrole1",
        {"label": "label-value", "description": "description-value"},
    ),
    (
        "okta.create_custom_role_permission",
        {
            "custom_role_id": "customrole1",
            "permission_type": "permission_type-value",
            "conditions": {"k": "v"},
        },
        "POST",
        "/iam/roles/customrole1/permissions/permission_type-value",
        {"conditions": {"k": "v"}},
    ),
    (
        "okta.replace_custom_role_permission",
        {
            "custom_role_id": "customrole1",
            "permission_type": "permission_type-value",
            "conditions": {"k": "v"},
        },
        "PUT",
        "/iam/roles/customrole1/permissions/permission_type-value",
        {"conditions": {"k": "v"}},
    ),
    (
        "okta.create_resource_set",
        {
            "label": "label-value",
            "description": "description-value",
            "resources": ["v1"],
        },
        "POST",
        "/iam/resource-sets",
        {
            "label": "label-value",
            "description": "description-value",
            "resources": ["v1"],
        },
    ),
    (
        "okta.replace_resource_set",
        {
            "resource_set_id": "resourceset1",
            "label": "label-value",
            "description": "description-value",
        },
        "PUT",
        "/iam/resource-sets/resourceset1",
        {"label": "label-value", "description": "description-value"},
    ),
    (
        "okta.add_resource_set_resource",
        {
            "resource_set_id": "resourceset1",
            "resourceOrnOrUrl": "resourceOrnOrUrl-value",
            "conditions": {"k": "v"},
        },
        "POST",
        "/iam/resource-sets/resourceset1/resources",
        {"resourceOrnOrUrl": "resourceOrnOrUrl-value", "conditions": {"k": "v"}},
    ),
    (
        "okta.add_resource_set_resources",
        {"resource_set_id": "resourceset1", "additions": ["v1"]},
        "PATCH",
        "/iam/resource-sets/resourceset1/resources",
        {"additions": ["v1"]},
    ),
    (
        "okta.replace_resource_set_resource",
        {
            "resource_set_id": "resourceset1",
            "resource_id": "resource1",
            "conditions": {"k": "v"},
        },
        "PUT",
        "/iam/resource-sets/resourceset1/resources/resource1",
        {"conditions": {"k": "v"}},
    ),
    (
        "okta.create_resource_set_binding",
        {"resource_set_id": "resourceset1", "role": "role-value", "members": ["v1"]},
        "POST",
        "/iam/resource-sets/resourceset1/bindings",
        {"role": "role-value", "members": ["v1"]},
    ),
    (
        "okta.add_resource_set_binding_members",
        {
            "resource_set_id": "resourceset1",
            "binding_role_id": "bindingrole1",
            "additions": ["v1"],
        },
        "PATCH",
        "/iam/resource-sets/resourceset1/bindings/bindingrole1/members",
        {"additions": ["v1"]},
    ),
    (
        "okta.create_behavior_rule",
        {"name": "name-value", "type": "ANOMALOUS_LOCATION", "settings": {"k": "v"}},
        "POST",
        "/behaviors",
        {"name": "name-value", "type": "ANOMALOUS_LOCATION", "settings": {"k": "v"}},
    ),
    (
        "okta.update_threat_insight_configuration",
        {"action": "none", "excludeZones": ["v1"]},
        "POST",
        "/threats/configuration",
        {"action": "none", "excludeZones": ["v1"]},
    ),
]


@pytest.mark.parametrize(
    "capability,params,method,path,body",
    _BODY_CALLS,
    ids=[c[0] for c in _BODY_CALLS],
)
def test_body_calls(capability, params, method, path, body):
    session = fake_session([FakeResponse(200, json_body={"id": "r1"})])
    adapter = _adapter_with(session)
    adapter.execute(capability, params, _ssws_creds())
    call = session.request.call_args
    assert call.args[:2] == (method, f"{BASE}{path}")
    assert call.kwargs["json"] == body


# (capability, params, path, current object, expected PUT body)
_MERGE_CALLS = [
    (
        "okta.update_policy",
        {"policy_id": "policy1", "name": "name-value"},
        "/policies/policy1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_policy_rule",
        {"policy_id": "policy1", "policy_rule_id": "policyrule1", "name": "name-value"},
        "/policies/policy1/rules/policyrule1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authorization_server",
        {"auth_server_id": "authserver1", "name": "name-value"},
        "/authorizationServers/authserver1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authorization_server_claim",
        {"auth_server_id": "authserver1", "claim_id": "claim1", "name": "name-value"},
        "/authorizationServers/authserver1/claims/claim1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authorization_server_policy",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "name": "name-value",
        },
        "/authorizationServers/authserver1/policies/authserverpolicy1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authorization_server_policy_rule",
        {
            "auth_server_id": "authserver1",
            "auth_server_policy_id": "authserverpolicy1",
            "auth_server_rule_id": "authserverrule1",
            "name": "name-value",
        },
        "/authorizationServers/authserver1/policies/authserverpolicy1/rules/authserverrule1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authorization_server_scope",
        {"auth_server_id": "authserver1", "scope_id": "scope1", "name": "name-value"},
        "/authorizationServers/authserver1/scopes/scope1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_identity_provider",
        {"idp_id": "idp1", "name": "name-value"},
        "/idps/idp1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authenticator",
        {"authenticator_id": "authenticator1", "name": "name-value"},
        "/authenticators/authenticator1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_authenticator_method",
        {
            "authenticator_id": "authenticator1",
            "method_type": "method_type-value",
            "settings": {"k": "v"},
        },
        "/authenticators/authenticator1/methods/method_type-value",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "settings": {"k": "v"}},
    ),
    (
        "okta.update_device_assurance_policy",
        {"device_assurance_id": "deviceassurance1", "name": "name-value"},
        "/device-assurances/deviceassurance1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_behavior_rule",
        {"behavior_id": "behavior1", "name": "name-value"},
        "/behaviors/behavior1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,path,current,body",
    _MERGE_CALLS,
    ids=[c[0] for c in _MERGE_CALLS],
)
def test_merge_calls(capability, params, path, current, body):
    session = fake_session(
        [
            FakeResponse(200, json_body=current),
            FakeResponse(200, json_body={"id": "r1"}),
        ]
    )
    adapter = _adapter_with(session)
    adapter.execute(capability, params, _ssws_creds())
    get, put = session.request.call_args_list
    assert get.args[:2] == ("GET", f"{BASE}{path}")
    assert put.args[:2] == ("PUT", f"{BASE}{path}")
    assert put.kwargs["json"] == body


@pytest.mark.parametrize("capability,params", [(c[0], c[1]) for c in _MERGE_CALLS])
def test_merge_calls_need_a_change(capability, params):
    ids = {k: v for k, v in params.items() if k.endswith("_id") or k == "method_type"}
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, ids, _ssws_creds())
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


ROOT = "https://acme.okta.com"

# (capability, params, response, method, url, query, result_key, result_value)
_URL_CALLS = [
    (
        "okta.replace_api_token",
        {"api_token_id": "apitoken1", "name": "name-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/api-tokens/apitoken1",
        None,
        "api_token",
        {"id": "r1"},
    ),
    (
        "okta.search_applications",
        {},
        (
            200,
            [
                {
                    "id": "r1",
                    "label": "App",
                    "credentials": {"oauthClient": {"client_secret": "LEAK"}},
                }
            ],
        ),
        "GET",
        "/api/v1/apps/search",
        {"limit": "50"},
        "applications",
        [{"id": "r1", "label": "App"}],
    ),
    (
        "okta.list_application_types",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/types",
        None,
        "app_types",
        [{"id": "r1"}],
    ),
    (
        "okta.get_provisioning_connection",
        {"app_id": "app1"},
        (
            200,
            {
                "authScheme": "TOKEN",
                "profile": {"authScheme": "TOKEN", "token": "LEAK"},
            },
        ),
        "GET",
        "/api/v1/apps/app1/connections/default",
        None,
        "connection",
        {"authScheme": "TOKEN", "profile": {"authScheme": "TOKEN"}},
    ),
    (
        "okta.update_provisioning_connection",
        {"app_id": "app1", "profile": {"k": "v"}},
        (
            200,
            {
                "authScheme": "TOKEN",
                "profile": {"authScheme": "TOKEN", "token": "LEAK"},
            },
        ),
        "POST",
        "/api/v1/apps/app1/connections/default",
        None,
        "connection",
        {"authScheme": "TOKEN", "profile": {"authScheme": "TOKEN"}},
    ),
    (
        "okta.get_provisioning_connection_jwks",
        {"app_id": "app1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/connections/default/jwks",
        None,
        "jwks",
        {"id": "r1"},
    ),
    (
        "okta.activate_provisioning_connection",
        {"app_id": "app1"},
        (200, {}),
        "POST",
        "/api/v1/apps/app1/connections/default/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_provisioning_connection",
        {"app_id": "app1"},
        (200, {}),
        "POST",
        "/api/v1/apps/app1/connections/default/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_cross_app_access_connections",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/cwo/connections",
        {"limit": "50"},
        "connections",
        [{"id": "r1"}],
    ),
    (
        "okta.create_cross_app_access_connection",
        {
            "app_id": "app1",
            "requestingAppInstanceId": "requestingAppInstanceId-value",
            "resourceAppInstanceId": "resourceAppInstanceId-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/cwo/connections",
        None,
        "connection",
        {"id": "r1"},
    ),
    (
        "okta.get_cross_app_access_connection",
        {"app_id": "app1", "cwo_connection_id": "cwoconnection1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/cwo/connections/cwoconnection1",
        None,
        "connection",
        {"id": "r1"},
    ),
    (
        "okta.update_cross_app_access_connection",
        {"app_id": "app1", "cwo_connection_id": "cwoconnection1", "status": "ACTIVE"},
        (200, {"id": "r1"}),
        "PATCH",
        "/api/v1/apps/app1/cwo/connections/cwoconnection1",
        None,
        "connection",
        {"id": "r1"},
    ),
    (
        "okta.delete_cross_app_access_connection",
        {"app_id": "app1", "cwo_connection_id": "cwoconnection1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/cwo/connections/cwoconnection1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_application_features",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/features",
        None,
        "features",
        [{"id": "r1"}],
    ),
    (
        "okta.get_application_feature",
        {"app_id": "app1", "feature_name": "x1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/features/x1",
        None,
        "feature",
        {"id": "r1"},
    ),
    (
        "okta.update_application_feature",
        {"app_id": "app1", "feature_name": "x1", "capabilities": {"k": "v"}},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/apps/app1/features/x1",
        None,
        "feature",
        {"id": "r1"},
    ),
    (
        "okta.grant_application_scope",
        {"app_id": "app1", "issuer": "issuer-value", "scopeId": "scopeId-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/grants",
        None,
        "grant",
        {"id": "r1"},
    ),
    (
        "okta.get_application_grant",
        {"app_id": "app1", "app_grant_id": "appgrant1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/grants/appgrant1",
        None,
        "grant",
        {"id": "r1"},
    ),
    (
        "okta.revoke_application_grant",
        {"app_id": "app1", "app_grant_id": "appgrant1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/grants/appgrant1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.patch_application_group",
        {"app_id": "app1", "group_id": "group1", "operations": [{"k": "v"}]},
        (200, {"id": "r1"}),
        "PATCH",
        "/api/v1/apps/app1/groups/group1",
        None,
        "assignment",
        {"id": "r1"},
    ),
    (
        "okta.list_interclient_allowed_apps",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/interclient-allowed-apps",
        {"limit": "50"},
        "apps",
        [{"id": "r1"}],
    ),
    (
        "okta.allow_interclient_app",
        {"app_id": "app1", "id": "id-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/interclient-allowed-apps",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.delete_interclient_allowed_app",
        {"app_id": "app1", "allowed_app_id": "allowedapp1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/interclient-allowed-apps/allowedapp1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_interclient_target_apps",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/interclient-target-apps",
        {"limit": "50"},
        "apps",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_application_policy",
        {"app_id": "app1", "policy_id": "policy1"},
        (204, None),
        "PUT",
        "/api/v1/apps/app1/policies/policy1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.list_application_csrs",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/credentials/csrs",
        None,
        "csrs",
        [{"id": "r1"}],
    ),
    (
        "okta.generate_application_csr",
        {"app_id": "app1", "subject": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/credentials/csrs",
        None,
        "csr",
        {"id": "r1"},
    ),
    (
        "okta.get_application_csr",
        {"app_id": "app1", "app_csr_id": "appcsr1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/credentials/csrs/appcsr1",
        None,
        "csr",
        {"id": "r1"},
    ),
    (
        "okta.revoke_application_csr",
        {"app_id": "app1", "app_csr_id": "appcsr1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/credentials/csrs/appcsr1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_application_keys",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/credentials/keys",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.generate_application_key",
        {"app_id": "app1", "validityYears": 2},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/credentials/keys/generate",
        {"validityYears": "2"},
        "key",
        {"id": "r1"},
    ),
    (
        "okta.get_application_key",
        {"app_id": "app1", "app_key_id": "appkey1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/credentials/keys/appkey1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.clone_application_key",
        {"app_id": "app1", "app_key_id": "appkey1", "targetAid": "targetAid-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/credentials/keys/appkey1/clone",
        {"targetAid": "targetAid-value"},
        "key",
        {"id": "r1"},
    ),
    (
        "okta.list_federated_claims",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/federated-claims",
        None,
        "claims",
        [{"id": "r1"}],
    ),
    (
        "okta.create_federated_claim",
        {"app_id": "app1", "name": "name-value", "expression": "expression-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/federated-claims",
        None,
        "claim",
        {"id": "r1"},
    ),
    (
        "okta.get_federated_claim",
        {"app_id": "app1", "federated_claim_id": "federatedclaim1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/federated-claims/federatedclaim1",
        None,
        "claim",
        {"id": "r1"},
    ),
    (
        "okta.replace_federated_claim",
        {
            "app_id": "app1",
            "federated_claim_id": "federatedclaim1",
            "name": "name-value",
            "expression": "expression-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/apps/app1/federated-claims/federatedclaim1",
        None,
        "claim",
        {"id": "r1"},
    ),
    (
        "okta.delete_federated_claim",
        {"app_id": "app1", "federated_claim_id": "federatedclaim1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/federated-claims/federatedclaim1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_application_jwks",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/credentials/jwks",
        None,
        "keys",
        [{"id": "r1"}],
    ),
    (
        "okta.add_application_jwk",
        {"app_id": "app1", "kty": "RSA"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/credentials/jwks",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.get_application_jwk",
        {"app_id": "app1", "jwk_id": "jwk1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/credentials/jwks/jwk1",
        None,
        "key",
        {"id": "r1"},
    ),
    (
        "okta.delete_application_jwk",
        {"app_id": "app1", "jwk_id": "jwk1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/credentials/jwks/jwk1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_application_jwk",
        {"app_id": "app1", "jwk_id": "jwk1"},
        (200, {}),
        "POST",
        "/api/v1/apps/app1/credentials/jwks/jwk1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_application_jwk",
        {"app_id": "app1", "jwk_id": "jwk1"},
        (200, {}),
        "POST",
        "/api/v1/apps/app1/credentials/jwks/jwk1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_application_client_secrets",
        {"app_id": "app1"},
        (200, [{"id": "r1", "client_secret": "LEAK", "secret_hash": "h"}]),
        "GET",
        "/api/v1/apps/app1/credentials/secrets",
        None,
        "client_secrets",
        [{"id": "r1", "secret_hash": "h"}],
    ),
    (
        "okta.create_application_client_secret",
        {"app_id": "app1"},
        (200, {"id": "r1", "client_secret": "LEAK", "secret_hash": "h"}),
        "POST",
        "/api/v1/apps/app1/credentials/secrets",
        None,
        "client_secret",
        {"id": "r1", "secret_hash": "h"},
    ),
    (
        "okta.get_application_client_secret",
        {"app_id": "app1", "client_secret_id": "clientsecret1"},
        (200, {"id": "r1", "client_secret": "LEAK", "secret_hash": "h"}),
        "GET",
        "/api/v1/apps/app1/credentials/secrets/clientsecret1",
        None,
        "client_secret",
        {"id": "r1", "secret_hash": "h"},
    ),
    (
        "okta.delete_application_client_secret",
        {"app_id": "app1", "client_secret_id": "clientsecret1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/credentials/secrets/clientsecret1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_application_client_secret",
        {"app_id": "app1", "client_secret_id": "clientsecret1"},
        (200, {}),
        "POST",
        "/api/v1/apps/app1/credentials/secrets/clientsecret1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_application_client_secret",
        {"app_id": "app1", "client_secret_id": "clientsecret1"},
        (200, {}),
        "POST",
        "/api/v1/apps/app1/credentials/secrets/clientsecret1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.get_application_token",
        {"app_id": "app1", "app_token_id": "apptoken1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/tokens/apptoken1",
        None,
        "token",
        {"id": "r1"},
    ),
    (
        "okta.revoke_application_token",
        {"app_id": "app1", "app_token_id": "apptoken1"},
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/tokens/apptoken1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_xaa_resource_server",
        {"app_id": "app1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/xaa/resource-server",
        None,
        "resource_server",
        {"id": "r1"},
    ),
    (
        "okta.list_group_push_mappings",
        {"app_id": "app1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/apps/app1/group-push/mappings",
        {"limit": "50"},
        "mappings",
        [{"id": "r1"}],
    ),
    (
        "okta.create_group_push_mapping",
        {"app_id": "app1", "sourceGroupId": "sourceGroupId-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/apps/app1/group-push/mappings",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.get_group_push_mapping",
        {"app_id": "app1", "group_push_mapping_id": "grouppushmapping1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/apps/app1/group-push/mappings/grouppushmapping1",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.update_group_push_mapping",
        {
            "app_id": "app1",
            "group_push_mapping_id": "grouppushmapping1",
            "status": "ACTIVE",
        },
        (200, {"id": "r1"}),
        "PATCH",
        "/api/v1/apps/app1/group-push/mappings/grouppushmapping1",
        None,
        "mapping",
        {"id": "r1"},
    ),
    (
        "okta.delete_group_push_mapping",
        {
            "app_id": "app1",
            "group_push_mapping_id": "grouppushmapping1",
            "deleteTargetGroup": "true",
        },
        (204, None),
        "DELETE",
        "/api/v1/apps/app1/group-push/mappings/grouppushmapping1",
        {"deleteTargetGroup": "true"},
        "deleted",
        True,
    ),
    (
        "okta.get_first_party_app_settings",
        {"first_party_app": "admin-console"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/first-party-app-settings/admin-console",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_first_party_app_settings",
        {
            "first_party_app": "admin-console",
            "sessionIdleTimeoutMinutes": 2,
            "sessionMaxLifetimeMinutes": 2,
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/first-party-app-settings/admin-console",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.list_api_service_integrations",
        {},
        (
            200,
            [
                {
                    "id": "r1",
                    "clientSecret": "LEAK",
                    "client_secret": "LEAK",
                    "type": "t",
                }
            ],
        ),
        "GET",
        "/integrations/api/v1/api-services",
        {"limit": "50"},
        "api_services",
        [{"id": "r1", "type": "t"}],
    ),
    (
        "okta.create_api_service_integration",
        {"type": "type-value", "grantedScopes": ["v1"]},
        (
            200,
            {"id": "r1", "clientSecret": "LEAK", "client_secret": "LEAK", "type": "t"},
        ),
        "POST",
        "/integrations/api/v1/api-services",
        None,
        "api_service",
        {"id": "r1", "type": "t"},
    ),
    (
        "okta.get_api_service_integration",
        {"api_service_id": "apiservice1"},
        (
            200,
            {"id": "r1", "clientSecret": "LEAK", "client_secret": "LEAK", "type": "t"},
        ),
        "GET",
        "/integrations/api/v1/api-services/apiservice1",
        None,
        "api_service",
        {"id": "r1", "type": "t"},
    ),
    (
        "okta.delete_api_service_integration",
        {"api_service_id": "apiservice1"},
        (204, None),
        "DELETE",
        "/integrations/api/v1/api-services/apiservice1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_api_service_integration_secrets",
        {"api_service_id": "apiservice1"},
        (200, [{"id": "r1", "client_secret": "LEAK", "secret_hash": "h"}]),
        "GET",
        "/integrations/api/v1/api-services/apiservice1/credentials/secrets",
        None,
        "client_secrets",
        [{"id": "r1", "secret_hash": "h"}],
    ),
    (
        "okta.create_api_service_integration_secret",
        {"api_service_id": "apiservice1"},
        (200, {"id": "r1", "client_secret": "LEAK", "secret_hash": "h"}),
        "POST",
        "/integrations/api/v1/api-services/apiservice1/credentials/secrets",
        None,
        "client_secret",
        {"id": "r1", "secret_hash": "h"},
    ),
    (
        "okta.delete_api_service_integration_secret",
        {"api_service_id": "apiservice1", "api_service_secret_id": "apiservicesecret1"},
        (204, None),
        "DELETE",
        "/integrations/api/v1/api-services/apiservice1/credentials/secrets/apiservicesecret1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_api_service_integration_secret",
        {"api_service_id": "apiservice1", "api_service_secret_id": "apiservicesecret1"},
        (200, {}),
        "POST",
        "/integrations/api/v1/api-services/apiservice1/credentials/secrets/apiservicesecret1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_api_service_integration_secret",
        {"api_service_id": "apiservice1", "api_service_secret_id": "apiservicesecret1"},
        (200, {}),
        "POST",
        "/integrations/api/v1/api-services/apiservice1/credentials/secrets/apiservicesecret1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_brands",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/brands",
        {"limit": "50"},
        "brands",
        [{"id": "r1"}],
    ),
    (
        "okta.create_brand",
        {"name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/brands",
        None,
        "brand",
        {"id": "r1"},
    ),
    (
        "okta.get_brand",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1",
        None,
        "brand",
        {"id": "r1"},
    ),
    (
        "okta.delete_brand",
        {"brand_id": "brand1"},
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_brand_domains",
        {"brand_id": "brand1"},
        (200, {"domains": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/api/v1/brands/brand1/domains",
        None,
        "domains",
        [{"id": "r1"}],
    ),
    (
        "okta.list_brand_themes",
        {"brand_id": "brand1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/brands/brand1/themes",
        None,
        "themes",
        [{"id": "r1"}],
    ),
    (
        "okta.get_brand_theme",
        {"brand_id": "brand1", "theme_id": "theme1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/themes/theme1",
        None,
        "theme",
        {"id": "r1"},
    ),
    (
        "okta.list_brand_well_known_uris",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/well-known-uris",
        None,
        "well_known_uris",
        {"id": "r1"},
    ),
    (
        "okta.get_brand_well_known_uri",
        {"brand_id": "brand1", "well_known_path": "apple-app-site-association"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/well-known-uris/apple-app-site-association",
        None,
        "well_known_uri",
        {"id": "r1"},
    ),
    (
        "okta.get_brand_well_known_uri_customized",
        {"brand_id": "brand1", "well_known_path": "apple-app-site-association"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/well-known-uris/apple-app-site-association/customized",
        None,
        "well_known_uri",
        {"id": "r1"},
    ),
    (
        "okta.replace_brand_well_known_uri_customized",
        {
            "brand_id": "brand1",
            "well_known_path": "apple-app-site-association",
            "representation": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/well-known-uris/apple-app-site-association/customized",
        None,
        "well_known_uri",
        {"id": "r1"},
    ),
    (
        "okta.get_well_known_apple_app_site_association",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/.well-known/apple-app-site-association",
        None,
        "content",
        {"id": "r1"},
    ),
    (
        "okta.get_well_known_assetlinks",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/.well-known/assetlinks.json",
        None,
        "content",
        {"id": "r1"},
    ),
    (
        "okta.get_well_known_webauthn",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/.well-known/webauthn",
        None,
        "content",
        {"id": "r1"},
    ),
    (
        "okta.get_error_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/error",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.get_customized_error_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/error/customized",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.get_default_error_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/error/default",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.get_preview_error_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/error/preview",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.replace_customized_error_page",
        {"brand_id": "brand1", "pageContent": "pageContent-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/pages/error/customized",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.delete_customized_error_page",
        {"brand_id": "brand1"},
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1/pages/error/customized",
        None,
        "deleted",
        True,
    ),
    (
        "okta.replace_preview_error_page",
        {"brand_id": "brand1", "pageContent": "pageContent-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/pages/error/preview",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.delete_preview_error_page",
        {"brand_id": "brand1"},
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1/pages/error/preview",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_sign_in_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/sign-in",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.get_customized_sign_in_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/sign-in/customized",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.get_default_sign_in_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/sign-in/default",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.get_preview_sign_in_page",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/sign-in/preview",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.replace_customized_sign_in_page",
        {"brand_id": "brand1", "pageContent": "pageContent-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/pages/sign-in/customized",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.delete_customized_sign_in_page",
        {"brand_id": "brand1"},
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1/pages/sign-in/customized",
        None,
        "deleted",
        True,
    ),
    (
        "okta.replace_preview_sign_in_page",
        {"brand_id": "brand1", "pageContent": "pageContent-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/pages/sign-in/preview",
        None,
        "page",
        {"id": "r1"},
    ),
    (
        "okta.delete_preview_sign_in_page",
        {"brand_id": "brand1"},
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1/pages/sign-in/preview",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_sign_in_widget_versions",
        {"brand_id": "brand1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/brands/brand1/pages/sign-in/widget-versions",
        None,
        "versions",
        [{"id": "r1"}],
    ),
    (
        "okta.get_sign_out_page_settings",
        {"brand_id": "brand1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/pages/sign-out/customized",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_sign_out_page_settings",
        {"brand_id": "brand1", "type": "OKTA_DEFAULT"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/pages/sign-out/customized",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.list_email_templates",
        {"brand_id": "brand1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/brands/brand1/templates/email",
        {"limit": "50"},
        "templates",
        [{"id": "r1"}],
    ),
    (
        "okta.get_email_template",
        {"brand_id": "brand1", "template_name": "x1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1",
        None,
        "template",
        {"id": "r1"},
    ),
    (
        "okta.list_email_customizations",
        {"brand_id": "brand1", "template_name": "x1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1/customizations",
        {"limit": "50"},
        "customizations",
        [{"id": "r1"}],
    ),
    (
        "okta.create_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "language": "language-value",
            "subject": "subject-value",
            "body": "body-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/brands/brand1/templates/email/x1/customizations",
        None,
        "customization",
        {"id": "r1"},
    ),
    (
        "okta.delete_email_customizations",
        {"brand_id": "brand1", "template_name": "x1"},
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1/templates/email/x1/customizations",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "customization_id": "customization1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1/customizations/customization1",
        None,
        "customization",
        {"id": "r1"},
    ),
    (
        "okta.replace_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "customization_id": "customization1",
            "language": "language-value",
            "subject": "subject-value",
            "body": "body-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/templates/email/x1/customizations/customization1",
        None,
        "customization",
        {"id": "r1"},
    ),
    (
        "okta.delete_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "customization_id": "customization1",
        },
        (204, None),
        "DELETE",
        "/api/v1/brands/brand1/templates/email/x1/customizations/customization1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.preview_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "customization_id": "customization1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1/customizations/customization1/preview",
        None,
        "preview",
        {"id": "r1"},
    ),
    (
        "okta.get_email_default_content",
        {"brand_id": "brand1", "template_name": "x1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1/default-content",
        None,
        "content",
        {"id": "r1"},
    ),
    (
        "okta.preview_email_default_content",
        {"brand_id": "brand1", "template_name": "x1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1/default-content/preview",
        None,
        "preview",
        {"id": "r1"},
    ),
    (
        "okta.get_email_template_settings",
        {"brand_id": "brand1", "template_name": "x1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/brands/brand1/templates/email/x1/settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_email_template_settings",
        {"brand_id": "brand1", "template_name": "x1", "recipients": "ALL_USERS"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/brands/brand1/templates/email/x1/settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.send_test_email",
        {"brand_id": "brand1", "template_name": "x1"},
        (204, None),
        "POST",
        "/api/v1/brands/brand1/templates/email/x1/test",
        None,
        "http_status",
        204,
    ),
    (
        "okta.list_custom_domains",
        {},
        (200, {"domains": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/api/v1/domains",
        None,
        "domains",
        [{"id": "r1"}],
    ),
    (
        "okta.create_custom_domain",
        {"domain": "domain-value", "certificateSourceType": "OKTA_MANAGED"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/domains",
        None,
        "domain",
        {"id": "r1"},
    ),
    (
        "okta.get_custom_domain",
        {"domain_id": "domain1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/domains/domain1",
        None,
        "domain",
        {"id": "r1"},
    ),
    (
        "okta.replace_custom_domain",
        {"domain_id": "domain1", "brandId": "brandId-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/domains/domain1",
        None,
        "domain",
        {"id": "r1"},
    ),
    (
        "okta.delete_custom_domain",
        {"domain_id": "domain1"},
        (204, None),
        "DELETE",
        "/api/v1/domains/domain1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.upsert_custom_domain_certificate",
        {
            "domain_id": "domain1",
            "type": "PEM",
            "certificate": "certificate-value",
            "certificateChain": "certificateChain-value",
            "privateKey": "privateKey-value",
        },
        (204, None),
        "PUT",
        "/api/v1/domains/domain1/certificate",
        None,
        "http_status",
        204,
    ),
    (
        "okta.verify_custom_domain",
        {"domain_id": "domain1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/domains/domain1/verify",
        None,
        "domain",
        {"id": "r1"},
    ),
    (
        "okta.list_email_domains",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/email-domains",
        None,
        "email_domains",
        [{"id": "r1"}],
    ),
    (
        "okta.create_email_domain",
        {
            "brandId": "brandId-value",
            "domain": "domain-value",
            "displayName": "displayName-value",
            "userName": "userName-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/email-domains",
        None,
        "email_domain",
        {"id": "r1"},
    ),
    (
        "okta.get_email_domain",
        {"email_domain_id": "emaildomain1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/email-domains/emaildomain1",
        None,
        "email_domain",
        {"id": "r1"},
    ),
    (
        "okta.replace_email_domain",
        {
            "email_domain_id": "emaildomain1",
            "displayName": "displayName-value",
            "userName": "userName-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/email-domains/emaildomain1",
        None,
        "email_domain",
        {"id": "r1"},
    ),
    (
        "okta.delete_email_domain",
        {"email_domain_id": "emaildomain1"},
        (204, None),
        "DELETE",
        "/api/v1/email-domains/emaildomain1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.verify_email_domain",
        {"email_domain_id": "emaildomain1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/email-domains/emaildomain1/verify",
        None,
        "email_domain",
        {"id": "r1"},
    ),
    (
        "okta.list_email_servers",
        {},
        (
            200,
            {
                "email-servers": [
                    {
                        "id": "r1",
                        "host": "smtp",
                        "password": "LEAK",
                        "clientSecret": "LEAK",
                    }
                ],
                "_links": {},
            },
        ),
        "GET",
        "/api/v1/email-servers",
        None,
        "email_servers",
        [{"id": "r1", "host": "smtp"}],
    ),
    (
        "okta.create_email_server",
        {
            "alias": "alias-value",
            "host": "host-value",
            "port": 2,
            "username": "username-value",
            "enabled": True,
            "authType": "BASIC_SMTP_AUTH",
        },
        (200, {"id": "r1", "host": "smtp", "password": "LEAK", "clientSecret": "LEAK"}),
        "POST",
        "/api/v1/email-servers",
        None,
        "email_server",
        {"id": "r1", "host": "smtp"},
    ),
    (
        "okta.get_email_server",
        {"email_server_id": "emailserver1"},
        (200, {"id": "r1", "host": "smtp", "password": "LEAK", "clientSecret": "LEAK"}),
        "GET",
        "/api/v1/email-servers/emailserver1",
        None,
        "email_server",
        {"id": "r1", "host": "smtp"},
    ),
    (
        "okta.update_email_server",
        {"email_server_id": "emailserver1", "authType": "BASIC_SMTP_AUTH"},
        (200, {"id": "r1", "host": "smtp", "password": "LEAK", "clientSecret": "LEAK"}),
        "PATCH",
        "/api/v1/email-servers/emailserver1",
        None,
        "email_server",
        {"id": "r1", "host": "smtp"},
    ),
    (
        "okta.delete_email_server",
        {"email_server_id": "emailserver1"},
        (204, None),
        "DELETE",
        "/api/v1/email-servers/emailserver1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.test_email_server",
        {
            "email_server_id": "emailserver1",
            "fromAddress": "fromAddress-value",
            "toAddress": "toAddress-value",
        },
        (204, None),
        "POST",
        "/api/v1/email-servers/emailserver1/test",
        None,
        "http_status",
        204,
    ),
    (
        "okta.remove_email_bounces",
        {"emailAddresses": ["v1"]},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/email/bounces/remove-list",
        None,
        "result",
        {"id": "r1"},
    ),
    (
        "okta.list_sms_templates",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/templates/sms",
        None,
        "templates",
        [{"id": "r1"}],
    ),
    (
        "okta.create_sms_template",
        {"name": "name-value", "type": "SMS_VERIFY_CODE", "template": "template-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/templates/sms",
        None,
        "template",
        {"id": "r1"},
    ),
    (
        "okta.get_sms_template",
        {"sms_template_id": "smstemplate1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/templates/sms/smstemplate1",
        None,
        "template",
        {"id": "r1"},
    ),
    (
        "okta.update_sms_template",
        {"sms_template_id": "smstemplate1", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/templates/sms/smstemplate1",
        None,
        "template",
        {"id": "r1"},
    ),
    (
        "okta.replace_sms_template",
        {
            "sms_template_id": "smstemplate1",
            "name": "name-value",
            "type": "SMS_VERIFY_CODE",
            "template": "template-value",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/templates/sms/smstemplate1",
        None,
        "template",
        {"id": "r1"},
    ),
    (
        "okta.delete_sms_template",
        {"sms_template_id": "smstemplate1"},
        (204, None),
        "DELETE",
        "/api/v1/templates/sms/smstemplate1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_org_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org",
        None,
        "org",
        {"id": "r1"},
    ),
    (
        "okta.update_org_settings",
        {"companyName": "companyName-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org",
        None,
        "org",
        {"id": "r1"},
    ),
    (
        "okta.replace_org_settings",
        {"companyName": "companyName-value", "website": "website-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/org",
        None,
        "org",
        {"id": "r1"},
    ),
    (
        "okta.get_org_metadata",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/.well-known/okta-organization",
        None,
        "metadata",
        {"id": "r1"},
    ),
    (
        "okta.list_org_contact_types",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/org/contacts",
        None,
        "contacts",
        [{"id": "r1"}],
    ),
    (
        "okta.get_org_contact",
        {"contact_type": "BILLING"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/contacts/BILLING",
        None,
        "contact",
        {"id": "r1"},
    ),
    (
        "okta.replace_org_contact",
        {"contact_type": "BILLING", "userId": "userId-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/org/contacts/BILLING",
        None,
        "contact",
        {"id": "r1"},
    ),
    (
        "okta.get_org_preferences",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/preferences",
        None,
        "preferences",
        {"id": "r1"},
    ),
    (
        "okta.hide_end_user_footer",
        {},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/preferences/hideEndUserFooter",
        None,
        "preferences",
        {"id": "r1"},
    ),
    (
        "okta.show_end_user_footer",
        {},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/preferences/showEndUserFooter",
        None,
        "preferences",
        {"id": "r1"},
    ),
    (
        "okta.get_okta_communication_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/privacy/oktaCommunication",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.opt_in_okta_communication",
        {},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/privacy/oktaCommunication/optIn",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.opt_out_okta_communication",
        {},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/privacy/oktaCommunication/optOut",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.get_okta_support_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/privacy/oktaSupport",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.list_okta_support_cases",
        {},
        (200, {"supportCases": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/api/v1/org/privacy/oktaSupport/cases",
        None,
        "cases",
        [{"id": "r1"}],
    ),
    (
        "okta.update_okta_support_case",
        {"case_number": "case_number-value", "impersonation": {"k": "v"}},
        (200, {"id": "r1"}),
        "PATCH",
        "/api/v1/org/privacy/oktaSupport/cases/case_number-value",
        None,
        "case",
        {"id": "r1"},
    ),
    (
        "okta.get_aerial_consent",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/privacy/aerial",
        None,
        "consent",
        {"id": "r1"},
    ),
    (
        "okta.grant_aerial_consent",
        {"accountId": "accountId-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/privacy/aerial/grant",
        None,
        "consent",
        {"id": "r1"},
    ),
    (
        "okta.revoke_aerial_consent",
        {"accountId": "accountId-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/privacy/aerial/revoke",
        None,
        "consent",
        {"id": "r1"},
    ),
    (
        "okta.get_third_party_admin_setting",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/orgSettings/thirdPartyAdminSetting",
        None,
        "setting",
        {"id": "r1"},
    ),
    (
        "okta.update_third_party_admin_setting",
        {"thirdPartyAdmin": True},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/orgSettings/thirdPartyAdminSetting",
        None,
        "setting",
        {"id": "r1"},
    ),
    (
        "okta.get_auto_assign_admin_app_setting",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/settings/autoAssignAdminAppSetting",
        None,
        "setting",
        {"id": "r1"},
    ),
    (
        "okta.update_auto_assign_admin_app_setting",
        {"autoAssignAdminAppSetting": True},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/org/settings/autoAssignAdminAppSetting",
        None,
        "setting",
        {"id": "r1"},
    ),
    (
        "okta.get_client_privileges_setting",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/settings/clientPrivilegesSetting",
        None,
        "setting",
        {"id": "r1"},
    ),
    (
        "okta.replace_client_privileges_setting",
        {"clientPrivilegesSetting": True},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/org/settings/clientPrivilegesSetting",
        None,
        "setting",
        {"id": "r1"},
    ),
    (
        "okta.get_authenticator_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/attack-protection/api/v1/authenticator-settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_authenticator_settings",
        {"verifyKnowledgeSecondWhen2faRequired": True},
        (200, {"id": "r1"}),
        "PUT",
        "/attack-protection/api/v1/authenticator-settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.get_user_lockout_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/attack-protection/api/v1/user-lockout-settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_user_lockout_settings",
        {"preventBruteForceLockoutFromUnknownDevices": True},
        (200, {"id": "r1"}),
        "PUT",
        "/attack-protection/api/v1/user-lockout-settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.get_bot_protection_configuration",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/bot-protection/configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
    (
        "okta.update_bot_protection_configuration",
        {"mode": "DISABLED", "level": "ANY"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/bot-protection/configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
    (
        "okta.get_breached_credential_protection",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/breached-credential-protection/configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
    (
        "okta.replace_breached_credential_protection",
        {"detectionMethod": "STANDARD"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/breached-credential-protection/configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
    (
        "okta.list_captchas",
        {},
        (200, [{"id": "r1", "siteKey": "pub", "secretKey": "LEAK"}]),
        "GET",
        "/api/v1/captchas",
        None,
        "captchas",
        [{"id": "r1", "siteKey": "pub"}],
    ),
    (
        "okta.create_captcha",
        {
            "name": "name-value",
            "type": "HCAPTCHA",
            "siteKey": "siteKey-value",
            "secretKey": "secretKey-value",
        },
        (200, {"id": "r1", "siteKey": "pub", "secretKey": "LEAK"}),
        "POST",
        "/api/v1/captchas",
        None,
        "captcha",
        {"id": "r1", "siteKey": "pub"},
    ),
    (
        "okta.get_captcha",
        {"captcha_id": "captcha1"},
        (200, {"id": "r1", "siteKey": "pub", "secretKey": "LEAK"}),
        "GET",
        "/api/v1/captchas/captcha1",
        None,
        "captcha",
        {"id": "r1", "siteKey": "pub"},
    ),
    (
        "okta.update_captcha",
        {"captcha_id": "captcha1", "name": "name-value"},
        (200, {"id": "r1", "siteKey": "pub", "secretKey": "LEAK"}),
        "POST",
        "/api/v1/captchas/captcha1",
        None,
        "captcha",
        {"id": "r1", "siteKey": "pub"},
    ),
    (
        "okta.replace_captcha",
        {
            "captcha_id": "captcha1",
            "name": "name-value",
            "type": "HCAPTCHA",
            "siteKey": "siteKey-value",
            "secretKey": "secretKey-value",
        },
        (200, {"id": "r1", "siteKey": "pub", "secretKey": "LEAK"}),
        "PUT",
        "/api/v1/captchas/captcha1",
        None,
        "captcha",
        {"id": "r1", "siteKey": "pub"},
    ),
    (
        "okta.delete_captcha",
        {"captcha_id": "captcha1"},
        (204, None),
        "DELETE",
        "/api/v1/captchas/captcha1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_org_captcha_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/captcha",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_org_captcha_settings",
        {"captchaId": "captchaId-value", "enabledPages": ["v1"]},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/org/captcha",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.delete_org_captcha_settings",
        {},
        (204, None),
        "DELETE",
        "/api/v1/org/captcha",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_rate_limit_admin_notifications",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/rate-limit-settings/admin-notifications",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_rate_limit_admin_notifications",
        {"notificationsEnabled": True},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/rate-limit-settings/admin-notifications",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.get_per_client_rate_limit_settings",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/rate-limit-settings/per-client",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_per_client_rate_limit_settings",
        {"defaultMode": "ENFORCE"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/rate-limit-settings/per-client",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.get_rate_limit_warning_threshold",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/rate-limit-settings/warning-threshold",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.replace_rate_limit_warning_threshold",
        {"warningThreshold": 2},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/rate-limit-settings/warning-threshold",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.list_principal_rate_limits",
        {"filter": "filter-value"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/principal-rate-limits",
        {"limit": "50", "filter": "filter-value"},
        "rate_limits",
        [{"id": "r1"}],
    ),
    (
        "okta.create_principal_rate_limit",
        {"principalId": "principalId-value", "principalType": "SSWS_TOKEN"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/principal-rate-limits",
        None,
        "rate_limit",
        {"id": "r1"},
    ),
    (
        "okta.get_principal_rate_limit",
        {"principal_rate_limit_id": "principalratelimit1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/principal-rate-limits/principalratelimit1",
        None,
        "rate_limit",
        {"id": "r1"},
    ),
    (
        "okta.replace_principal_rate_limit",
        {
            "principal_rate_limit_id": "principalratelimit1",
            "principalId": "principalId-value",
            "principalType": "SSWS_TOKEN",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/principal-rate-limits/principalratelimit1",
        None,
        "rate_limit",
        {"id": "r1"},
    ),
    (
        "okta.list_policy_branches",
        {"policy_id": "policy1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/policies/policy1/branches",
        None,
        "branches",
        [{"id": "r1"}],
    ),
    (
        "okta.create_policy_branch",
        {"policy_id": "policy1", "name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/policies/policy1/branches",
        None,
        "branch",
        {"id": "r1"},
    ),
    (
        "okta.get_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/policies/policy1/branches/branch1",
        None,
        "branch",
        {"id": "r1"},
    ),
    (
        "okta.replace_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1", "name": "name-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/policies/policy1/branches/branch1",
        None,
        "branch",
        {"id": "r1"},
    ),
    (
        "okta.delete_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1"},
        (204, None),
        "DELETE",
        "/api/v1/policies/policy1/branches/branch1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.promote_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/policies/policy1/branches/branch1/lifecycle/promote",
        None,
        "branch",
        {"id": "r1"},
    ),
    (
        "okta.preview_policy_branch_promotion",
        {"policy_id": "policy1", "branch_id": "branch1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/policies/policy1/branches/branch1/lifecycle/promote/preview",
        None,
        "preview",
        {"id": "r1"},
    ),
    (
        "okta.stage_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/policies/policy1/branches/branch1/lifecycle/stage",
        None,
        "branch",
        {"id": "r1"},
    ),
    (
        "okta.list_policy_branch_rules",
        {"policy_id": "policy1", "branch_id": "branch1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/policies/policy1/branches/branch1/rules",
        None,
        "rules",
        [{"id": "r1"}],
    ),
    (
        "okta.create_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "name": "name-value",
            "type": "ACCESS_POLICY",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/policies/policy1/branches/branch1/rules",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.get_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "branch_rule_id": "branchrule1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/policies/policy1/branches/branch1/rules/branchrule1",
        None,
        "rule",
        {"id": "r1"},
    ),
    (
        "okta.delete_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "branch_rule_id": "branchrule1",
        },
        (204, None),
        "DELETE",
        "/api/v1/policies/policy1/branches/branch1/rules/branchrule1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "branch_rule_id": "branchrule1",
        },
        (200, {}),
        "POST",
        "/api/v1/policies/policy1/branches/branch1/rules/branchrule1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "branch_rule_id": "branchrule1",
        },
        (200, {}),
        "POST",
        "/api/v1/policies/policy1/branches/branch1/rules/branchrule1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.list_policy_history",
        {"policy_id": "policy1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/policies/policy1/history",
        None,
        "history",
        [{"id": "r1"}],
    ),
    (
        "okta.get_policy_history_entry",
        {"policy_id": "policy1", "history_branch_id": "historybranch1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/policies/policy1/history/historybranch1",
        None,
        "entry",
        {"id": "r1"},
    ),
    (
        "okta.rollback_policy",
        {"policy_id": "policy1", "history_branch_id": "historybranch1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/policies/policy1/history/historybranch1/lifecycle/rollback",
        None,
        "branch",
        {"id": "r1"},
    ),
    (
        "okta.list_policy_history_rules",
        {"policy_id": "policy1", "history_branch_id": "historybranch1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/policies/policy1/history/historybranch1/rules",
        None,
        "rules",
        [{"id": "r1"}],
    ),
    (
        "okta.list_authenticator_groups",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/authenticator-groups",
        None,
        "authenticator_groups",
        [{"id": "r1"}],
    ),
    (
        "okta.create_authenticator_group",
        {"name": "name-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/authenticator-groups",
        None,
        "authenticator_group",
        {"id": "r1"},
    ),
    (
        "okta.get_authenticator_group",
        {"authenticator_group_id": "authenticatorgroup1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/authenticator-groups/authenticatorgroup1",
        None,
        "authenticator_group",
        {"id": "r1"},
    ),
    (
        "okta.replace_authenticator_group",
        {"authenticator_group_id": "authenticatorgroup1", "name": "name-value"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/authenticator-groups/authenticatorgroup1",
        None,
        "authenticator_group",
        {"id": "r1"},
    ),
    (
        "okta.delete_authenticator_group",
        {"authenticator_group_id": "authenticatorgroup1"},
        (204, None),
        "DELETE",
        "/api/v1/authenticator-groups/authenticatorgroup1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_users_with_roles",
        {},
        (200, {"value": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/api/v1/iam/assignees/users",
        None,
        "users",
        [{"id": "r1"}],
    ),
    (
        "okta.get_user_role_governance",
        {"user_id": "user1", "role_assignment_id": "roleassignment1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/roles/roleassignment1/governance",
        None,
        "governance",
        {"id": "r1"},
    ),
    (
        "okta.get_user_role_governance_grant",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "governance_grant_id": "governancegrant1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/roles/roleassignment1/governance/governancegrant1",
        None,
        "grant",
        {"id": "r1"},
    ),
    (
        "okta.list_user_role_governance_grant_resources",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "governance_grant_id": "governancegrant1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/roles/roleassignment1/governance/governancegrant1/resources",
        None,
        "resources",
        {"id": "r1"},
    ),
    (
        "okta.get_group_role",
        {"group_id": "group1", "role_assignment_id": "roleassignment1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/groups/group1/roles/roleassignment1",
        None,
        "role",
        {"id": "r1"},
    ),
    (
        "okta.list_client_roles",
        {"oauth_client_id": "oauthclient1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/oauth2/v1/clients/oauthclient1/roles",
        None,
        "roles",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_client_role",
        {"oauth_client_id": "oauthclient1", "type": "type-value"},
        (200, {"id": "r1"}),
        "POST",
        "/oauth2/v1/clients/oauthclient1/roles",
        None,
        "role",
        {"id": "r1"},
    ),
    (
        "okta.get_client_role",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1",
        None,
        "role",
        {"id": "r1"},
    ),
    (
        "okta.unassign_client_role",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
        },
        (204, None),
        "DELETE",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_user_role_app_targets",
        {"user_id": "user1", "role_assignment_id": "roleassignment1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/users/user1/roles/roleassignment1/targets/catalog/apps",
        {"limit": "50"},
        "apps",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_all_apps_to_user_role",
        {"user_id": "user1", "role_assignment_id": "roleassignment1"},
        (204, None),
        "PUT",
        "/api/v1/users/user1/roles/roleassignment1/targets/catalog/apps",
        None,
        "http_status",
        204,
    ),
    (
        "okta.assign_user_role_app_target",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
        },
        (204, None),
        "PUT",
        "/api/v1/users/user1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_user_role_app_target",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
        },
        (204, None),
        "DELETE",
        "/api/v1/users/user1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value",
        None,
        "deleted",
        True,
    ),
    (
        "okta.assign_user_role_app_instance_target",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
            "app_id": "app1",
        },
        (204, None),
        "PUT",
        "/api/v1/users/user1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value/app1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_user_role_app_instance_target",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
            "app_id": "app1",
        },
        (204, None),
        "DELETE",
        "/api/v1/users/user1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value/app1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_user_role_group_targets",
        {"user_id": "user1", "role_assignment_id": "roleassignment1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/users/user1/roles/roleassignment1/targets/groups",
        {"limit": "50"},
        "groups",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_user_role_group_target",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "target_group_id": "targetgroup1",
        },
        (204, None),
        "PUT",
        "/api/v1/users/user1/roles/roleassignment1/targets/groups/targetgroup1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_user_role_group_target",
        {
            "user_id": "user1",
            "role_assignment_id": "roleassignment1",
            "target_group_id": "targetgroup1",
        },
        (204, None),
        "DELETE",
        "/api/v1/users/user1/roles/roleassignment1/targets/groups/targetgroup1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_group_role_app_targets",
        {"group_id": "group1", "role_assignment_id": "roleassignment1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/groups/group1/roles/roleassignment1/targets/catalog/apps",
        {"limit": "50"},
        "apps",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_group_role_app_target",
        {
            "group_id": "group1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
        },
        (204, None),
        "PUT",
        "/api/v1/groups/group1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_group_role_app_target",
        {
            "group_id": "group1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
        },
        (204, None),
        "DELETE",
        "/api/v1/groups/group1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value",
        None,
        "deleted",
        True,
    ),
    (
        "okta.assign_group_role_app_instance_target",
        {
            "group_id": "group1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
            "app_id": "app1",
        },
        (204, None),
        "PUT",
        "/api/v1/groups/group1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value/app1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_group_role_app_instance_target",
        {
            "group_id": "group1",
            "role_assignment_id": "roleassignment1",
            "catalog_app_name": "catalog_app_name-value",
            "app_id": "app1",
        },
        (204, None),
        "DELETE",
        "/api/v1/groups/group1/roles/roleassignment1/targets/catalog/apps/catalog_app_name-value/app1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_group_role_group_targets",
        {"group_id": "group1", "role_assignment_id": "roleassignment1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/groups/group1/roles/roleassignment1/targets/groups",
        {"limit": "50"},
        "groups",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_group_role_group_target",
        {
            "group_id": "group1",
            "role_assignment_id": "roleassignment1",
            "target_group_id": "targetgroup1",
        },
        (204, None),
        "PUT",
        "/api/v1/groups/group1/roles/roleassignment1/targets/groups/targetgroup1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_group_role_group_target",
        {
            "group_id": "group1",
            "role_assignment_id": "roleassignment1",
            "target_group_id": "targetgroup1",
        },
        (204, None),
        "DELETE",
        "/api/v1/groups/group1/roles/roleassignment1/targets/groups/targetgroup1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_client_role_app_targets",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
        },
        (200, [{"id": "r1"}]),
        "GET",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/catalog/apps",
        {"limit": "50"},
        "apps",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_client_role_app_target",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
            "catalog_app_name": "catalog_app_name-value",
        },
        (204, None),
        "PUT",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/catalog/apps/catalog_app_name-value",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_client_role_app_target",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
            "catalog_app_name": "catalog_app_name-value",
        },
        (204, None),
        "DELETE",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/catalog/apps/catalog_app_name-value",
        None,
        "deleted",
        True,
    ),
    (
        "okta.assign_client_role_app_instance_target",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
            "catalog_app_name": "catalog_app_name-value",
            "app_id": "app1",
        },
        (204, None),
        "PUT",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/catalog/apps/catalog_app_name-value/app1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_client_role_app_instance_target",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
            "catalog_app_name": "catalog_app_name-value",
            "app_id": "app1",
        },
        (204, None),
        "DELETE",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/catalog/apps/catalog_app_name-value/app1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_client_role_group_targets",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
        },
        (200, [{"id": "r1"}]),
        "GET",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/groups",
        {"limit": "50"},
        "groups",
        [{"id": "r1"}],
    ),
    (
        "okta.assign_client_role_group_target",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
            "target_group_id": "targetgroup1",
        },
        (204, None),
        "PUT",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/groups/targetgroup1",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unassign_client_role_group_target",
        {
            "oauth_client_id": "oauthclient1",
            "client_role_assignment_id": "clientroleassignment1",
            "target_group_id": "targetgroup1",
        },
        (204, None),
        "DELETE",
        "/oauth2/v1/clients/oauthclient1/roles/clientroleassignment1/targets/groups/targetgroup1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_user_role_targets",
        {"user_id": "user1", "role_ref": "role_ref-value"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/users/user1/roles/role_ref-value/targets",
        {"limit": "50"},
        "targets",
        [{"id": "r1"}],
    ),
    (
        "okta.list_role_subscriptions",
        {"role_ref": "role_ref-value"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/roles/role_ref-value/subscriptions",
        None,
        "subscriptions",
        [{"id": "r1"}],
    ),
    (
        "okta.get_role_subscription",
        {"role_ref": "role_ref-value", "notification_type": "notification_type-value"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/roles/role_ref-value/subscriptions/notification_type-value",
        None,
        "subscription",
        {"id": "r1"},
    ),
    (
        "okta.subscribe_role_notification",
        {"role_ref": "role_ref-value", "notification_type": "notification_type-value"},
        (204, None),
        "POST",
        "/api/v1/roles/role_ref-value/subscriptions/notification_type-value/subscribe",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unsubscribe_role_notification",
        {"role_ref": "role_ref-value", "notification_type": "notification_type-value"},
        (204, None),
        "POST",
        "/api/v1/roles/role_ref-value/subscriptions/notification_type-value/unsubscribe",
        None,
        "http_status",
        204,
    ),
    (
        "okta.list_user_subscriptions",
        {"user_id": "user1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/users/user1/subscriptions",
        None,
        "subscriptions",
        [{"id": "r1"}],
    ),
    (
        "okta.get_user_subscription",
        {"user_id": "user1", "notification_type": "notification_type-value"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/subscriptions/notification_type-value",
        None,
        "subscription",
        {"id": "r1"},
    ),
    (
        "okta.subscribe_user_notification",
        {"user_id": "user1", "notification_type": "notification_type-value"},
        (204, None),
        "POST",
        "/api/v1/users/user1/subscriptions/notification_type-value/subscribe",
        None,
        "http_status",
        204,
    ),
    (
        "okta.unsubscribe_user_notification",
        {"user_id": "user1", "notification_type": "notification_type-value"},
        (204, None),
        "POST",
        "/api/v1/users/user1/subscriptions/notification_type-value/unsubscribe",
        None,
        "http_status",
        204,
    ),
    (
        "okta.replace_user",
        {"user_id": "user1", "profile": {"k": "v"}},
        (
            200,
            {
                "id": "r1",
                "profile": {"login": "a"},
                "credentials": {"password": "LEAK"},
            },
        ),
        "PUT",
        "/api/v1/users/user1",
        None,
        "user",
        {"id": "r1", "profile": {"login": "a"}},
    ),
    (
        "okta.clear_user_chrome_data",
        {"user_id": "user1"},
        (204, None),
        "POST",
        "/api/v1/users/user1/clear-chrome-data",
        None,
        "http_status",
        204,
    ),
    (
        "okta.list_user_group_rules",
        {"group_id": "group1", "user_id": "user1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/groups/group1/users/user1/group-rules",
        None,
        "rules",
        [{"id": "r1"}],
    ),
    (
        "okta.list_user_authenticator_enrollments",
        {"user_id": "user1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/authenticator-enrollments",
        None,
        "enrollments",
        {"id": "r1"},
    ),
    (
        "okta.enroll_user_phone_authenticator",
        {
            "user_id": "user1",
            "authenticatorId": "authenticatorId-value",
            "profile": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/users/user1/authenticator-enrollments/phone",
        None,
        "enrollment",
        {"id": "r1"},
    ),
    (
        "okta.get_user_authenticator_enrollment",
        {"user_id": "user1", "enrollment_id": "enrollment1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/authenticator-enrollments/enrollment1",
        None,
        "enrollment",
        {"id": "r1"},
    ),
    (
        "okta.delete_user_authenticator_enrollment",
        {"user_id": "user1", "enrollment_id": "enrollment1"},
        (204, None),
        "DELETE",
        "/api/v1/users/user1/authenticator-enrollments/enrollment1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_user_classification",
        {"user_id": "user1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/classification",
        None,
        "classification",
        {"id": "r1"},
    ),
    (
        "okta.replace_user_classification",
        {"user_id": "user1", "type": "STANDARD"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/users/user1/classification",
        None,
        "classification",
        {"id": "r1"},
    ),
    (
        "okta.get_user_risk",
        {"user_id": "user1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/risk",
        None,
        "risk",
        {"id": "r1"},
    ),
    (
        "okta.upsert_user_risk",
        {"user_id": "user1", "riskLevel": "LOW"},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/users/user1/risk",
        None,
        "risk",
        {"id": "r1"},
    ),
    (
        "okta.get_user_client_token",
        {"user_id": "user1", "client_id": "client1", "token_id": "token1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/clients/client1/tokens/token1",
        None,
        "token",
        {"id": "r1"},
    ),
    (
        "okta.enroll_user_factor",
        {"user_id": "user1", "factorType": "sms", "provider": "provider-value"},
        (
            200,
            {
                "id": "r1",
                "profile": {"credentialId": "c", "sharedSecret": "LEAK"},
                "_embedded": {
                    "activation": {
                        "timeStep": 30,
                        "sharedSecret": "LEAK",
                        "_links": {"qrcode": {"href": "LEAK"}},
                    }
                },
            },
        ),
        "POST",
        "/api/v1/users/user1/factors",
        None,
        "factor",
        {
            "id": "r1",
            "profile": {"credentialId": "c"},
            "_embedded": {"activation": {"timeStep": 30, "_links": {}}},
        },
    ),
    (
        "okta.list_user_security_questions",
        {"user_id": "user1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/users/user1/factors/questions",
        None,
        "questions",
        [{"id": "r1"}],
    ),
    (
        "okta.activate_user_factor",
        {"user_id": "user1", "factor_id": "factor1"},
        (
            200,
            {
                "id": "r1",
                "profile": {"credentialId": "c", "sharedSecret": "LEAK"},
                "_embedded": {
                    "activation": {
                        "timeStep": 30,
                        "sharedSecret": "LEAK",
                        "_links": {"qrcode": {"href": "LEAK"}},
                    }
                },
            },
        ),
        "POST",
        "/api/v1/users/user1/factors/factor1/lifecycle/activate",
        None,
        "factor",
        {
            "id": "r1",
            "profile": {"credentialId": "c"},
            "_embedded": {"activation": {"timeStep": 30, "_links": {}}},
        },
    ),
    (
        "okta.resend_user_factor_enrollment",
        {"user_id": "user1", "factor_id": "factor1", "factorType": "sms"},
        (
            200,
            {
                "id": "r1",
                "profile": {"credentialId": "c", "sharedSecret": "LEAK"},
                "_embedded": {
                    "activation": {
                        "timeStep": 30,
                        "sharedSecret": "LEAK",
                        "_links": {"qrcode": {"href": "LEAK"}},
                    }
                },
            },
        ),
        "POST",
        "/api/v1/users/user1/factors/factor1/resend",
        None,
        "factor",
        {
            "id": "r1",
            "profile": {"credentialId": "c"},
            "_embedded": {"activation": {"timeStep": 30, "_links": {}}},
        },
    ),
    (
        "okta.get_user_factor_transaction",
        {"user_id": "user1", "factor_id": "factor1", "transaction_id": "transaction1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/users/user1/factors/factor1/transactions/transaction1",
        None,
        "transaction",
        {"id": "r1"},
    ),
    (
        "okta.verify_user_factor",
        {"user_id": "user1", "factor_id": "factor1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/users/user1/factors/factor1/verify",
        None,
        "verification",
        {"id": "r1"},
    ),
    (
        "okta.list_yubikey_tokens",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/org/factors/yubikey_token/tokens",
        {"limit": "50"},
        "tokens",
        [{"id": "r1"}],
    ),
    (
        "okta.get_yubikey_token",
        {"yubikey_token_id": "yubikeytoken1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/org/factors/yubikey_token/tokens/yubikeytoken1",
        None,
        "token",
        {"id": "r1"},
    ),
    (
        "okta.list_webauthn_preregistrations",
        {"user_id": "user1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/webauthn-registration/api/v1/users/user1/enrollments",
        None,
        "enrollments",
        [{"id": "r1"}],
    ),
    (
        "okta.delete_webauthn_preregistration",
        {"user_id": "user1", "webauthn_enrollment_id": "webauthnenrollment1"},
        (204, None),
        "DELETE",
        "/webauthn-registration/api/v1/users/user1/enrollments/webauthnenrollment1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.mark_webauthn_preregistration_error",
        {"user_id": "user1", "webauthn_enrollment_id": "webauthnenrollment1"},
        (204, None),
        "POST",
        "/webauthn-registration/api/v1/users/user1/enrollments/webauthnenrollment1/mark-error",
        None,
        "http_status",
        204,
    ),
    (
        "okta.initiate_webauthn_fulfillment",
        {"userId": "userId-value", "fulfillmentProvider": "yubico"},
        (200, {"id": "r1"}),
        "POST",
        "/webauthn-registration/api/v1/initiate-fulfillment-request",
        None,
        "result",
        {"id": "r1"},
    ),
    (
        "okta.enroll_webauthn_preregistration",
        {"userId": "userId-value", "fulfillmentProvider": "yubico"},
        (200, {"id": "r1"}),
        "POST",
        "/webauthn-registration/api/v1/enroll",
        None,
        "enrollment",
        {"id": "r1"},
    ),
    (
        "okta.activate_webauthn_preregistration",
        {"userId": "userId-value", "fulfillmentProvider": "yubico"},
        (200, {"id": "r1"}),
        "POST",
        "/webauthn-registration/api/v1/activate",
        None,
        "enrollment",
        {"id": "r1"},
    ),
    (
        "okta.send_webauthn_preregistration_pin",
        {
            "userId": "userId-value",
            "authenticatorEnrollmentId": "authenticatorEnrollmentId-value",
            "fulfillmentProvider": "yubico",
        },
        (200, {"id": "r1"}),
        "POST",
        "/webauthn-registration/api/v1/send-pin",
        None,
        "result",
        {"id": "r1"},
    ),
    (
        "okta.list_device_authenticator_enrollments",
        {"device_id": "device1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/devices/device1/authenticator-enrollments",
        None,
        "enrollments",
        [{"id": "r1"}],
    ),
    (
        "okta.get_device_capabilities",
        {"device_id": "device1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/devices/device1/capabilities",
        None,
        "capabilities",
        {"id": "r1"},
    ),
    (
        "okta.list_device_sessions",
        {"device_id": "device1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/devices/device1/device-sessions",
        None,
        "sessions",
        [{"id": "r1"}],
    ),
    (
        "okta.list_device_os_accounts",
        {"device_id": "device1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/devices/device1/os-accounts",
        None,
        "os_accounts",
        [{"id": "r1"}],
    ),
    (
        "okta.get_device_os_account",
        {"device_id": "device1", "os_account_id": "osaccount1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/devices/device1/os-accounts/osaccount1",
        None,
        "os_account",
        {"id": "r1"},
    ),
    (
        "okta.get_device_os_account_capabilities",
        {"device_id": "device1", "os_account_id": "osaccount1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/devices/device1/os-accounts/osaccount1/capabilities",
        None,
        "capabilities",
        {"id": "r1"},
    ),
    (
        "okta.list_device_posture_checks",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/device-posture-checks",
        None,
        "posture_checks",
        [{"id": "r1"}],
    ),
    (
        "okta.list_default_device_posture_checks",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/device-posture-checks/default",
        None,
        "posture_checks",
        [{"id": "r1"}],
    ),
    (
        "okta.create_device_posture_check",
        {
            "name": "name-value",
            "platform": "MACOS",
            "query": "query-value",
            "variableName": "variableName-value",
            "mappingType": "CHECKBOX",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/device-posture-checks",
        None,
        "posture_check",
        {"id": "r1"},
    ),
    (
        "okta.get_device_posture_check",
        {"posture_check_id": "posturecheck1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/device-posture-checks/posturecheck1",
        None,
        "posture_check",
        {"id": "r1"},
    ),
    (
        "okta.replace_device_posture_check",
        {
            "posture_check_id": "posturecheck1",
            "name": "name-value",
            "platform": "MACOS",
            "query": "query-value",
            "variableName": "variableName-value",
            "mappingType": "CHECKBOX",
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/device-posture-checks/posturecheck1",
        None,
        "posture_check",
        {"id": "r1"},
    ),
    (
        "okta.delete_device_posture_check",
        {"posture_check_id": "posturecheck1"},
        (204, None),
        "DELETE",
        "/api/v1/device-posture-checks/posturecheck1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_proximity_provider_types",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/proximity-providers",
        None,
        "providers",
        [{"id": "r1"}],
    ),
    (
        "okta.get_proximity_provider",
        {"proximity_provider_type": "proximity_provider_type-value"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/proximity-providers/proximity_provider_type-value",
        None,
        "provider",
        {"id": "r1"},
    ),
    (
        "okta.list_push_providers",
        {},
        (
            200,
            [
                {
                    "id": "r1",
                    "configuration": {
                        "keyId": "k",
                        "tokenSigningKey": "LEAK",
                        "serviceAccountJson": {"private_key": "LEAK"},
                    },
                }
            ],
        ),
        "GET",
        "/api/v1/push-providers",
        None,
        "push_providers",
        [{"id": "r1", "configuration": {"keyId": "k"}}],
    ),
    (
        "okta.create_push_provider",
        {"name": "name-value", "providerType": "APNS", "configuration": {"k": "v"}},
        (
            200,
            {
                "id": "r1",
                "configuration": {
                    "keyId": "k",
                    "tokenSigningKey": "LEAK",
                    "serviceAccountJson": {"private_key": "LEAK"},
                },
            },
        ),
        "POST",
        "/api/v1/push-providers",
        None,
        "push_provider",
        {"id": "r1", "configuration": {"keyId": "k"}},
    ),
    (
        "okta.get_push_provider",
        {"push_provider_id": "pushprovider1"},
        (
            200,
            {
                "id": "r1",
                "configuration": {
                    "keyId": "k",
                    "tokenSigningKey": "LEAK",
                    "serviceAccountJson": {"private_key": "LEAK"},
                },
            },
        ),
        "GET",
        "/api/v1/push-providers/pushprovider1",
        None,
        "push_provider",
        {"id": "r1", "configuration": {"keyId": "k"}},
    ),
    (
        "okta.replace_push_provider",
        {
            "push_provider_id": "pushprovider1",
            "name": "name-value",
            "providerType": "APNS",
        },
        (
            200,
            {
                "id": "r1",
                "configuration": {
                    "keyId": "k",
                    "tokenSigningKey": "LEAK",
                    "serviceAccountJson": {"private_key": "LEAK"},
                },
            },
        ),
        "PUT",
        "/api/v1/push-providers/pushprovider1",
        None,
        "push_provider",
        {"id": "r1", "configuration": {"keyId": "k"}},
    ),
    (
        "okta.delete_push_provider",
        {"push_provider_id": "pushprovider1"},
        (204, None),
        "DELETE",
        "/api/v1/push-providers/pushprovider1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_telephony_providers",
        {},
        (200, [{"id": "r1", "providerSid": "AC1", "providerAuthToken": "LEAK"}]),
        "GET",
        "/api/v1/telephony-providers",
        None,
        "telephony_providers",
        [{"id": "r1", "providerSid": "AC1"}],
    ),
    (
        "okta.create_telephony_provider",
        {
            "providerName": "TWILIO",
            "providerSid": "providerSid-value",
            "providerAuthToken": "providerAuthToken-value",
        },
        (200, {"id": "r1", "providerSid": "AC1", "providerAuthToken": "LEAK"}),
        "POST",
        "/api/v1/telephony-providers",
        None,
        "telephony_provider",
        {"id": "r1", "providerSid": "AC1"},
    ),
    (
        "okta.get_telephony_provider",
        {"telephony_provider_id": "telephonyprovider1"},
        (200, {"id": "r1", "providerSid": "AC1", "providerAuthToken": "LEAK"}),
        "GET",
        "/api/v1/telephony-providers/telephonyprovider1",
        None,
        "telephony_provider",
        {"id": "r1", "providerSid": "AC1"},
    ),
    (
        "okta.update_telephony_provider",
        {
            "telephony_provider_id": "telephonyprovider1",
            "providerSid": "providerSid-value",
        },
        (200, {"id": "r1", "providerSid": "AC1", "providerAuthToken": "LEAK"}),
        "PATCH",
        "/api/v1/telephony-providers/telephonyprovider1",
        None,
        "telephony_provider",
        {"id": "r1", "providerSid": "AC1"},
    ),
    (
        "okta.delete_telephony_provider",
        {"telephony_provider_id": "telephonyprovider1"},
        (204, None),
        "DELETE",
        "/api/v1/telephony-providers/telephonyprovider1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_telephony_provider",
        {"telephony_provider_id": "telephonyprovider1"},
        (200, {}),
        "POST",
        "/api/v1/telephony-providers/telephonyprovider1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_telephony_provider",
        {"telephony_provider_id": "telephonyprovider1"},
        (200, {}),
        "POST",
        "/api/v1/telephony-providers/telephonyprovider1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.set_primary_telephony_provider",
        {"telephony_provider_id": "telephonyprovider1"},
        (200, {"id": "r1", "providerSid": "AC1", "providerAuthToken": "LEAK"}),
        "POST",
        "/api/v1/telephony-providers/telephonyprovider1/setAsPrimary",
        None,
        "telephony_provider",
        {"id": "r1", "providerSid": "AC1"},
    ),
    (
        "okta.test_telephony_provider",
        {
            "telephony_provider_id": "telephonyprovider1",
            "phoneNumber": "phoneNumber-value",
            "factor": "SMS",
        },
        (204, None),
        "POST",
        "/api/v1/telephony-providers/telephonyprovider1/test",
        None,
        "http_status",
        204,
    ),
    (
        "okta.list_certificate_authorities",
        {},
        (200, {"data": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/pki/api/v2/certificate-authorities",
        None,
        "certificate_authorities",
        [{"id": "r1"}],
    ),
    (
        "okta.get_certificate_authority",
        {"certificate_authority_id": "certificateauthority1"},
        (200, {"id": "r1"}),
        "GET",
        "/pki/api/v2/certificate-authorities/certificateauthority1",
        None,
        "certificate_authority",
        {"id": "r1"},
    ),
    (
        "okta.list_certificate_authority_certificates",
        {"certificate_authority_id": "certificateauthority1"},
        (200, {"data": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/pki/api/v2/certificate-authorities/certificateauthority1/certificates",
        None,
        "certificates",
        [{"id": "r1"}],
    ),
    (
        "okta.get_certificate_authority_certificate",
        {"certificate_authority_id": "certificateauthority1", "ski": "ski-value"},
        (200, {"id": "r1"}),
        "GET",
        "/pki/api/v2/certificate-authorities/certificateauthority1/certificates/ski-value",
        None,
        "certificate",
        {"id": "r1"},
    ),
    (
        "okta.list_registration_authorities",
        {"certificate_authority_id": "certificateauthority1"},
        (200, {"data": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/pki/api/v2/certificate-authorities/certificateauthority1/registration-authorities",
        None,
        "registration_authorities",
        [{"id": "r1"}],
    ),
    (
        "okta.get_registration_authority",
        {
            "certificate_authority_id": "certificateauthority1",
            "registration_authority_id": "registrationauthority1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/pki/api/v2/certificate-authorities/certificateauthority1/registration-authorities/registrationauthority1",
        None,
        "registration_authority",
        {"id": "r1"},
    ),
    (
        "okta.renew_certificate_authority",
        {"certificate_authority_id": "certificateauthority1"},
        (200, {"id": "r1"}),
        "POST",
        "/pki/api/v2/certificate-authorities/certificateauthority1/renew",
        None,
        "certificate_authority",
        {"id": "r1"},
    ),
    (
        "okta.replace_certificate_authority_mappings",
        {"scope": "scope-value", "mappings": [{"k": "v"}]},
        (200, [{"id": "r1"}]),
        "PUT",
        "/device-identity/api/v1/certificate-authority-mappings",
        {"scope": "scope-value"},
        "mappings",
        [{"id": "r1"}],
    ),
    (
        "okta.list_scope_certificate_authorities",
        {"scope": "scope-value"},
        (200, [{"id": "r1"}]),
        "GET",
        "/device-identity/api/v1/certificate-authority-mappings/certificate-authorities",
        {"scope": "scope-value"},
        "certificate_authorities",
        [{"id": "r1"}],
    ),
    (
        "okta.get_app_authenticator_configuration",
        {"oauthClientId": "oauthClientId-value"},
        (200, [{"id": "r1"}]),
        "GET",
        "/.well-known/app-authenticator-configuration",
        {"oauthClientId": "oauthClientId-value"},
        "configurations",
        [{"id": "r1"}],
    ),
    (
        "okta.list_realms",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/realms",
        {"limit": "50"},
        "realms",
        [{"id": "r1"}],
    ),
    (
        "okta.create_realm",
        {"profile": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/realms",
        None,
        "realm",
        {"id": "r1"},
    ),
    (
        "okta.get_realm",
        {"realm_id": "realm1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/realms/realm1",
        None,
        "realm",
        {"id": "r1"},
    ),
    (
        "okta.replace_realm",
        {"realm_id": "realm1", "profile": {"k": "v"}},
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/realms/realm1",
        None,
        "realm",
        {"id": "r1"},
    ),
    (
        "okta.delete_realm",
        {"realm_id": "realm1"},
        (204, None),
        "DELETE",
        "/api/v1/realms/realm1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_realm_assignments",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/realm-assignments",
        {"limit": "50"},
        "assignments",
        [{"id": "r1"}],
    ),
    (
        "okta.create_realm_assignment",
        {"name": "name-value", "conditions": {"k": "v"}, "actions": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/realm-assignments",
        None,
        "assignment",
        {"id": "r1"},
    ),
    (
        "okta.list_realm_assignment_operations",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/realm-assignments/operations",
        {"limit": "50"},
        "operations",
        [{"id": "r1"}],
    ),
    (
        "okta.execute_realm_assignment",
        {"assignmentId": "assignmentId-value"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/realm-assignments/operations",
        None,
        "operation",
        {"id": "r1"},
    ),
    (
        "okta.get_realm_assignment",
        {"realm_assignment_id": "realmassignment1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/realm-assignments/realmassignment1",
        None,
        "assignment",
        {"id": "r1"},
    ),
    (
        "okta.replace_realm_assignment",
        {
            "realm_assignment_id": "realmassignment1",
            "name": "name-value",
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/realm-assignments/realmassignment1",
        None,
        "assignment",
        {"id": "r1"},
    ),
    (
        "okta.delete_realm_assignment",
        {"realm_assignment_id": "realmassignment1"},
        (204, None),
        "DELETE",
        "/api/v1/realm-assignments/realmassignment1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_realm_assignment",
        {"realm_assignment_id": "realmassignment1"},
        (200, {}),
        "POST",
        "/api/v1/realm-assignments/realmassignment1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_realm_assignment",
        {"realm_assignment_id": "realmassignment1"},
        (200, {}),
        "POST",
        "/api/v1/realm-assignments/realmassignment1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.create_identity_source_group",
        {
            "identity_source_id": "identitysource1",
            "externalId": "externalId-value",
            "profile": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/identity-sources/identitysource1/groups",
        None,
        "group",
        {"id": "r1"},
    ),
    (
        "okta.get_identity_source_group",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value",
        None,
        "group",
        {"id": "r1"},
    ),
    (
        "okta.update_identity_source_group",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
            "externalId": "externalId-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value",
        None,
        "group",
        {"id": "r1"},
    ),
    (
        "okta.delete_identity_source_group",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
        },
        (204, None),
        "DELETE",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_identity_source_group_members",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
        },
        (200, {"memberExternalIds": [{"id": "r1"}], "_links": {}}),
        "GET",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value/membership",
        None,
        "members",
        [{"id": "r1"}],
    ),
    (
        "okta.add_identity_source_group_member",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
            "memberExternalId": "memberExternalId-value",
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value/membership",
        None,
        "http_status",
        204,
    ),
    (
        "okta.remove_identity_source_group_member",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
            "member_external_id": "memberexternal1",
        },
        (204, None),
        "DELETE",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value/membership/memberexternal1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.list_identity_source_sessions",
        {"identity_source_id": "identitysource1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/identity-sources/identitysource1/sessions",
        None,
        "sessions",
        [{"id": "r1"}],
    ),
    (
        "okta.create_identity_source_session",
        {"identity_source_id": "identitysource1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions",
        None,
        "session",
        {"id": "r1"},
    ),
    (
        "okta.get_identity_source_session",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1",
        None,
        "session",
        {"id": "r1"},
    ),
    (
        "okta.delete_identity_source_session",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
        },
        (204, None),
        "DELETE",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.upload_identity_source_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-upsert",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-delete",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_groups_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-groups-upsert",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_groups_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "externalIds": ["v1"],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-groups-delete",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_group_memberships_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "memberships": [{"k": "v"}],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-group-memberships-upsert",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_group_memberships_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "memberships": [{"k": "v"}],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-group-memberships-delete",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_devices_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-devices-upsert",
        None,
        "http_status",
        204,
    ),
    (
        "okta.upload_identity_source_devices_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "externalIds": ["v1"],
        },
        (204, None),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-devices-delete",
        None,
        "http_status",
        204,
    ),
    (
        "okta.start_identity_source_import",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/start-import",
        None,
        "session",
        {"id": "r1"},
    ),
    (
        "okta.create_identity_source_user",
        {
            "identity_source_id": "identitysource1",
            "externalId": "externalId-value",
            "profile": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/identity-sources/identitysource1/users",
        None,
        "user",
        {"id": "r1"},
    ),
    (
        "okta.get_identity_source_user",
        {"identity_source_id": "identitysource1", "external_id": "external1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/identity-sources/identitysource1/users/external1",
        None,
        "user",
        {"id": "r1"},
    ),
    (
        "okta.replace_identity_source_user",
        {
            "identity_source_id": "identitysource1",
            "external_id": "external1",
            "profile": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/identity-sources/identitysource1/users/external1",
        None,
        "user",
        {"id": "r1"},
    ),
    (
        "okta.update_identity_source_user",
        {
            "identity_source_id": "identitysource1",
            "external_id": "external1",
            "profile": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PATCH",
        "/api/v1/identity-sources/identitysource1/users/external1",
        None,
        "user",
        {"id": "r1"},
    ),
    (
        "okta.delete_identity_source_user",
        {"identity_source_id": "identitysource1", "external_id": "external1"},
        (204, None),
        "DELETE",
        "/api/v1/identity-sources/identitysource1/users/external1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.update_directory_group_membership",
        {
            "directory_app_id": "directoryapp1",
            "id": "id-value",
            "parameters": {"k": "v"},
        },
        (204, None),
        "POST",
        "/api/v1/directories/directoryapp1/groups/modify",
        None,
        "http_status",
        204,
    ),
    (
        "okta.query_directory_group",
        {
            "directory_app_id": "directoryapp1",
            "group_id": "group1",
            "attributes": ["v1"],
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/directories/directoryapp1/groups/group1/query",
        None,
        "query",
        {"id": "r1"},
    ),
    (
        "okta.get_directory_group_query_result",
        {
            "directory_app_id": "directoryapp1",
            "group_id": "group1",
            "query_result_id": "queryresult1",
        },
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/directories/directoryapp1/groups/group1/query/queryresult1",
        None,
        "result",
        {"id": "r1"},
    ),
    (
        "okta.invoke_directory_remote_script",
        {"directory_app_id": "directoryapp1", "type": "POWERSHELL"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/directories/directoryapp1/invoke-remote-script",
        None,
        "result",
        {"id": "r1"},
    ),
    (
        "okta.list_agent_pools",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/agentPools",
        None,
        "agent_pools",
        [{"id": "r1"}],
    ),
    (
        "okta.list_agent_pool_updates",
        {"agent_pool_id": "agentpool1"},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/agentPools/agentpool1/updates",
        None,
        "updates",
        [{"id": "r1"}],
    ),
    (
        "okta.create_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agentType": "AD"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.get_agent_pool_update_settings",
        {"agent_pool_id": "agentpool1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/agentPools/agentpool1/updates/settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.update_agent_pool_update_settings",
        {"agent_pool_id": "agentpool1", "agentType": "AD"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/settings",
        None,
        "settings",
        {"id": "r1"},
    ),
    (
        "okta.get_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.update_agent_pool_update",
        {
            "agent_pool_id": "agentpool1",
            "agent_update_id": "agentupdate1",
            "name": "name-value",
        },
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.delete_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (204, None),
        "DELETE",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1/activate",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.deactivate_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1/deactivate",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.pause_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1/pause",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.resume_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1/resume",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.retry_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1/retry",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.stop_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agent_update_id": "agentupdate1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1/stop",
        None,
        "update",
        {"id": "r1"},
    ),
    (
        "okta.list_security_events_providers",
        {},
        (200, [{"id": "r1"}]),
        "GET",
        "/api/v1/security-events-providers",
        None,
        "providers",
        [{"id": "r1"}],
    ),
    (
        "okta.create_security_events_provider",
        {"name": "name-value", "type": "type-value", "settings": {"k": "v"}},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/security-events-providers",
        None,
        "provider",
        {"id": "r1"},
    ),
    (
        "okta.get_security_events_provider",
        {"security_events_provider_id": "securityeventsprovider1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/security-events-providers/securityeventsprovider1",
        None,
        "provider",
        {"id": "r1"},
    ),
    (
        "okta.replace_security_events_provider",
        {
            "security_events_provider_id": "securityeventsprovider1",
            "name": "name-value",
            "type": "type-value",
            "settings": {"k": "v"},
        },
        (200, {"id": "r1"}),
        "PUT",
        "/api/v1/security-events-providers/securityeventsprovider1",
        None,
        "provider",
        {"id": "r1"},
    ),
    (
        "okta.delete_security_events_provider",
        {"security_events_provider_id": "securityeventsprovider1"},
        (204, None),
        "DELETE",
        "/api/v1/security-events-providers/securityeventsprovider1",
        None,
        "deleted",
        True,
    ),
    (
        "okta.activate_security_events_provider",
        {"security_events_provider_id": "securityeventsprovider1"},
        (200, {}),
        "POST",
        "/api/v1/security-events-providers/securityeventsprovider1/lifecycle/activate",
        None,
        "lifecycle",
        "activate",
    ),
    (
        "okta.deactivate_security_events_provider",
        {"security_events_provider_id": "securityeventsprovider1"},
        (200, {}),
        "POST",
        "/api/v1/security-events-providers/securityeventsprovider1/lifecycle/deactivate",
        None,
        "lifecycle",
        "deactivate",
    ),
    (
        "okta.get_ssf_configuration",
        {},
        (200, {"id": "r1"}),
        "GET",
        "/.well-known/ssf-configuration",
        None,
        "configuration",
        {"id": "r1"},
    ),
    (
        "okta.get_ssf_streams",
        {},
        (
            200,
            {
                "stream_id": "r1",
                "delivery": {
                    "endpoint_url": "https://rx",
                    "authorization_header": "LEAK",
                },
            },
        ),
        "GET",
        "/api/v1/ssf/stream",
        None,
        "streams",
        {"stream_id": "r1", "delivery": {"endpoint_url": "https://rx"}},
    ),
    (
        "okta.create_ssf_stream",
        {"delivery": {"k": "v"}, "events_requested": ["v1"]},
        (
            200,
            {
                "stream_id": "r1",
                "delivery": {
                    "endpoint_url": "https://rx",
                    "authorization_header": "LEAK",
                },
            },
        ),
        "POST",
        "/api/v1/ssf/stream",
        None,
        "stream",
        {"stream_id": "r1", "delivery": {"endpoint_url": "https://rx"}},
    ),
    (
        "okta.replace_ssf_stream",
        {"stream_id": "stream1", "delivery": {"k": "v"}, "events_requested": ["v1"]},
        (
            200,
            {
                "stream_id": "r1",
                "delivery": {
                    "endpoint_url": "https://rx",
                    "authorization_header": "LEAK",
                },
            },
        ),
        "PUT",
        "/api/v1/ssf/stream",
        None,
        "stream",
        {"stream_id": "r1", "delivery": {"endpoint_url": "https://rx"}},
    ),
    (
        "okta.update_ssf_stream",
        {"stream_id": "stream1", "delivery": {"k": "v"}, "events_requested": ["v1"]},
        (
            200,
            {
                "stream_id": "r1",
                "delivery": {
                    "endpoint_url": "https://rx",
                    "authorization_header": "LEAK",
                },
            },
        ),
        "PATCH",
        "/api/v1/ssf/stream",
        None,
        "stream",
        {"stream_id": "r1", "delivery": {"endpoint_url": "https://rx"}},
    ),
    (
        "okta.delete_ssf_stream",
        {},
        (204, None),
        "DELETE",
        "/api/v1/ssf/stream",
        None,
        "deleted",
        True,
    ),
    (
        "okta.get_ssf_stream_status",
        {"stream_id": "stream1"},
        (200, {"id": "r1"}),
        "GET",
        "/api/v1/ssf/stream/status",
        {"stream_id": "stream1"},
        "status",
        {"id": "r1"},
    ),
    (
        "okta.verify_ssf_stream",
        {"stream_id": "stream1"},
        (200, {"id": "r1"}),
        "POST",
        "/api/v1/ssf/stream/verification",
        None,
        "result",
        {"id": "r1"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,response,method,url,query,result_key,result_value",
    _URL_CALLS,
    ids=[c[0] for c in _URL_CALLS],
)
def test_url_calls(
    capability, params, response, method, url, query, result_key, result_value
):
    status, body = response
    session = fake_session([FakeResponse(status, json_body=body)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _ssws_creds())
    call = session.request.call_args
    assert call.args[:2] == (method, f"{ROOT}{url}")
    assert call.kwargs.get("params") == query
    assert result[result_key] == result_value
    assert "LEAK" not in str(result)


_URL_ID_CALLS = [c for c in _URL_CALLS if c[1]]


@pytest.mark.parametrize(
    "capability,params",
    [(c[0], c[1]) for c in _URL_ID_CALLS],
    ids=[c[0] for c in _URL_ID_CALLS],
)
def test_url_calls_require_params(capability, params):
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, {}, _ssws_creds())
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


# (capability, params, method, url, json body)
_URL_BODY_CALLS = [
    (
        "okta.replace_api_token",
        {"api_token_id": "apitoken1", "name": "name-value", "network": {"k": "v"}},
        "PUT",
        "/api/v1/api-tokens/apitoken1",
        {"name": "name-value", "network": {"k": "v"}},
    ),
    (
        "okta.update_provisioning_connection",
        {"app_id": "app1", "profile": {"k": "v"}, "baseUrl": "baseUrl-value"},
        "POST",
        "/api/v1/apps/app1/connections/default",
        {"profile": {"k": "v"}, "baseUrl": "baseUrl-value"},
    ),
    (
        "okta.create_cross_app_access_connection",
        {
            "app_id": "app1",
            "requestingAppInstanceId": "requestingAppInstanceId-value",
            "resourceAppInstanceId": "resourceAppInstanceId-value",
            "status": "ACTIVE",
        },
        "POST",
        "/api/v1/apps/app1/cwo/connections",
        {
            "requestingAppInstanceId": "requestingAppInstanceId-value",
            "resourceAppInstanceId": "resourceAppInstanceId-value",
            "status": "ACTIVE",
        },
    ),
    (
        "okta.update_cross_app_access_connection",
        {"app_id": "app1", "cwo_connection_id": "cwoconnection1", "status": "ACTIVE"},
        "PATCH",
        "/api/v1/apps/app1/cwo/connections/cwoconnection1",
        {"status": "ACTIVE"},
    ),
    (
        "okta.update_application_feature",
        {"app_id": "app1", "feature_name": "x1", "capabilities": {"k": "v"}},
        "PUT",
        "/api/v1/apps/app1/features/x1",
        {"k": "v"},
    ),
    (
        "okta.grant_application_scope",
        {"app_id": "app1", "issuer": "issuer-value", "scopeId": "scopeId-value"},
        "POST",
        "/api/v1/apps/app1/grants",
        {"issuer": "issuer-value", "scopeId": "scopeId-value"},
    ),
    (
        "okta.patch_application_group",
        {"app_id": "app1", "group_id": "group1", "operations": [{"k": "v"}]},
        "PATCH",
        "/api/v1/apps/app1/groups/group1",
        [{"k": "v"}],
    ),
    (
        "okta.allow_interclient_app",
        {"app_id": "app1", "id": "id-value"},
        "POST",
        "/api/v1/apps/app1/interclient-allowed-apps",
        {"id": "id-value"},
    ),
    (
        "okta.generate_application_csr",
        {"app_id": "app1", "subject": {"k": "v"}, "subjectAltNames": {"k": "v"}},
        "POST",
        "/api/v1/apps/app1/credentials/csrs",
        {"subject": {"k": "v"}, "subjectAltNames": {"k": "v"}},
    ),
    (
        "okta.create_federated_claim",
        {"app_id": "app1", "name": "name-value", "expression": "expression-value"},
        "POST",
        "/api/v1/apps/app1/federated-claims",
        {"name": "name-value", "expression": "expression-value"},
    ),
    (
        "okta.replace_federated_claim",
        {
            "app_id": "app1",
            "federated_claim_id": "federatedclaim1",
            "name": "name-value",
            "expression": "expression-value",
        },
        "PUT",
        "/api/v1/apps/app1/federated-claims/federatedclaim1",
        {"name": "name-value", "expression": "expression-value"},
    ),
    (
        "okta.add_application_jwk",
        {"app_id": "app1", "kty": "RSA", "kid": "kid-value"},
        "POST",
        "/api/v1/apps/app1/credentials/jwks",
        {"kid": "kid-value", "kty": "RSA"},
    ),
    (
        "okta.create_application_client_secret",
        {"app_id": "app1", "status": "ACTIVE"},
        "POST",
        "/api/v1/apps/app1/credentials/secrets",
        {"status": "ACTIVE"},
    ),
    (
        "okta.create_group_push_mapping",
        {
            "app_id": "app1",
            "sourceGroupId": "sourceGroupId-value",
            "targetGroupId": "targetGroupId-value",
        },
        "POST",
        "/api/v1/apps/app1/group-push/mappings",
        {
            "sourceGroupId": "sourceGroupId-value",
            "targetGroupId": "targetGroupId-value",
        },
    ),
    (
        "okta.update_group_push_mapping",
        {
            "app_id": "app1",
            "group_push_mapping_id": "grouppushmapping1",
            "status": "ACTIVE",
        },
        "PATCH",
        "/api/v1/apps/app1/group-push/mappings/grouppushmapping1",
        {"status": "ACTIVE"},
    ),
    (
        "okta.replace_first_party_app_settings",
        {
            "first_party_app": "admin-console",
            "sessionIdleTimeoutMinutes": 2,
            "sessionMaxLifetimeMinutes": 2,
        },
        "PUT",
        "/api/v1/first-party-app-settings/admin-console",
        {"sessionIdleTimeoutMinutes": 2, "sessionMaxLifetimeMinutes": 2},
    ),
    (
        "okta.create_api_service_integration",
        {"type": "type-value", "grantedScopes": ["v1"], "properties": {"k": "v"}},
        "POST",
        "/integrations/api/v1/api-services",
        {"type": "type-value", "grantedScopes": ["v1"], "properties": {"k": "v"}},
    ),
    (
        "okta.create_brand",
        {"name": "name-value"},
        "POST",
        "/api/v1/brands",
        {"name": "name-value"},
    ),
    (
        "okta.replace_brand_well_known_uri_customized",
        {
            "brand_id": "brand1",
            "well_known_path": "apple-app-site-association",
            "representation": {"k": "v"},
        },
        "PUT",
        "/api/v1/brands/brand1/well-known-uris/apple-app-site-association/customized",
        {"representation": {"k": "v"}},
    ),
    (
        "okta.replace_customized_error_page",
        {
            "brand_id": "brand1",
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
        "PUT",
        "/api/v1/brands/brand1/pages/error/customized",
        {
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
    ),
    (
        "okta.replace_preview_error_page",
        {
            "brand_id": "brand1",
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
        "PUT",
        "/api/v1/brands/brand1/pages/error/preview",
        {
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
    ),
    (
        "okta.replace_customized_sign_in_page",
        {
            "brand_id": "brand1",
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
        "PUT",
        "/api/v1/brands/brand1/pages/sign-in/customized",
        {
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
    ),
    (
        "okta.replace_preview_sign_in_page",
        {
            "brand_id": "brand1",
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
        "PUT",
        "/api/v1/brands/brand1/pages/sign-in/preview",
        {
            "pageContent": "pageContent-value",
            "contentSecurityPolicySetting": {"k": "v"},
        },
    ),
    (
        "okta.replace_sign_out_page_settings",
        {"brand_id": "brand1", "type": "OKTA_DEFAULT", "url": "url-value"},
        "PUT",
        "/api/v1/brands/brand1/pages/sign-out/customized",
        {"type": "OKTA_DEFAULT", "url": "url-value"},
    ),
    (
        "okta.create_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "language": "language-value",
            "subject": "subject-value",
            "body": "body-value",
            "isDefault": True,
        },
        "POST",
        "/api/v1/brands/brand1/templates/email/x1/customizations",
        {
            "language": "language-value",
            "subject": "subject-value",
            "body": "body-value",
            "isDefault": True,
        },
    ),
    (
        "okta.replace_email_customization",
        {
            "brand_id": "brand1",
            "template_name": "x1",
            "customization_id": "customization1",
            "language": "language-value",
            "subject": "subject-value",
            "body": "body-value",
            "isDefault": True,
        },
        "PUT",
        "/api/v1/brands/brand1/templates/email/x1/customizations/customization1",
        {
            "language": "language-value",
            "subject": "subject-value",
            "body": "body-value",
            "isDefault": True,
        },
    ),
    (
        "okta.replace_email_template_settings",
        {"brand_id": "brand1", "template_name": "x1", "recipients": "ALL_USERS"},
        "PUT",
        "/api/v1/brands/brand1/templates/email/x1/settings",
        {"recipients": "ALL_USERS"},
    ),
    (
        "okta.create_custom_domain",
        {"domain": "domain-value", "certificateSourceType": "OKTA_MANAGED"},
        "POST",
        "/api/v1/domains",
        {"domain": "domain-value", "certificateSourceType": "OKTA_MANAGED"},
    ),
    (
        "okta.replace_custom_domain",
        {"domain_id": "domain1", "brandId": "brandId-value"},
        "PUT",
        "/api/v1/domains/domain1",
        {"brandId": "brandId-value"},
    ),
    (
        "okta.upsert_custom_domain_certificate",
        {
            "domain_id": "domain1",
            "type": "PEM",
            "certificate": "certificate-value",
            "certificateChain": "certificateChain-value",
            "privateKey": "privateKey-value",
        },
        "PUT",
        "/api/v1/domains/domain1/certificate",
        {
            "type": "PEM",
            "certificate": "certificate-value",
            "certificateChain": "certificateChain-value",
            "privateKey": "privateKey-value",
        },
    ),
    (
        "okta.create_email_domain",
        {
            "brandId": "brandId-value",
            "domain": "domain-value",
            "displayName": "displayName-value",
            "userName": "userName-value",
            "validationSubdomain": "validationSubdomain-value",
        },
        "POST",
        "/api/v1/email-domains",
        {
            "brandId": "brandId-value",
            "domain": "domain-value",
            "displayName": "displayName-value",
            "userName": "userName-value",
            "validationSubdomain": "validationSubdomain-value",
        },
    ),
    (
        "okta.replace_email_domain",
        {
            "email_domain_id": "emaildomain1",
            "displayName": "displayName-value",
            "userName": "userName-value",
        },
        "PUT",
        "/api/v1/email-domains/emaildomain1",
        {"displayName": "displayName-value", "userName": "userName-value"},
    ),
    (
        "okta.create_email_server",
        {
            "alias": "alias-value",
            "host": "host-value",
            "port": 2,
            "username": "username-value",
            "enabled": True,
            "authType": "BASIC_SMTP_AUTH",
            "password": "password-value",
        },
        "POST",
        "/api/v1/email-servers",
        {
            "alias": "alias-value",
            "host": "host-value",
            "port": 2,
            "username": "username-value",
            "enabled": True,
            "authType": "BASIC_SMTP_AUTH",
            "password": "password-value",
        },
    ),
    (
        "okta.update_email_server",
        {
            "email_server_id": "emailserver1",
            "authType": "BASIC_SMTP_AUTH",
            "alias": "alias-value",
        },
        "PATCH",
        "/api/v1/email-servers/emailserver1",
        {"alias": "alias-value", "authType": "BASIC_SMTP_AUTH"},
    ),
    (
        "okta.test_email_server",
        {
            "email_server_id": "emailserver1",
            "fromAddress": "fromAddress-value",
            "toAddress": "toAddress-value",
        },
        "POST",
        "/api/v1/email-servers/emailserver1/test",
        {"fromAddress": "fromAddress-value", "toAddress": "toAddress-value"},
    ),
    (
        "okta.remove_email_bounces",
        {"emailAddresses": ["v1"]},
        "POST",
        "/api/v1/org/email/bounces/remove-list",
        {"emailAddresses": ["v1"]},
    ),
    (
        "okta.create_sms_template",
        {
            "name": "name-value",
            "type": "SMS_VERIFY_CODE",
            "template": "template-value",
            "translations": {"k": "v"},
        },
        "POST",
        "/api/v1/templates/sms",
        {
            "name": "name-value",
            "type": "SMS_VERIFY_CODE",
            "template": "template-value",
            "translations": {"k": "v"},
        },
    ),
    (
        "okta.update_sms_template",
        {"sms_template_id": "smstemplate1", "name": "name-value"},
        "POST",
        "/api/v1/templates/sms/smstemplate1",
        {"name": "name-value"},
    ),
    (
        "okta.replace_sms_template",
        {
            "sms_template_id": "smstemplate1",
            "name": "name-value",
            "type": "SMS_VERIFY_CODE",
            "template": "template-value",
            "translations": {"k": "v"},
        },
        "PUT",
        "/api/v1/templates/sms/smstemplate1",
        {
            "name": "name-value",
            "type": "SMS_VERIFY_CODE",
            "template": "template-value",
            "translations": {"k": "v"},
        },
    ),
    (
        "okta.update_org_settings",
        {"companyName": "companyName-value"},
        "POST",
        "/api/v1/org",
        {"companyName": "companyName-value"},
    ),
    (
        "okta.replace_org_settings",
        {
            "companyName": "companyName-value",
            "website": "website-value",
            "phoneNumber": "phoneNumber-value",
        },
        "PUT",
        "/api/v1/org",
        {
            "companyName": "companyName-value",
            "website": "website-value",
            "phoneNumber": "phoneNumber-value",
        },
    ),
    (
        "okta.replace_org_contact",
        {"contact_type": "BILLING", "userId": "userId-value"},
        "PUT",
        "/api/v1/org/contacts/BILLING",
        {"userId": "userId-value"},
    ),
    (
        "okta.update_okta_support_case",
        {"case_number": "case_number-value", "impersonation": {"k": "v"}},
        "PATCH",
        "/api/v1/org/privacy/oktaSupport/cases/case_number-value",
        {"impersonation": {"k": "v"}},
    ),
    (
        "okta.grant_aerial_consent",
        {"accountId": "accountId-value"},
        "POST",
        "/api/v1/org/privacy/aerial/grant",
        {"accountId": "accountId-value"},
    ),
    (
        "okta.revoke_aerial_consent",
        {"accountId": "accountId-value"},
        "POST",
        "/api/v1/org/privacy/aerial/revoke",
        {"accountId": "accountId-value"},
    ),
    (
        "okta.update_third_party_admin_setting",
        {"thirdPartyAdmin": True},
        "POST",
        "/api/v1/org/orgSettings/thirdPartyAdminSetting",
        {"thirdPartyAdmin": True},
    ),
    (
        "okta.update_auto_assign_admin_app_setting",
        {"autoAssignAdminAppSetting": True},
        "POST",
        "/api/v1/org/settings/autoAssignAdminAppSetting",
        {"autoAssignAdminAppSetting": True},
    ),
    (
        "okta.replace_client_privileges_setting",
        {"clientPrivilegesSetting": True},
        "PUT",
        "/api/v1/org/settings/clientPrivilegesSetting",
        {"clientPrivilegesSetting": True},
    ),
    (
        "okta.replace_authenticator_settings",
        {"verifyKnowledgeSecondWhen2faRequired": True},
        "PUT",
        "/attack-protection/api/v1/authenticator-settings",
        {"verifyKnowledgeSecondWhen2faRequired": True},
    ),
    (
        "okta.replace_user_lockout_settings",
        {"preventBruteForceLockoutFromUnknownDevices": True},
        "PUT",
        "/attack-protection/api/v1/user-lockout-settings",
        {"preventBruteForceLockoutFromUnknownDevices": True},
    ),
    (
        "okta.update_bot_protection_configuration",
        {"mode": "DISABLED", "level": "ANY", "enforcementType": "OKTA_CHALLENGE"},
        "POST",
        "/api/v1/bot-protection/configuration",
        {"mode": "DISABLED", "level": "ANY", "enforcementType": "OKTA_CHALLENGE"},
    ),
    (
        "okta.replace_breached_credential_protection",
        {"detectionMethod": "STANDARD"},
        "PUT",
        "/api/v1/breached-credential-protection/configuration",
        {"detectionMethod": "STANDARD"},
    ),
    (
        "okta.create_captcha",
        {
            "name": "name-value",
            "type": "HCAPTCHA",
            "siteKey": "siteKey-value",
            "secretKey": "secretKey-value",
        },
        "POST",
        "/api/v1/captchas",
        {
            "name": "name-value",
            "type": "HCAPTCHA",
            "siteKey": "siteKey-value",
            "secretKey": "secretKey-value",
        },
    ),
    (
        "okta.update_captcha",
        {"captcha_id": "captcha1", "name": "name-value"},
        "POST",
        "/api/v1/captchas/captcha1",
        {"name": "name-value"},
    ),
    (
        "okta.replace_captcha",
        {
            "captcha_id": "captcha1",
            "name": "name-value",
            "type": "HCAPTCHA",
            "siteKey": "siteKey-value",
            "secretKey": "secretKey-value",
        },
        "PUT",
        "/api/v1/captchas/captcha1",
        {
            "name": "name-value",
            "type": "HCAPTCHA",
            "siteKey": "siteKey-value",
            "secretKey": "secretKey-value",
        },
    ),
    (
        "okta.replace_org_captcha_settings",
        {"captchaId": "captchaId-value", "enabledPages": ["v1"]},
        "PUT",
        "/api/v1/org/captcha",
        {"captchaId": "captchaId-value", "enabledPages": ["v1"]},
    ),
    (
        "okta.replace_rate_limit_admin_notifications",
        {"notificationsEnabled": True},
        "PUT",
        "/api/v1/rate-limit-settings/admin-notifications",
        {"notificationsEnabled": True},
    ),
    (
        "okta.replace_per_client_rate_limit_settings",
        {"defaultMode": "ENFORCE", "useCaseModeOverrides": {"k": "v"}},
        "PUT",
        "/api/v1/rate-limit-settings/per-client",
        {"defaultMode": "ENFORCE", "useCaseModeOverrides": {"k": "v"}},
    ),
    (
        "okta.replace_rate_limit_warning_threshold",
        {"warningThreshold": 2},
        "PUT",
        "/api/v1/rate-limit-settings/warning-threshold",
        {"warningThreshold": 2},
    ),
    (
        "okta.create_principal_rate_limit",
        {
            "principalId": "principalId-value",
            "principalType": "SSWS_TOKEN",
            "defaultPercentage": 2,
        },
        "POST",
        "/api/v1/principal-rate-limits",
        {
            "principalId": "principalId-value",
            "principalType": "SSWS_TOKEN",
            "defaultPercentage": 2,
        },
    ),
    (
        "okta.replace_principal_rate_limit",
        {
            "principal_rate_limit_id": "principalratelimit1",
            "principalId": "principalId-value",
            "principalType": "SSWS_TOKEN",
            "defaultPercentage": 2,
        },
        "PUT",
        "/api/v1/principal-rate-limits/principalratelimit1",
        {
            "principalId": "principalId-value",
            "principalType": "SSWS_TOKEN",
            "defaultPercentage": 2,
        },
    ),
    (
        "okta.create_policy_branch",
        {
            "policy_id": "policy1",
            "name": "name-value",
            "description": "description-value",
        },
        "POST",
        "/api/v1/policies/policy1/branches",
        {"name": "name-value", "description": "description-value"},
    ),
    (
        "okta.replace_policy_branch",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "name": "name-value",
            "description": "description-value",
        },
        "PUT",
        "/api/v1/policies/policy1/branches/branch1",
        {"name": "name-value", "description": "description-value"},
    ),
    (
        "okta.promote_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1", "comments": "comments-value"},
        "POST",
        "/api/v1/policies/policy1/branches/branch1/lifecycle/promote",
        {"comments": "comments-value"},
    ),
    (
        "okta.stage_policy_branch",
        {"policy_id": "policy1", "branch_id": "branch1", "comments": "comments-value"},
        "POST",
        "/api/v1/policies/policy1/branches/branch1/lifecycle/stage",
        {"comments": "comments-value"},
    ),
    (
        "okta.create_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "name": "name-value",
            "type": "ACCESS_POLICY",
            "priority": 2,
        },
        "POST",
        "/api/v1/policies/policy1/branches/branch1/rules",
        {"name": "name-value", "type": "ACCESS_POLICY", "priority": 2},
    ),
    (
        "okta.rollback_policy",
        {
            "policy_id": "policy1",
            "history_branch_id": "historybranch1",
            "comments": "comments-value",
        },
        "POST",
        "/api/v1/policies/policy1/history/historybranch1/lifecycle/rollback",
        {"comments": "comments-value"},
    ),
    (
        "okta.create_authenticator_group",
        {"name": "name-value", "description": "description-value"},
        "POST",
        "/api/v1/authenticator-groups",
        {"name": "name-value", "description": "description-value"},
    ),
    (
        "okta.replace_authenticator_group",
        {
            "authenticator_group_id": "authenticatorgroup1",
            "name": "name-value",
            "description": "description-value",
        },
        "PUT",
        "/api/v1/authenticator-groups/authenticatorgroup1",
        {"name": "name-value", "description": "description-value"},
    ),
    (
        "okta.assign_client_role",
        {"oauth_client_id": "oauthclient1", "type": "type-value", "role": "role-value"},
        "POST",
        "/oauth2/v1/clients/oauthclient1/roles",
        {"type": "type-value", "role": "role-value"},
    ),
    (
        "okta.replace_user",
        {"user_id": "user1", "profile": {"k": "v"}, "credentials": {"k": "v"}},
        "PUT",
        "/api/v1/users/user1",
        {"profile": {"k": "v"}, "credentials": {"k": "v"}},
    ),
    (
        "okta.enroll_user_phone_authenticator",
        {
            "user_id": "user1",
            "authenticatorId": "authenticatorId-value",
            "profile": {"k": "v"},
        },
        "POST",
        "/api/v1/users/user1/authenticator-enrollments/phone",
        {"authenticatorId": "authenticatorId-value", "profile": {"k": "v"}},
    ),
    (
        "okta.replace_user_classification",
        {"user_id": "user1", "type": "STANDARD"},
        "PUT",
        "/api/v1/users/user1/classification",
        {"type": "STANDARD"},
    ),
    (
        "okta.upsert_user_risk",
        {"user_id": "user1", "riskLevel": "LOW", "riskReason": "riskReason-value"},
        "PUT",
        "/api/v1/users/user1/risk",
        {"riskLevel": "LOW", "riskReason": "riskReason-value"},
    ),
    (
        "okta.enroll_user_factor",
        {
            "user_id": "user1",
            "factorType": "sms",
            "provider": "provider-value",
            "profile": {"k": "v"},
        },
        "POST",
        "/api/v1/users/user1/factors",
        {"factorType": "sms", "provider": "provider-value", "profile": {"k": "v"}},
    ),
    (
        "okta.activate_user_factor",
        {"user_id": "user1", "factor_id": "factor1", "passCode": "passCode-value"},
        "POST",
        "/api/v1/users/user1/factors/factor1/lifecycle/activate",
        {"passCode": "passCode-value"},
    ),
    (
        "okta.resend_user_factor_enrollment",
        {"user_id": "user1", "factor_id": "factor1", "factorType": "sms"},
        "POST",
        "/api/v1/users/user1/factors/factor1/resend",
        {"factorType": "sms"},
    ),
    (
        "okta.verify_user_factor",
        {"user_id": "user1", "factor_id": "factor1", "passCode": "passCode-value"},
        "POST",
        "/api/v1/users/user1/factors/factor1/verify",
        {"passCode": "passCode-value"},
    ),
    (
        "okta.initiate_webauthn_fulfillment",
        {
            "userId": "userId-value",
            "fulfillmentProvider": "yubico",
            "fulfillmentData": [{"k": "v"}],
        },
        "POST",
        "/webauthn-registration/api/v1/initiate-fulfillment-request",
        {
            "userId": "userId-value",
            "fulfillmentProvider": "yubico",
            "fulfillmentData": [{"k": "v"}],
        },
    ),
    (
        "okta.enroll_webauthn_preregistration",
        {
            "userId": "userId-value",
            "fulfillmentProvider": "yubico",
            "enrollmentRpIds": ["v1"],
        },
        "POST",
        "/webauthn-registration/api/v1/enroll",
        {
            "userId": "userId-value",
            "fulfillmentProvider": "yubico",
            "enrollmentRpIds": ["v1"],
        },
    ),
    (
        "okta.activate_webauthn_preregistration",
        {
            "userId": "userId-value",
            "fulfillmentProvider": "yubico",
            "serial": "serial-value",
        },
        "POST",
        "/webauthn-registration/api/v1/activate",
        {
            "userId": "userId-value",
            "fulfillmentProvider": "yubico",
            "serial": "serial-value",
        },
    ),
    (
        "okta.send_webauthn_preregistration_pin",
        {
            "userId": "userId-value",
            "authenticatorEnrollmentId": "authenticatorEnrollmentId-value",
            "fulfillmentProvider": "yubico",
        },
        "POST",
        "/webauthn-registration/api/v1/send-pin",
        {
            "userId": "userId-value",
            "authenticatorEnrollmentId": "authenticatorEnrollmentId-value",
            "fulfillmentProvider": "yubico",
        },
    ),
    (
        "okta.create_device_posture_check",
        {
            "name": "name-value",
            "platform": "MACOS",
            "query": "query-value",
            "variableName": "variableName-value",
            "mappingType": "CHECKBOX",
            "description": "description-value",
        },
        "POST",
        "/api/v1/device-posture-checks",
        {
            "name": "name-value",
            "description": "description-value",
            "platform": "MACOS",
            "query": "query-value",
            "variableName": "variableName-value",
            "mappingType": "CHECKBOX",
        },
    ),
    (
        "okta.replace_device_posture_check",
        {
            "posture_check_id": "posturecheck1",
            "name": "name-value",
            "platform": "MACOS",
            "query": "query-value",
            "variableName": "variableName-value",
            "mappingType": "CHECKBOX",
            "description": "description-value",
        },
        "PUT",
        "/api/v1/device-posture-checks/posturecheck1",
        {
            "name": "name-value",
            "description": "description-value",
            "platform": "MACOS",
            "query": "query-value",
            "variableName": "variableName-value",
            "mappingType": "CHECKBOX",
        },
    ),
    (
        "okta.create_push_provider",
        {"name": "name-value", "providerType": "APNS", "configuration": {"k": "v"}},
        "POST",
        "/api/v1/push-providers",
        {"name": "name-value", "providerType": "APNS", "configuration": {"k": "v"}},
    ),
    (
        "okta.replace_push_provider",
        {
            "push_provider_id": "pushprovider1",
            "name": "name-value",
            "providerType": "APNS",
            "configuration": {"k": "v"},
        },
        "PUT",
        "/api/v1/push-providers/pushprovider1",
        {"name": "name-value", "providerType": "APNS", "configuration": {"k": "v"}},
    ),
    (
        "okta.create_telephony_provider",
        {
            "providerName": "TWILIO",
            "providerSid": "providerSid-value",
            "providerAuthToken": "providerAuthToken-value",
            "providerCapability": "ALL",
        },
        "POST",
        "/api/v1/telephony-providers",
        {
            "providerName": "TWILIO",
            "providerCapability": "ALL",
            "providerSid": "providerSid-value",
            "providerAuthToken": "providerAuthToken-value",
        },
    ),
    (
        "okta.update_telephony_provider",
        {
            "telephony_provider_id": "telephonyprovider1",
            "providerSid": "providerSid-value",
        },
        "PATCH",
        "/api/v1/telephony-providers/telephonyprovider1",
        {"providerSid": "providerSid-value"},
    ),
    (
        "okta.test_telephony_provider",
        {
            "telephony_provider_id": "telephonyprovider1",
            "phoneNumber": "phoneNumber-value",
            "factor": "SMS",
            "countryCodeIso2": "countryCodeIso2-value",
        },
        "POST",
        "/api/v1/telephony-providers/telephonyprovider1/test",
        {
            "phoneNumber": "phoneNumber-value",
            "countryCodeIso2": "countryCodeIso2-value",
            "factor": "SMS",
        },
    ),
    (
        "okta.renew_certificate_authority",
        {
            "certificate_authority_id": "certificateauthority1",
            "parallelConfigs": [{"k": "v"}],
        },
        "POST",
        "/pki/api/v2/certificate-authorities/certificateauthority1/renew",
        {"parallelConfigs": [{"k": "v"}]},
    ),
    (
        "okta.replace_certificate_authority_mappings",
        {"scope": "scope-value", "mappings": [{"k": "v"}]},
        "PUT",
        "/device-identity/api/v1/certificate-authority-mappings",
        [{"k": "v"}],
    ),
    (
        "okta.create_realm",
        {"profile": {"k": "v"}},
        "POST",
        "/api/v1/realms",
        {"profile": {"k": "v"}},
    ),
    (
        "okta.replace_realm",
        {"realm_id": "realm1", "profile": {"k": "v"}},
        "PUT",
        "/api/v1/realms/realm1",
        {"profile": {"k": "v"}},
    ),
    (
        "okta.create_realm_assignment",
        {
            "name": "name-value",
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
            "priority": 2,
        },
        "POST",
        "/api/v1/realm-assignments",
        {
            "name": "name-value",
            "priority": 2,
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
        },
    ),
    (
        "okta.execute_realm_assignment",
        {"assignmentId": "assignmentId-value"},
        "POST",
        "/api/v1/realm-assignments/operations",
        {"assignmentId": "assignmentId-value"},
    ),
    (
        "okta.replace_realm_assignment",
        {
            "realm_assignment_id": "realmassignment1",
            "name": "name-value",
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
            "priority": 2,
        },
        "PUT",
        "/api/v1/realm-assignments/realmassignment1",
        {
            "name": "name-value",
            "priority": 2,
            "conditions": {"k": "v"},
            "actions": {"k": "v"},
        },
    ),
    (
        "okta.create_identity_source_group",
        {
            "identity_source_id": "identitysource1",
            "externalId": "externalId-value",
            "profile": {"k": "v"},
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/groups",
        {"externalId": "externalId-value", "profile": {"k": "v"}},
    ),
    (
        "okta.update_identity_source_group",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
            "externalId": "externalId-value",
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value",
        {"externalId": "externalId-value"},
    ),
    (
        "okta.add_identity_source_group_member",
        {
            "identity_source_id": "identitysource1",
            "source_group_ref": "source_group_ref-value",
            "memberExternalId": "memberExternalId-value",
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/groups/source_group_ref-value/membership",
        {"memberExternalId": "memberExternalId-value"},
    ),
    (
        "okta.upload_identity_source_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
            "entityType": "USERS",
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-upsert",
        {"entityType": "USERS", "profiles": [{"k": "v"}]},
    ),
    (
        "okta.upload_identity_source_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
            "entityType": "USERS",
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-delete",
        {"entityType": "USERS", "profiles": [{"k": "v"}]},
    ),
    (
        "okta.upload_identity_source_groups_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-groups-upsert",
        {"profiles": [{"k": "v"}]},
    ),
    (
        "okta.upload_identity_source_groups_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "externalIds": ["v1"],
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-groups-delete",
        {"externalIds": ["v1"]},
    ),
    (
        "okta.upload_identity_source_group_memberships_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "memberships": [{"k": "v"}],
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-group-memberships-upsert",
        {"memberships": [{"k": "v"}]},
    ),
    (
        "okta.upload_identity_source_group_memberships_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "memberships": [{"k": "v"}],
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-group-memberships-delete",
        {"memberships": [{"k": "v"}]},
    ),
    (
        "okta.upload_identity_source_devices_upsert",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "profiles": [{"k": "v"}],
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-devices-upsert",
        {"profiles": [{"k": "v"}]},
    ),
    (
        "okta.upload_identity_source_devices_delete",
        {
            "identity_source_id": "identitysource1",
            "identity_source_session_id": "identitysourcesession1",
            "externalIds": ["v1"],
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/sessions/identitysourcesession1/bulk-devices-delete",
        {"externalIds": ["v1"]},
    ),
    (
        "okta.create_identity_source_user",
        {
            "identity_source_id": "identitysource1",
            "externalId": "externalId-value",
            "profile": {"k": "v"},
        },
        "POST",
        "/api/v1/identity-sources/identitysource1/users",
        {"externalId": "externalId-value", "profile": {"k": "v"}},
    ),
    (
        "okta.replace_identity_source_user",
        {
            "identity_source_id": "identitysource1",
            "external_id": "external1",
            "profile": {"k": "v"},
            "externalId": "externalId-value",
        },
        "PUT",
        "/api/v1/identity-sources/identitysource1/users/external1",
        {"externalId": "externalId-value", "profile": {"k": "v"}},
    ),
    (
        "okta.update_identity_source_user",
        {
            "identity_source_id": "identitysource1",
            "external_id": "external1",
            "profile": {"k": "v"},
        },
        "PATCH",
        "/api/v1/identity-sources/identitysource1/users/external1",
        {"profile": {"k": "v"}},
    ),
    (
        "okta.update_directory_group_membership",
        {
            "directory_app_id": "directoryapp1",
            "id": "id-value",
            "parameters": {"k": "v"},
        },
        "POST",
        "/api/v1/directories/directoryapp1/groups/modify",
        {"id": "id-value", "parameters": {"k": "v"}},
    ),
    (
        "okta.query_directory_group",
        {
            "directory_app_id": "directoryapp1",
            "group_id": "group1",
            "attributes": ["v1"],
        },
        "POST",
        "/api/v1/directories/directoryapp1/groups/group1/query",
        {"attributes": ["v1"]},
    ),
    (
        "okta.invoke_directory_remote_script",
        {
            "directory_app_id": "directoryapp1",
            "type": "POWERSHELL",
            "payload": {"k": "v"},
        },
        "POST",
        "/api/v1/directories/directoryapp1/invoke-remote-script",
        {"type": "POWERSHELL", "payload": {"k": "v"}},
    ),
    (
        "okta.create_agent_pool_update",
        {"agent_pool_id": "agentpool1", "agentType": "AD", "name": "name-value"},
        "POST",
        "/api/v1/agentPools/agentpool1/updates",
        {"name": "name-value", "agentType": "AD"},
    ),
    (
        "okta.update_agent_pool_update_settings",
        {"agent_pool_id": "agentpool1", "agentType": "AD", "releaseChannel": "GA"},
        "POST",
        "/api/v1/agentPools/agentpool1/updates/settings",
        {"agentType": "AD", "releaseChannel": "GA"},
    ),
    (
        "okta.update_agent_pool_update",
        {
            "agent_pool_id": "agentpool1",
            "agent_update_id": "agentupdate1",
            "name": "name-value",
        },
        "POST",
        "/api/v1/agentPools/agentpool1/updates/agentupdate1",
        {"name": "name-value"},
    ),
    (
        "okta.create_security_events_provider",
        {"name": "name-value", "type": "type-value", "settings": {"k": "v"}},
        "POST",
        "/api/v1/security-events-providers",
        {"name": "name-value", "type": "type-value", "settings": {"k": "v"}},
    ),
    (
        "okta.replace_security_events_provider",
        {
            "security_events_provider_id": "securityeventsprovider1",
            "name": "name-value",
            "type": "type-value",
            "settings": {"k": "v"},
        },
        "PUT",
        "/api/v1/security-events-providers/securityeventsprovider1",
        {"name": "name-value", "type": "type-value", "settings": {"k": "v"}},
    ),
    (
        "okta.create_ssf_stream",
        {"delivery": {"k": "v"}, "events_requested": ["v1"], "format": "iss_sub"},
        "POST",
        "/api/v1/ssf/stream",
        {"delivery": {"k": "v"}, "events_requested": ["v1"], "format": "iss_sub"},
    ),
    (
        "okta.replace_ssf_stream",
        {
            "stream_id": "stream1",
            "delivery": {"k": "v"},
            "events_requested": ["v1"],
            "format": "iss_sub",
        },
        "PUT",
        "/api/v1/ssf/stream",
        {
            "delivery": {"k": "v"},
            "events_requested": ["v1"],
            "format": "iss_sub",
            "stream_id": "stream1",
        },
    ),
    (
        "okta.update_ssf_stream",
        {
            "stream_id": "stream1",
            "delivery": {"k": "v"},
            "events_requested": ["v1"],
            "format": "iss_sub",
        },
        "PATCH",
        "/api/v1/ssf/stream",
        {
            "delivery": {"k": "v"},
            "events_requested": ["v1"],
            "format": "iss_sub",
            "stream_id": "stream1",
        },
    ),
    (
        "okta.verify_ssf_stream",
        {"stream_id": "stream1", "state": "state-value"},
        "POST",
        "/api/v1/ssf/stream/verification",
        {"stream_id": "stream1", "state": "state-value"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,method,url,body",
    _URL_BODY_CALLS,
    ids=[c[0] for c in _URL_BODY_CALLS],
)
def test_url_body_calls(capability, params, method, url, body):
    session = fake_session([FakeResponse(200, json_body={"id": "r1"})])
    adapter = _adapter_with(session)
    adapter.execute(capability, params, _ssws_creds())
    call = session.request.call_args
    assert call.args[:2] == (method, f"{ROOT}{url}")
    assert call.kwargs["json"] == body


# (capability, params, url, current object, expected PUT body)
_URL_MERGE_CALLS = [
    (
        "okta.update_brand",
        {"brand_id": "brand1", "name": "name-value"},
        "/api/v1/brands/brand1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
    (
        "okta.update_brand_theme",
        {
            "brand_id": "brand1",
            "theme_id": "theme1",
            "primaryColorHex": "primaryColorHex-value",
        },
        "/api/v1/brands/brand1/themes/theme1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "primaryColorHex": "primaryColorHex-value"},
    ),
    (
        "okta.update_policy_branch_rule",
        {
            "policy_id": "policy1",
            "branch_id": "branch1",
            "branch_rule_id": "branchrule1",
            "name": "name-value",
        },
        "/api/v1/policies/policy1/branches/branch1/rules/branchrule1",
        {"id": "r1", "status": "ACTIVE", "_links": {}, "keep": "yes"},
        {"keep": "yes", "name": "name-value"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,url,current,body",
    _URL_MERGE_CALLS,
    ids=[c[0] for c in _URL_MERGE_CALLS],
)
def test_url_merge_calls(capability, params, url, current, body):
    session = fake_session(
        [
            FakeResponse(200, json_body=current),
            FakeResponse(200, json_body={"id": "r1"}),
        ]
    )
    adapter = _adapter_with(session)
    adapter.execute(capability, params, _ssws_creds())
    get, put = session.request.call_args_list
    assert get.args[:2] == ("GET", f"{ROOT}{url}")
    assert put.args[:2] == ("PUT", f"{ROOT}{url}")
    assert put.kwargs["json"] == body


def test_create_requires_fields():
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("okta.create_policy", {"type": "PASSWORD"}, _ssws_creds())
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


def test_boolean_query_flags():
    session = fake_session(
        [FakeResponse(200, json_body={"id": "p1"}), FakeResponse(200, json_body=[])]
    )
    adapter = _adapter_with(session)
    adapter.execute(
        "okta.create_policy",
        {"type": "PASSWORD", "name": "Default", "activate": False},
        _ssws_creds(),
    )
    adapter.execute(
        "okta.list_associated_authorization_servers",
        {"auth_server_id": "as1", "trusted": False},
        _ssws_creds(),
    )
    first, second = session.request.call_args_list
    assert first.kwargs["params"] == {"activate": "false"}
    assert second.kwargs["params"] == {"limit": "50", "trusted": "false"}


def test_identity_provider_client_secret_removed():
    idp = {
        "id": "idp1",
        "protocol": {
            "type": "OIDC",
            "credentials": {"client": {"client_id": "c1", "client_secret": "s"}},
        },
    }
    session = fake_session(
        [FakeResponse(200, json_body=[idp]), FakeResponse(200, json_body=idp)]
    )
    adapter = _adapter_with(session)
    listed = adapter.execute("okta.list_identity_providers", {}, _ssws_creds())
    got = adapter.execute(
        "okta.get_identity_provider", {"idp_id": "idp1"}, _ssws_creds()
    )
    client = listed["identity_providers"][0]["protocol"]["credentials"]["client"]
    assert client == {"client_id": "c1"}
    assert "client_secret" not in str(got)


_APPLE_IDP = {
    "id": "idpApple",
    "type": "APPLE",
    "protocol": {
        "type": "OIDC",
        "credentials": {
            "client": {"client_id": "c1"},
            "signing": {"kid": "k1", "teamId": "t1", "privateKey": "PRIVKEY"},
        },
    },
}
_PERSONA_IDP = {
    "id": "idpPersona",
    "type": "IDV_PERSONA",
    "protocol": {
        "type": "ID_PROOFING",
        "credentials": {"bearer": {"apiKey": "APIKEY"}},
    },
}


@pytest.mark.parametrize(
    "capability,params,response",
    [
        ("okta.list_identity_providers", {}, [_APPLE_IDP, _PERSONA_IDP]),
        ("okta.get_identity_provider", {"idp_id": "idpApple"}, _APPLE_IDP),
        ("okta.get_identity_provider", {"idp_id": "idpPersona"}, _PERSONA_IDP),
        (
            "okta.create_identity_provider",
            {"type": "APPLE", "name": "Apple", "protocol": {"type": "OIDC"}},
            _APPLE_IDP,
        ),
        (
            "okta.list_user_identity_providers",
            {"user_id": "user1"},
            [_APPLE_IDP, _PERSONA_IDP],
        ),
    ],
)
def test_identity_provider_key_material_removed(capability, params, response):
    session = fake_session([FakeResponse(200, json_body=response)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _ssws_creds())
    assert "PRIVKEY" not in str(result)
    assert "APIKEY" not in str(result)
    assert "teamId" in str(result) or "bearer" in str(result)


def test_identity_provider_update_removes_key_material():
    session = fake_session(
        [
            FakeResponse(200, json_body=_APPLE_IDP),
            FakeResponse(200, json_body=_APPLE_IDP),
        ]
    )
    adapter = _adapter_with(session)
    result = adapter.execute(
        "okta.update_identity_provider",
        {"idp_id": "idpApple", "name": "Apple 2"},
        _ssws_creds(),
    )
    signing = result["identity_provider"]["protocol"]["credentials"]["signing"]
    assert signing == {"kid": "k1", "teamId": "t1"}


def test_required_query_param():
    adapter = _adapter_with(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "okta.generate_identity_provider_signing_key",
            {"idp_id": "idp1"},
            _ssws_creds(),
        )
    assert exc.value.code == BAD_REQUEST


def test_inline_hook_secrets_removed():
    hook = {
        "id": "ih1",
        "channel": {
            "type": "OAUTH",
            "config": {
                "uri": "https://hooks.example.com",
                "clientSecret": "s1",
                "authScheme": {
                    "type": "HEADER",
                    "key": "Authorization",
                    "value": "s2",
                },
                "headers": [{"key": "X-Api-Key", "value": "s3"}],
            },
        },
    }
    session = fake_session([FakeResponse(200, json_body=hook)])
    adapter = _adapter_with(session)
    result = adapter.execute(
        "okta.get_inline_hook", {"inline_hook_id": "ih1"}, _ssws_creds()
    )
    config = result["inline_hook"]["channel"]["config"]
    assert config == {
        "uri": "https://hooks.example.com",
        "authScheme": {"type": "HEADER", "key": "Authorization"},
        "headers": [{"key": "X-Api-Key"}],
    }


def test_log_stream_token_removed():
    stream = {
        "id": "ls1",
        "type": "splunk_cloud_logstreaming",
        "settings": {"host": "acme.splunkcloud.com", "token": "hec"},
    }
    session = fake_session([FakeResponse(200, json_body=[stream])])
    adapter = _adapter_with(session)
    result = adapter.execute("okta.list_log_streams", {}, _ssws_creds())
    assert result["log_streams"][0]["settings"] == {"host": "acme.splunkcloud.com"}


def test_execute_inline_hook_returns_reply():
    reply = {"commands": [{"type": "com.okta.action.update"}]}
    session = fake_session([FakeResponse(200, json_body=reply)])
    adapter = _adapter_with(session)
    result = adapter.execute(
        "okta.execute_inline_hook",
        {"inline_hook_id": "ih1", "payload": {"data": {}}},
        _ssws_creds(),
    )
    assert result == {"result": reply}
    assert session.request.call_args.kwargs["json"] == {"data": {}}


def test_iam_list_follows_links_cursor():
    body = {
        "roles": [{"id": "cr1", "label": "Helpdesk"}],
        "_links": {
            "next": {"href": "https://acme.okta.com/api/v1/iam/roles?after=cr1"}
        },
    }
    session = fake_session([FakeResponse(200, json_body=body)])
    adapter = _adapter_with(session)
    result = adapter.execute("okta.list_custom_roles", {"after": "cr0"}, _ssws_creds())
    assert result == {
        "roles": [{"id": "cr1", "label": "Helpdesk"}],
        "next_after": "cr1",
    }
    assert session.request.call_args.kwargs["params"] == {"after": "cr0"}


def test_lifecycle_path_param_validated():
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError):
        adapter.execute(
            "okta.update_feature_lifecycle",
            {"feature_id": "f1", "lifecycle": ".."},
            _ssws_creds(),
        )
    assert session.request.call_count == 0


def test_root_api_url_stays_on_tenant_host():
    session = fake_session([FakeResponse(200, json_body={"id": "s1"})])
    adapter = _adapter_with(session)
    adapter.execute(
        "okta.get_api_service_integration",
        {"api_service_id": "https://evil.example/x"},
        _oauth_creds(),
    )
    call = session.request.call_args
    assert call.args[1] == (
        "https://acme.okta.com/integrations/api/v1/api-services/"
        "https%3A%2F%2Fevil.example%2Fx"
    )
    assert call.kwargs["headers"]["Authorization"] == "Bearer BEAR"


def test_client_secret_create_hides_value():
    created = {
        "id": "cs1",
        "status": "ACTIVE",
        "client_secret": "s3",
        "secret_hash": "h",
    }
    session = fake_session([FakeResponse(201, json_body=created)])
    adapter = _adapter_with(session)
    result = adapter.execute(
        "okta.create_application_client_secret",
        {"app_id": "a1", "status": "ACTIVE"},
        _ssws_creds(),
    )
    assert result == {
        "client_secret": {"id": "cs1", "status": "ACTIVE", "secret_hash": "h"}
    }
    assert session.request.call_args.kwargs["json"] == {"status": "ACTIVE"}


def test_principal_rate_limits_need_filter():
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("okta.list_principal_rate_limits", {}, _ssws_creds())
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


def test_client_role_targets_use_oauth2_root():
    session = fake_session([FakeResponse(200, json_body=[{"name": "salesforce"}])])
    adapter = _adapter_with(session)
    result = adapter.execute(
        "okta.list_client_role_app_targets",
        {"oauth_client_id": "0oa1", "client_role_assignment_id": "ra1"},
        _ssws_creds(),
    )
    call = session.request.call_args
    assert call.args[1] == (
        "https://acme.okta.com/oauth2/v1/clients/0oa1/roles/ra1/targets/catalog/apps"
    )
    assert result["apps"] == [{"name": "salesforce"}]


def test_verify_user_factor_sends_code():
    session = fake_session([FakeResponse(200, json_body={"factorResult": "SUCCESS"})])
    adapter = _adapter_with(session)
    result = adapter.execute(
        "okta.verify_user_factor",
        {"user_id": "u1", "factor_id": "f1", "passCode": "123456"},
        _ssws_creds(),
    )
    call = session.request.call_args
    assert call.args[:2] == ("POST", f"{BASE}/users/u1/factors/f1/verify")
    assert call.kwargs["json"] == {"passCode": "123456"}
    assert result == {"verification": {"factorResult": "SUCCESS"}}


def test_ssf_stream_list_scrubs_each_stream():
    streams = [
        {"stream_id": "s1", "delivery": {"authorization_header": "Bearer x"}},
        {"stream_id": "s2", "delivery": {"endpoint_url": "https://rx"}},
    ]
    session = fake_session([FakeResponse(200, json_body=streams)])
    adapter = _adapter_with(session)
    result = adapter.execute("okta.get_ssf_streams", {}, _ssws_creds())
    assert result["streams"] == [
        {"stream_id": "s1", "delivery": {}},
        {"stream_id": "s2", "delivery": {"endpoint_url": "https://rx"}},
    ]


_CRED_USER = {
    "id": "user1",
    "profile": {"login": "a@acme.com"},
    "credentials": {"recovery_question": {"question": "q"}, "password": {}},
}


@pytest.mark.parametrize(
    "capability,params,response,users_of",
    [
        (
            "okta.list_device_users",
            {"device_id": "device1"},
            [{"managementStatus": "MANAGED", "user": _CRED_USER}],
            lambda r: [u["user"] for u in r["users"]],
        ),
        (
            "okta.list_devices",
            {"expand": "user"},
            [{"id": "d1", "_embedded": {"users": [{"user": _CRED_USER}]}}],
            lambda r: [u["user"] for u in r["devices"][0]["_embedded"]["users"]],
        ),
        (
            "okta.list_device_os_accounts",
            {"device_id": "device1", "expand": ["users"]},
            [{"id": "os1", "_embedded": {"users": [_CRED_USER]}}],
            lambda r: r["os_accounts"][0]["_embedded"]["users"],
        ),
        (
            "okta.get_device_os_account",
            {"device_id": "device1", "os_account_id": "os1", "expand": ["users"]},
            {"id": "os1", "_embedded": {"users": [_CRED_USER]}},
            lambda r: r["os_account"]["_embedded"]["users"],
        ),
    ],
)
def test_device_embedded_users_drop_credentials(capability, params, response, users_of):
    session = fake_session([FakeResponse(200, json_body=response)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _ssws_creds())
    users = users_of(result)
    assert users == [{"id": "user1", "profile": {"login": "a@acme.com"}}]


@pytest.mark.parametrize(
    "capability,params,path,query",
    [
        (
            "okta.list_device_os_accounts",
            {"device_id": "device1", "expand": ["users", "account_linked_enrollments"]},
            "/devices/device1/os-accounts",
            {"expand": "users,account_linked_enrollments"},
        ),
        (
            "okta.get_device_os_account",
            {"device_id": "device1", "os_account_id": "os1", "expand": ["users"]},
            "/devices/device1/os-accounts/os1",
            {"expand": "users"},
        ),
        (
            "okta.list_user_authenticator_enrollments",
            {"user_id": "user1", "discloseIdentifiers": ["phone"]},
            "/users/user1/authenticator-enrollments",
            {"discloseIdentifiers": "phone"},
        ),
        (
            "okta.get_user_authenticator_enrollment",
            {
                "user_id": "user1",
                "enrollment_id": "e1",
                "discloseIdentifiers": ["phone"],
            },
            "/users/user1/authenticator-enrollments/e1",
            {"discloseIdentifiers": "phone"},
        ),
    ],
)
def test_array_query_params_joined(capability, params, path, query):
    session = fake_session([FakeResponse(200, json_body={})])
    adapter = _adapter_with(session)
    adapter.execute(capability, params, _ssws_creds())
    call = session.request.call_args
    assert call.args[1] == f"{BASE}{path}"
    assert call.kwargs["params"] == query


def test_add_resource_set_resource_needs_conditions():
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "okta.add_resource_set_resource",
            {"resource_set_id": "rs1", "resourceOrnOrUrl": "orn:okta:x"},
            _ssws_creds(),
        )
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


def test_map_resource_to_policy_schema_matches_okta():
    from capabilities import CAPABILITIES

    cap = next(
        c for c in CAPABILITIES if c["capability_id"] == "okta.map_resource_to_policy"
    )
    props = cap["parameter_schema"]["properties"]
    assert props["resourceType"]["enum"] == ["ACCESS_POLICY", "PROFILE_ENROLLMENT"]
    assert props["resourceId"]["x-enum-from"] == "okta.list_policies"


_PEM = "-----BEGIN CERTIFICATE-----\nMIIC\n-----END CERTIFICATE-----"


@pytest.mark.parametrize(
    "capability,params,path",
    [
        (
            "okta.publish_application_csr",
            {"app_id": "app1", "app_csr_id": "csr1"},
            "/apps/app1/credentials/csrs/csr1/lifecycle/publish",
        ),
        (
            "okta.publish_identity_provider_csr",
            {"idp_id": "idp1", "idp_csr_id": "csr1"},
            "/idps/idp1/credentials/csrs/csr1/lifecycle/publish",
        ),
    ],
)
def test_publish_csr_sends_pem(capability, params, path):
    key = {"kid": "k1", "kty": "RSA", "x5c": ["MIIC"]}
    session = fake_session([FakeResponse(201, json_body=key)])
    adapter = _adapter_with(session)
    result = adapter.execute(
        capability, {**params, "certificate": f"  {_PEM}\n"}, _ssws_creds()
    )
    call = session.request.call_args
    assert call.args[:2] == ("POST", f"{BASE}{path}")
    assert call.kwargs["headers"]["Content-Type"] == "application/x-pem-file"
    assert call.kwargs["data"] == (_PEM + "\n").encode("utf-8")
    assert "json" not in call.kwargs
    assert result == {"key": key}


@pytest.mark.parametrize("certificate", ["", "MIIC", "-----BEGIN RSA PRIVATE KEY-----"])
def test_publish_csr_rejects_non_pem(certificate):
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "okta.publish_application_csr",
            {"app_id": "app1", "app_csr_id": "csr1", "certificate": certificate},
            _ssws_creds(),
        )
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


def test_publish_csr_escapes_ids():
    session = fake_session([FakeResponse(201, json_body={})])
    adapter = _adapter_with(session)
    adapter.execute(
        "okta.publish_identity_provider_csr",
        {"idp_id": "a/../b", "idp_csr_id": "c", "certificate": _PEM},
        _ssws_creds(),
    )
    assert session.request.call_args.args[1] == (
        f"{BASE}/idps/a%2F..%2Fb/credentials/csrs/c/lifecycle/publish"
    )
