"""Tests for the Asana adapter."""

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

from adapter import API_BASE, AsanaAdapter


def _adapter_with(session) -> AsanaAdapter:
    adapter = AsanaAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_workspaces", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"message": "bad token"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_workspaces", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errors": [{"message": "missing"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.get_task", {"task_gid": "999"}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        # Four 429s: initial + 3 retries
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_workspaces", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestVerify:
    def test_verify_gets_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"gid": "1"}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "asana.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/users/me")

    def test_verify_401_has_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"message": "bad token"}]})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "asana.get_me")
        assert not cap.get("destructive")


class TestWorkspaces:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "gid": "ws1",
                                "name": "Acme",
                                "resource_type": "workspace",
                            },
                        ],
                        "next_page": {"offset": "abc123"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("asana.list_workspaces", {"limit": 10}, _credentials())
        assert result["workspaces"][0]["gid"] == "ws1"
        assert result["next_offset"] == "abc123"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"


class TestProjects:
    def test_list_requires_workspace(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_projects", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"gid": "p1", "name": "Roadmap"}],
                        "next_page": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_projects",
            {"workspace_gid": "ws1", "archived": False, "team_gid": "t1"},
            _credentials(),
        )
        assert result["projects"][0]["gid"] == "p1"
        assert result["next_offset"] is None
        params = session.request.call_args.kwargs["params"]
        assert params["workspace"] == "ws1"
        assert params["archived"] == "false"
        assert params["team"] == "t1"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"gid": "p1", "name": "Roadmap"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_project",
            {"project_gid": "p1", "opt_fields": ["name", "owner"]},
            _credentials(),
        )
        assert result["project"]["name"] == "Roadmap"
        params = session.request.call_args.kwargs["params"]
        assert params["opt_fields"] == "name,owner"


class TestTasks:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"gid": "t1", "name": "Ship it"}],
                        "next_page": {"offset": "next"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_tasks",
            {"project_gid": "p1", "completed_since": "now"},
            _credentials(),
        )
        assert result["tasks"][0]["gid"] == "t1"
        assert result["next_offset"] == "next"
        params = session.request.call_args.kwargs["params"]
        assert params["completed_since"] == "now"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"gid": "t1", "name": "Ship it"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("asana.get_task", {"task_gid": "t1"}, _credentials())
        assert result["task"]["gid"] == "t1"

    def test_create_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.create_task", {"name": "Task"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_with_project(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"data": {"gid": "new1", "name": "New Task"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_task",
            {
                "name": "New Task",
                "project_gid": "p1",
                "notes": "details",
                "due_on": "2026-06-01",
                "assignee_gid": "u1",
                "tags": ["tag1"],
                "followers": ["u2", "u3"],
                "custom_fields": {"cf1": "value"},
            },
            _credentials(),
        )
        assert result["task"]["gid"] == "new1"
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["projects"] == ["p1"]
        assert body["data"]["assignee"] == "u1"
        assert body["data"]["due_on"] == "2026-06-01"
        assert body["data"]["custom_fields"] == {"cf1": "value"}
        assert body["data"]["followers"] == ["u2", "u3"]

    def test_create_with_workspace_only(self):
        session = fake_session(
            [FakeResponse(201, json_body={"data": {"gid": "new2", "name": "Loose"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_task",
            {"name": "Loose", "workspace_gid": "ws1"},
            _credentials(),
        )
        assert result["task"]["gid"] == "new2"
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["workspace"] == "ws1"
        assert "projects" not in body["data"]

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.update_task", {"task_gid": "t1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": {"gid": "t1", "name": "Renamed"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.update_task",
            {"task_gid": "t1", "name": "Renamed", "notes": "x"},
            _credentials(),
        )
        assert result["task"]["name"] == "Renamed"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        body = call.kwargs["json"]
        assert body["data"] == {"name": "Renamed", "notes": "x"}

    def test_complete(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"gid": "t1", "completed": True}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.complete_task", {"task_gid": "t1"}, _credentials()
        )
        assert result["task"]["completed"] is True
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["completed"] is True

    def test_uncomplete(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"gid": "t1", "completed": False}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.complete_task",
            {"task_gid": "t1", "completed": False},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["completed"] is False


class TestSections:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"gid": "s1", "name": "To Do"}],
                        "next_page": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_sections", {"project_gid": "p1"}, _credentials()
        )
        assert result["sections"][0]["name"] == "To Do"


