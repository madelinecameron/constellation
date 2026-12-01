"""Tests for the Toggl Track adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    API_BASE,
    CREATED_WITH,
    REPORTS_BASE,
    WEBHOOKS_BASE,
    TogglAdapter,
    TogglHTTPClient,
)


def _adapter_with(session) -> TogglAdapter:
    adapter = TogglAdapter()
    bound = session
    adapter._http_factory = lambda session=None: TogglHTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_token": "TOK"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.get_me", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_basic_auth_used(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 1, "fullname": "Test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute("toggl.get_me", {}, _credentials())
        kwargs = session.request.call_args.kwargs
        assert kwargs["auth"] == ("TOK", "api_token")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad token"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.get_me", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    @pytest.mark.parametrize(
        "body", ["Incorrect username and/or password", "Invalid API token", ""]
    )
    def test_403_bad_credentials_invalid_token(self, body):
        session = fake_session([FakeResponse(403, text=body)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.get_me", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_403_role_denial_is_bad_request(self):
        session = fake_session(
            [FakeResponse(403, text="User does not have access to this resource.")]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.list_organization_users", {"organization_id": 9}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "does not have access" in str(exc.value)

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.list_projects", {"workspace_id": 999}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.list_workspaces", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestVerify:
    def test_verify_gets_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "toggl.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/me")

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, text="Unauthorized")])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "toggl.get_me")
        assert not cap.get("destructive")


class TestMeWorkspaces:
    def test_get_me(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": 7, "fullname": "Ada", "default_workspace_id": 42},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("toggl.get_me", {}, _credentials())
        assert result["user"]["id"] == 7
        assert result["user"]["default_workspace_id"] == 42

    def test_get_me_drops_api_token(self):
        # Toggl /me echoes api_token; the adapter must scrub it before
        # the response reaches an agent.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 7,
                        "fullname": "Ada",
                        "api_token": "STOLEN_TOKEN",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("toggl.get_me", {}, _credentials())
        assert "api_token" not in result["user"]
        assert result["user"]["id"] == 7

    def test_list_workspaces(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 42, "name": "Acme"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("toggl.list_workspaces", {}, _credentials())
        assert result["workspaces"][0]["id"] == 42
        assert _call(session)[:2] == ("GET", f"{API_BASE}/me/workspaces")


class TestProjectsClientsTags:
    def test_list_projects_requires_workspace(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.list_projects", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_projects(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "name": "Web"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.list_projects",
            {"workspace_id": 42, "active": True},
            _credentials(),
        )
        assert result["projects"][0]["id"] == 1
        params = session.request.call_args.kwargs.get("params")
        assert params == {"active": "true"}

    def test_list_projects_pagination(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "name": "Web"}])]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "toggl.list_projects",
            {"workspace_id": 42, "page": 2, "per_page": 50},
            _credentials(),
        )
        params = session.request.call_args.kwargs.get("params")
        assert params == {"page": "2", "per_page": "50"}

    def test_list_projects_per_page_clamped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "toggl.list_projects",
            {"workspace_id": 42, "per_page": 9999},
            _credentials(),
        )
        params = session.request.call_args.kwargs.get("params")
        assert params == {"per_page": "200"}

    def test_list_clients(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 5, "name": "Globex"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.list_clients", {"workspace_id": 42}, _credentials()
        )
        assert result["clients"][0]["name"] == "Globex"

    def test_list_tags(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 9, "name": "billable"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.list_tags", {"workspace_id": 42}, _credentials()
        )
        assert result["tags"][0]["name"] == "billable"


class TestTimeEntries:
    def test_list_time_entries(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 100, "description": "code"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.list_time_entries",
            {"start_date": "2026-05-01", "end_date": "2026-05-19"},
            _credentials(),
        )
        assert result["time_entries"][0]["id"] == 100
        params = session.request.call_args.kwargs.get("params")
        assert params == {"start_date": "2026-05-01", "end_date": "2026-05-19"}

    def test_list_time_entries_cursor_params(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "toggl.list_time_entries",
            {"since": 1700000000, "before": "2026-05-19", "meta": True},
            _credentials(),
        )
        params = session.request.call_args.kwargs.get("params")
        assert params == {"since": "1700000000", "before": "2026-05-19", "meta": "true"}

    def test_get_current_running(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 200, "duration": -1})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("toggl.get_current_time_entry", {}, _credentials())
        assert result["time_entry"]["duration"] == -1

    def test_get_current_none(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("toggl.get_current_time_entry", {}, _credentials())
        assert result["time_entry"] is None

    def test_start_requires_workspace(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.start_time_entry", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_start(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": 300, "duration": -1, "description": "writing"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.start_time_entry",
            {
                "workspace_id": 42,
                "project_id": 1,
                "description": "writing",
                "start": "2026-05-19T10:00:00Z",
                "billable": True,
                "tags": ["focus"],
            },
            _credentials(),
        )
        assert result["time_entry"]["id"] == 300
        body = session.request.call_args.kwargs["json"]
        assert body["workspace_id"] == 42
        assert body["duration"] == -1
        assert body["start"] == "2026-05-19T10:00:00Z"
        assert body["created_with"] == CREATED_WITH
        assert body["project_id"] == 1
        assert body["description"] == "writing"
        assert body["billable"] is True
        assert body["tags"] == ["focus"]

    def test_start_defaults_start_to_now(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 301, "duration": -1})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "toggl.start_time_entry",
            {"workspace_id": 42},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert "start" in body and body["start"].endswith("Z")

    def test_stop(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 300, "duration": 1800})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.stop_time_entry",
            {"workspace_id": 42, "time_entry_id": 300},
            _credentials(),
        )
        assert result["time_entry"]["duration"] == 1800
        call = session.request.call_args
        assert call.args[0] == "PATCH"

    def test_create_requires_duration_or_stop(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.create_time_entry",
                {"workspace_id": 42, "start": "2026-05-19T10:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_with_duration(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 400, "duration": 3600})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "toggl.create_time_entry",
            {
                "workspace_id": 42,
                "start": "2026-05-19T10:00:00Z",
                "duration": 3600,
                "description": "review",
                "project_id": 1,
            },
            _credentials(),
        )
        assert result["time_entry"]["id"] == 400
        body = session.request.call_args.kwargs["json"]
        assert body["duration"] == 3600
        assert body["start"] == "2026-05-19T10:00:00Z"
        assert body["created_with"] == CREATED_WITH
        assert body["project_id"] == 1

    def test_create_with_stop(self):
        session = fake_session([FakeResponse(200, json_body={"id": 401})])
        adapter = _adapter_with(session)
        adapter.execute(
            "toggl.create_time_entry",
            {
                "workspace_id": 42,
                "start": "2026-05-19T10:00:00Z",
                "stop": "2026-05-19T11:00:00Z",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["stop"] == "2026-05-19T11:00:00Z"
        assert "duration" not in body


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _run(capability, params, responses):
    session = fake_session(responses)
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    return result, session


class TestIdValidation:
    @pytest.mark.parametrize("bad", ["../me", "1/2", -1, 0, True, "abc", 1.5])
    def test_rejects_non_integer_path_ids(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.get_project",
                {"workspace_id": 42, "project_id": bad},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_accepts_numeric_string(self):
        result, session = _run(
            "toggl.get_workspace",
            {"workspace_id": "42"},
            [FakeResponse(200, json_body={"id": 42})],
        )
        assert _call(session)[1] == f"{API_BASE}/workspaces/42"
        assert result["workspace"]["id"] == 42


class TestMe:
    def test_update_me(self):
        result, session = _run(
            "toggl.update_me",
            {"fullname": "Ada L", "timezone": "Europe/Copenhagen"},
            [
                FakeResponse(
                    200, json_body={"id": 7, "fullname": "Ada L", "api_token": "SECRET"}
                )
            ],
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/me"
        assert kwargs["json"] == {"fullname": "Ada L", "timezone": "Europe/Copenhagen"}
        assert result["user"]["fullname"] == "Ada L"
        assert "api_token" not in result["user"]

    def test_update_me_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("toggl.update_me", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_organizations(self):
        result, session = _run(
            "toggl.list_organizations",
            {},
            [FakeResponse(200, json_body=[{"id": 3, "name": "Org"}])],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/me/organizations")
        assert result["organizations"][0]["id"] == 3

    def test_get_quota(self):
        result, session = _run(
            "toggl.get_quota",
            {},
            [FakeResponse(200, json_body=[{"organization_id": 3, "remaining": 29}])],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/me/quota")
        assert result["quotas"][0]["remaining"] == 29

    def test_get_preferences(self):
        result, session = _run(
            "toggl.get_preferences",
            {},
            [FakeResponse(200, json_body={"date_format": "YYYY-MM-DD"})],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/me/preferences")
        assert result["preferences"]["date_format"] == "YYYY-MM-DD"

    def test_list_my_projects(self):
        result, session = _run(
            "toggl.list_my_projects",
            {"include_archived": True, "since": 1700000000},
            [FakeResponse(200, json_body=[{"id": 1}])],
        )
        method, url, kwargs = _call(session)
        assert url == f"{API_BASE}/me/projects"
        assert kwargs["params"] == {"include_archived": "true", "since": "1700000000"}
        assert result["projects"] == [{"id": 1}]

    def test_list_my_tasks(self):
        result, session = _run(
            "toggl.list_my_tasks",
            {"include_not_active": False, "meta": True, "offset": 10, "per_page": 500},
            [FakeResponse(200, json_body=[{"id": 5}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/me/tasks"
        assert kwargs["params"] == {
            "include_not_active": "false",
            "meta": "true",
            "offset": "10",
            "per_page": "200",
        }
        assert result["tasks"][0]["id"] == 5

    def test_list_my_tags_and_clients(self):
        result, session = _run(
            "toggl.list_my_tags",
            {"since": 5},
            [FakeResponse(200, json_body=[{"id": 9}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/me/tags"
        assert kwargs["params"] == {"since": "5"}
        assert result["tags"][0]["id"] == 9

        result, session = _run(
            "toggl.list_my_clients", {}, [FakeResponse(200, json_body=[{"id": 4}])]
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/me/clients"
        assert "params" not in kwargs
        assert result["clients"][0]["id"] == 4


class TestWorkspaces:
    def test_list_workspaces_scrubs_tokens(self):
        result, _ = _run(
            "toggl.list_workspaces",
            {},
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 42,
                            "name": "Acme",
                            "api_token": "WS_TOKEN",
                            "ical_url": "/ical/workspace_user/abc",
                        }
                    ],
                )
            ],
        )
        assert result["workspaces"] == [{"id": 42, "name": "Acme"}]

    def test_get_workspace_scrubs_tokens(self):
        result, session = _run(
            "toggl.get_workspace",
            {"workspace_id": 42},
            [
                FakeResponse(
                    200, json_body={"id": 42, "api_token": "X", "ical_url": "u"}
                )
            ],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/workspaces/42")
        assert result["workspace"] == {"id": 42}

    def test_list_workspace_users(self):
        result, session = _run(
            "toggl.list_workspace_users",
            {"workspace_id": 42, "exclude_deleted": True},
            [FakeResponse(200, json_body=[{"id": 7, "fullname": "Ada"}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/workspaces/42/users"
        assert kwargs["params"] == {"exclude_deleted": "true"}
        assert result["users"][0]["fullname"] == "Ada"


class TestProjects:
    def test_get_project(self):
        result, session = _run(
            "toggl.get_project",
            {"workspace_id": 42, "project_id": 1},
            [FakeResponse(200, json_body={"id": 1, "name": "Web"})],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/workspaces/42/projects/1")
        assert result["project"]["name"] == "Web"

    def test_create_project(self):
        result, session = _run(
            "toggl.create_project",
            {
                "workspace_id": 42,
                "name": "Web",
                "client_id": 5,
                "is_private": False,
                "color": "#06aaf5",
            },
            [FakeResponse(200, json_body={"id": 11, "name": "Web"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/projects")
        assert kwargs["json"] == {
            "name": "Web",
            "client_id": 5,
            "is_private": False,
            "color": "#06aaf5",
        }
        assert result["project"]["id"] == 11

    def test_create_project_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.create_project", {"workspace_id": 42}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_project(self):
        result, session = _run(
            "toggl.update_project",
            {"workspace_id": 42, "project_id": 11, "active": False},
            [FakeResponse(200, json_body={"id": 11, "active": False})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/42/projects/11")
        assert kwargs["json"] == {"active": False}
        assert result["project"]["active"] is False

    def test_update_project_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.update_project",
                {"workspace_id": 42, "project_id": 11},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_project(self):
        result, session = _run(
            "toggl.delete_project",
            {
                "workspace_id": 42,
                "project_id": 11,
                "time_entry_deletion_mode": "unassign",
            },
            [FakeResponse(200, json_body=11)],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/workspaces/42/projects/11")
        assert kwargs["params"] == {"teDeletionMode": "unassign"}
        assert result == {"deleted": True, "project_id": 11}

    def test_pin_project(self):
        result, session = _run(
            "toggl.pin_project",
            {"workspace_id": 42, "project_id": 11, "pin": True},
            [FakeResponse(200, text="")],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/projects/11/pin")
        assert kwargs["json"] == {"pin": True}
        assert result == {"project_id": 11, "pinned": True}


class TestProjectUsers:
    def test_list_project_users(self):
        result, session = _run(
            "toggl.list_project_users",
            {"workspace_id": 42, "project_ids": [1, 2], "user_id": 7},
            [FakeResponse(200, json_body=[{"id": 70, "project_id": 1}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/workspaces/42/project_users"
        assert kwargs["params"] == {"project_ids": "1,2", "user_id": "7"}
        assert result["project_users"][0]["id"] == 70

    def test_add_project_user(self):
        result, session = _run(
            "toggl.add_project_user",
            {"workspace_id": 42, "project_id": 1, "user_id": 7, "manager": True},
            [FakeResponse(200, json_body={"id": 70})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/project_users")
        assert kwargs["json"] == {"project_id": 1, "user_id": 7, "manager": True}
        assert result["project_user"]["id"] == 70

    def test_update_project_user(self):
        result, session = _run(
            "toggl.update_project_user",
            {"workspace_id": 42, "project_user_id": 70, "rate": 100.0},
            [FakeResponse(200, json_body={"id": 70, "rate": 100.0})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/42/project_users/70")
        assert kwargs["json"] == {"rate": 100.0}
        assert result["project_user"]["rate"] == 100.0

    def test_remove_project_user(self):
        result, session = _run(
            "toggl.remove_project_user",
            {"workspace_id": 42, "project_user_id": 70},
            [FakeResponse(200, text="")],
        )
        assert _call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/workspaces/42/project_users/70",
        )
        assert result == {"deleted": True, "project_user_id": 70}


class TestTasks:
    def test_list_tasks(self):
        result, session = _run(
            "toggl.list_tasks",
            {
                "workspace_id": 42,
                "project_id": 1,
                "active": True,
                "search": "review",
                "sort_field": "created_at",
                "page": 2,
                "per_page": 20,
            },
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": 5}],
                        "page": 2,
                        "per_page": 20,
                        "total_count": 21,
                    },
                )
            ],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/workspaces/42/tasks"
        assert kwargs["params"] == {
            "pid": "1",
            "active": "true",
            "search": "review",
            "sort_field": "created_at",
            "page": "2",
            "per_page": "20",
        }
        assert result == {
            "tasks": [{"id": 5}],
            "page": 2,
            "per_page": 20,
            "total_count": 21,
        }

    def test_list_project_tasks(self):
        result, session = _run(
            "toggl.list_project_tasks",
            {"workspace_id": 42, "project_id": 1, "active": False},
            [FakeResponse(200, json_body=[{"id": 5, "name": "Design"}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/workspaces/42/projects/1/tasks"
        assert kwargs["params"] == {"active": "false"}
        assert result["tasks"][0]["name"] == "Design"

    def test_get_task(self):
        result, session = _run(
            "toggl.get_task",
            {"workspace_id": 42, "project_id": 1, "task_id": 5},
            [FakeResponse(200, json_body={"id": 5})],
        )
        assert _call(session)[:2] == (
            "GET",
            f"{API_BASE}/workspaces/42/projects/1/tasks/5",
        )
        assert result["task"]["id"] == 5

    def test_create_task(self):
        result, session = _run(
            "toggl.create_task",
            {
                "workspace_id": 42,
                "project_id": 1,
                "name": "Design",
                "estimated_seconds": 3600,
            },
            [FakeResponse(200, json_body={"id": 5, "name": "Design"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/projects/1/tasks")
        assert kwargs["json"] == {"name": "Design", "estimated_seconds": 3600}
        assert result["task"]["id"] == 5

    def test_update_task(self):
        result, session = _run(
            "toggl.update_task",
            {"workspace_id": 42, "project_id": 1, "task_id": 5, "active": False},
            [FakeResponse(200, json_body={"id": 5, "active": False})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/42/projects/1/tasks/5")
        assert kwargs["json"] == {"active": False}
        assert result["task"]["active"] is False

    def test_delete_task(self):
        result, session = _run(
            "toggl.delete_task",
            {"workspace_id": 42, "project_id": 1, "task_id": 5},
            [FakeResponse(200, text="")],
        )
        assert _call(session)[0] == "DELETE"
        assert result == {"deleted": True, "task_id": 5}


class TestClients:
    def test_list_clients_filters(self):
        result, session = _run(
            "toggl.list_clients",
            {"workspace_id": 42, "status": "both", "name": "glo"},
            [FakeResponse(200, json_body=[{"id": 5}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/workspaces/42/clients"
        assert kwargs["params"] == {"status": "both", "name": "glo"}

    def test_get_client(self):
        result, session = _run(
            "toggl.get_client",
            {"workspace_id": 42, "client_id": 5},
            [FakeResponse(200, json_body={"id": 5, "name": "Globex"})],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/workspaces/42/clients/5")
        assert result["client"]["name"] == "Globex"

    def test_create_client(self):
        result, session = _run(
            "toggl.create_client",
            {"workspace_id": 42, "name": "Globex", "notes": "net 30"},
            [FakeResponse(200, json_body={"id": 5})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/clients")
        assert kwargs["json"] == {"name": "Globex", "notes": "net 30"}
        assert result["client"]["id"] == 5

    def test_update_client(self):
        result, session = _run(
            "toggl.update_client",
            {"workspace_id": 42, "client_id": 5, "name": "Globex Inc"},
            [FakeResponse(200, json_body={"id": 5, "name": "Globex Inc"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/42/clients/5")
        assert kwargs["json"] == {"name": "Globex Inc"}

    def test_delete_client(self):
        result, session = _run(
            "toggl.delete_client",
            {"workspace_id": 42, "client_id": 5},
            [FakeResponse(200, text="")],
        )
        assert _call(session)[:2] == ("DELETE", f"{API_BASE}/workspaces/42/clients/5")
        assert result == {"deleted": True, "client_id": 5}

    def test_archive_client(self):
        result, session = _run(
            "toggl.archive_client",
            {"workspace_id": 42, "client_id": 5},
            [FakeResponse(200, json_body=[1, 2])],
        )
        assert _call(session)[:2] == (
            "POST",
            f"{API_BASE}/workspaces/42/clients/5/archive",
        )
        assert result == {"archived_project_ids": [1, 2]}

    def test_restore_client(self):
        result, session = _run(
            "toggl.restore_client",
            {"workspace_id": 42, "client_id": 5, "project_ids": [1]},
            [FakeResponse(200, json_body={"id": 5, "archived": False})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/clients/5/restore")
        assert kwargs["json"] == {"projects": [1]}
        assert result["client"]["archived"] is False


class TestTagWrites:
    def test_create_tag(self):
        result, session = _run(
            "toggl.create_tag",
            {"workspace_id": 42, "name": "focus"},
            [FakeResponse(200, json_body={"id": 9, "name": "focus"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/42/tags")
        assert kwargs["json"] == {"name": "focus"}
        assert result["tag"]["id"] == 9

    def test_update_tag(self):
        result, session = _run(
            "toggl.update_tag",
            {"workspace_id": 42, "tag_id": 9, "name": "deep"},
            [FakeResponse(200, json_body={"id": 9, "name": "deep"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/42/tags/9")
        assert kwargs["json"] == {"name": "deep"}
        assert result["tag"]["name"] == "deep"

    def test_delete_tag(self):
        result, session = _run(
            "toggl.delete_tag",
            {"workspace_id": 42, "tag_id": 9},
            [FakeResponse(200, text="")],
        )
        assert _call(session)[:2] == ("DELETE", f"{API_BASE}/workspaces/42/tags/9")
        assert result == {"deleted": True, "tag_id": 9}


class TestTimeEntryWrites:
    def test_get_time_entry(self):
        result, session = _run(
            "toggl.get_time_entry",
            {"time_entry_id": 300, "meta": True},
            [FakeResponse(200, json_body={"id": 300})],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/me/time_entries/300"
        assert kwargs["params"] == {"meta": "true"}
        assert result["time_entry"]["id"] == 300

    def test_update_time_entry(self):
        result, session = _run(
            "toggl.update_time_entry",
            {
                "workspace_id": 42,
                "time_entry_id": 300,
                "description": "fixed",
                "tags": ["focus"],
                "tag_action": "add",
            },
            [FakeResponse(200, json_body={"id": 300, "description": "fixed"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/42/time_entries/300")
        assert kwargs["json"] == {
            "description": "fixed",
            "tags": ["focus"],
            "tag_action": "add",
            "workspace_id": 42,
        }
        assert result["time_entry"]["description"] == "fixed"

    def test_update_time_entry_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.update_time_entry",
                {"workspace_id": 42, "time_entry_id": 300},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_update_time_entries(self):
        result, session = _run(
            "toggl.bulk_update_time_entries",
            {
                "workspace_id": 42,
                "time_entry_ids": [300, 301],
                "operations": [
                    {"op": "replace", "path": "/project_id", "value": 1},
                    {"op": "add", "path": "/tags", "value": ["focus"]},
                ],
            },
            [FakeResponse(200, json_body={"success": [300], "failure": [{"id": 301}]})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "PATCH",
            f"{API_BASE}/workspaces/42/time_entries/300,301",
        )
        assert kwargs["json"] == [
            {"op": "replace", "path": "/project_id", "value": 1},
            {"op": "add", "path": "/tags", "value": ["focus"]},
        ]
        assert result == {"success": [300], "failure": [{"id": 301}]}

    @pytest.mark.parametrize(
        "operation",
        [
            {"op": "move", "path": "/description", "value": "x"},
            {"op": "replace", "path": "/workspace_id", "value": 1},
            "replace",
        ],
    )
    def test_bulk_update_rejects_bad_operations(self, operation):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.bulk_update_time_entries",
                {"workspace_id": 42, "time_entry_ids": [1], "operations": [operation]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_update_caps_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.bulk_update_time_entries",
                {
                    "workspace_id": 42,
                    "time_entry_ids": list(range(1, 102)),
                    "operations": [
                        {"op": "replace", "path": "/billable", "value": True}
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_time_entry(self):
        result, session = _run(
            "toggl.delete_time_entry",
            {"workspace_id": 42, "time_entry_id": 300},
            [FakeResponse(200, text="")],
        )
        assert _call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/workspaces/42/time_entries/300",
        )
        assert result == {"deleted": True, "time_entry_id": 300}

    def test_delete_time_entry_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.delete_time_entry",
                {"workspace_id": 42, "time_entry_id": 300},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestOrganizations:
    def test_get_organization(self):
        result, session = _run(
            "toggl.get_organization",
            {"organization_id": 3},
            [FakeResponse(200, json_body={"id": 3, "name": "Org"})],
        )
        assert _call(session)[:2] == ("GET", f"{API_BASE}/organizations/3")
        assert result["organization"]["name"] == "Org"

    def test_list_organization_users(self):
        result, session = _run(
            "toggl.list_organization_users",
            {
                "organization_id": 3,
                "filter": "ada",
                "active_status": ["active", "invited"],
                "only_admins": True,
                "workspace_ids": [42],
                "page": 1,
                "per_page": 25,
            },
            [FakeResponse(200, json_body=[{"id": 1, "name": "Ada"}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/organizations/3/users"
        assert kwargs["params"] == {
            "filter": "ada",
            "active_status": "active,invited",
            "only_admins": "true",
            "workspaces": "42",
            "page": "1",
            "per_page": "25",
        }
        assert result["users"][0]["name"] == "Ada"


class TestReports:
    def test_detailed_report_paging(self):
        result, session = _run(
            "toggl.get_detailed_report",
            {
                "workspace_id": 42,
                "start_date": "2026-05-01",
                "end_date": "2026-05-31",
                "project_ids": [1],
                "page_size": 100,
                "first_id": 9,
            },
            [
                FakeResponse(
                    200,
                    json_body=[{"user_id": 7, "time_entries": [{"id": 300}]}],
                    headers={"X-Next-ID": "301", "X-Next-Row-Number": "101"},
                )
            ],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{REPORTS_BASE}/workspace/42/search/time_entries",
        )
        assert kwargs["json"] == {
            "start_date": "2026-05-01",
            "end_date": "2026-05-31",
            "project_ids": [1],
            "page_size": 100,
            "first_id": 9,
        }
        assert kwargs["auth"] == ("TOK", "api_token")
        assert result["rows"][0]["user_id"] == 7
        assert result["next_id"] == 301
        assert result["next_row_number"] == 101
        assert result["next_timestamp"] is None

    def test_detailed_report_totals(self):
        result, session = _run(
            "toggl.get_detailed_report_totals",
            {"workspace_id": 42, "start_date": "2026-05-01", "granularity": "week"},
            [FakeResponse(200, json_body={"seconds": 3600})],
        )
        method, url, kwargs = _call(session)
        assert url == f"{REPORTS_BASE}/workspace/42/search/time_entries/totals"
        assert kwargs["json"] == {"start_date": "2026-05-01", "granularity": "week"}
        assert result["totals"]["seconds"] == 3600

    def test_summary_report(self):
        result, session = _run(
            "toggl.get_summary_report",
            {
                "workspace_id": 42,
                "start_date": "2026-05-01",
                "grouping": "clients",
                "sub_grouping": "projects",
            },
            [FakeResponse(200, json_body={"groups": [{"id": 5}]})],
        )
        _, url, kwargs = _call(session)
        assert url == f"{REPORTS_BASE}/workspace/42/summary/time_entries"
        assert kwargs["json"] == {
            "start_date": "2026-05-01",
            "grouping": "clients",
            "sub_grouping": "projects",
        }
        assert result["report"]["groups"][0]["id"] == 5

    def test_weekly_report(self):
        result, session = _run(
            "toggl.get_weekly_report",
            {"workspace_id": 42, "start_date": "2026-05-04", "user_ids": [7]},
            [FakeResponse(200, json_body=[{"user_id": 7, "seconds": [0, 3600]}])],
        )
        _, url, kwargs = _call(session)
        assert url == f"{REPORTS_BASE}/workspace/42/weekly/time_entries"
        assert kwargs["json"] == {"start_date": "2026-05-04", "user_ids": [7]}
        assert result["rows"][0]["user_id"] == 7

    def test_project_summary_report(self):
        result, session = _run(
            "toggl.get_project_summary_report",
            {"workspace_id": 42, "project_id": 1, "start_date": "2026-05-01"},
            [FakeResponse(200, json_body={"seconds": 7200})],
        )
        _, url, kwargs = _call(session)
        assert url == f"{REPORTS_BASE}/workspace/42/projects/1/summary"
        assert kwargs["json"] == {"start_date": "2026-05-01"}
        assert result["summary"]["seconds"] == 7200

    def test_report_ignores_unknown_fields(self):
        _, session = _run(
            "toggl.get_weekly_report",
            {"workspace_id": 42, "order_by": "date", "grouping": "users"},
            [FakeResponse(200, json_body=[])],
        )
        assert _call(session)[2]["json"] == {}


class TestWebhooks:
    def test_list_event_filters(self):
        result, session = _run(
            "toggl.list_webhook_event_filters",
            {},
            [FakeResponse(200, json_body={"project": ["created", "deleted"]})],
        )
        assert _call(session)[:2] == ("GET", f"{WEBHOOKS_BASE}/event_filters")
        assert result["event_filters"]["project"] == ["created", "deleted"]

    def test_get_limits(self):
        result, session = _run(
            "toggl.get_webhook_limits",
            {"workspace_id": 42},
            [FakeResponse(200, json_body={"max_webhooks": 5})],
        )
        assert _call(session)[:2] == ("GET", f"{WEBHOOKS_BASE}/limits/42")
        assert result["limits"]["max_webhooks"] == 5

    def test_list_subscriptions_scrubs_secret(self):
        result, session = _run(
            "toggl.list_webhook_subscriptions",
            {"workspace_id": 42},
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"subscription_id": 8, "description": "x", "secret": "S"}
                    ],
                )
            ],
        )
        assert _call(session)[:2] == ("GET", f"{WEBHOOKS_BASE}/subscriptions/42")
        assert result["subscriptions"] == [{"subscription_id": 8, "description": "x"}]

    def test_create_subscription(self):
        result, session = _run(
            "toggl.create_webhook_subscription",
            {
                "workspace_id": 42,
                "url_callback": "https://example.com/hook",
                "description": "sync",
                "event_filters": [{"entity": "time_entry", "action": "*"}],
            },
            [FakeResponse(200, json_body={"subscription_id": 8, "secret": "S"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{WEBHOOKS_BASE}/subscriptions/42")
        assert kwargs["json"] == {
            "url_callback": "https://example.com/hook",
            "description": "sync",
            "event_filters": [{"entity": "time_entry", "action": "*"}],
            "enabled": True,
        }
        assert result["subscription"] == {"subscription_id": 8}

    def test_create_subscription_requires_filters(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.create_webhook_subscription",
                {
                    "workspace_id": 42,
                    "url_callback": "https://example.com/hook",
                    "description": "sync",
                    "event_filters": [{"entity": "project"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_subscription(self):
        result, session = _run(
            "toggl.update_webhook_subscription",
            {
                "workspace_id": 42,
                "subscription_id": 8,
                "url_callback": "https://example.com/v2",
                "description": "sync",
                "event_filters": [{"entity": "project", "action": "created"}],
                "enabled": False,
            },
            [FakeResponse(200, json_body={"subscription_id": 8, "secret": "S"})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{WEBHOOKS_BASE}/subscriptions/42/8")
        assert kwargs["json"]["enabled"] is False
        assert kwargs["json"]["url_callback"] == "https://example.com/v2"
        assert "secret" not in result["subscription"]

    def test_update_subscription_keeps_enabled_when_omitted(self):
        result, session = _run(
            "toggl.update_webhook_subscription",
            {
                "workspace_id": 42,
                "subscription_id": 8,
                "url_callback": "https://example.com/v2",
                "description": "new label",
                "event_filters": [{"entity": "project", "action": "created"}],
            },
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"subscription_id": 7, "enabled": True},
                        {"subscription_id": 8, "enabled": False, "secret": "S"},
                    ],
                ),
                FakeResponse(200, json_body={"subscription_id": 8, "enabled": False}),
            ],
        )
        calls = session.request.call_args_list
        assert calls[0].args[:2] == ("GET", f"{WEBHOOKS_BASE}/subscriptions/42")
        assert calls[1].args[:2] == ("PUT", f"{WEBHOOKS_BASE}/subscriptions/42/8")
        assert calls[1].kwargs["json"]["enabled"] is False
        assert calls[1].kwargs["json"]["description"] == "new label"
        assert result["subscription"]["enabled"] is False

    def test_update_subscription_missing_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"subscription_id": 7, "enabled": True}])]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.update_webhook_subscription",
                {
                    "workspace_id": 42,
                    "subscription_id": 8,
                    "url_callback": "https://example.com/v2",
                    "description": "sync",
                    "event_filters": [{"entity": "project", "action": "created"}],
                },
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_set_enabled(self):
        result, session = _run(
            "toggl.set_webhook_subscription_enabled",
            {"workspace_id": 42, "subscription_id": 8, "enabled": False},
            [FakeResponse(200, json_body={"subscription_id": 8, "enabled": False})],
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{WEBHOOKS_BASE}/subscriptions/42/8")
        assert kwargs["json"] == {"enabled": False}
        assert result["subscription"]["enabled"] is False

    def test_delete_subscription(self):
        result, session = _run(
            "toggl.delete_webhook_subscription",
            {"workspace_id": 42, "subscription_id": 8},
            [FakeResponse(200, json_body={"subscription_id": 8, "secret": "S"})],
        )
        assert _call(session)[:2] == ("DELETE", f"{WEBHOOKS_BASE}/subscriptions/42/8")
        assert result == {"deleted": True, "subscription_id": 8}

    def test_ping_subscription(self):
        result, session = _run(
            "toggl.ping_webhook_subscription",
            {"workspace_id": 42, "subscription_id": 8},
            [FakeResponse(200, json_body={"status": "ok"})],
        )
        assert _call(session)[:2] == ("POST", f"{WEBHOOKS_BASE}/ping/42/8")
        assert result["result"]["status"] == "ok"


class TestCapabilityDeclarations:
    @pytest.mark.parametrize(
        "capability_id,ops",
        [
            ("toggl.bulk_update_time_entries", ["add", "remove", "replace"]),
            ("toggl.bulk_update_projects", ["add", "remove", "replace"]),
            ("toggl.bulk_update_tasks", ["add", "remove", "replace"]),
            ("toggl.bulk_update_organization_group", ["add", "remove"]),
        ],
    )
    def test_bulk_patch_schemas_enumerate_paths(self, capability_id, ops):
        from capabilities import (
            CAPABILITIES,
            GROUP_PATCH_PATHS,
            PROJECT_PATCH_PATHS,
            TASK_PATCH_PATHS,
            TIME_ENTRY_PATCH_PATHS,
        )

        paths = {
            "toggl.bulk_update_time_entries": TIME_ENTRY_PATCH_PATHS,
            "toggl.bulk_update_projects": PROJECT_PATCH_PATHS,
            "toggl.bulk_update_tasks": TASK_PATCH_PATHS,
            "toggl.bulk_update_organization_group": GROUP_PATCH_PATHS,
        }[capability_id]
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability_id)
        item = cap["parameter_schema"]["properties"]["operations"]["items"]
        assert item["properties"]["path"]["enum"] == list(paths)
        assert item["properties"]["op"]["enum"] == ops

    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in str(exc), cap["capability_id"]

    def test_writes_are_not_read(self):
        from capabilities import CAPABILITIES

        write_verbs = (
            "create_",
            "update_",
            "delete_",
            "start_",
            "stop_",
            "add_",
            "remove_",
            "archive_",
            "restore_",
            "pin_",
            "set_",
            "ping_",
            "bulk_",
            "accept_",
            "reject_",
            "resend_",
            "respond_",
            "validate_",
        )
        for cap in CAPABILITIES:
            name = cap["capability_id"].split(".", 1)[1]
            if name.startswith(write_verbs):
                assert cap["effect"] in ("write", "destructive"), cap["capability_id"]
            else:
                assert cap["effect"] == "read", cap["capability_id"]


INSIGHTS = "https://api.track.toggl.com/insights/api/v1"
WS_URL = f"{API_BASE}/workspaces/42"
ORG_URL = f"{API_BASE}/organizations/9"
RPT_URL = f"{REPORTS_BASE}/workspace/42"
OPS = [{"op": "replace", "path": "/active", "value": False}]

# (capability, params, response body, method, url, expected json, expected query, result key)
_ENDPOINT_CASES = [
    (
        "list_countries",
        {},
        [{"id": 1}],
        "GET",
        f"{API_BASE}/countries",
        None,
        None,
        "countries",
    ),
    (
        "list_country_subdivisions",
        {"country_id": 70},
        [{"name": "Hovedstaden"}],
        "GET",
        f"{API_BASE}/countries/70/subdivisions",
        None,
        None,
        "subdivisions",
    ),
    (
        "list_currencies",
        {},
        [{"iso_code": "EUR"}],
        "GET",
        f"{API_BASE}/currencies",
        None,
        None,
        "currencies",
    ),
    (
        "list_timezones",
        {},
        ["UTC"],
        "GET",
        f"{API_BASE}/timezones",
        None,
        None,
        "timezones",
    ),
    (
        "list_timezone_offsets",
        {},
        [{"name": "UTC", "utc": "+00:00"}],
        "GET",
        f"{API_BASE}/timezones/offsets",
        None,
        None,
        "timezones",
    ),
    (
        "list_my_workspaces",
        {"since": 100},
        [{"id": 42}],
        "GET",
        f"{API_BASE}/me/workspaces",
        None,
        {"since": "100"},
        "workspaces",
    ),
    (
        "list_my_projects_paginated",
        {"start_project_id": 5, "per_page": 50},
        [{"id": 6}, {"id": 7}],
        "GET",
        f"{API_BASE}/me/projects/paginated",
        None,
        {"start_project_id": "5", "per_page": "50"},
        "projects",
    ),
    (
        "list_my_timesheets",
        {},
        [{"timesheet_id": 1}],
        "GET",
        f"{API_BASE}/me/timesheets",
        None,
        None,
        "timesheets",
    ),
    (
        "update_preferences",
        {
            "date_format": "YYYY-MM-DD",
            "send_weekly_report": False,
            "remember_last_project": True,
            "bogus": 1,
        },
        None,
        "POST",
        f"{API_BASE}/me/preferences",
        {
            "date_format": "YYYY-MM-DD",
            "send_weekly_report": False,
            "remember_last_project": "true",
        },
        None,
        "preferences",
    ),
    (
        "list_time_entry_sharing",
        {"time_entries": [{"workspace_id": 42, "time_entry_id": 300}]},
        [{"time_entry_id": 300, "user_id": 8}],
        "POST",
        f"{API_BASE}/me/time_entries_shared_with",
        [{"workspace_id": 42, "time_entry_id": 300}],
        None,
        "sharing",
    ),
    (
        "get_invitation",
        {"invitation_code": "abc-123"},
        {"code": "abc-123", "organization_id": 9},
        "GET",
        f"{API_BASE}/invitations/abc-123",
        None,
        None,
        "invitation",
    ),
    (
        "list_favorites",
        {},
        [{"favorite_id": 3}],
        "GET",
        f"{API_BASE}/me/favorites",
        None,
        None,
        "favorites",
    ),
    (
        "list_favorites",
        {"workspace_id": 42, "since": 5},
        [{"favorite_id": 3}],
        "GET",
        f"{WS_URL}/favorites",
        None,
        {"since": "5"},
        "favorites",
    ),
    (
        "create_favorite",
        {
            "workspace_id": 42,
            "description": "Standup",
            "project_id": 1,
            "tag_ids": [2],
            "meta": True,
        },
        {"favorite_id": 3},
        "POST",
        f"{WS_URL}/favorites",
        {"description": "Standup", "project_id": 1, "tag_ids": [2]},
        {"meta": "true"},
        "favorite",
    ),
    (
        "update_favorite",
        {"workspace_id": 42, "favorite_id": 3, "rank": 1},
        {"favorite_id": 3},
        "PUT",
        f"{WS_URL}/favorites",
        {"rank": 1, "favorite_id": 3},
        None,
        "favorite",
    ),
    (
        "delete_favorite",
        {"workspace_id": 42, "favorite_id": 3},
        None,
        "DELETE",
        f"{WS_URL}/favorites/3",
        None,
        None,
        "deleted",
    ),
    (
        "create_suggested_favorites",
        {"workspace_id": 42},
        [{"favorite_id": 4}],
        "POST",
        f"{WS_URL}/favorites/suggestions",
        None,
        None,
        "favorites",
    ),
    (
        "create_organization",
        {"name": "Acme", "workspace_name": "Main"},
        {"id": 9},
        "POST",
        f"{API_BASE}/organizations",
        {"name": "Acme", "workspace_name": "Main"},
        None,
        "organization",
    ),
    (
        "update_organization",
        {"organization_id": 9, "name": "Acme 2"},
        None,
        "PUT",
        ORG_URL,
        {"name": "Acme 2"},
        None,
        "organization",
    ),
    (
        "accept_organization_invitation",
        {"invitation_code": "abc"},
        None,
        "POST",
        f"{API_BASE}/organizations/invitations/abc/accept",
        None,
        None,
        "accepted",
    ),
    (
        "reject_organization_invitation",
        {"invitation_code": "abc"},
        None,
        "POST",
        f"{API_BASE}/organizations/invitations/abc/reject",
        None,
        None,
        "rejected",
    ),
    (
        "get_organization_owner",
        {"organization_id": 9},
        {"user_id": 7},
        "GET",
        f"{ORG_URL}/owner",
        None,
        None,
        "owner",
    ),
    (
        "list_organization_roles",
        {"organization_id": 9, "include_permissions": True},
        [{"role_id": 1}],
        "GET",
        f"{ORG_URL}/roles",
        None,
        {"include_permissions": "true"},
        "roles",
    ),
    (
        "list_audit_logs",
        {
            "organization_id": 9,
            "from": "2026-05-01T00:00:00Z",
            "to": "2026-05-31T23:59:59+02:00",
            "workspace_id": 42,
            "action": "deleted",
            "page_size": 50,
        },
        [{"id": 1, "action": "deleted"}],
        "GET",
        f"{API_BASE}/audit_logs/9/2026-05-01T00:00:00Z/2026-05-31T23:59:59+02:00",
        None,
        {"workspace_id": "42", "action": "deleted", "page_size": "50"},
        "audit_logs",
    ),
    (
        "list_my_track_reminders",
        {},
        [{"reminder_id": 4}],
        "GET",
        f"{API_BASE}/me/track_reminders",
        None,
        None,
        "reminders",
    ),
    (
        "list_organization_groups",
        {"organization_id": 9, "name": "Dev", "workspace_id": 42},
        [{"group_id": 5}],
        "GET",
        f"{ORG_URL}/groups",
        None,
        {"name": "Dev", "workspace": "42"},
        "groups",
    ),
    (
        "create_organization_group",
        {"organization_id": 9, "name": "Dev", "user_ids": [7], "workspace_ids": [42]},
        {"group_id": 5},
        "POST",
        f"{ORG_URL}/groups",
        {"name": "Dev", "users": [7], "workspaces": [42]},
        None,
        "group",
    ),
    (
        "update_organization_group",
        {"organization_id": 9, "group_id": 5, "name": "Devs"},
        {"group_id": 5},
        "PUT",
        f"{ORG_URL}/groups/5",
        {"name": "Devs"},
        None,
        "group",
    ),
    (
        "bulk_update_organization_group",
        {
            "organization_id": 9,
            "group_id": 5,
            "operations": [{"op": "add", "path": "/users", "value": [7, "8"]}],
        },
        {"success": [7, 8], "failure": []},
        "PATCH",
        f"{ORG_URL}/groups/5",
        [{"op": "add", "path": "/users", "value": [7, 8]}],
        None,
        "success",
    ),
    (
        "delete_organization_group",
        {"organization_id": 9, "group_id": 5},
        None,
        "DELETE",
        f"{ORG_URL}/groups/5",
        None,
        None,
        "deleted",
    ),
    (
        "create_organization_invitation",
        {
            "organization_id": 9,
            "emails": ["a@example.com"],
            "workspaces": [{"workspace_id": 42, "admin": False}],
            "skip_email": True,
        },
        {"invitations": [{"id": 1}]},
        "POST",
        f"{ORG_URL}/invitations",
        {
            "emails": ["a@example.com"],
            "workspaces": [{"workspace_id": 42, "admin": False}],
            "skip_email": True,
        },
        None,
        "result",
    ),
    (
        "resend_organization_invitation",
        {"organization_id": 9, "invitation_id": 3},
        None,
        "PUT",
        f"{ORG_URL}/invitations/3/resend",
        None,
        None,
        "resent",
    ),
    (
        "list_organization_users_detailed",
        {
            "organization_id": 9,
            "active_status": ["active", "invited"],
            "group_ids": [5],
            "page": 2,
        },
        [{"id": 1}],
        "GET",
        f"{ORG_URL}/users/detailed",
        None,
        {"active_status": "active,invited", "groups": "5", "page": "2"},
        "users",
    ),
    (
        "update_organization_user",
        {
            "organization_id": 9,
            "organization_user_id": 11,
            "inactive": True,
            "group_ids": [5],
            "workspaces": [{"workspace_id": 42, "rate": 50}],
        },
        None,
        "PUT",
        f"{ORG_URL}/users/11",
        {
            "inactive": True,
            "groups": [5],
            "workspaces": [{"workspace_id": 42, "rate": 50}],
        },
        None,
        "updated",
    ),
    (
        "remove_organization_users",
        {"organization_id": 9, "organization_user_ids": [11, 12]},
        None,
        "PATCH",
        f"{ORG_URL}/users",
        {"delete": [11, 12]},
        None,
        "removed",
    ),
    (
        "create_workspace",
        {"organization_id": 9, "name": "Ops", "admin_user_ids": [7]},
        {"id": 43},
        "POST",
        f"{ORG_URL}/workspaces",
        {"name": "Ops", "admins": [7]},
        None,
        "workspace",
    ),
    (
        "get_organization_workspace_statistics",
        {"organization_id": 9},
        {"42": {"members_count": 3}},
        "GET",
        f"{ORG_URL}/workspaces/statistics",
        None,
        None,
        "statistics",
    ),
    (
        "list_organization_workspace_groups",
        {"organization_id": 9, "workspace_id": 42},
        [{"group_id": 5}],
        "GET",
        f"{ORG_URL}/workspaces/42/groups",
        None,
        None,
        "groups",
    ),
    (
        "list_organization_workspace_users",
        {"organization_id": 9, "workspace_id": 42, "search": "ada", "active": True},
        [{"id": 1}],
        "GET",
        f"{ORG_URL}/workspaces/42/workspace_users",
        None,
        {"search": "ada", "active": "true"},
        "workspace_users",
    ),
    (
        "remove_organization_workspace_users",
        {"organization_id": 9, "workspace_id": 42, "workspace_user_ids": [21]},
        None,
        "PATCH",
        f"{ORG_URL}/workspaces/42/workspace_users",
        {"delete": [21]},
        None,
        "removed",
    ),
    (
        "update_workspace",
        {"workspace_id": 42, "name": "Main", "rounding_minutes": 15},
        {"id": 42},
        "PUT",
        WS_URL,
        {"name": "Main", "rounding_minutes": 15},
        None,
        "workspace",
    ),
    (
        "get_workspace_preferences",
        {"workspace_id": 42},
        {"logo": ""},
        "GET",
        f"{WS_URL}/preferences",
        None,
        None,
        "preferences",
    ),
    (
        "update_workspace_preferences",
        {"workspace_id": 42, "disable_expenses": True, "single_sign_on": True},
        {},
        "POST",
        f"{WS_URL}/preferences",
        {"disable_expenses": True},
        None,
        "preferences",
    ),
    (
        "get_workspace_statistics",
        {"workspace_id": 42},
        {"members_count": 3},
        "GET",
        f"{WS_URL}/statistics",
        None,
        None,
        "statistics",
    ),
    (
        "list_workspace_currencies",
        {"workspace_id": 42},
        ["EUR"],
        "GET",
        f"{WS_URL}/currencies",
        None,
        None,
        "currencies",
    ),
    (
        "get_time_entry_constraints",
        {"workspace_id": 42},
        {"project_present": True},
        "GET",
        f"{WS_URL}/time_entry_constraints",
        None,
        None,
        "constraints",
    ),
    (
        "update_time_entry_constraints",
        {
            "workspace_id": 42,
            "time_entry_constraints_enabled": True,
            "project_present": True,
        },
        {"wid": 42},
        "POST",
        f"{WS_URL}/time_entry_constraints",
        {"time_entry_constraints_enabled": True, "project_present": True},
        None,
        "constraints",
    ),
    (
        "list_expenses",
        {"workspace_id": 42},
        [{"id": 1}],
        "GET",
        f"{WS_URL}/expenses",
        None,
        None,
        "expenses",
    ),
    (
        "get_dashboard_all_activity",
        {"workspace_id": 42, "since": 10},
        [{"user_id": 7}],
        "GET",
        f"{WS_URL}/dashboard/all_activity",
        None,
        {"since": "10"},
        "activity",
    ),
    (
        "get_dashboard_most_active",
        {"workspace_id": 42},
        [{"user_id": 7}],
        "GET",
        f"{WS_URL}/dashboard/most_active",
        None,
        None,
        "users",
    ),
    (
        "get_dashboard_top_activity",
        {"workspace_id": 42},
        [{"user_id": 7}],
        "GET",
        f"{WS_URL}/dashboard/top_activity",
        None,
        None,
        "activity",
    ),
    (
        "list_workspace_users_by_ids",
        {"workspace_id": 42, "user_ids": [7, 8]},
        [{"id": 7}],
        "POST",
        f"{WS_URL}/users/data",
        [7, 8],
        None,
        "users",
    ),
    (
        "list_workspace_memberships",
        {"workspace_id": 42, "include_indirect": True},
        [{"id": 21}],
        "GET",
        f"{WS_URL}/workspace_users",
        None,
        {"includeIndirect": "true"},
        "workspace_users",
    ),
    (
        "update_workspace_membership",
        {
            "workspace_id": 42,
            "workspace_user_id": 21,
            "role": "projectlead",
            "rate": 80,
        },
        None,
        "PUT",
        f"{WS_URL}/workspace_users/21",
        {"role": "projectlead", "rate": 80},
        None,
        "workspace_user_id",
    ),
    (
        "remove_workspace_membership",
        {"workspace_id": 42, "workspace_user_id": 21},
        None,
        "DELETE",
        f"{WS_URL}/workspace_users/21",
        None,
        None,
        "deleted",
    ),
    (
        "create_group",
        {"workspace_id": 42, "name": "QA"},
        {"id": 6},
        "POST",
        f"{WS_URL}/groups",
        {"name": "QA"},
        None,
        "group",
    ),
    (
        "update_group",
        {"workspace_id": 42, "group_id": 6, "name": "QA2"},
        {"id": 6},
        "PUT",
        f"{WS_URL}/groups/6",
        {"name": "QA2"},
        None,
        "group",
    ),
    (
        "delete_group",
        {"workspace_id": 42, "group_id": 6},
        None,
        "DELETE",
        f"{WS_URL}/groups/6",
        None,
        None,
        "deleted",
    ),
    (
        "get_projects_billable_amounts",
        {"workspace_id": 42, "project_ids": [1]},
        [{"id": 1}],
        "POST",
        f"{WS_URL}/projects/billable-amounts",
        {"project_ids": [1]},
        None,
        "projects",
    ),
    (
        "get_projects_task_count",
        {"workspace_id": 42, "project_ids": [1]},
        [{"project_id": 1, "count": 3}],
        "POST",
        f"{WS_URL}/projects/task_count",
        {"project_ids": [1]},
        None,
        "counts",
    ),
    (
        "get_projects_user_count",
        {"workspace_id": 42, "project_ids": [1]},
        [{"project_id": 1, "count": 2}],
        "POST",
        f"{WS_URL}/projects/user_count",
        {"project_ids": [1]},
        None,
        "counts",
    ),
    (
        "list_project_templates",
        {"workspace_id": 42},
        [{"id": 2}],
        "GET",
        f"{WS_URL}/projects/templates",
        None,
        None,
        "templates",
    ),
    (
        "bulk_update_projects",
        {"workspace_id": 42, "project_ids": [1, 2], "operations": OPS},
        {"success": [1, 2], "failure": []},
        "PATCH",
        f"{WS_URL}/projects/1,2",
        OPS,
        None,
        "success",
    ),
    (
        "list_project_periods",
        {"workspace_id": 42, "project_id": 1, "start_date": "2026-01-01"},
        [{"start_date": "2026-01-01"}],
        "GET",
        f"{WS_URL}/projects/1/periods",
        None,
        {"start_date": "2026-01-01"},
        "periods",
    ),
    (
        "get_project_statistics",
        {"workspace_id": 42, "project_id": 1},
        {"earliest_time_entry": "2026-01-01"},
        "GET",
        f"{WS_URL}/projects/1/statistics",
        None,
        None,
        "statistics",
    ),
    (
        "bulk_update_tasks",
        {"workspace_id": 42, "project_id": 1, "task_ids": [3, 4], "operations": OPS},
        {"success": [3], "failure": [{"id": 4}]},
        "PATCH",
        f"{WS_URL}/projects/1/tasks/3,4",
        OPS,
        None,
        "failure",
    ),
    (
        "list_project_users_paginated",
        {"workspace_id": 42, "project_ids": [1], "page": 2},
        [{"id": 10}],
        "POST",
        f"{WS_URL}/project_users/paginated",
        [1],
        {"page": "2"},
        "project_users",
    ),
    (
        "list_project_groups",
        {"workspace_id": 42, "project_ids": [1, 2]},
        [{"id": 12}],
        "GET",
        f"{WS_URL}/project_groups",
        None,
        {"project_ids": "1,2"},
        "project_groups",
    ),
    (
        "add_project_group",
        {"workspace_id": 42, "project_id": 1, "group_id": 6},
        None,
        "POST",
        f"{WS_URL}/project_groups",
        {"project_id": 1, "group_id": 6},
        None,
        "project_group",
    ),
    (
        "remove_project_group",
        {"workspace_id": 42, "project_group_id": 12},
        None,
        "DELETE",
        f"{WS_URL}/project_groups/12",
        None,
        None,
        "deleted",
    ),
    (
        "list_clients_by_ids",
        {"workspace_id": 42, "client_ids": [5]},
        [{"id": 5}],
        "POST",
        f"{WS_URL}/clients/data",
        [5],
        None,
        "clients",
    ),
    (
        "bulk_archive_clients",
        {"workspace_id": 42, "client_ids": [5]},
        [{"client_ids": [5], "project_ids": [1]}],
        "POST",
        f"{WS_URL}/clients/archive",
        [5],
        None,
        "archived",
    ),
    (
        "bulk_delete_clients",
        {"workspace_id": 42, "client_ids": [5, 6]},
        None,
        "POST",
        f"{WS_URL}/clients/delete",
        [5, 6],
        None,
        "client_ids",
    ),
    (
        "list_basic_tasks",
        {"workspace_id": 42, "active": "both", "project_ids": [1, 2], "only_me": False},
        {"data": [{"id": 3}], "page": 1, "per_page": 50, "total_count": 1},
        "GET",
        f"{WS_URL}/tasks/basic",
        None,
        {"active": "both", "project_ids": "1,2", "only_me": "false"},
        "tasks",
    ),
    (
        "list_tasks_by_ids",
        {"workspace_id": 42, "project_ids": [1]},
        {"data": [{"id": 3}]},
        "POST",
        f"{WS_URL}/tasks/data",
        {"project_ids": [1]},
        {"search": "", "page": "1", "per_page": "50"},
        "tasks",
    ),
    (
        "create_rate",
        {
            "workspace_id": 42,
            "level": "project",
            "level_id": 1,
            "amount": 90,
            "type": "billable_rates",
            "mode": "start-today",
        },
        {"id": 77},
        "POST",
        f"{WS_URL}/rates",
        {
            "level": "project",
            "level_id": 1,
            "amount": 90,
            "type": "billable_rates",
            "mode": "start-today",
        },
        None,
        "rate",
    ),
    (
        "list_rates",
        {"workspace_id": 42, "level": "task", "level_id": 3, "type": "labor_costs"},
        [{"id": 77}],
        "GET",
        f"{WS_URL}/rates/task/3",
        None,
        {"type": "labor_costs"},
        "rates",
    ),
    (
        "list_alerts",
        {"workspace_id": 42},
        [{"id": 8}],
        "GET",
        f"{WS_URL}/alerts",
        None,
        None,
        "alerts",
    ),
    (
        "create_alert",
        {
            "workspace_id": 42,
            "project_id": 1,
            "source_kind": "estimated_hours",
            "threshold_type": "percentage",
            "thresholds": [80, 100],
            "receiver_user_ids": [7],
        },
        {"id": 8},
        "POST",
        f"{WS_URL}/alerts",
        {
            "project_id": 1,
            "source_kind": "estimated_hours",
            "threshold_type": "percentage",
            "thresholds": [80, 100],
            "receiver_users": [7],
        },
        None,
        "alert",
    ),
    (
        "update_alert",
        {
            "workspace_id": 42,
            "alert_id": 8,
            "project_id": 1,
            "source_kind": "estimated_hours",
            "threshold_type": "percentage",
            "thresholds": [90],
        },
        {"id": 8},
        "PUT",
        f"{WS_URL}/alerts/8",
        {
            "project_id": 1,
            "source_kind": "estimated_hours",
            "threshold_type": "percentage",
            "thresholds": [90],
        },
        None,
        "alert",
    ),
    (
        "delete_alert",
        {"workspace_id": 42, "alert_id": 8},
        None,
        "DELETE",
        f"{WS_URL}/alerts/8",
        None,
        None,
        "deleted",
    ),
    (
        "list_alert_deliveries",
        {"workspace_id": 42, "alert_id": 8, "after_id": 100},
        [{"id": 101}, {"id": 102}],
        "GET",
        f"{WS_URL}/alerts/8/deliveries",
        None,
        {"after_id": "100"},
        "deliveries",
    ),
    (
        "list_goals",
        {"workspace_id": 42, "team_goals": True, "per_page": 50},
        [{"goal_id": 2}],
        "GET",
        f"{WS_URL}/goals",
        None,
        {"team_goals": "true", "per_page": "50"},
        "goals",
    ),
    (
        "get_goal",
        {"workspace_id": 42, "goal_id": 2},
        {"goal_id": 2},
        "GET",
        f"{WS_URL}/goals/2",
        None,
        None,
        "goal",
    ),
    (
        "create_goal",
        {
            "workspace_id": 42,
            "name": "Deep work",
            "target_seconds": 7200,
            "project_ids": [1],
            "user_id": 7,
        },
        {"id": 2},
        "POST",
        f"{WS_URL}/goals",
        {"name": "Deep work", "target_seconds": 7200, "project_ids": [1], "user_id": 7},
        None,
        "goal",
    ),
    (
        "update_goal",
        {"workspace_id": 42, "goal_id": 2, "active": False},
        {"id": 2},
        "PUT",
        f"{WS_URL}/goals/2",
        {"active": False},
        None,
        "goal",
    ),
    (
        "delete_goal",
        {"workspace_id": 42, "goal_id": 2},
        None,
        "DELETE",
        f"{WS_URL}/goals/2",
        None,
        None,
        "deleted",
    ),
    (
        "list_track_reminders",
        {"workspace_id": 42},
        [{"reminder_id": 4}],
        "GET",
        f"{WS_URL}/track_reminders",
        None,
        None,
        "reminders",
    ),
    (
        "create_track_reminder",
        {
            "workspace_id": 42,
            "frequency": 1,
            "threshold": 6,
            "user_ids": [7],
            "email_reminder_enabled": True,
        },
        {"reminder_id": 4},
        "POST",
        f"{WS_URL}/track_reminders",
        {
            "frequency": 1,
            "threshold": 6,
            "user_ids": [7],
            "email_reminder_enabled": True,
        },
        None,
        "reminder",
    ),
    (
        "update_track_reminder",
        {
            "workspace_id": 42,
            "reminder_id": 4,
            "frequency": 7,
            "threshold": 30,
            "group_ids": [5],
        },
        {"reminder_id": 4},
        "PUT",
        f"{WS_URL}/track_reminders/4",
        {"frequency": 7, "threshold": 30, "group_ids": [5]},
        None,
        "reminder",
    ),
    (
        "delete_track_reminder",
        {"workspace_id": 42, "reminder_id": 4},
        None,
        "DELETE",
        f"{WS_URL}/track_reminders/4",
        None,
        None,
        "deleted",
    ),
    (
        "list_time_entry_invitations",
        {"workspace_id": 42},
        [{"time_entry_invitation_id": 15}],
        "GET",
        f"{WS_URL}/time_entry_invitations",
        None,
        None,
        "invitations",
    ),
    (
        "respond_time_entry_invitation",
        {"workspace_id": 42, "time_entry_invitation_id": 15, "action": "accept"},
        None,
        "POST",
        f"{WS_URL}/time_entry_invitations/15/accept",
        None,
        None,
        "action",
    ),
    (
        "list_timesheet_setups",
        {"workspace_id": 42, "member_ids": [7, 8]},
        {"data": [{"id": 30}]},
        "GET",
        f"{WS_URL}/timesheet_setups",
        None,
        {"member_ids": "7,8"},
        "setups",
    ),
    (
        "create_timesheet_setup",
        {
            "workspace_id": 42,
            "member_ids": [7],
            "periodicity": "weekly",
            "start_date": "2026-06-01",
            "approver_id": 8,
        },
        [{"id": 30}],
        "POST",
        f"{WS_URL}/timesheet_setups",
        {
            "member_ids": [7],
            "approver_id": 8,
            "periodicity": "weekly",
            "start_date": "2026-06-01",
        },
        None,
        "setups",
    ),
    (
        "update_timesheet_setup",
        {"workspace_id": 42, "setup_id": 30, "end_date": "2026-12-31"},
        {"id": 30},
        "POST",
        f"{WS_URL}/timesheet_setups/30",
        {"end_date": "2026-12-31"},
        None,
        "setup",
    ),
    (
        "delete_timesheet_setup",
        {"workspace_id": 42, "setup_id": 30},
        None,
        "DELETE",
        f"{WS_URL}/timesheet_setups/30",
        None,
        None,
        "deleted",
    ),
    (
        "list_timesheets",
        {
            "workspace_id": 42,
            "statuses": ["submitted"],
            "after": "2026-01-01",
            "page": 1,
        },
        {
            "data": [{"timesheet_setup_id": 30}],
            "page": 1,
            "per_page": 20,
            "total_count": 1,
        },
        "GET",
        f"{WS_URL}/timesheets",
        None,
        {"after": "2026-01-01", "page": "1", "statuses": "submitted"},
        "timesheets",
    ),
    (
        "update_timesheet",
        {
            "workspace_id": 42,
            "setup_id": 30,
            "start_date": "2026-06-01",
            "status": "approved",
        },
        {"status": "approved"},
        "PUT",
        f"{WS_URL}/timesheets/30/2026-06-01",
        {"status": "approved"},
        None,
        "timesheet",
    ),
    (
        "bulk_update_timesheets",
        {
            "workspace_id": 42,
            "timesheets": [
                {
                    "timesheet_setup_id": 30,
                    "start_date": "2026-06-01",
                    "status": "rejected",
                    "rejection_comment": "Missing Friday",
                }
            ],
        },
        [{"status": "rejected"}],
        "PUT",
        f"{WS_URL}/timesheets",
        [
            {
                "timesheet_setup_id": 30,
                "start_date": "2026-06-01",
                "status": "rejected",
                "rejection_comment": "Missing Friday",
            }
        ],
        None,
        "timesheets",
    ),
    (
        "get_timesheet_hours",
        {
            "workspace_id": 42,
            "timesheets": [{"timesheet_setup_id": 30, "start_date": "2026-06-01"}],
        },
        [{"total_seconds": 3600}],
        "POST",
        f"{WS_URL}/timesheets/hours",
        [{"timesheet_setup_id": 30, "start_date": "2026-06-01"}],
        None,
        "hours",
    ),
    (
        "get_timesheet_history",
        {"workspace_id": 42, "setup_id": 30, "start_date": "2026-06-01"},
        [{"id": 1}],
        "GET",
        f"{WS_URL}/timesheets/30/2026-06-01/history",
        None,
        None,
        "history",
    ),
    (
        "list_timesheet_time_entries",
        {"workspace_id": 42, "setup_id": 30, "start_date": "2026-06-01"},
        [{"id": 300}],
        "GET",
        f"{WS_URL}/timesheets/30/2026-06-01/time_entries",
        None,
        None,
        "time_entries",
    ),
    (
        "list_saved_reports",
        {"workspace_id": 42, "public": True, "sort_direction": "desc"},
        [{"id": 50}],
        "GET",
        f"{WS_URL}/reports/shared",
        None,
        {"public": "true", "sort_direction": "desc"},
        "reports",
    ),
    (
        "get_saved_report",
        {"workspace_id": 42, "report_id": 50},
        {"id": 50},
        "GET",
        f"{WS_URL}/reports/shared/50",
        None,
        None,
        "report",
    ),
    (
        "create_saved_report",
        {
            "workspace_id": 42,
            "name": "Monthly",
            "params": {"grouping": "projects"},
            "public": False,
        },
        {"id": 50},
        "POST",
        f"{WS_URL}/reports/shared",
        {"name": "Monthly", "params": {"grouping": "projects"}, "public": False},
        None,
        "report",
    ),
    (
        "update_saved_report",
        {"workspace_id": 42, "report_id": 50, "regenerate_token": True},
        {"id": 50},
        "PUT",
        f"{WS_URL}/reports/shared/50",
        {"regenerate_token": True, "id": 50},
        None,
        "report",
    ),
    (
        "bulk_update_saved_reports",
        {"workspace_id": 42, "reports": [{"id": 50, "public": True}]},
        [{"id": 50}],
        "PUT",
        f"{WS_URL}/reports/shared",
        [{"public": True, "id": 50}],
        None,
        "reports",
    ),
    (
        "delete_saved_report",
        {"workspace_id": 42, "report_id": 50},
        None,
        "DELETE",
        f"{WS_URL}/reports/shared/50",
        None,
        None,
        "deleted",
    ),
    (
        "bulk_delete_saved_reports",
        {"workspace_id": 42, "report_ids": [50, 51]},
        [{"id": 50}],
        "PATCH",
        f"{WS_URL}/reports/shared/bulk_delete",
        {"ids": [50, 51]},
        None,
        "report_ids",
    ),
    (
        "list_scheduled_reports",
        {"workspace_id": 42},
        [{"report_id": 60}],
        "GET",
        f"{WS_URL}/scheduled_reports",
        None,
        None,
        "scheduled_reports",
    ),
    (
        "create_scheduled_report",
        {"workspace_id": 42, "report_id": 50, "frequency": 2, "user_ids": [7]},
        {"report_id": 60},
        "POST",
        f"{WS_URL}/scheduled_reports",
        {"bookmark_id": 50, "frequency": 2, "user_ids": [7]},
        None,
        "scheduled_report",
    ),
    (
        "delete_scheduled_report",
        {"workspace_id": 42, "scheduled_report_id": 60},
        None,
        "DELETE",
        f"{WS_URL}/scheduled_reports/60",
        None,
        None,
        "deleted",
    ),
    (
        "get_comparative_report",
        {
            "workspace_id": 42,
            "start_date": "2026-05-01",
            "resolution": "week",
            "project_ids": [1],
        },
        {"graph": []},
        "POST",
        f"{RPT_URL}/comparative",
        {"start_date": "2026-05-01", "resolution": "week", "project_ids": [1]},
        None,
        "report",
    ),
    (
        "get_client_trends",
        {"workspace_id": 42, "start_date": "2026-05-01", "client_ids": [5]},
        {"graph": []},
        "POST",
        f"{RPT_URL}/data_trends/clients",
        {"start_date": "2026-05-01", "ids": [5]},
        None,
        "trends",
    ),
    (
        "get_project_trends",
        {"workspace_id": 42, "currency": "EUR", "project_ids": [1]},
        {"graph": []},
        "POST",
        f"{RPT_URL}/data_trends/projects",
        {"currency": "EUR", "ids": [1]},
        None,
        "trends",
    ),
    (
        "get_user_trends",
        {"workspace_id": 42, "user_ids": [7]},
        {"graph": []},
        "POST",
        f"{RPT_URL}/data_trends/users",
        {"ids": [7]},
        None,
        "trends",
    ),
    (
        "get_project_trends_insights",
        {
            "workspace_id": 42,
            "start_date": "2026-05-01",
            "end_date": "2026-05-31",
            "previous_period_start": "2026-04-01",
        },
        [{"project_id": 1}],
        "POST",
        f"{INSIGHTS}/workspace/42/data_trends/projects",
        {
            "start_date": "2026-05-01",
            "end_date": "2026-05-31",
            "previous_period_start": "2026-04-01",
        },
        None,
        "trends",
    ),
    (
        "get_profitability_report",
        {"workspace_id": 42, "currency": "usd", "resolution": "month"},
        {"table": []},
        "POST",
        f"{RPT_URL}/profitability/projects",
        {"currency": "usd", "resolution": "month"},
        None,
        "report",
    ),
    (
        "get_projects_summary_report",
        {"workspace_id": 42, "start_date": "2026-05-01", "end_date": "2026-05-31"},
        [{"project_id": 1}],
        "POST",
        f"{RPT_URL}/projects/summary",
        {"start_date": "2026-05-01", "end_date": "2026-05-31"},
        None,
        "rows",
    ),
    (
        "get_shared_report",
        {"report_token": "tok_ABC", "start_date": "2026-05-01", "grouping": "projects"},
        {"report_type": "summary"},
        "POST",
        f"{REPORTS_BASE}/shared/tok_ABC",
        {"start_date": "2026-05-01", "grouping": "projects"},
        None,
        "report",
    ),
    (
        "list_report_clients",
        {"workspace_id": 42, "name": "Glo", "start": 4},
        [{"id": 5}],
        "POST",
        f"{RPT_URL}/filters/clients",
        {"name": "Glo", "start": 4},
        None,
        "clients",
    ),
    (
        "search_report_clients",
        {"workspace_id": 42, "ids": [5]},
        [{"id": 5}],
        "POST",
        f"{RPT_URL}/search/clients",
        {"ids": [5]},
        None,
        "clients",
    ),
    (
        "list_report_projects",
        {"workspace_id": 42, "is_active": True, "page_size": 10},
        [{"id": 1}],
        "POST",
        f"{RPT_URL}/filters/projects",
        {"is_active": True, "page_size": 10},
        None,
        "projects",
    ),
    (
        "search_report_projects",
        {"workspace_id": 42, "client_ids": [5]},
        [{"id": 1}],
        "POST",
        f"{RPT_URL}/search/projects",
        {"client_ids": [5]},
        None,
        "projects",
    ),
    (
        "list_report_users",
        {"workspace_id": 42, "active": False},
        [{"id": 7}],
        "POST",
        f"{RPT_URL}/filters/users",
        {"active": False},
        None,
        "users",
    ),
    (
        "search_report_users",
        {"workspace_id": 42, "ids": [7]},
        [{"id": 7}],
        "POST",
        f"{RPT_URL}/search/users",
        {"ids": [7]},
        None,
        "users",
    ),
    (
        "list_report_tasks",
        {"workspace_id": 42, "project_ids": [1]},
        [{"id": 3}],
        "POST",
        f"{RPT_URL}/filters/tasks",
        {"project_ids": [1]},
        None,
        "tasks",
    ),
    (
        "search_report_tasks",
        {"workspace_id": 42, "name": "Review"},
        [{"id": 3}],
        "POST",
        f"{RPT_URL}/search/tasks",
        {"name": "Review"},
        None,
        "tasks",
    ),
    (
        "list_report_project_groups",
        {"workspace_id": 42, "project_ids": [1]},
        [{"id": 12}],
        "POST",
        f"{RPT_URL}/filters/project_groups",
        {"project_ids": [1]},
        None,
        "project_groups",
    ),
    (
        "list_report_project_users",
        {"workspace_id": 42, "client_ids": [5]},
        [{"id": 10}],
        "POST",
        f"{RPT_URL}/filters/project_users",
        {"client_ids": [5]},
        None,
        "project_users",
    ),
    (
        "get_report_project_statuses",
        {"workspace_id": 42, "project_ids": [1], "active": True},
        [{"id": 1, "tracked_seconds": 60}],
        "POST",
        f"{RPT_URL}/filters/projects/status",
        {"ids": [1], "active": True},
        None,
        "statuses",
    ),
    (
        "get_report_task_statuses",
        {"workspace_id": 42, "task_ids": [3]},
        [{"id": 3}],
        "POST",
        f"{RPT_URL}/filters/tasks/status",
        {"ids": [3]},
        None,
        "statuses",
    ),
    (
        "validate_webhook_subscription",
        {"workspace_id": 42, "subscription_id": 7, "validation_code": "c0de"},
        None,
        "GET",
        f"{WEBHOOKS_BASE}/validate/42/7/c0de",
        None,
        None,
        "validated",
    ),
]


class TestEndpointRequests:
    @pytest.mark.parametrize(
        "capability,params,body,method,url,json_body,query,key",
        _ENDPOINT_CASES,
        ids=[f"{c[0]}-{i}" for i, c in enumerate(_ENDPOINT_CASES)],
    )
    def test_request_and_shape(
        self, capability, params, body, method, url, json_body, query, key
    ):
        response = (
            FakeResponse(200, json_body=body) if body is not None else FakeResponse(200)
        )
        result, session = _run(f"toggl.{capability}", params, [response])
        got_method, got_url, kwargs = _call(session)
        assert (got_method, got_url) == (method, url)
        assert kwargs.get("json") == json_body
        assert kwargs.get("params") == query
        assert kwargs["auth"] == ("TOK", "api_token")
        assert key in result

    def test_every_extended_capability_has_a_case(self):
        from capabilities import EXTENDED_CAPABILITIES

        covered = {f"toggl.{c[0]}" for c in _ENDPOINT_CASES}
        missing = {c["capability_id"] for c in EXTENDED_CAPABILITIES} - covered
        assert not missing


class TestResponseShaping:
    def test_invitation_token_scrubbed(self):
        result, _ = _run(
            "toggl.get_invitation",
            {"invitation_code": "abc"},
            [FakeResponse(200, json_body={"code": "abc", "token": "SECRET"})],
        )
        assert "token" not in result["invitation"]
        assert result["invitation"]["code"] == "abc"

    @pytest.mark.parametrize(
        "capability,params,list_payload",
        [
            ("toggl.list_my_workspaces", {}, True),
            ("toggl.create_workspace", {"organization_id": 9, "name": "Ops"}, False),
            ("toggl.update_workspace", {"workspace_id": 42, "name": "Ops"}, False),
        ],
    )
    def test_workspace_tokens_scrubbed(self, capability, params, list_payload):
        ws = {"id": 42, "api_token": "SECRET", "ical_url": "https://x/ical/SECRET"}
        body = [ws] if list_payload else ws
        result, _ = _run(capability, params, [FakeResponse(200, json_body=body)])
        record = result["workspaces"][0] if list_payload else result["workspace"]
        assert "api_token" not in record and "ical_url" not in record
        assert record["id"] == 42

    def test_paginated_projects_cursor(self):
        result, _ = _run(
            "toggl.list_my_projects_paginated",
            {},
            [FakeResponse(200, json_body=[{"id": 6}, {"id": 9}])],
        )
        assert result["next_start_project_id"] == 9

    def test_alert_deliveries_cursor(self):
        result, _ = _run(
            "toggl.list_alert_deliveries",
            {"workspace_id": 42, "alert_id": 8},
            [FakeResponse(200, json_body=[])],
        )
        assert result == {"deliveries": [], "next_after_id": None}

    def test_basic_tasks_paging(self):
        result, _ = _run(
            "toggl.list_basic_tasks",
            {"workspace_id": 42},
            [
                FakeResponse(
                    200, json_body={"data": [{"id": 3}], "page": 2, "total_count": 9}
                )
            ],
        )
        assert result["tasks"] == [{"id": 3}]
        assert result["page"] == 2
        assert result["total_count"] == 9


class TestParamValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("toggl.get_invitation", {"invitation_code": "../me"}),
            ("toggl.accept_organization_invitation", {"invitation_code": "a/b"}),
            ("toggl.get_shared_report", {"report_token": "x?y=1"}),
            (
                "toggl.validate_webhook_subscription",
                {"workspace_id": 42, "subscription_id": 7, "validation_code": "a b"},
            ),
            (
                "toggl.update_timesheet",
                {
                    "workspace_id": 42,
                    "setup_id": 30,
                    "start_date": "2026/06/01",
                    "status": "approved",
                },
            ),
            (
                "toggl.bulk_update_projects",
                {
                    "workspace_id": 42,
                    "project_ids": [1],
                    "operations": [
                        {"op": "replace", "path": "/workspace_id", "value": 1}
                    ],
                },
            ),
            (
                "toggl.bulk_update_tasks",
                {
                    "workspace_id": 42,
                    "project_id": 1,
                    "task_ids": [3],
                    "operations": [{"op": "move", "path": "/name"}],
                },
            ),
            (
                "toggl.bulk_update_organization_group",
                {
                    "organization_id": 9,
                    "group_id": 5,
                    "operations": [{"op": "add", "path": "/name", "value": [1]}],
                },
            ),
            (
                "toggl.bulk_update_organization_group",
                {
                    "organization_id": 9,
                    "group_id": 5,
                    "operations": [{"op": "replace", "path": "/users", "value": [1]}],
                },
            ),
            (
                "toggl.bulk_update_organization_group",
                {
                    "organization_id": 9,
                    "group_id": 5,
                    "operations": [
                        {"op": "add", "path": "/users", "value": list(range(1, 102))}
                    ],
                },
            ),
            (
                "toggl.bulk_update_projects",
                {
                    "workspace_id": 42,
                    "project_ids": list(range(1, 102)),
                    "operations": OPS,
                },
            ),
            ("toggl.list_rates", {"workspace_id": 42, "level": "../x", "level_id": 1}),
            (
                "toggl.list_audit_logs",
                {"organization_id": 9, "from": "2026-05-01/../x", "to": "2026-05-31"},
            ),
            (
                "toggl.create_rate",
                {
                    "workspace_id": 42,
                    "level": "project",
                    "level_id": 1,
                    "amount": 5,
                    "type": "billable_rates",
                },
            ),
            (
                "toggl.respond_time_entry_invitation",
                {
                    "workspace_id": 42,
                    "time_entry_invitation_id": 15,
                    "action": "delete",
                },
            ),
            (
                "toggl.create_track_reminder",
                {"workspace_id": 42, "frequency": 1, "threshold": 6},
            ),
            (
                "toggl.create_track_reminder",
                {"workspace_id": 42, "frequency": 3, "threshold": 6, "user_ids": [7]},
            ),
            ("toggl.list_tasks_by_ids", {"workspace_id": 42}),
            ("toggl.list_report_project_groups", {"workspace_id": 42}),
            (
                "toggl.create_organization_invitation",
                {"organization_id": 9, "emails": ["a@example.com"]},
            ),
            (
                "toggl.remove_organization_users",
                {"organization_id": 9, "organization_user_ids": []},
            ),
            ("toggl.update_preferences", {"bogus": True}),
            (
                "toggl.create_saved_report",
                {"workspace_id": 42, "name": "x", "params": "grouping=projects"},
            ),
            ("toggl.list_time_entry_sharing", {"time_entries": [{"workspace_id": 42}]}),
            ("toggl.get_profitability_report", {"workspace_id": 42}),
        ],
    )
    def test_rejected_before_request(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_upstream_error_maps(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "toggl.get_goal", {"workspace_id": 42, "goal_id": 2}, _credentials()
            )
        assert exc.value.code == NOT_FOUND