class TestComments:
    def test_requires_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.add_comment", {"task_gid": "t1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_text(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"data": {"gid": "story1", "text": "looks good"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_comment",
            {"task_gid": "t1", "text": "looks good"},
            _credentials(),
        )
        assert result["story"]["gid"] == "story1"
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["text"] == "looks good"

    def test_html_text(self):
        session = fake_session(
            [FakeResponse(201, json_body={"data": {"gid": "story2"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.add_comment",
            {"task_gid": "t1", "html_text": "<body>hi</body>"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["html_text"] == "<body>hi</body>"
        assert "text" not in body["data"]


class TestPriorityLabel:
    """Canonical priority labels surface alongside Asana's native custom_field
    priority. Asana scale: 1=urgent → 4=low."""

    from adapter import _label_priority

    @pytest.mark.parametrize(
        "native,expected",
        [
            (1, "urgent"),
            (2, "high"),
            (3, "normal"),
            (4, "low"),
            ("1", "urgent"),
            (0, None),
            (5, None),
            (None, None),
            ("garbage", None),
        ],
    )
    def test_label_priority(self, native, expected):
        from adapter import _label_priority

        assert _label_priority(native) == expected

    def test_get_task_attaches_label_from_number_value(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "gid": "t1",
                            "name": "Ship feature",
                            "custom_fields": [
                                {
                                    "name": "Priority",
                                    "number_value": 1,
                                }
                            ],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("asana.get_task", {"task_gid": "t1"}, _credentials())
        assert result["task"]["priority_label"] == "urgent"

    def test_get_task_attaches_label_from_enum_value(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "gid": "t1",
                            "custom_fields": [
                                {"name": "Priority", "enum_value": {"name": "High"}}
                            ],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("asana.get_task", {"task_gid": "t1"}, _credentials())
        assert result["task"]["priority_label"] == "high"

    def test_no_priority_field_no_label(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"gid": "t1", "custom_fields": []}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("asana.get_task", {"task_gid": "t1"}, _credentials())
        assert "priority_label" not in result["task"]

    def test_list_tasks_labels_each_task(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "gid": "t1",
                                "custom_fields": [
                                    {"name": "Priority", "number_value": 2}
                                ],
                            },
                            {
                                "gid": "t2",
                                "custom_fields": [
                                    {"name": "Priority", "number_value": 4}
                                ],
                            },
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_tasks", {"project_gid": "p1"}, _credentials()
        )
        assert result["tasks"][0]["priority_label"] == "high"
        assert result["tasks"][1]["priority_label"] == "low"


def _ok_data(data) -> FakeResponse:
    return FakeResponse(200, json_body={"data": data})


class TestSelfAndDirectory:
    def test_get_me(self):
        session = fake_session([_ok_data({"gid": "u1", "name": "Anna"})])
        adapter = _adapter_with(session)
        result = adapter.execute("asana.get_me", {}, _credentials())
        assert result["user"]["gid"] == "u1"

    def test_list_users_workspace(self):
        session = fake_session([_ok_data([{"gid": "u1", "name": "Anna"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_users", {"workspace_gid": "ws1"}, _credentials()
        )
        assert result["users"][0]["gid"] == "u1"
        assert "/workspaces/ws1/users" in session.request.call_args.args[1]

    def test_list_users_team(self):
        session = fake_session([_ok_data([{"gid": "u1"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_users",
            {"workspace_gid": "ws1", "team_gid": "t1"},
            _credentials(),
        )
        assert "/teams/t1/users" in session.request.call_args.args[1]

    def test_list_teams(self):
        session = fake_session([_ok_data([{"gid": "t1", "name": "Eng"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_teams", {"workspace_gid": "ws1"}, _credentials()
        )
        assert result["teams"][0]["gid"] == "t1"


class TestProjectMutations:
    def test_create_project(self):
        session = fake_session([_ok_data({"gid": "p1", "name": "P"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_project",
            {"workspace_gid": "ws1", "name": "P", "team_gid": "t1"},
            _credentials(),
        )
        assert result["project"]["gid"] == "p1"
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["workspace"] == "ws1"
        assert body["data"]["team"] == "t1"

    def test_update_project(self):
        session = fake_session([_ok_data({"gid": "p1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.update_project",
            {"project_gid": "p1", "name": "X"},
            _credentials(),
        )
        assert result["project"]["gid"] == "p1"

    def test_update_project_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.update_project", {"project_gid": "p1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_project(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_project",
            {"project_gid": "p1"},
            _credentials(),
        )
        assert result["deleted_project_gid"] == "p1"
        assert session.request.call_args.args[0] == "DELETE"

    def test_duplicate_project(self):
        session = fake_session([_ok_data({"gid": "job1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.duplicate_project",
            {"project_gid": "p1", "name": "Copy", "include": ["tasks"]},
            _credentials(),
        )
        assert result["job"]["gid"] == "job1"


class TestSectionMutations:
    def test_create_section(self):
        session = fake_session([_ok_data({"gid": "s1", "name": "S"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_section",
            {"project_gid": "p1", "name": "S"},
            _credentials(),
        )
        assert result["section"]["gid"] == "s1"

    def test_update_section(self):
        session = fake_session([_ok_data({"gid": "s1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.update_section",
            {"section_gid": "s1", "name": "X"},
            _credentials(),
        )
        assert result["section"]["name"] == "X"

    def test_delete_section(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_section",
            {"section_gid": "s1"},
            _credentials(),
        )
        assert result["deleted_section_gid"] == "s1"

    def test_move_task_to_section(self):
        session = fake_session([_ok_data({"gid": "t1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.move_task_to_section",
            {"section_gid": "s1", "task_gid": "t1"},
            _credentials(),
        )
        assert result["moved_task_gid"] == "t1"


class TestTaskExtras:
    def test_search_tasks(self):
        session = fake_session([_ok_data([{"gid": "t1", "name": "Ship"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.search_tasks",
            {"workspace_gid": "ws1", "text": "ship", "completed": False},
            _credentials(),
        )
        assert result["tasks"][0]["gid"] == "t1"
        params = session.request.call_args.kwargs["params"]
        assert params["text"] == "ship"
        assert params["completed"] == "false"

    def test_list_subtasks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"gid": "s1", "name": "Sub"}],
                        "next_page": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_subtasks", {"task_gid": "t1"}, _credentials()
        )
        assert result["subtasks"][0]["gid"] == "s1"

    def test_delete_task(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_task",
            {"task_gid": "t1"},
            _credentials(),
        )
        assert result["deleted_task_gid"] == "t1"


class TestTaskRelations:
    def test_add_followers(self):
        session = fake_session([_ok_data({"gid": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.add_followers",
            {"task_gid": "t1", "followers": ["u1", "u2"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["followers"] == ["u1", "u2"]

    def test_remove_followers(self):
        session = fake_session([_ok_data({"gid": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.remove_followers",
            {"task_gid": "t1", "followers": ["u1"]},
            _credentials(),
        )

    def test_add_dependencies(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_dependencies",
            {"task_gid": "t1", "dependencies": ["t2", "t3"]},
            _credentials(),
        )
        assert result["dependencies"] == ["t2", "t3"]

    def test_set_parent(self):
        session = fake_session([_ok_data({"gid": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.set_parent",
            {"task_gid": "t1", "parent_gid": "tp"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["parent"] == "tp"

    def test_add_project(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_project",
            {"task_gid": "t1", "project_gid": "p1", "section_gid": "s1"},
            _credentials(),
        )
        assert result["project_gid"] == "p1"
        body = session.request.call_args.kwargs["json"]
        assert body["data"]["section"] == "s1"

    def test_remove_project(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_project",
            {"task_gid": "t1", "project_gid": "p1"},
            _credentials(),
        )
        assert result["project_gid"] == "p1"

    def test_add_tag_to_task(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_tag_to_task",
            {"task_gid": "t1", "tag_gid": "tg1"},
            _credentials(),
        )
        assert result["tag_gid"] == "tg1"

    def test_remove_tag_from_task(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_tag_from_task",
            {"task_gid": "t1", "tag_gid": "tg1"},
            _credentials(),
        )
        assert result["tag_gid"] == "tg1"


class TestStoriesAndTags:
    def test_list_stories(self):
        session = fake_session([_ok_data([{"gid": "st1", "text": "hi"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_stories", {"task_gid": "t1"}, _credentials()
        )
        assert result["stories"][0]["gid"] == "st1"

    def test_delete_story(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_story",
            {"story_gid": "st1"},
            _credentials(),
        )
        assert result["deleted_story_gid"] == "st1"

    def test_list_tags(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"gid": "tg1", "name": "bug"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_tags", {"workspace_gid": "ws1"}, _credentials()
        )
        assert result["tags"][0]["gid"] == "tg1"

    def test_create_tag(self):
        session = fake_session([_ok_data({"gid": "tg1", "name": "bug"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_tag",
            {"workspace_gid": "ws1", "name": "bug", "color": "red"},
            _credentials(),
        )
        assert result["tag"]["gid"] == "tg1"


class TestCustomFieldsAndAttachments:
    def test_list_custom_fields_project(self):
        session = fake_session([_ok_data([{"gid": "cf1", "name": "Status"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_custom_fields", {"project_gid": "p1"}, _credentials()
        )
        assert result["custom_fields"][0]["gid"] == "cf1"

    def test_list_custom_fields_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_custom_fields", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_attachments(self):
        session = fake_session([_ok_data([{"gid": "a1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_attachments", {"task_gid": "t1"}, _credentials()
        )
        assert result["attachments"][0]["gid"] == "a1"

    def test_create_attachment(self):
        session = fake_session([_ok_data({"gid": "a1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_attachment",
            {"task_gid": "t1", "url": "https://x", "name": "f"},
            _credentials(),
        )
        assert result["attachment"]["gid"] == "a1"
        kwargs = session.request.call_args.kwargs
        assert "json" not in kwargs
        assert kwargs["files"] == {
            "parent": (None, "t1"),
            "name": (None, "f"),
            "url": (None, "https://x"),
        }

    def test_create_attachment_upload(self):
        session = fake_session([_ok_data({"gid": "a2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.create_attachment",
            {
                "task_gid": "t1",
                "file": "aGVsbG8=",
                "name": "hello.txt",
                "content_type": "text/plain",
            },
            _credentials(),
        )
        files = session.request.call_args.kwargs["files"]
        assert files["parent"] == (None, "t1")
        assert files["file"] == ("hello.txt", b"hello", "text/plain")

    @pytest.mark.parametrize(
        "params",
        [
            {"task_gid": "t1"},
            {"task_gid": "t1", "file": "aGVsbG8=", "url": "https://x"},
            {"task_gid": "t1", "file": "not base64!"},
        ],
    )
    def test_create_attachment_rejects_bad_input(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.create_attachment", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete_attachment(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_attachment",
            {"attachment_gid": "a1"},
            _credentials(),
        )
        assert result["deleted_attachment_gid"] == "a1"


class TestWebhooks:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"gid": "w1"}], "next_page": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_webhooks", {"workspace_gid": "ws1"}, _credentials()
        )
        assert result["webhooks"][0]["gid"] == "w1"

    def test_create(self):
        session = fake_session([_ok_data({"gid": "w1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_webhook",
            {"resource": "t1", "target": "https://hook"},
            _credentials(),
        )
        assert result["webhook"]["gid"] == "w1"

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_webhook",
            {"webhook_gid": "w1"},
            _credentials(),
        )
        assert result["deleted_webhook_gid"] == "w1"


def _last_call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


class TestTaskListingRoutes:
    @pytest.mark.parametrize(
        "params,path",
        [
            ({"project_gid": "p1", "section_gid": "s1"}, "/sections/s1/tasks"),
            ({"tag_gid": "tg1"}, "/tags/tg1/tasks"),
            ({"user_task_list_gid": "utl1"}, "/user_task_lists/utl1/tasks"),
            ({"project_gid": "p1"}, "/projects/p1/tasks"),
        ],
    )
    def test_routes(self, params, path):
        session = fake_session([_ok_data([{"gid": "t1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("asana.list_tasks", params, _credentials())
        method, url, _ = _last_call(session)
        assert method == "GET"
        assert url == f"{API_BASE}{path}"
        assert result["tasks"][0]["gid"] == "t1"

    def test_assignee_and_workspace(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_tasks",
            {
                "assignee_gid": "u1",
                "workspace_gid": "ws1",
                "modified_since": "2026-01-01T00:00:00Z",
            },
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/tasks"
        assert kwargs["params"]["assignee"] == "u1"
        assert kwargs["params"]["workspace"] == "ws1"
        assert kwargs["params"]["modified_since"] == "2026-01-01T00:00:00Z"

    def test_requires_a_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_tasks", {"assignee_gid": "u1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_path_segment_is_escaped(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute("asana.list_tasks", {"project_gid": "../users"}, _credentials())
        _, url, _ = _last_call(session)
        assert url == f"{API_BASE}/projects/..%2Fusers/tasks"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_tasks", {"project_gid": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestTaskRelationsExtended:
    def test_create_task_new_fields(self):
        session = fake_session([_ok_data({"gid": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.create_task",
            {
                "name": "Approve",
                "workspace_gid": "ws1",
                "resource_subtype": "approval",
                "approval_status": "pending",
                "assignee_section_gid": "sec9",
            },
            _credentials(),
        )
        data = _last_call(session)[2]["json"]["data"]
        assert data["resource_subtype"] == "approval"
        assert data["approval_status"] == "pending"
        assert data["assignee_section"] == "sec9"

    def test_list_dependencies(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"gid": "t2"}], "next_page": {"offset": "o"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_dependencies", {"task_gid": "t1"}, _credentials()
        )
        method, url, _ = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/tasks/t1/dependencies")
        assert result == {"dependencies": [{"gid": "t2"}], "next_offset": "o"}

    def test_list_dependents(self):
        session = fake_session([_ok_data([{"gid": "t3"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_dependents", {"task_gid": "t1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/tasks/t1/dependents"
        assert result["dependents"][0]["gid"] == "t3"

    @pytest.mark.parametrize(
        "capability,field,suffix,result_key",
        [
            (
                "asana.remove_dependencies",
                "dependencies",
                "removeDependencies",
                "removed_dependencies",
            ),
            ("asana.add_dependents", "dependents", "addDependents", "dependents"),
            (
                "asana.remove_dependents",
                "dependents",
                "removeDependents",
                "removed_dependents",
            ),
        ],
    )
    def test_dependency_mutations(self, capability, field, suffix, result_key):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {"task_gid": "t1", field: ["t2", 3]}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/tasks/t1/{suffix}")
        assert kwargs["json"] == {"data": {field: ["t2", "3"]}}
        assert result[result_key] == ["t2", "3"]

    def test_duplicate_task(self):
        session = fake_session([_ok_data({"gid": "job1", "status": "in_progress"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.duplicate_task",
            {"task_gid": "t1", "name": "Copy", "include": ["notes", "subtasks"]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/tasks/t1/duplicate")
        assert kwargs["json"]["data"] == {"name": "Copy", "include": "notes,subtasks"}
        assert result["job"]["gid"] == "job1"

    def test_create_subtask(self):
        session = fake_session([_ok_data({"gid": "st1", "name": "Sub"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_subtask",
            {"task_gid": "t1", "name": "Sub", "assignee_gid": "u1", "due_on": "x"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/tasks/t1/subtasks")
        assert kwargs["json"]["data"] == {
            "name": "Sub",
            "assignee": "u1",
            "due_on": "x",
        }
        assert result["task"]["gid"] == "st1"

    def test_get_task_by_custom_id(self):
        session = fake_session([_ok_data({"gid": "t9"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_task_by_custom_id",
            {"workspace_gid": "ws1", "custom_id": "ENG-12"},
            _credentials(),
        )
        assert _last_call(session)[1] == (
            f"{API_BASE}/workspaces/ws1/tasks/custom_id/ENG-12"
        )
        assert result["task"]["gid"] == "t9"

    def test_list_task_projects(self):
        session = fake_session([_ok_data([{"gid": "p1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_task_projects",
            {"task_gid": "t1", "include_inherited_projects": True},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/tasks/t1/projects"
        assert kwargs["params"]["include_inherited_projects"] == "true"
        assert result["projects"][0]["gid"] == "p1"

    def test_list_task_tags(self):
        session = fake_session([_ok_data([{"gid": "tg1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_task_tags", {"task_gid": "t1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/tasks/t1/tags"
        assert result["tags"][0]["gid"] == "tg1"

    def test_get_user_task_list_by_user(self):
        session = fake_session([_ok_data({"gid": "utl1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_user_task_list",
            {"user_gid": "me", "workspace_gid": "ws1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/users/me/user_task_list"
        assert kwargs["params"]["workspace"] == "ws1"
        assert result["user_task_list"]["gid"] == "utl1"

    def test_get_user_task_list_by_gid(self):
        session = fake_session([_ok_data({"gid": "utl1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.get_user_task_list", {"user_task_list_gid": "utl1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/user_task_lists/utl1"

    def test_get_user_task_list_requires_workspace(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.get_user_task_list", {"user_gid": "me"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cap["capability_id"]

    def test_every_capability_is_under_a_scope_option(self):
        from capabilities import _SCOPE_OPTIONS, CAPABILITIES

        listed = {c for option in _SCOPE_OPTIONS for c in option["capabilities"]}
        for cap in CAPABILITIES:
            assert cap["capability_id"] in listed, cap["capability_id"]
            assert cap["required_scopes"], cap["capability_id"]

    def test_capability_ids_unique(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        def walk(props, cap_id):
            for name, prop in props.items():
                desc = prop.get("description")
                if desc is not None:
                    assert "—" not in desc and "–" not in desc, (cap_id, name)
                    assert len(desc) <= 100, (cap_id, name, len(desc))
                if isinstance(prop.get("items"), dict):
                    walk({name: prop["items"]}, cap_id)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"].get("properties", {}), cap["capability_id"])

    def test_enum_dependencies_are_declared(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            props = cap["parameter_schema"].get("properties", {})
            for name, prop in props.items():
                for dep in prop.get("x-enum-depends-on", []):
                    assert dep in props, (cap["capability_id"], name, dep)

    def test_descriptions_say_more_than_the_name(self):
        import re

        from capabilities import CAPABILITIES

        filler = {"a", "an", "the", "of", "on", "in", "to", "from", "for", "and"}

        def stem(word):
            word = word.lower()
            return word[:-1] if word.endswith("s") and len(word) > 3 else word

        for cap in CAPABILITIES:
            name_words = {
                stem(w) for w in cap["capability_id"].split(".")[1].split("_")
            }
            extra = [
                w
                for w in map(stem, re.findall(r"[A-Za-z]+", cap["description"]))
                if w not in filler and w not in name_words | {"get"}
            ]
            assert extra, cap["capability_id"]


class TestSimpleReads:
    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            ("asana.get_story", {"story_gid": "st1"}, "/stories/st1", "story"),
            ("asana.get_tag", {"tag_gid": "tg1"}, "/tags/tg1", "tag"),
            (
                "asana.get_attachment",
                {"attachment_gid": "a1"},
                "/attachments/a1",
                "attachment",
            ),
            ("asana.get_section", {"section_gid": "s1"}, "/sections/s1", "section"),
            ("asana.get_job", {"job_gid": "j1"}, "/jobs/j1", "job"),
            ("asana.get_webhook", {"webhook_gid": "w1"}, "/webhooks/w1", "webhook"),
        ],
    )
    def test_get(self, capability, params, path, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {**params, "opt_fields": ["name", "created_at"]}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}{path}")
        assert kwargs["params"] == {"opt_fields": "name,created_at"}
        assert result == {key: {"gid": "x1"}}


class TestStoriesTagsSections:
    def test_update_story(self):
        session = fake_session([_ok_data({"gid": "st1", "is_pinned": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.update_story",
            {"story_gid": "st1", "text": "edited", "is_pinned": True},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/stories/st1")
        assert kwargs["json"] == {"data": {"text": "edited", "is_pinned": True}}
        assert result["story"]["is_pinned"] is True

    def test_update_story_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.update_story", {"story_gid": "st1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_tag(self):
        session = fake_session([_ok_data({"gid": "tg1", "name": "p0"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.update_tag",
            {"tag_gid": "tg1", "name": "p0", "color": "dark-red"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/tags/tg1")
        assert kwargs["json"]["data"] == {"name": "p0", "color": "dark-red"}
        assert result["tag"]["name"] == "p0"

    def test_delete_tag(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute("asana.delete_tag", {"tag_gid": "tg1"}, _credentials())
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/tags/tg1")
        assert "json" not in kwargs
        assert result == {"deleted_tag_gid": "tg1"}

    def test_insert_section(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.insert_section",
            {"project_gid": "p1", "section_gid": "s2", "before_section_gid": "s1"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects/p1/sections/insert")
        assert kwargs["json"]["data"] == {"section": "s2", "before_section": "s1"}
        assert result == {"section_gid": "s2", "project_gid": "p1"}

    @pytest.mark.parametrize(
        "extra",
        [{}, {"before_section_gid": "a", "after_section_gid": "b"}],
    )
    def test_insert_section_needs_exactly_one_anchor(self, extra):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.insert_section",
                {"project_gid": "p1", "section_gid": "s2", **extra},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestWebhooksAndEvents:
    def test_create_with_filters(self):
        session = fake_session([_ok_data({"gid": "w1"})])
        adapter = _adapter_with(session)
        filters = [{"resource_type": "task", "action": "changed", "fields": ["due_on"]}]
        adapter.execute(
            "asana.create_webhook",
            {"resource": "p1", "target": "https://hook", "filters": filters},
            _credentials(),
        )
        assert _last_call(session)[2]["json"]["data"]["filters"] == filters

    def test_update_webhook(self):
        session = fake_session([_ok_data({"gid": "w1"})])
        adapter = _adapter_with(session)
        filters = [{"resource_type": "story"}]
        result = adapter.execute(
            "asana.update_webhook",
            {"webhook_gid": "w1", "filters": filters},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/webhooks/w1")
        assert kwargs["json"] == {"data": {"filters": filters}}
        assert result["webhook"]["gid"] == "w1"

    def test_get_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"action": "changed"}],
                        "sync": "tok2",
                        "has_more": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_events", {"resource_gid": "p1", "sync": "tok1"}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/events")
        assert kwargs["params"] == {"resource": "p1", "sync": "tok1"}
        assert result == {
            "events": [{"action": "changed"}],
            "sync": "tok2",
            "has_more": True,
            "sync_reset": False,
        }

    def test_get_events_412_returns_new_token(self):
        session = fake_session(
            [
                FakeResponse(
                    412,
                    json_body={
                        "errors": [{"message": "Sync token invalid"}],
                        "sync": "fresh",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_events", {"resource_gid": "p1"}, _credentials()
        )
        assert result == {
            "events": [],
            "sync": "fresh",
            "has_more": False,
            "sync_reset": True,
        }

    def test_get_events_other_errors_still_raise(self):
        session = fake_session([FakeResponse(404, json_body={"errors": []})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.get_events", {"resource_gid": "p1"}, _credentials())
        assert exc.value.code == NOT_FOUND


class TestProjectsExtended:
    def test_create_project_extra_fields(self):
        session = fake_session([_ok_data({"gid": "p1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.create_project",
            {
                "workspace_gid": "ws1",
                "name": "Launch",
                "owner_gid": "u1",
                "privacy_setting": "private",
                "default_view": "board",
            },
            _credentials(),
        )
        data = _last_call(session)[2]["json"]["data"]
        assert data["owner"] == "u1"
        assert data["privacy_setting"] == "private"
        assert data["default_view"] == "board"

    def test_update_project_extra_fields(self):
        session = fake_session([_ok_data({"gid": "p1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_project",
            {"project_gid": "p1", "start_on": "2026-01-01", "due_on": "2026-02-01"},
            _credentials(),
        )
        data = _last_call(session)[2]["json"]["data"]
        assert data == {"start_on": "2026-01-01", "due_on": "2026-02-01"}

    def test_task_counts_default_fields(self):
        session = fake_session([_ok_data({"num_tasks": 4})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_project_task_counts", {"project_gid": "p1"}, _credentials()
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/projects/p1/task_counts"
        assert "num_tasks" in kwargs["params"]["opt_fields"]
        assert result["task_counts"]["num_tasks"] == 4

    @pytest.mark.parametrize(
        "capability,field,suffix",
        [
            ("asana.add_project_members", "members", "addMembers"),
            ("asana.remove_project_members", "members", "removeMembers"),
            ("asana.add_project_followers", "followers", "addFollowers"),
            ("asana.remove_project_followers", "followers", "removeFollowers"),
        ],
    )
    def test_member_and_follower_changes(self, capability, field, suffix):
        session = fake_session([_ok_data({"gid": "p1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {"project_gid": "p1", field: ["u1", "u2"]}, _credentials()
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects/p1/{suffix}")
        assert kwargs["json"] == {"data": {field: "u1,u2"}}
        assert result["project"]["gid"] == "p1"

    def test_add_custom_field_to_project(self):
        session = fake_session([_ok_data({"gid": "cfs1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_custom_field_to_project",
            {"project_gid": "p1", "custom_field_gid": "cf1", "is_important": True},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/projects/p1/addCustomFieldSetting",
        )
        assert kwargs["json"]["data"] == {"custom_field": "cf1", "is_important": True}
        assert result["custom_field_setting"]["gid"] == "cfs1"

    def test_remove_custom_field_from_project(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_custom_field_from_project",
            {"project_gid": "p1", "custom_field_gid": "cf1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/projects/p1/removeCustomFieldSetting"
        assert kwargs["json"]["data"] == {"custom_field": "cf1"}
        assert result["removed_custom_field_gid"] == "cf1"

    def test_list_project_memberships(self):
        session = fake_session([_ok_data([{"gid": "pm1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_project_memberships",
            {"project_gid": "p1", "user_gid": "u1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/projects/p1/project_memberships"
        assert kwargs["params"]["user"] == "u1"
        assert result["project_memberships"][0]["gid"] == "pm1"

    def test_get_project_membership(self):
        session = fake_session([_ok_data({"gid": "pm1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_project_membership",
            {"project_membership_gid": "pm1"},
            _credentials(),
        )
        assert _last_call(session)[1] == f"{API_BASE}/project_memberships/pm1"
        assert result["project_membership"]["gid"] == "pm1"

    def test_save_project_as_template(self):
        session = fake_session([_ok_data({"gid": "job1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.save_project_as_template",
            {"project_gid": "p1", "name": "T", "team_gid": "tm1"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects/p1/saveAsTemplate")
        assert kwargs["json"]["data"] == {"name": "T", "public": False, "team": "tm1"}
        assert result["job"]["gid"] == "job1"

    def test_save_project_as_template_needs_owner(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.save_project_as_template",
                {"project_gid": "p1", "name": "T"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTemplates:
    def test_list_project_templates_workspace(self):
        session = fake_session([_ok_data([{"gid": "pt1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_project_templates", {"workspace_gid": "ws1"}, _credentials()
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/project_templates"
        assert kwargs["params"]["workspace"] == "ws1"
        assert result["project_templates"][0]["gid"] == "pt1"

    def test_list_project_templates_team(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_project_templates",
            {"workspace_gid": "ws1", "team_gid": "tm1"},
            _credentials(),
        )
        assert _last_call(session)[1] == f"{API_BASE}/teams/tm1/project_templates"

    def test_get_project_template(self):
        session = fake_session([_ok_data({"gid": "pt1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.get_project_template",
            {"project_template_gid": "pt1"},
            _credentials(),
        )
        assert _last_call(session)[1] == f"{API_BASE}/project_templates/pt1"

    def test_delete_project_template(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_project_template",
            {"project_template_gid": "pt1"},
            _credentials(),
        )
        assert _last_call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/project_templates/pt1",
        )
        assert result == {"deleted_project_template_gid": "pt1"}

    def test_instantiate_project_template(self):
        session = fake_session([_ok_data({"gid": "job1", "new_project": None})])
        adapter = _adapter_with(session)
        dates = [{"gid": "1", "value": "2026-06-01"}]
        result = adapter.execute(
            "asana.instantiate_project_template",
            {
                "project_template_gid": "pt1",
                "name": "Q3 launch",
                "team_gid": "tm1",
                "requested_dates": dates,
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/project_templates/pt1/instantiateProject",
        )
        assert kwargs["json"]["data"] == {
            "name": "Q3 launch",
            "team": "tm1",
            "requested_dates": dates,
        }
        assert result["job"]["gid"] == "job1"

    def test_list_task_templates(self):
        session = fake_session([_ok_data([{"gid": "tt1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_task_templates", {"project_gid": "p1"}, _credentials()
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/task_templates"
        assert kwargs["params"]["project"] == "p1"
        assert result["task_templates"][0]["gid"] == "tt1"

    def test_get_task_template(self):
        session = fake_session([_ok_data({"gid": "tt1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_task_template", {"task_template_gid": "tt1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/task_templates/tt1"
        assert result["task_template"]["gid"] == "tt1"

    def test_delete_task_template(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_task_template", {"task_template_gid": "tt1"}, _credentials()
        )
        assert _last_call(session)[0] == "DELETE"
        assert result == {"deleted_task_template_gid": "tt1"}

    def test_instantiate_task_template(self):
        session = fake_session([_ok_data({"gid": "job2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.instantiate_task_template",
            {"task_template_gid": "tt1", "name": "Bug triage"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/task_templates/tt1/instantiateTask",
        )
        assert kwargs["json"] == {"data": {"name": "Bug triage"}}
        assert result["job"]["gid"] == "job2"


class TestBriefsAndStatusUpdates:
    def test_get_project_brief(self):
        session = fake_session([_ok_data({"gid": "pb1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_project_brief", {"project_brief_gid": "pb1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/project_briefs/pb1"
        assert result["project_brief"]["gid"] == "pb1"

    def test_create_project_brief(self):
        session = fake_session([_ok_data({"gid": "pb1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.create_project_brief",
            {"project_gid": "p1", "title": "Why", "text": "Because"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects/p1/project_briefs")
        assert kwargs["json"]["data"] == {"title": "Why", "text": "Because"}

    def test_create_project_brief_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.create_project_brief", {"project_gid": "p1"}, _credentials()
            )

    def test_update_project_brief(self):
        session = fake_session([_ok_data({"gid": "pb1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_project_brief",
            {"project_brief_gid": "pb1", "html_text": "<body>x</body>"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/project_briefs/pb1")
        assert kwargs["json"]["data"] == {"html_text": "<body>x</body>"}

    def test_delete_project_brief(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_project_brief", {"project_brief_gid": "pb1"}, _credentials()
        )
        assert _last_call(session)[0] == "DELETE"
        assert result == {"deleted_project_brief_gid": "pb1"}

    def test_list_status_updates(self):
        session = fake_session([_ok_data([{"gid": "su1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_status_updates",
            {"parent_gid": "p1", "created_since": "2026-01-01T00:00:00Z"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/status_updates"
        assert kwargs["params"]["parent"] == "p1"
        assert kwargs["params"]["created_since"] == "2026-01-01T00:00:00Z"
        assert result["status_updates"][0]["gid"] == "su1"

    def test_list_status_updates_requires_parent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("asana.list_status_updates", {}, _credentials())

    def test_get_status_update(self):
        session = fake_session([_ok_data({"gid": "su1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.get_status_update", {"status_update_gid": "su1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/status_updates/su1"

    def test_create_status_update(self):
        session = fake_session([_ok_data({"gid": "su1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_status_update",
            {
                "parent_gid": "p1",
                "status_type": "at_risk",
                "title": "Week 3",
                "text": "Slipping",
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/status_updates")
        assert kwargs["json"]["data"] == {
            "parent": "p1",
            "status_type": "at_risk",
            "title": "Week 3",
            "text": "Slipping",
        }
        assert result["status_update"]["gid"] == "su1"

    def test_create_status_update_requires_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.create_status_update",
                {"parent_gid": "p1", "status_type": "on_track", "html_text": "<body/>"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_status_update(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_status_update", {"status_update_gid": "su1"}, _credentials()
        )
        assert _last_call(session)[:2] == ("DELETE", f"{API_BASE}/status_updates/su1")
        assert result == {"deleted_status_update_gid": "su1"}


class TestPeople:
    def test_get_user_with_workspace(self):
        session = fake_session([_ok_data({"gid": "u1", "name": "Ann"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_user",
            {"user_gid": "ann@example.com", "workspace_gid": "ws1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/users/ann%40example.com"
        assert kwargs["params"] == {"workspace": "ws1"}
        assert result["user"]["name"] == "Ann"

    def test_update_user(self):
        session = fake_session([_ok_data({"gid": "u1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_user",
            {"workspace_gid": "ws1", "user_gid": "u1", "custom_fields": {"cf1": "x"}},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/ws1/users/u1")
        assert kwargs["json"] == {"data": {"custom_fields": {"cf1": "x"}}}

    def test_update_user_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.update_user",
                {"workspace_gid": "ws1", "user_gid": "u1"},
                _credentials(),
            )

    def test_list_user_favorites(self):
        session = fake_session([_ok_data([{"gid": "p1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_user_favorites",
            {"user_gid": "me", "workspace_gid": "ws1", "resource_type": "project"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/users/me/favorites"
        assert kwargs["params"]["resource_type"] == "project"
        assert kwargs["params"]["workspace"] == "ws1"
        assert result["favorites"][0]["gid"] == "p1"

    def test_get_workspace(self):
        session = fake_session([_ok_data({"gid": "ws1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_workspace", {"workspace_gid": "ws1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/workspaces/ws1"
        assert result["workspace"]["gid"] == "ws1"

    def test_update_workspace(self):
        session = fake_session([_ok_data({"gid": "ws1", "name": "New"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_workspace",
            {"workspace_gid": "ws1", "name": "New"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/workspaces/ws1")
        assert kwargs["json"] == {"data": {"name": "New"}}

    @pytest.mark.parametrize(
        "capability,suffix",
        [
            ("asana.add_user_to_workspace", "addUser"),
            ("asana.remove_user_from_workspace", "removeUser"),
        ],
    )
    def test_workspace_user_changes(self, capability, suffix):
        session = fake_session([_ok_data({"gid": "u1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            capability,
            {"workspace_gid": "ws1", "user": "a@b.co"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/workspaces/ws1/{suffix}")
        assert kwargs["json"] == {"data": {"user": "a@b.co"}}

    def test_typeahead(self):
        session = fake_session([_ok_data([{"gid": "t1", "name": "Ship"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.typeahead",
            {
                "workspace_gid": "ws1",
                "resource_type": "task",
                "query": "ship",
                "count": 500,
            },
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/workspaces/ws1/typeahead"
        assert kwargs["params"] == {
            "resource_type": "task",
            "query": "ship",
            "count": "100",
        }
        assert result["results"][0]["name"] == "Ship"

    def test_get_team(self):
        session = fake_session([_ok_data({"gid": "tm1"})])
        adapter = _adapter_with(session)
        result = adapter.execute("asana.get_team", {"team_gid": "tm1"}, _credentials())
        assert _last_call(session)[1] == f"{API_BASE}/teams/tm1"
        assert result["team"]["gid"] == "tm1"

    def test_list_user_teams(self):
        session = fake_session([_ok_data([{"gid": "tm1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_user_teams",
            {"user_gid": "me", "workspace_gid": "ws1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/users/me/teams"
        assert kwargs["params"]["organization"] == "ws1"
        assert result["teams"][0]["gid"] == "tm1"

    def test_create_team(self):
        session = fake_session([_ok_data({"gid": "tm1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_team",
            {"workspace_gid": "ws1", "name": "Eng", "visibility": "secret"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/teams")
        assert kwargs["json"]["data"] == {
            "organization": "ws1",
            "name": "Eng",
            "visibility": "secret",
        }
        assert result["team"]["gid"] == "tm1"

    def test_update_team(self):
        session = fake_session([_ok_data({"gid": "tm1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_team",
            {"team_gid": "tm1", "description": "Builders"},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/teams/tm1")
        assert kwargs["json"]["data"] == {"description": "Builders"}

    def test_add_user_to_team(self):
        session = fake_session([_ok_data({"gid": "tmm1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_user_to_team", {"team_gid": "tm1", "user": "u1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/teams/tm1/addUser"
        assert result["team_membership"]["gid"] == "tmm1"

    def test_remove_user_from_team(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_user_from_team",
            {"team_gid": "tm1", "user": "u1"},
            _credentials(),
        )
        assert _last_call(session)[1] == f"{API_BASE}/teams/tm1/removeUser"
        assert result == {"team_gid": "tm1", "removed_user": "u1"}

    def test_list_team_memberships_by_team(self):
        session = fake_session([_ok_data([{"gid": "tmm1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_team_memberships", {"team_gid": "tm1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/teams/tm1/team_memberships"
        assert result["team_memberships"][0]["gid"] == "tmm1"

    def test_list_team_memberships_by_user(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_team_memberships",
            {"user_gid": "u1", "workspace_gid": "ws1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/users/u1/team_memberships"
        assert kwargs["params"]["workspace"] == "ws1"

    def test_list_team_memberships_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("asana.list_team_memberships", {}, _credentials())

    def test_get_team_membership(self):
        session = fake_session([_ok_data({"gid": "tmm1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.get_team_membership", {"team_membership_gid": "tmm1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/team_memberships/tmm1"

    def test_list_workspace_memberships(self):
        session = fake_session([_ok_data([{"gid": "wm1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_workspace_memberships",
            {"workspace_gid": "ws1", "user_gid": "u1"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/workspaces/ws1/workspace_memberships"
        assert kwargs["params"]["user"] == "u1"
        assert result["workspace_memberships"][0]["gid"] == "wm1"

    def test_list_workspace_memberships_for_user(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_workspace_memberships", {"user_gid": "me"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/users/me/workspace_memberships"

    def test_get_workspace_membership(self):
        session = fake_session([_ok_data({"gid": "wm1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_workspace_membership",
            {"workspace_membership_gid": "wm1"},
            _credentials(),
        )
        assert _last_call(session)[1] == f"{API_BASE}/workspace_memberships/wm1"
        assert result["workspace_membership"]["gid"] == "wm1"


class TestCustomFieldDefinitions:
    def test_get_custom_field(self):
        session = fake_session([_ok_data({"gid": "cf1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_custom_field", {"custom_field_gid": "cf1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/custom_fields/cf1"
        assert result["custom_field"]["gid"] == "cf1"

    def test_create_custom_field(self):
        session = fake_session([_ok_data({"gid": "cf1"})])
        adapter = _adapter_with(session)
        options = [{"name": "High", "color": "red"}]
        result = adapter.execute(
            "asana.create_custom_field",
            {
                "workspace_gid": "ws1",
                "name": "Risk",
                "resource_subtype": "enum",
                "enum_options": options,
            },
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/custom_fields")
        assert kwargs["json"]["data"] == {
            "workspace": "ws1",
            "name": "Risk",
            "resource_subtype": "enum",
            "enum_options": options,
        }
        assert result["custom_field"]["gid"] == "cf1"

    def test_update_custom_field_ignores_enum_options(self):
        session = fake_session([_ok_data({"gid": "cf1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_custom_field",
            {"custom_field_gid": "cf1", "name": "Risk", "enum_options": [{}]},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/custom_fields/cf1")
        assert kwargs["json"]["data"] == {"name": "Risk"}

    def test_delete_custom_field(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_custom_field", {"custom_field_gid": "cf1"}, _credentials()
        )
        assert _last_call(session)[:2] == ("DELETE", f"{API_BASE}/custom_fields/cf1")
        assert result == {"deleted_custom_field_gid": "cf1"}

    def test_create_enum_option(self):
        session = fake_session([_ok_data({"gid": "eo1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.create_enum_option",
            {"custom_field_gid": "cf1", "name": "Low", "color": "green"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/custom_fields/cf1/enum_options"
        assert kwargs["json"]["data"] == {"name": "Low", "color": "green"}
        assert result["enum_option"]["gid"] == "eo1"

    def test_insert_enum_option(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.insert_enum_option",
            {
                "custom_field_gid": "cf1",
                "enum_option_gid": "eo2",
                "after_enum_option_gid": "eo1",
            },
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/custom_fields/cf1/enum_options/insert"
        assert kwargs["json"]["data"] == {
            "enum_option": "eo2",
            "after_enum_option": "eo1",
        }

    def test_insert_enum_option_needs_anchor(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.insert_enum_option",
                {"custom_field_gid": "cf1", "enum_option_gid": "eo2"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_enum_option(self):
        session = fake_session([_ok_data({"gid": "eo1", "enabled": False})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.update_enum_option",
            {"enum_option_gid": "eo1", "enabled": False},
            _credentials(),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/enum_options/eo1")
        assert kwargs["json"]["data"] == {"enabled": False}
        assert result["enum_option"]["enabled"] is False

    def test_list_team_custom_field_settings(self):
        session = fake_session([_ok_data([{"gid": "cfs1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_team_custom_field_settings", {"team_gid": "tm1"}, _credentials()
        )
        assert _last_call(session)[1] == f"{API_BASE}/teams/tm1/custom_field_settings"
        assert result["custom_field_settings"][0]["gid"] == "cfs1"


def _assert_call(session, method, path, body=None, params=None):
    got_method, url, kwargs = _last_call(session)
    assert (got_method, url) == (method, f"{API_BASE}{path}")
    if body is not None:
        assert kwargs["json"] == {"data": body}
    for key, value in (params or {}).items():
        assert kwargs["params"][key] == value


class TestPortfolios:
    def test_list_portfolios_defaults_owner_to_me(self):
        session = fake_session([_ok_data([{"gid": "pf1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_portfolios", {"workspace_gid": "ws1"}, _credentials()
        )
        _assert_call(
            session, "GET", "/portfolios", params={"workspace": "ws1", "owner": "me"}
        )
        assert result["portfolios"][0]["gid"] == "pf1"

    @pytest.mark.parametrize(
        "capability,params,method,path,body,key",
        [
            (
                "asana.get_portfolio",
                {"portfolio_gid": "pf1"},
                "GET",
                "/portfolios/pf1",
                None,
                "portfolio",
            ),
            (
                "asana.create_portfolio",
                {"workspace_gid": "ws1", "name": "Bets", "public": True},
                "POST",
                "/portfolios",
                {"workspace": "ws1", "name": "Bets", "public": True},
                "portfolio",
            ),
            (
                "asana.update_portfolio",
                {"portfolio_gid": "pf1", "archived": True},
                "PUT",
                "/portfolios/pf1",
                {"archived": True},
                "portfolio",
            ),
            (
                "asana.duplicate_portfolio",
                {"portfolio_gid": "pf1", "name": "Copy", "include": ["members"]},
                "POST",
                "/portfolios/pf1/duplicate",
                {"name": "Copy", "include": "members"},
                "job",
            ),
            (
                "asana.add_portfolio_members",
                {"portfolio_gid": "pf1", "members": ["u1", "u2"]},
                "POST",
                "/portfolios/pf1/addMembers",
                {"members": "u1,u2"},
                "portfolio",
            ),
            (
                "asana.remove_portfolio_members",
                {"portfolio_gid": "pf1", "members": ["u1"]},
                "POST",
                "/portfolios/pf1/removeMembers",
                {"members": "u1"},
                "portfolio",
            ),
            (
                "asana.add_custom_field_to_portfolio",
                {"portfolio_gid": "pf1", "custom_field_gid": "cf1"},
                "POST",
                "/portfolios/pf1/addCustomFieldSetting",
                {"custom_field": "cf1"},
                "custom_field_setting",
            ),
            (
                "asana.get_portfolio_membership",
                {"portfolio_membership_gid": "pm1"},
                "GET",
                "/portfolio_memberships/pm1",
                None,
                "portfolio_membership",
            ),
        ],
    )
    def test_object_calls(self, capability, params, method, path, body, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, method, path, body)
        assert result[key] == {"gid": "x1"}

    def test_update_portfolio_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.update_portfolio", {"portfolio_gid": "pf1"}, _credentials()
            )

    def test_delete_portfolio(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_portfolio", {"portfolio_gid": "pf1"}, _credentials()
        )
        _assert_call(session, "DELETE", "/portfolios/pf1")
        assert result == {"deleted_portfolio_gid": "pf1"}

    def test_list_portfolio_items(self):
        session = fake_session([_ok_data([{"gid": "p1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_portfolio_items", {"portfolio_gid": "pf1"}, _credentials()
        )
        _assert_call(session, "GET", "/portfolios/pf1/items")
        assert result["items"][0]["gid"] == "p1"

    def test_add_portfolio_item(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.add_portfolio_item",
            {"portfolio_gid": "pf1", "item_gid": "p1", "insert_after": "p0"},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/portfolios/pf1/addItem",
            {"item": "p1", "insert_after": "p0"},
        )
        assert result == {"portfolio_gid": "pf1", "item_gid": "p1"}

    def test_remove_portfolio_item(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_portfolio_item",
            {"portfolio_gid": "pf1", "item_gid": "p1"},
            _credentials(),
        )
        _assert_call(session, "POST", "/portfolios/pf1/removeItem", {"item": "p1"})
        assert result["removed_item_gid"] == "p1"

    def test_remove_custom_field_from_portfolio(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_custom_field_from_portfolio",
            {"portfolio_gid": "pf1", "custom_field_gid": "cf1"},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/portfolios/pf1/removeCustomFieldSetting",
            {"custom_field": "cf1"},
        )
        assert result["removed_custom_field_gid"] == "cf1"

    def test_list_portfolio_custom_field_settings(self):
        session = fake_session([_ok_data([{"gid": "cfs1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_portfolio_custom_field_settings",
            {"portfolio_gid": "pf1"},
            _credentials(),
        )
        _assert_call(session, "GET", "/portfolios/pf1/custom_field_settings")
        assert result["custom_field_settings"][0]["gid"] == "cfs1"

    def test_list_portfolio_memberships_by_portfolio(self):
        session = fake_session([_ok_data([{"gid": "pm1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_portfolio_memberships", {"portfolio_gid": "pf1"}, _credentials()
        )
        _assert_call(session, "GET", "/portfolios/pf1/portfolio_memberships")
        assert result["portfolio_memberships"][0]["gid"] == "pm1"

    def test_list_portfolio_memberships_by_user(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_portfolio_memberships",
            {"workspace_gid": "ws1", "user_gid": "me"},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/portfolio_memberships",
            params={"workspace": "ws1", "user": "me"},
        )

    def test_list_portfolio_memberships_requires_scope(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.list_portfolio_memberships",
                {"workspace_gid": "ws1"},
                _credentials(),
            )


class TestGoals:
    def test_list_goals(self):
        session = fake_session([_ok_data([{"gid": "g1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_goals",
            {
                "workspace_gid": "ws1",
                "is_workspace_level": True,
                "time_period_gids": ["tp1", "tp2"],
            },
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/goals",
            params={
                "workspace": "ws1",
                "is_workspace_level": "true",
                "time_periods": "tp1,tp2",
            },
        )
        assert result["goals"][0]["gid"] == "g1"

    def test_list_goals_requires_scope(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.list_goals", {"is_workspace_level": True}, _credentials()
            )

    @pytest.mark.parametrize(
        "capability,params,method,path,body,key",
        [
            ("asana.get_goal", {"goal_gid": "g1"}, "GET", "/goals/g1", None, "goal"),
            (
                "asana.create_goal",
                {
                    "workspace_gid": "ws1",
                    "name": "Grow",
                    "team_gid": "tm1",
                    "time_period_gid": "tp1",
                    "followers": ["u1"],
                },
                "POST",
                "/goals",
                {
                    "workspace": "ws1",
                    "name": "Grow",
                    "team": "tm1",
                    "time_period": "tp1",
                    "followers": ["u1"],
                },
                "goal",
            ),
            (
                "asana.update_goal",
                {"goal_gid": "g1", "status": "yellow", "owner_gid": "u2"},
                "PUT",
                "/goals/g1",
                {"owner": "u2", "status": "yellow"},
                "goal",
            ),
            (
                "asana.set_goal_metric",
                {
                    "goal_gid": "g1",
                    "unit": "percentage",
                    "target_number_value": 1,
                    "initial_number_value": 0,
                },
                "POST",
                "/goals/g1/setMetric",
                {
                    "unit": "percentage",
                    "initial_number_value": 0,
                    "target_number_value": 1,
                },
                "goal",
            ),
            (
                "asana.update_goal_metric_value",
                {"goal_gid": "g1", "current_number_value": 0.5},
                "POST",
                "/goals/g1/setMetricCurrentValue",
                {"current_number_value": 0.5},
                "goal",
            ),
            (
                "asana.add_goal_followers",
                {"goal_gid": "g1", "followers": ["u1"]},
                "POST",
                "/goals/g1/addFollowers",
                {"followers": ["u1"]},
                "goal",
            ),
            (
                "asana.remove_goal_followers",
                {"goal_gid": "g1", "followers": ["u1"]},
                "POST",
                "/goals/g1/removeFollowers",
                {"followers": ["u1"]},
                "goal",
            ),
            (
                "asana.add_custom_field_to_goal",
                {"goal_gid": "g1", "custom_field_gid": "cf1", "is_important": False},
                "POST",
                "/goals/g1/addCustomFieldSetting",
                {"custom_field": "cf1", "is_important": False},
                "custom_field_setting",
            ),
            (
                "asana.get_goal_relationship",
                {"goal_relationship_gid": "gr1"},
                "GET",
                "/goal_relationships/gr1",
                None,
                "goal_relationship",
            ),
            (
                "asana.update_goal_relationship",
                {"goal_relationship_gid": "gr1", "contribution_weight": 0.25},
                "PUT",
                "/goal_relationships/gr1",
                {"contribution_weight": 0.25},
                "goal_relationship",
            ),
            (
                "asana.add_goal_supporting_relationship",
                {"goal_gid": "g1", "supporting_resource_gid": "p1"},
                "POST",
                "/goals/g1/addSupportingRelationship",
                {"supporting_resource": "p1"},
                "goal_relationship",
            ),
            (
                "asana.add_goal_comment",
                {"goal_gid": "g1", "text": "Nice", "is_pinned": True},
                "POST",
                "/goals/g1/stories",
                {"text": "Nice", "is_pinned": True},
                "story",
            ),
            (
                "asana.get_time_period",
                {"time_period_gid": "tp1"},
                "GET",
                "/time_periods/tp1",
                None,
                "time_period",
            ),
        ],
    )
    def test_object_calls(self, capability, params, method, path, body, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, method, path, body)
        assert result[key] == {"gid": "x1"}

    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            (
                "asana.list_goal_custom_field_settings",
                {"goal_gid": "g1"},
                "/goals/g1/custom_field_settings",
                "custom_field_settings",
            ),
            (
                "asana.list_goal_stories",
                {"goal_gid": "g1"},
                "/goals/g1/stories",
                "stories",
            ),
        ],
    )
    def test_lists(self, capability, params, path, key):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"gid": "x"}], "next_page": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "GET", path)
        assert result == {key: [{"gid": "x"}], "next_offset": None}

    def test_delete_goal(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.delete_goal", {"goal_gid": "g1"}, _credentials()
        )
        _assert_call(session, "DELETE", "/goals/g1")
        assert result == {"deleted_goal_gid": "g1"}

    def test_set_goal_metric_requires_target_or_source(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.set_goal_metric",
                {"goal_gid": "g1", "unit": "none"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_custom_field_from_goal(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_custom_field_from_goal",
            {"goal_gid": "g1", "custom_field_gid": "cf1"},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/goals/g1/removeCustomFieldSetting",
            {"custom_field": "cf1"},
        )
        assert result == {"goal_gid": "g1", "removed_custom_field_gid": "cf1"}

    def test_list_goal_relationships(self):
        session = fake_session([_ok_data([{"gid": "gr1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_goal_relationships",
            {"goal_gid": "g1", "resource_subtype": "subgoal"},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/goal_relationships",
            params={"supported_goal": "g1", "resource_subtype": "subgoal"},
        )
        assert result["goal_relationships"][0]["gid"] == "gr1"

    def test_remove_goal_supporting_relationship(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_goal_supporting_relationship",
            {"goal_gid": "g1", "supporting_resource_gid": "p1"},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/goals/g1/removeSupportingRelationship",
            {"supporting_resource": "p1"},
        )
        assert result["removed_supporting_resource"] == "p1"

    def test_add_goal_comment_requires_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.add_goal_comment", {"goal_gid": "g1"}, _credentials()
            )

    def test_add_goal_comment_prefers_html(self):
        session = fake_session([_ok_data({"gid": "st1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.add_goal_comment",
            {"goal_gid": "g1", "text": "a", "html_text": "<body>a</body>"},
            _credentials(),
        )
        _assert_call(
            session, "POST", "/goals/g1/stories", {"html_text": "<body>a</body>"}
        )

    def test_list_time_periods(self):
        session = fake_session([_ok_data([{"gid": "tp1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_time_periods",
            {"workspace_gid": "ws1", "start_on": "2026-01-01"},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/time_periods",
            params={"workspace": "ws1", "start_on": "2026-01-01"},
        )
        assert result["time_periods"][0]["gid"] == "tp1"


class TestTimeTracking:
    def test_list_time_tracking_entries(self):
        session = fake_session([_ok_data([{"gid": "te1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_time_tracking_entries",
            {
                "workspace_gid": "ws1",
                "attributable_to_gid": "p1",
                "entered_on_start_date": "2026-06-01",
            },
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/time_tracking_entries",
            params={
                "workspace": "ws1",
                "attributable_to": "p1",
                "entered_on_start_date": "2026-06-01",
            },
        )
        assert result["time_tracking_entries"][0]["gid"] == "te1"

    @pytest.mark.parametrize(
        "capability,params,method,path,body,key",
        [
            (
                "asana.get_time_tracking_entry",
                {"time_tracking_entry_gid": "te1"},
                "GET",
                "/time_tracking_entries/te1",
                None,
                "time_tracking_entry",
            ),
            (
                "asana.create_time_tracking_entry",
                {
                    "task_gid": "t1",
                    "duration_minutes": 90,
                    "entered_on": "2026-06-01",
                    "category_gids": ["c1"],
                    "billable_status": "billable",
                },
                "POST",
                "/tasks/t1/time_tracking_entries",
                {
                    "duration_minutes": 90,
                    "entered_on": "2026-06-01",
                    "billable_status": "billable",
                    "categories": ["c1"],
                },
                "time_tracking_entry",
            ),
            (
                "asana.update_time_tracking_entry",
                {"time_tracking_entry_gid": "te1", "duration_minutes": 30},
                "PUT",
                "/time_tracking_entries/te1",
                {"duration_minutes": 30},
                "time_tracking_entry",
            ),
            (
                "asana.get_time_tracking_category",
                {"time_tracking_category_gid": "c1"},
                "GET",
                "/time_tracking_categories/c1",
                None,
                "time_tracking_category",
            ),
            (
                "asana.create_time_tracking_category",
                {"workspace_gid": "ws1", "name": "Design", "color": "red"},
                "POST",
                "/time_tracking_categories",
                {"workspace": "ws1", "name": "Design", "color": "red"},
                "time_tracking_category",
            ),
            (
                "asana.update_time_tracking_category",
                {"time_tracking_category_gid": "c1", "is_archived": True},
                "PUT",
                "/time_tracking_categories/c1",
                {"is_archived": True},
                "time_tracking_category",
            ),
            (
                "asana.get_timesheet_approval_status",
                {"timesheet_approval_status_gid": "ts1"},
                "GET",
                "/timesheet_approval_statuses/ts1",
                None,
                "timesheet_approval_status",
            ),
            (
                "asana.create_timesheet_approval_status",
                {
                    "workspace_gid": "ws1",
                    "user_gid": "u1",
                    "start_date": "2026-06-01",
                    "end_date": "2026-06-07",
                },
                "POST",
                "/timesheet_approval_statuses",
                {
                    "workspace": "ws1",
                    "user": "u1",
                    "start_date": "2026-06-01",
                    "end_date": "2026-06-07",
                },
                "timesheet_approval_status",
            ),
            (
                "asana.update_timesheet_approval_status",
                {
                    "timesheet_approval_status_gid": "ts1",
                    "approval_status": "rejected",
                    "message": "Missing Friday",
                },
                "PUT",
                "/timesheet_approval_statuses/ts1",
                {"approval_status": "rejected", "message": "Missing Friday"},
                "timesheet_approval_status",
            ),
        ],
    )
    def test_object_calls(self, capability, params, method, path, body, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, method, path, body)
        assert result[key] == {"gid": "x1"}

    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            (
                "asana.delete_time_tracking_entry",
                {"time_tracking_entry_gid": "te1"},
                "/time_tracking_entries/te1",
                "deleted_time_tracking_entry_gid",
            ),
            (
                "asana.delete_time_tracking_category",
                {"time_tracking_category_gid": "c1"},
                "/time_tracking_categories/c1",
                "deleted_time_tracking_category_gid",
            ),
        ],
    )
    def test_deletes(self, capability, params, path, key):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "DELETE", path)
        assert result == {key: next(iter(params.values()))}

    def test_update_time_tracking_entry_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.update_time_tracking_entry",
                {"time_tracking_entry_gid": "te1"},
                _credentials(),
            )

    def test_list_time_tracking_categories(self):
        session = fake_session([_ok_data([{"gid": "c1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_time_tracking_categories",
            {"workspace_gid": "ws1", "is_archived": False},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/time_tracking_categories",
            params={"workspace": "ws1", "is_archived": "false"},
        )
        assert result["time_tracking_categories"][0]["gid"] == "c1"

    def test_list_time_tracking_category_entries(self):
        session = fake_session([_ok_data([{"gid": "te1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_time_tracking_category_entries",
            {"time_tracking_category_gid": "c1", "start_date": "2026-06-01"},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/time_tracking_categories/c1/time_tracking_entries",
            params={"start_date": "2026-06-01"},
        )
        assert result["time_tracking_entries"][0]["gid"] == "te1"

    def test_list_timesheet_approval_statuses(self):
        session = fake_session([_ok_data([{"gid": "ts1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_timesheet_approval_statuses",
            {"workspace_gid": "ws1", "approval_statuses": ["submitted", "draft"]},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/timesheet_approval_statuses",
            params={"workspace": "ws1", "approval_statuses": "submitted,draft"},
        )
        assert result["timesheet_approval_statuses"][0]["gid"] == "ts1"


class TestCollaboration:
    @pytest.mark.parametrize(
        "capability,params,method,path,body,key",
        [
            (
                "asana.get_membership",
                {"membership_gid": "m1"},
                "GET",
                "/memberships/m1",
                None,
                "membership",
            ),
            (
                "asana.create_membership",
                {"parent_gid": "g1", "member_gid": "u1", "access_level": "editor"},
                "POST",
                "/memberships",
                {"parent": "g1", "member": "u1", "access_level": "editor"},
                "membership",
            ),
            (
                "asana.update_membership",
                {"membership_gid": "m1", "access_level": "viewer"},
                "PUT",
                "/memberships/m1",
                {"access_level": "viewer"},
                "membership",
            ),
            (
                "asana.create_access_request",
                {"target_gid": "p1", "message": "please"},
                "POST",
                "/access_requests",
                {"target": "p1", "message": "please"},
                "access_request",
            ),
            (
                "asana.get_ooo_entry",
                {"ooo_entry_gid": "o1"},
                "GET",
                "/ooo_entries/o1",
                None,
                "ooo_entry",
            ),
            (
                "asana.create_ooo_entry",
                {
                    "workspace_gid": "ws1",
                    "user_gid": "me",
                    "start_date": "2026-07-01",
                    "end_date": "2026-07-03",
                },
                "POST",
                "/ooo_entries",
                {
                    "workspace": "ws1",
                    "user": "me",
                    "start_date": "2026-07-01",
                    "end_date": "2026-07-03",
                },
                "ooo_entry",
            ),
            (
                "asana.update_ooo_entry",
                {"ooo_entry_gid": "o1", "end_date": "2026-07-05"},
                "PUT",
                "/ooo_entries/o1",
                {"end_date": "2026-07-05"},
                "ooo_entry",
            ),
            (
                "asana.get_custom_type",
                {"custom_type_gid": "ct1"},
                "GET",
                "/custom_types/ct1",
                None,
                "custom_type",
            ),
            (
                "asana.get_agent",
                {"agent_gid": "ag1"},
                "GET",
                "/agents/ag1",
                None,
                "agent",
            ),
            (
                "asana.get_project_portfolio_setting",
                {"project_portfolio_setting_gid": "pps1"},
                "GET",
                "/project_portfolio_settings/pps1",
                None,
                "project_portfolio_setting",
            ),
            (
                "asana.update_project_portfolio_setting",
                {
                    "project_portfolio_setting_gid": "pps1",
                    "is_access_control_inherited": False,
                },
                "PUT",
                "/project_portfolio_settings/pps1",
                {"is_access_control_inherited": False},
                "project_portfolio_setting",
            ),
            (
                "asana.rollup_task_dates",
                {"task_gid": "t1"},
                "POST",
                "/tasks/t1/rollup",
                None,
                "job",
            ),
            (
                "asana.rollup_project_dates",
                {"project_gid": "p1"},
                "POST",
                "/projects/p1/rollup",
                None,
                "job",
            ),
            (
                "asana.create_graph_export",
                {"parent_gid": "p1"},
                "POST",
                "/exports/graph",
                {"parent": "p1"},
                "export",
            ),
            (
                "asana.create_resource_export",
                {
                    "workspace_gid": "ws1",
                    "export_request_parameters": [{"resource_type": "task"}],
                },
                "POST",
                "/exports/resource",
                {
                    "workspace": "ws1",
                    "export_request_parameters": [{"resource_type": "task"}],
                },
                "export",
            ),
        ],
    )
    def test_object_calls(self, capability, params, method, path, body, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, method, path, body)
        assert result[key] == {"gid": "x1"}

    @pytest.mark.parametrize(
        "capability,params,method,path,result_value",
        [
            (
                "asana.delete_membership",
                {"membership_gid": "m1"},
                "DELETE",
                "/memberships/m1",
                {"deleted_membership_gid": "m1"},
            ),
            (
                "asana.approve_access_request",
                {"access_request_gid": "ar1"},
                "POST",
                "/access_requests/ar1/approve",
                {"approved_access_request_gid": "ar1"},
            ),
            (
                "asana.reject_access_request",
                {"access_request_gid": "ar1"},
                "POST",
                "/access_requests/ar1/reject",
                {"rejected_access_request_gid": "ar1"},
            ),
            (
                "asana.delete_ooo_entry",
                {"ooo_entry_gid": "o1"},
                "DELETE",
                "/ooo_entries/o1",
                {"deleted_ooo_entry_gid": "o1"},
            ),
        ],
    )
    def test_actions(self, capability, params, method, path, result_value):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        method_got, url, kwargs = _last_call(session)
        assert (method_got, url) == (method, f"{API_BASE}{path}")
        assert "json" not in kwargs
        assert result == result_value

    @pytest.mark.parametrize(
        "capability,params,path,expected_params,key",
        [
            (
                "asana.list_memberships",
                {"parent_gid": "g1", "member_gid": "u1"},
                "/memberships",
                {"parent": "g1", "member": "u1"},
                "memberships",
            ),
            (
                "asana.list_reactions",
                {"target_gid": "st1", "emoji_base": "x"},
                "/reactions",
                {"target": "st1", "emoji_base": "x"},
                "reactions",
            ),
            (
                "asana.list_notifications",
                {"workspace_gid": "ws1"},
                "/users/me/notifications",
                {"workspace": "ws1"},
                "notifications",
            ),
            (
                "asana.list_ooo_entries",
                {"workspace_gid": "ws1", "user_gid": "u1", "start_date": "2026-01-01"},
                "/ooo_entries",
                {"workspace": "ws1", "user": "u1", "start_date": "2026-01-01"},
                "ooo_entries",
            ),
            (
                "asana.list_custom_types",
                {"workspace_gid": "ws1"},
                "/custom_types",
                {"workspace": "ws1"},
                "custom_types",
            ),
            (
                "asana.list_custom_types",
                {"workspace_gid": "ws1", "project_gid": "p1"},
                "/custom_types",
                {"project": "p1"},
                "custom_types",
            ),
            (
                "asana.list_agents",
                {"workspace_gid": "ws1"},
                "/workspaces/ws1/agents",
                {},
                "agents",
            ),
            (
                "asana.list_project_portfolio_settings",
                {"project_gid": "p1"},
                "/projects/p1/project_portfolio_settings",
                {},
                "project_portfolio_settings",
            ),
            (
                "asana.list_project_portfolio_settings",
                {"portfolio_gid": "pf1"},
                "/portfolios/pf1/project_portfolio_settings",
                {},
                "project_portfolio_settings",
            ),
        ],
    )
    def test_lists(self, capability, params, path, expected_params, key):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"gid": "x"}], "next_page": {"offset": "n"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "GET", path, params=expected_params)
        assert result == {key: [{"gid": "x"}], "next_offset": "n"}

    def test_list_custom_types_project_only_sends_project(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_custom_types",
            {"workspace_gid": "ws1", "project_gid": "p1"},
            _credentials(),
        )
        assert "workspace" not in _last_call(session)[2]["params"]

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("asana.list_memberships", {"member_gid": "u1"}),
            ("asana.list_project_portfolio_settings", {}),
        ],
    )
    def test_list_requires_scope(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,suffix",
        [
            ("asana.mark_notifications_read", "markRead"),
            ("asana.mark_notifications_unread", "markUnread"),
        ],
    )
    def test_mark_notifications(self, capability, suffix):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability,
            {"workspace_gid": "ws1", "notification_gids": ["n1", "n2"]},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            f"/users/me/notifications/{suffix}",
            {"workspace": "ws1", "notification_gids": ["n1", "n2"]},
        )
        assert result == {"notification_gids": ["n1", "n2"]}

    def test_trigger_rule(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"message": "Success"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.trigger_rule",
            {"rule_trigger_gid": "rt1", "task_gid": "t1", "action_data": {"k": "v"}},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/rule_triggers/rt1/run",
            {"resource": "t1", "action_data": {"k": "v"}},
        )
        assert result == {"result": {"message": "Success"}}


class TestSearchProjects:
    def test_search_projects(self):
        session = fake_session([_ok_data([{"gid": "p1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.search_projects",
            {
                "workspace_gid": "ws1",
                "text": "launch",
                "completed": False,
                "owner.any": "me",
                "due_on.before": "2026-12-31",
                "limit": 500,
            },
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/workspaces/ws1/projects/search",
            params={
                "text": "launch",
                "completed": "false",
                "owner.any": "me",
                "due_on.before": "2026-12-31",
                "limit": "100",
            },
        )
        assert result == {"projects": [{"gid": "p1"}]}


class TestTablesAndRecords:
    @pytest.mark.parametrize(
        "capability,params,method,path,body,key",
        [
            (
                "asana.get_table",
                {"table_gid": "tb1"},
                "GET",
                "/tables/tb1",
                None,
                "table",
            ),
            (
                "asana.create_table",
                {"workspace_gid": "ws1", "name": "Vendors"},
                "POST",
                "/tables",
                {"workspace": "ws1", "name": "Vendors"},
                "table",
            ),
            (
                "asana.update_table",
                {"table_gid": "tb1", "name": "Suppliers"},
                "PUT",
                "/tables/tb1",
                {"name": "Suppliers"},
                "table",
            ),
            (
                "asana.add_custom_field_to_table",
                {"table_gid": "tb1", "custom_field_gid": "cf1"},
                "POST",
                "/tables/tb1/addCustomFieldSetting",
                {"custom_field": "cf1"},
                "custom_field_setting",
            ),
            (
                "asana.get_record",
                {"record_gid": "r1"},
                "GET",
                "/records/r1",
                None,
                "record",
            ),
            (
                "asana.create_record",
                {
                    "table_gid": "tb1",
                    "name": "Acme",
                    "custom_fields": {"cf1": "x"},
                    "unique_fingerprint": "acme-1",
                },
                "POST",
                "/records",
                {
                    "table": "tb1",
                    "name": "Acme",
                    "custom_fields": {"cf1": "x"},
                    "unique_fingerprint": "acme-1",
                },
                "record",
            ),
            (
                "asana.update_record",
                {"record_gid": "r1", "name": "Acme Inc"},
                "PUT",
                "/records/r1",
                {"name": "Acme Inc"},
                "record",
            ),
            (
                "asana.add_record_comment",
                {"record_gid": "r1", "text": "Signed"},
                "POST",
                "/records/r1/stories",
                {"text": "Signed"},
                "story",
            ),
        ],
    )
    def test_object_calls(self, capability, params, method, path, body, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, method, path, body)
        assert result[key] == {"gid": "x1"}

    @pytest.mark.parametrize(
        "capability,params,path,expected_params,key",
        [
            (
                "asana.list_tables",
                {"workspace_gid": "ws1"},
                "/workspaces/ws1/tables",
                {},
                "tables",
            ),
            (
                "asana.list_table_custom_field_settings",
                {"table_gid": "tb1"},
                "/tables/tb1/custom_field_settings",
                {},
                "custom_field_settings",
            ),
            (
                "asana.list_records",
                {"table_gid": "tb1", "modified_since": "2026-01-01T00:00:00Z"},
                "/tables/tb1/records",
                {"modified_since": "2026-01-01T00:00:00Z"},
                "records",
            ),
            (
                "asana.list_record_stories",
                {"record_gid": "r1", "sort_ascending": True},
                "/records/r1/stories",
                {"sort_ascending": "true"},
                "stories",
            ),
        ],
    )
    def test_lists(self, capability, params, path, expected_params, key):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"gid": "x"}], "next_page": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "GET", path, params=expected_params)
        assert result == {key: [{"gid": "x"}], "next_offset": None}

    def test_search_records(self):
        session = fake_session([_ok_data([{"gid": "r1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.search_records",
            {"workspace_gid": "ws1", "text": "acme", "table_gids": ["tb1", "tb2"]},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/workspaces/ws1/records/search",
            params={"text": "acme", "tables.any": "tb1,tb2"},
        )
        assert result == {"records": [{"gid": "r1"}]}

    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            (
                "asana.delete_table",
                {"table_gid": "tb1"},
                "/tables/tb1",
                "deleted_table_gid",
            ),
            (
                "asana.delete_record",
                {"record_gid": "r1"},
                "/records/r1",
                "deleted_record_gid",
            ),
        ],
    )
    def test_deletes(self, capability, params, path, key):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "DELETE", path)
        assert result == {key: next(iter(params.values()))}

    def test_remove_custom_field_from_table(self):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.remove_custom_field_from_table",
            {"table_gid": "tb1", "custom_field_gid": "cf1"},
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/tables/tb1/removeCustomFieldSetting",
            {"custom_field": "cf1"},
        )
        assert result["removed_custom_field_gid"] == "cf1"

    def test_update_record_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("asana.update_record", {"record_gid": "r1"}, _credentials())

    def test_add_record_comment_requires_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "asana.add_record_comment", {"record_gid": "r1"}, _credentials()
            )


class TestRolesAndResourceManagement:
    @pytest.mark.parametrize(
        "capability,params,method,path,body,key",
        [
            ("asana.get_role", {"role_gid": "rl1"}, "GET", "/roles/rl1", None, "role"),
            (
                "asana.create_role",
                {
                    "workspace_gid": "ws1",
                    "name": "Contractor",
                    "description": "Limited",
                    "base_role_type": "guest",
                },
                "POST",
                "/roles",
                {
                    "workspace": "ws1",
                    "name": "Contractor",
                    "description": "Limited",
                    "base_role_type": "guest",
                },
                "role",
            ),
            (
                "asana.update_role",
                {"role_gid": "rl1", "description": "Very limited"},
                "PUT",
                "/roles/rl1",
                {"description": "Very limited"},
                "role",
            ),
            (
                "asana.get_allocation",
                {"allocation_gid": "al1"},
                "GET",
                "/allocations/al1",
                None,
                "allocation",
            ),
            (
                "asana.create_allocation",
                {
                    "project_gid": "p1",
                    "assignee_gid": "u1",
                    "start_date": "2026-06-01",
                    "end_date": "2026-06-30",
                    "effort": {"type": "hours", "value": 20},
                },
                "POST",
                "/allocations",
                {
                    "parent": "p1",
                    "assignee": "u1",
                    "start_date": "2026-06-01",
                    "end_date": "2026-06-30",
                    "effort": {"type": "hours", "value": 20},
                },
                "allocation",
            ),
            (
                "asana.update_allocation",
                {"allocation_gid": "al1", "end_date": "2026-07-15"},
                "PUT",
                "/allocations/al1",
                {"end_date": "2026-07-15"},
                "allocation",
            ),
            (
                "asana.get_budget",
                {"budget_gid": "b1"},
                "GET",
                "/budgets/b1",
                None,
                "budget",
            ),
            (
                "asana.create_budget",
                {
                    "project_gid": "p1",
                    "budget_type": "time",
                    "total": {"enabled": True, "value": 6000},
                },
                "POST",
                "/budgets",
                {
                    "parent": "p1",
                    "budget_type": "time",
                    "total": {"enabled": True, "value": 6000},
                },
                "budget",
            ),
            (
                "asana.update_budget",
                {"budget_gid": "b1", "budget_type": "cost"},
                "PUT",
                "/budgets/b1",
                {"budget_type": "cost"},
                "budget",
            ),
            ("asana.get_rate", {"rate_gid": "rt1"}, "GET", "/rates/rt1", None, "rate"),
            (
                "asana.create_rate",
                {"project_gid": "p1", "resource_gid": "u1", "rate": 150},
                "POST",
                "/rates",
                {"parent": "p1", "resource": "u1", "rate": 150},
                "rate",
            ),
            (
                "asana.update_rate",
                {"rate_gid": "rt1", "rate": 175.5},
                "PUT",
                "/rates/rt1",
                {"rate": 175.5},
                "rate",
            ),
        ],
    )
    def test_object_calls(self, capability, params, method, path, body, key):
        session = fake_session([_ok_data({"gid": "x1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, method, path, body)
        assert result[key] == {"gid": "x1"}

    @pytest.mark.parametrize(
        "capability,params,path,expected_params,key",
        [
            (
                "asana.list_roles",
                {"workspace_gid": "ws1", "archived": False},
                "/roles",
                {"workspace": "ws1", "archived": "false"},
                "roles",
            ),
            (
                "asana.list_allocations",
                {"project_gid": "p1", "workspace_gid": "ws1"},
                "/allocations",
                {"parent": "p1", "workspace": "ws1"},
                "allocations",
            ),
            (
                "asana.list_rates",
                {"project_gid": "p1", "resource_gid": "u1"},
                "/rates",
                {"parent": "p1", "resource": "u1"},
                "rates",
            ),
        ],
    )
    def test_lists(self, capability, params, path, expected_params, key):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"gid": "x"}], "next_page": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "GET", path, params=expected_params)
        assert result == {key: [{"gid": "x"}], "next_offset": None}

    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            (
                "asana.delete_role",
                {"role_gid": "rl1"},
                "/roles/rl1",
                "deleted_role_gid",
            ),
            (
                "asana.delete_allocation",
                {"allocation_gid": "al1"},
                "/allocations/al1",
                "deleted_allocation_gid",
            ),
            (
                "asana.delete_budget",
                {"budget_gid": "b1"},
                "/budgets/b1",
                "deleted_budget_gid",
            ),
            (
                "asana.delete_rate",
                {"rate_gid": "rt1"},
                "/rates/rt1",
                "deleted_rate_gid",
            ),
        ],
    )
    def test_deletes(self, capability, params, path, key):
        session = fake_session([_ok_data({})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        _assert_call(session, "DELETE", path)
        assert result == {key: next(iter(params.values()))}

    def test_list_allocations_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.list_allocations", {"workspace_gid": "ws1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_role_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("asana.update_role", {"role_gid": "rl1"}, _credentials())


class TestPathSegments:
    def test_original_handlers_escape_path_segments(self):
        session = fake_session([FakeResponse(200, json_body={"data": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.delete_project", {"project_gid": "../tasks/123"}, _credentials()
        )
        assert _last_call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/projects/..%2Ftasks%2F123",
        )

    def test_list_users_escapes_team_segment(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute("asana.list_users", {"team_gid": "../goals"}, _credentials())
        assert _last_call(session)[1] == f"{API_BASE}/teams/..%2Fgoals/users"


class TestReviewFixes:
    def test_time_entries_filter_by_timesheet_gid(self):
        session = fake_session([_ok_data([{"gid": "te1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_time_tracking_entries",
            {"workspace_gid": "ws1", "timesheet_approval_status_gid": "tas1"},
            _credentials(),
        )
        _assert_call(
            session,
            "GET",
            "/time_tracking_entries",
            params={"workspace": "ws1", "timesheet_approval_status": "tas1"},
        )
        assert result["time_tracking_entries"] == [{"gid": "te1"}]

    def test_create_ooo_entry_requires_end_date(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "asana.create_ooo_entry",
                {"workspace_gid": "ws1", "user_gid": "me", "start_date": "2026-07-01"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params,path,expected_params,key",
        [
            (
                "asana.list_budgets",
                {"project_gid": "p1"},
                "/budgets",
                {"parent": "p1"},
                "budgets",
            ),
            (
                "asana.list_access_requests",
                {"target_gid": "p1", "user_gid": "u1", "opt_fields": ["message"]},
                "/access_requests",
                {"target": "p1", "user": "u1", "opt_fields": "message"},
                "access_requests",
            ),
            (
                "asana.list_parent_goals",
                {"goal_gid": "g1", "opt_fields": ["name"]},
                "/goals/g1/parentGoals",
                {"opt_fields": "name"},
                "goals",
            ),
            (
                "asana.list_team_custom_field_settings",
                {"team_gid": "tm1"},
                "/teams/tm1/custom_field_settings",
                None,
                "custom_field_settings",
            ),
        ],
    )
    def test_unpaginated_lists(self, capability, params, path, expected_params, key):
        session = fake_session([_ok_data([{"gid": "x"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {**params, "limit": 5}, _credentials())
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}{path}"
        assert kwargs.get("params") == expected_params
        assert result == {key: [{"gid": "x"}]}

    def test_list_reactions_never_sends_opt_fields(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_reactions",
            {"target_gid": "st1", "emoji_base": "x", "opt_fields": ["user"]},
            _credentials(),
        )
        params = _last_call(session)[2]["params"]
        assert "opt_fields" not in params
        assert params["target"] == "st1"

    def test_list_tasks_tag_drops_completed_since(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_tasks",
            {"tag_gid": "tg1", "completed_since": "now"},
            _credentials(),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/tags/tg1/tasks"
        assert "completed_since" not in kwargs["params"]

    def test_list_tasks_assignee_custom_type(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.list_tasks",
            {"assignee_gid": "me", "workspace_gid": "ws1", "custom_type": "ct1"},
            _credentials(),
        )
        _assert_call(session, "GET", "/tasks", params={"custom_type": "ct1"})

    def test_duplicate_project_sends_include_as_csv(self):
        session = fake_session([_ok_data({"gid": "job1"})])
        adapter = _adapter_with(session)
        schedule = {"should_skip_weekends": True, "start_on": "2026-11-02"}
        adapter.execute(
            "asana.duplicate_project",
            {
                "project_gid": "p1",
                "name": "Copy",
                "include": ["members", "task_dates"],
                "schedule_dates": schedule,
            },
            _credentials(),
        )
        _assert_call(
            session,
            "POST",
            "/projects/p1/duplicate",
            body={
                "name": "Copy",
                "include": "members,task_dates",
                "schedule_dates": schedule,
            },
        )

    def test_list_attachments_uses_parent_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"gid": "a1"}], "next_page": {"offset": "o2"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_attachments", {"task_gid": "t1", "limit": 10}, _credentials()
        )
        _assert_call(
            session, "GET", "/attachments", params={"parent": "t1", "limit": "10"}
        )
        assert result == {"attachments": [{"gid": "a1"}], "next_offset": "o2"}

    def test_list_attachments_for_project(self):
        session = fake_session([_ok_data([])])
        adapter = _adapter_with(session)
        adapter.execute("asana.list_attachments", {"parent_gid": "p1"}, _credentials())
        _assert_call(session, "GET", "/attachments", params={"parent": "p1"})

    def test_list_attachments_requires_parent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("asana.list_attachments", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_project_custom_field_settings(self):
        session = fake_session([_ok_data([{"gid": "cfs1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.list_project_custom_field_settings",
            {"project_gid": "p1", "limit": 20},
            _credentials(),
        )
        _assert_call(
            session, "GET", "/projects/p1/custom_field_settings", params={"limit": "20"}
        )
        assert result == {
            "custom_field_settings": [{"gid": "cfs1"}],
            "next_offset": None,
        }

    def test_list_custom_fields_needs_only_custom_fields_scope(self):
        from capabilities import CAPABILITIES

        scopes = {c["capability_id"]: c["required_scopes"] for c in CAPABILITIES}
        assert scopes["asana.list_custom_fields"] == ["custom_fields:read"]
        assert scopes["asana.list_project_custom_field_settings"] == ["projects:read"]

    def test_update_custom_field_clears_label_position(self):
        session = fake_session([_ok_data({"gid": "cf1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "asana.update_custom_field",
            {"custom_field_gid": "cf1", "custom_label_position": None},
            _credentials(),
        )
        _assert_call(
            session, "PUT", "/custom_fields/cf1", body={"custom_label_position": None}
        )

    def test_get_workspace_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"type": "task"}],
                        "sync": "t2",
                        "has_more": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_workspace_events",
            {"workspace_gid": "ws1", "sync": "t1"},
            _credentials(),
        )
        _assert_call(session, "GET", "/workspaces/ws1/events", params={"sync": "t1"})
        assert result == {
            "events": [{"type": "task"}],
            "sync": "t2",
            "has_more": True,
            "sync_reset": False,
        }

    def test_get_workspace_events_412_returns_new_token(self):
        session = fake_session([FakeResponse(412, json_body={"sync": "fresh"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "asana.get_workspace_events", {"workspace_gid": "ws1"}, _credentials()
        )
        assert result == {
            "events": [],
            "sync": "fresh",
            "has_more": False,
            "sync_reset": True,
        }
