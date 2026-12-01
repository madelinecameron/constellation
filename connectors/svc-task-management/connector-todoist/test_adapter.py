"""Tests for the Todoist adapter."""

import base64
import json

import pytest
from adapter import API_URL, TodoistAdapter
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session


CREDS = {"access_token": "test-token", "token_type": "Bearer"}


def _adapter_with(session) -> TodoistAdapter:
    adapter = TodoistAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_URL,
        session=bound,
        max_retries=0,
        backoff_base=0,
        backoff_max=0,
    )
    return adapter


class TestHTTPErrors:
    def test_401_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(401)]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.list_projects", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(403)]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.list_projects", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        adapter = _adapter_with(fake_session([FakeResponse(404)]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.get_project", {"project_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        adapter = _adapter_with(fake_session([FakeResponse(429)]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.list_projects", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream_error(self):
        adapter = _adapter_with(fake_session([FakeResponse(500)]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.list_projects", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_400_raises_bad_request(self):
        adapter = _adapter_with(
            fake_session([FakeResponse(400, text="invalid payload")])
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.create_task", {"content": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.list_projects", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestListProjects:
    def test_returns_projects(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "2203306141",
                            "name": "Inbox",
                            "color": "grey",
                            "is_shared": False,
                            "order": 0,
                            "is_inbox_project": True,
                        },
                        {
                            "id": "2203306142",
                            "name": "Work",
                            "color": "blue",
                            "is_shared": True,
                            "order": 1,
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.list_projects", {}, CREDS)
        assert len(result["projects"]) == 2
        assert result["projects"][0]["name"] == "Inbox"

        # Verify HTTP shape
        call_args = session.request.call_args
        assert call_args[0][0] == "GET"
        assert call_args[0][1].endswith("/projects")
        assert call_args[1]["headers"]["Authorization"] == "Bearer test-token"


class TestListAllPages:
    def test_follows_next_cursor_without_cursor_or_limit(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"results": [{"id": "p1"}], "next_cursor": "c2"}
                ),
                FakeResponse(
                    200, json_body={"results": [{"id": "p2"}], "next_cursor": None}
                ),
            ]
        )
        result = _adapter_with(session).execute("todoist.list_projects", {}, CREDS)
        assert result == {"projects": [{"id": "p1"}, {"id": "p2"}], "next_cursor": None}
        first, second = session.request.call_args_list
        assert first[1]["params"] == {"limit": 200}
        assert second[1]["params"] == {"limit": 200, "cursor": "c2"}

    def test_explicit_limit_returns_one_page(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"results": [{"id": "l1"}], "next_cursor": "c2"}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "todoist.list_labels", {"limit": 1}, CREDS
        )
        assert result == {"labels": [{"id": "l1"}], "next_cursor": "c2"}
        assert session.request.call_count == 1

    def test_stops_at_page_cap(self, monkeypatch):
        monkeypatch.setattr("adapter._MAX_PAGES", 2)
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"results": [{"id": "a"}], "next_cursor": "b"}
                ),
                FakeResponse(
                    200, json_body={"results": [{"id": "b"}], "next_cursor": "c"}
                ),
            ]
        )
        result = _adapter_with(session).execute(
            "todoist.list_sections", {"project_id": "p1"}, CREDS
        )
        assert [s["id"] for s in result["sections"]] == ["a", "b"]
        assert result["next_cursor"] == "c"


class TestGetProject:
    def test_returns_project(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "2203306142", "name": "Work", "color": "blue"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.get_project", {"project_id": "2203306142"}, CREDS
        )
        assert result["project"]["name"] == "Work"

    def test_missing_project_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.get_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListTasks:
    def test_returns_tasks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "2995104339",
                            "content": "Buy milk",
                            "project_id": "2203306141",
                            "priority": 1,
                            "is_completed": False,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.list_tasks", {}, CREDS)
        assert len(result["tasks"]) == 1
        assert result["tasks"][0]["content"] == "Buy milk"

    def test_filters_by_project(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("todoist.list_tasks", {"project_id": "2203306141"}, CREDS)
        assert session.request.call_args[1]["params"] == {
            "project_id": "2203306141",
            "limit": 200,
        }

    def test_filter_string_uses_filter_endpoint(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "todoist.list_tasks", {"filter": "today & p1", "lang": "en"}, CREDS
        )
        call_args = session.request.call_args
        assert call_args[0][1] == f"{API_URL}/tasks/filter"
        assert call_args[1]["params"] == {
            "query": "today & p1",
            "lang": "en",
            "limit": 200,
        }

    def test_paginated_results_and_cursor(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "t1", "priority": 4}],
                        "next_cursor": "abc",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.list_tasks",
            {"project_id": "p1", "cursor": "prev", "limit": 10},
            CREDS,
        )
        assert result["tasks"][0]["priority_label"] == "urgent"
        assert result["next_cursor"] == "abc"
        assert session.request.call_args[1]["params"] == {
            "project_id": "p1",
            "cursor": "prev",
            "limit": 10,
        }

    def test_filters_by_ids(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("todoist.list_tasks", {"ids": ["1", "2", "3"]}, CREDS)
        assert session.request.call_args[1]["params"] == {"ids": "1,2,3", "limit": 200}


class TestGetTask:
    def test_returns_task(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "2995104339",
                        "content": "Buy milk",
                        "priority": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.get_task", {"task_id": "2995104339"}, CREDS)
        assert result["task"]["content"] == "Buy milk"

    def test_missing_task_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.get_task", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateTask:
    def test_creates_task(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "2995104339",
                        "content": "Buy milk",
                        "project_id": "2203306141",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.create_task",
            {"content": "Buy milk", "project_id": "2203306141"},
            CREDS,
        )
        assert result["task"]["id"] == "2995104339"

        body = session.request.call_args[1]["json"]
        assert body["content"] == "Buy milk"
        assert body["project_id"] == "2203306141"

    def test_creates_task_with_full_payload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "new1", "content": "Task"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "todoist.create_task",
            {
                "content": "Task",
                "description": "notes",
                "project_id": "p1",
                "labels": ["work", "urgent"],
                "priority": 4,
                "due_string": "tomorrow at 5pm",
            },
            CREDS,
        )

        body = session.request.call_args[1]["json"]
        assert body["labels"] == ["work", "urgent"]
        assert body["priority"] == 4
        assert body["due_string"] == "tomorrow at 5pm"
        assert "due_date" not in body

    def test_missing_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.create_task", {"project_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateTask:
    def test_updates_task(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "2995104339",
                        "content": "Buy oat milk",
                        "priority": 3,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.update_task",
            {"task_id": "2995104339", "content": "Buy oat milk", "priority": 3},
            CREDS,
        )
        assert result["task"]["content"] == "Buy oat milk"

        call_args = session.request.call_args
        assert call_args[0][0] == "POST"
        assert call_args[0][1].endswith("/tasks/2995104339")
        assert call_args[1]["json"]["priority"] == 3
        assert "task_id" not in call_args[1]["json"]

    def test_missing_task_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.update_task", {"content": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_no_updatable_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.update_task", {"task_id": "1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCompleteTask:
    def test_completes_task(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.complete_task", {"task_id": "2995104339"}, CREDS
        )
        assert result["completed_task_id"] == "2995104339"

        call_args = session.request.call_args
        assert call_args[0][0] == "POST"
        assert call_args[0][1].endswith("/tasks/2995104339/close")

    def test_missing_task_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.complete_task", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListLabels:
    def test_returns_labels(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "2156154810",
                            "name": "work",
                            "color": "red",
                            "order": 1,
                        },
                        {
                            "id": "2156154811",
                            "name": "personal",
                            "color": "blue",
                            "order": 2,
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.list_labels", {}, CREDS)
        assert len(result["labels"]) == 2
        assert result["labels"][0]["name"] == "work"


class TestProjectMutations:
    def test_create_project(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "p1", "name": "New"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.create_project",
            {"name": "New", "color": "blue", "is_favorite": True},
            CREDS,
        )
        assert result["project"]["id"] == "p1"
        body = session.request.call_args[1]["json"]
        assert body == {"name": "New", "color": "blue", "is_favorite": True}

    def test_update_project(self):
        session = fake_session([FakeResponse(200, json_body={"id": "p1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.update_project",
            {"project_id": "p1", "name": "X"},
            CREDS,
        )
        assert result["project"]["name"] == "X"

    def test_update_project_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.update_project", {"project_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_archive_project(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.archive_project", {"project_id": "p1"}, CREDS)
        assert result["archived_project_id"] == "p1"
        assert session.request.call_args[0][1].endswith("/projects/p1/archive")

    def test_unarchive_project(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.unarchive_project", {"project_id": "p1"}, CREDS
        )
        assert result["unarchived_project_id"] == "p1"


class TestSections:
    def test_list_sections(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "s1", "name": "Backlog"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.list_sections", {"project_id": "p1"}, CREDS)
        assert result["sections"][0]["id"] == "s1"
        assert session.request.call_args[1]["params"] == {
            "project_id": "p1",
            "limit": 200,
        }

    def test_create_section(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "s2", "name": "Done"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.create_section",
            {"name": "Done", "project_id": "p1", "order": 3},
            CREDS,
        )
        assert result["section"]["id"] == "s2"
        body = session.request.call_args[1]["json"]
        assert body == {"name": "Done", "project_id": "p1", "order": 3}

    def test_update_section(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "s1", "name": "Done"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.update_section",
            {"section_id": "s1", "name": "Done"},
            CREDS,
        )
        assert result["section"]["name"] == "Done"


class TestCollaborators:
    def test_list_collaborators(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "u1", "name": "Anna"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.list_collaborators", {"project_id": "p1"}, CREDS
        )
        assert result["collaborators"][0]["name"] == "Anna"
        assert session.request.call_args[0][1].endswith("/projects/p1/collaborators")


class TestLabels:
    def test_create_label(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "lbl1", "name": "work"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.create_label",
            {"name": "work", "color": "red", "is_favorite": False},
            CREDS,
        )
        assert result["label"]["id"] == "lbl1"

    def test_update_label(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "lbl1", "name": "personal"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.update_label",
            {"label_id": "lbl1", "name": "personal"},
            CREDS,
        )
        assert result["label"]["name"] == "personal"


class TestReopenTask:
    def test_reopens(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.reopen_task", {"task_id": "t1"}, CREDS)
        assert result["reopened_task_id"] == "t1"
        assert session.request.call_args[0][1].endswith("/tasks/t1/reopen")


class TestComments:
    def test_list_comments_by_task(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "c1", "content": "hi"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.list_comments", {"task_id": "t1"}, CREDS)
        assert result["comments"][0]["id"] == "c1"
        assert session.request.call_args[1]["params"] == {"task_id": "t1", "limit": 200}

    def test_list_comments_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.list_comments", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_comment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "content": "hi"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.get_comment", {"comment_id": "c1"}, CREDS)
        assert result["comment"]["id"] == "c1"

    def test_create_comment_on_task(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.create_comment",
            {"task_id": "t1", "content": "great"},
            CREDS,
        )
        assert result["comment"]["id"] == "c1"
        body = session.request.call_args[1]["json"]
        assert body == {"content": "great", "task_id": "t1"}

    def test_create_comment_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("todoist.create_comment", {"content": "hi"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_comment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "content": "edited"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "todoist.update_comment",
            {"comment_id": "c1", "content": "edited"},
            CREDS,
        )
        assert result["comment"]["content"] == "edited"


class TestPriorityLabel:
    """Canonical priority labels surface alongside Todoist's *inverse* native
    priority. Todoist uses 1=lowest → 4=urgent (the opposite of every other
    task connector). Todoist also has only four levels, so we map 1→none."""

    @pytest.mark.parametrize(
        "native,expected",
        [
            (1, "none"),
            (2, "low"),
            (3, "normal"),
            (4, "urgent"),
            ("4", "urgent"),
            (0, None),
            (5, None),
            (None, None),
        ],
    )
    def test_label_priority(self, native, expected):
        from adapter import _label_priority

        assert _label_priority(native) == expected

    def test_get_task_attaches_label(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "t1", "content": "Ship", "priority": 4}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.get_task", {"task_id": "t1"}, CREDS)
        assert result["task"]["priority_label"] == "urgent"

    def test_list_tasks_labels_each(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "t1", "priority": 1},
                        {"id": "t2", "priority": 2},
                        {"id": "t3", "priority": 3},
                        {"id": "t4", "priority": 4},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("todoist.list_tasks", {}, CREDS)
        labels = [t["priority_label"] for t in result["tasks"]]
        assert labels == ["none", "low", "normal", "urgent"]


def _call(session):
    args = session.request.call_args
    return args[0][0], args[0][1], args[1]


def _run(capability, params, response=None):
    session = fake_session([response or FakeResponse(204)])
    result = _adapter_with(session).execute(capability, params, CREDS)
    return result, _call(session)


class TestMigration:
    def test_uses_unified_api_v1(self):
        _, (_, url, _) = _run(
            "todoist.list_projects", {}, FakeResponse(200, json_body={"results": []})
        )
        assert url == "https://api.todoist.com/api/v1/projects"

    def test_list_projects_unwraps_results(self):
        result, (_, _, kw) = _run(
            "todoist.list_projects",
            {"workspace_id": 7, "limit": 5},
            FakeResponse(
                200,
                json_body={"results": [{"id": "p1"}], "next_cursor": None},
            ),
        )
        assert result == {"projects": [{"id": "p1"}], "next_cursor": None}
        assert kw["params"] == {"workspace_id": 7, "limit": 5}

    def test_path_segments_are_escaped(self):
        _, (_, url, _) = _run(
            "todoist.get_task",
            {"task_id": "../projects/x?y"},
            FakeResponse(200, json_body={"id": "x"}),
        )
        assert url == f"{API_URL}/tasks/..%2Fprojects%2Fx%3Fy"

    @pytest.mark.parametrize("task_id", ["..", "."])
    def test_dot_path_segments_are_rejected(self, task_id):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "todoist.delete_task", {"task_id": task_id}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_archive_project_returns_project(self):
        result, (method, url, _) = _run(
            "todoist.archive_project",
            {"project_id": "p1"},
            FakeResponse(200, json_body={"id": "p1", "is_archived": True}),
        )
        assert method == "POST"
        assert url.endswith("/projects/p1/archive")
        assert result["archived_project_id"] == "p1"
        assert result["project"]["is_archived"] is True

    def test_create_project_new_fields(self):
        _, (_, _, kw) = _run(
            "todoist.create_project",
            {"name": "W", "workspace_id": 3, "icon": "star", "description": "d"},
            FakeResponse(200, json_body={"id": "p9"}),
        )
        assert kw["json"] == {
            "name": "W",
            "workspace_id": 3,
            "icon": "star",
            "description": "d",
        }


class TestNewProjectCapabilities:
    def test_delete_project(self):
        result, (method, url, _) = _run("todoist.delete_project", {"project_id": "p1"})
        assert method == "DELETE"
        assert url == f"{API_URL}/projects/p1"
        assert result == {"deleted_project_id": "p1"}

    def test_list_archived_projects(self):
        result, (method, url, kw) = _run(
            "todoist.list_archived_projects",
            {"cursor": "c1"},
            FakeResponse(
                200, json_body={"results": [{"id": "a"}], "next_cursor": "c2"}
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/projects/archived")
        assert kw["params"] == {"cursor": "c1"}
        assert result == {"projects": [{"id": "a"}], "next_cursor": "c2"}

    def test_search_projects(self):
        result, (_, url, kw) = _run(
            "todoist.search_projects",
            {"query": "home"},
            FakeResponse(200, json_body={"results": [{"id": "p"}]}),
        )
        assert url.endswith("/projects/search")
        assert kw["params"] == {"query": "home"}
        assert result["projects"] == [{"id": "p"}]

    def test_search_projects_requires_query(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.search_projects", {})
        assert exc.value.code == BAD_REQUEST

    def test_get_project_permissions(self):
        result, (method, url, _) = _run(
            "todoist.get_project_permissions",
            {},
            FakeResponse(200, json_body={"project_collaborator_actions": []}),
        )
        assert (method, url) == ("GET", f"{API_URL}/projects/permissions")
        assert result["permissions"] == {"project_collaborator_actions": []}

    def test_join_project(self):
        result, (method, url, _) = _run(
            "todoist.join_project",
            {"project_id": "p1"},
            FakeResponse(
                200, json_body={"project": {"id": "p1"}, "tasks": [{"priority": 2}]}
            ),
        )
        assert (method, url) == ("POST", f"{API_URL}/projects/p1/join")
        assert result["joined"]["tasks"][0]["priority_label"] == "low"


class TestNewSectionCapabilities:
    def test_delete_section(self):
        result, (method, url, _) = _run("todoist.delete_section", {"section_id": "s1"})
        assert (method, url) == ("DELETE", f"{API_URL}/sections/s1")
        assert result == {"deleted_section_id": "s1"}

    def test_archive_and_unarchive_section(self):
        result, (method, url, _) = _run(
            "todoist.archive_section",
            {"section_id": "s1"},
            FakeResponse(200, json_body={"id": "s1", "is_archived": True}),
        )
        assert (method, url) == ("POST", f"{API_URL}/sections/s1/archive")
        assert result["section"]["is_archived"] is True
        _, (method, url, _) = _run(
            "todoist.unarchive_section",
            {"section_id": "s1"},
            FakeResponse(200, json_body={"id": "s1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/sections/s1/unarchive")

    def test_search_sections(self):
        result, (_, url, kw) = _run(
            "todoist.search_sections",
            {"query": "Back", "project_id": "p1"},
            FakeResponse(200, json_body={"results": [{"id": "s1"}]}),
        )
        assert url.endswith("/sections/search")
        assert kw["params"] == {"query": "Back", "project_id": "p1"}
        assert result["sections"] == [{"id": "s1"}]

    def test_update_section_extra_fields(self):
        _, (_, _, kw) = _run(
            "todoist.update_section",
            {"section_id": "s1", "name": "N", "is_collapsed": True},
            FakeResponse(200, json_body={"id": "s1"}),
        )
        assert kw["json"] == {"name": "N", "is_collapsed": True}

    def test_update_section_without_name(self):
        _, (method, url, kw) = _run(
            "todoist.update_section",
            {"section_id": "s1", "is_collapsed": True, "section_order": 2},
            FakeResponse(200, json_body={"id": "s1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/sections/s1")
        assert kw["json"] == {"section_order": 2, "is_collapsed": True}

    def test_update_section_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.update_section", {"section_id": "s1"})
        assert exc.value.code == BAD_REQUEST


class TestNewTaskCapabilities:
    def test_delete_task(self):
        result, (method, url, _) = _run("todoist.delete_task", {"task_id": "t1"})
        assert (method, url) == ("DELETE", f"{API_URL}/tasks/t1")
        assert result == {"deleted_task_id": "t1"}

    def test_move_task(self):
        result, (method, url, kw) = _run(
            "todoist.move_task",
            {"task_id": "t1", "section_id": "s2"},
            FakeResponse(200, json_body={"id": "t1", "priority": 3}),
        )
        assert (method, url) == ("POST", f"{API_URL}/tasks/t1/move")
        assert kw["json"] == {"section_id": "s2"}
        assert result["task"]["priority_label"] == "normal"

    @pytest.mark.parametrize(
        "params",
        [{"task_id": "t1"}, {"task_id": "t1", "project_id": "p", "section_id": "s"}],
    )
    def test_move_task_requires_one_destination(self, params):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.move_task", params)
        assert exc.value.code == BAD_REQUEST

    def test_quick_add_task(self):
        result, (method, url, kw) = _run(
            "todoist.quick_add_task",
            {"text": "Call mom tomorrow p1", "note": "ask about trip"},
            FakeResponse(200, json_body={"id": "t9", "priority": 4}),
        )
        assert (method, url) == ("POST", f"{API_URL}/tasks/quick")
        assert kw["json"] == {"text": "Call mom tomorrow p1", "note": "ask about trip"}
        assert result["task"]["priority_label"] == "urgent"

    def test_update_task_new_fields(self):
        _, (_, _, kw) = _run(
            "todoist.update_task",
            {"task_id": "t1", "deadline_date": "2026-11-01", "day_order": 2},
            FakeResponse(200, json_body={"id": "t1"}),
        )
        assert kw["json"] == {"deadline_date": "2026-11-01", "day_order": 2}

    def test_list_completed_tasks_by_completion_date(self):
        result, (method, url, kw) = _run(
            "todoist.list_completed_tasks",
            {"since": "2026-10-01T00:00:00Z", "until": "2026-10-28T00:00:00Z"},
            FakeResponse(
                200,
                json_body={"items": [{"id": "t1", "priority": 1}], "next_cursor": "n"},
            ),
        )
        assert (method, url) == (
            "GET",
            f"{API_URL}/tasks/completed/by_completion_date",
        )
        assert kw["params"] == {
            "since": "2026-10-01T00:00:00Z",
            "until": "2026-10-28T00:00:00Z",
        }
        assert result["tasks"][0]["priority_label"] == "none"
        assert result["next_cursor"] == "n"

    def test_list_completed_tasks_by_due_date(self):
        _, (_, url, kw) = _run(
            "todoist.list_completed_tasks",
            {"since": "a", "until": "b", "by": "due_date", "project_id": "p1"},
            FakeResponse(200, json_body={"items": []}),
        )
        assert url == f"{API_URL}/tasks/completed/by_due_date"
        assert kw["params"]["project_id"] == "p1"

    def test_list_completed_tasks_rejects_bad_by(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.list_completed_tasks", {"since": "a", "until": "b", "by": "x"}
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_productivity_stats(self):
        result, (_, url, _) = _run(
            "todoist.get_productivity_stats",
            {},
            FakeResponse(200, json_body={"karma": 100}),
        )
        assert url == f"{API_URL}/tasks/completed/stats"
        assert result == {"stats": {"karma": 100}}


class TestNewLabelCapabilities:
    def test_get_label(self):
        result, (method, url, _) = _run(
            "todoist.get_label",
            {"label_id": "9"},
            FakeResponse(200, json_body={"id": "9", "name": "work"}),
        )
        assert (method, url) == ("GET", f"{API_URL}/labels/9")
        assert result["label"]["name"] == "work"

    def test_delete_label(self):
        result, (method, url, _) = _run("todoist.delete_label", {"label_id": "9"})
        assert (method, url) == ("DELETE", f"{API_URL}/labels/9")
        assert result == {"deleted_label_id": "9"}

    def test_search_labels(self):
        result, (_, url, kw) = _run(
            "todoist.search_labels",
            {"query": "wo"},
            FakeResponse(200, json_body={"results": [{"name": "work"}]}),
        )
        assert url.endswith("/labels/search")
        assert kw["params"] == {"query": "wo"}
        assert result["labels"] == [{"name": "work"}]

    def test_list_shared_labels(self):
        result, (_, url, kw) = _run(
            "todoist.list_shared_labels",
            {"omit_personal": True},
            FakeResponse(200, json_body={"results": ["team"]}),
        )
        assert url == f"{API_URL}/labels/shared"
        assert kw["params"] == {"omit_personal": True, "limit": 200}
        assert result["labels"] == ["team"]

    def test_rename_shared_label(self):
        result, (method, url, kw) = _run(
            "todoist.rename_shared_label", {"name": "a", "new_name": "b"}
        )
        assert (method, url) == ("POST", f"{API_URL}/labels/shared/rename")
        assert kw["json"] == {"name": "a", "new_name": "b"}
        assert result == {"renamed": "a", "new_name": "b"}

    def test_remove_shared_label(self):
        result, (method, url, kw) = _run("todoist.remove_shared_label", {"name": "a"})
        assert (method, url) == ("POST", f"{API_URL}/labels/shared/remove")
        assert kw["json"] == {"name": "a"}
        assert result == {"removed": "a"}


class TestNewCommentCapabilities:
    def test_delete_comment(self):
        result, (method, url, _) = _run("todoist.delete_comment", {"comment_id": "c1"})
        assert (method, url) == ("DELETE", f"{API_URL}/comments/c1")
        assert result == {"deleted_comment_id": "c1"}

    def test_add_reaction(self):
        result, (method, url, kw) = _run(
            "todoist.add_comment_reaction",
            {"comment_id": "c1", "reaction": "👍"},
            FakeResponse(200, json_body={"id": "c1", "reactions": {"👍": ["u"]}}),
        )
        assert (method, url) == ("POST", f"{API_URL}/comments/c1/reactions")
        assert kw["json"] == {"reaction": "👍"}
        assert result["comment"]["reactions"] == {"👍": ["u"]}

    def test_remove_reaction(self):
        result, (method, url, kw) = _run(
            "todoist.remove_comment_reaction", {"comment_id": "c1", "reaction": "👍"}
        )
        assert (method, url) == ("POST", f"{API_URL}/comments/c1/reactions/remove")
        assert kw["json"] == {"reaction": "👍"}
        assert result == {"comment_id": "c1", "removed_reaction": "👍"}

    def test_create_comment_notifies(self):
        _, (_, _, kw) = _run(
            "todoist.create_comment",
            {"task_id": "t1", "content": "hi", "uids_to_notify": ["u1"]},
            FakeResponse(200, json_body={"id": "c1"}),
        )
        assert kw["json"] == {
            "content": "hi",
            "task_id": "t1",
            "uids_to_notify": ["u1"],
        }


class TestReminders:
    def test_list_reminders(self):
        result, (method, url, kw) = _run(
            "todoist.list_reminders",
            {"task_id": "t1"},
            FakeResponse(
                200, json_body={"results": [{"id": "r1"}], "next_cursor": None}
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/reminders")
        assert kw["params"] == {"task_id": "t1", "limit": 200}
        assert result["reminders"] == [{"id": "r1"}]

    def test_get_reminder(self):
        result, (_, url, _) = _run(
            "todoist.get_reminder",
            {"reminder_id": "r1"},
            FakeResponse(200, json_body={"id": "r1"}),
        )
        assert url == f"{API_URL}/reminders/r1"
        assert result == {"reminder": {"id": "r1"}}

    def test_create_relative_reminder(self):
        result, (method, url, kw) = _run(
            "todoist.create_reminder",
            {"task_id": "t1", "reminder_type": "relative", "minute_offset": 30},
            FakeResponse(200, json_body={"id": "r1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/reminders")
        assert kw["json"] == {
            "task_id": "t1",
            "reminder_type": "relative",
            "minute_offset": 30,
        }
        assert result["reminder"]["id"] == "r1"

    def test_create_reminder_requires_timing(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.create_reminder", {"task_id": "t1"})
        assert exc.value.code == BAD_REQUEST

    def test_update_reminder(self):
        _, (method, url, kw) = _run(
            "todoist.update_reminder",
            {"reminder_id": "r1", "is_urgent": True},
            FakeResponse(200, json_body={"id": "r1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/reminders/r1")
        assert kw["json"] == {"is_urgent": True}

    def test_update_reminder_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.update_reminder", {"reminder_id": "r1"})
        assert exc.value.code == BAD_REQUEST

    def test_delete_reminder(self):
        result, (method, url, _) = _run(
            "todoist.delete_reminder", {"reminder_id": "r1"}
        )
        assert (method, url) == ("DELETE", f"{API_URL}/reminders/r1")
        assert result == {"deleted_reminder_id": "r1"}


class TestLocationReminders:
    def test_list(self):
        result, (_, url, _) = _run(
            "todoist.list_location_reminders",
            {},
            FakeResponse(200, json_body={"results": [{"id": "l1"}]}),
        )
        assert url == f"{API_URL}/location_reminders"
        assert result["location_reminders"] == [{"id": "l1"}]

    def test_get(self):
        result, (_, url, _) = _run(
            "todoist.get_location_reminder",
            {"reminder_id": "l1"},
            FakeResponse(200, json_body={"id": "l1"}),
        )
        assert url == f"{API_URL}/location_reminders/l1"
        assert result == {"location_reminder": {"id": "l1"}}

    def test_create(self):
        params = {
            "task_id": "t1",
            "name": "Office",
            "loc_lat": "52.52",
            "loc_long": "13.40",
            "loc_trigger": "on_enter",
            "radius": 50,
        }
        result, (method, url, kw) = _run(
            "todoist.create_location_reminder",
            params,
            FakeResponse(200, json_body={"id": "l1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/location_reminders")
        assert kw["json"] == params
        assert result["location_reminder"]["id"] == "l1"

    def test_create_requires_coordinates(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.create_location_reminder",
                {"task_id": "t1", "name": "x", "loc_trigger": "on_enter"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, (method, url, kw) = _run(
            "todoist.update_location_reminder",
            {"reminder_id": "l1", "radius": 80},
            FakeResponse(200, json_body={"id": "l1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/location_reminders/l1")
        assert kw["json"] == {"radius": 80}

    def test_delete(self):
        result, (method, url, _) = _run(
            "todoist.delete_location_reminder", {"reminder_id": "l1"}
        )
        assert (method, url) == ("DELETE", f"{API_URL}/location_reminders/l1")
        assert result == {"deleted_location_reminder_id": "l1"}


class TestUserAndAccount:
    def test_get_user_scrubs_token(self):
        result, (method, url, _) = _run(
            "todoist.get_user",
            {},
            FakeResponse(
                200, json_body={"id": "u1", "email": "a@example.com", "token": "secret"}
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/user")
        assert result["user"] == {"id": "u1", "email": "a@example.com"}

    def test_get_user_scrubs_push_device_token(self):
        result, _ = _run(
            "todoist.get_user",
            {},
            FakeResponse(
                200,
                json_body={
                    "id": "u1",
                    "urgent_reminder_device": {
                        "device_platform": "ios",
                        "device_id": "d1",
                        "device_token": "push-secret",
                        "device_name": "Phone",
                    },
                },
            ),
        )
        assert result["user"]["urgent_reminder_device"] == {
            "device_platform": "ios",
            "device_id": "d1",
            "device_name": "Phone",
        }

    def test_update_notification_setting(self):
        _, (method, url, kw) = _run(
            "todoist.update_notification_setting",
            {
                "notification_type": "item_completed",
                "service": "email",
                "dont_notify": True,
            },
            FakeResponse(200, json_body={}),
        )
        assert (method, url) == ("PUT", f"{API_URL}/notification_setting")
        assert kw["json"] == {
            "notification_type": "item_completed",
            "service": "email",
            "dont_notify": True,
        }

    def test_notification_types_match_spec(self):
        from capabilities import _NOTIFICATION_TYPES

        assert len(_NOTIFICATION_TYPES) == 30
        assert "workspace_team_cohort_tagged" in _NOTIFICATION_TYPES

    def test_list_activities(self):
        result, (_, url, kw) = _run(
            "todoist.list_activities",
            {"object_type": "item", "event_type": "completed", "limit": 20},
            FakeResponse(
                200, json_body={"results": [{"id": "e1"}], "next_cursor": "n"}
            ),
        )
        assert url == f"{API_URL}/activities"
        assert kw["params"] == {
            "object_type": "item",
            "event_type": "completed",
            "limit": 20,
        }
        assert result == {"events": [{"id": "e1"}], "next_cursor": "n"}

    def test_list_backups(self):
        result, (_, url, _) = _run(
            "todoist.list_backups",
            {},
            FakeResponse(200, json_body=[{"version": "2026-10-27", "url": "u"}]),
        )
        assert url == f"{API_URL}/backups"
        assert result["backups"][0]["version"] == "2026-10-27"

    def test_delete_filter(self):
        result, (method, url, _) = _run("todoist.delete_filter", {"filter_id": "f1"})
        assert (method, url) == ("DELETE", f"{API_URL}/filters/f1")
        assert result == {"deleted_filter_id": "f1"}

    def test_translate_ids(self):
        result, (_, url, _) = _run(
            "todoist.translate_ids",
            {"object_type": "tasks", "ids": ["1", "2"]},
            FakeResponse(200, json_body=[{"old_id": "1", "new_id": "a"}]),
        )
        assert url == f"{API_URL}/id_mappings/tasks/1,2"
        assert result["mappings"][0]["new_id"] == "a"

    def test_translate_ids_rejects_unknown_type(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.translate_ids", {"object_type": "../x", "ids": ["1"]})
        assert exc.value.code == BAD_REQUEST

    def test_translate_ids_escapes_ids(self):
        _, (_, url, _) = _run(
            "todoist.translate_ids",
            {"object_type": "tasks", "ids": ["a/b"]},
            FakeResponse(200, json_body=[]),
        )
        assert url == f"{API_URL}/id_mappings/tasks/a%2Fb"

    def test_translate_ids_rejects_dot_segment(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "todoist.translate_ids", {"object_type": "tasks", "ids": [".."]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_object_email(self):
        result, (method, url, kw) = _run(
            "todoist.get_object_email",
            {"obj_type": "project", "obj_id": "p1"},
            FakeResponse(200, json_body={"email": "add.x@todoist.net"}),
        )
        assert (method, url) == ("PUT", f"{API_URL}/emails")
        assert kw["json"] == {"obj_type": "project", "obj_id": "p1"}
        assert result == {"email": "add.x@todoist.net"}

    def test_disable_object_email(self):
        result, (method, url, kw) = _run(
            "todoist.disable_object_email",
            {"obj_type": "task", "obj_id": "t1"},
            FakeResponse(200, json_body={"status": "ok"}),
        )
        assert (method, url) == ("DELETE", f"{API_URL}/emails")
        assert kw["params"] == {"obj_type": "task", "obj_id": "t1"}
        assert result == {"status": "ok"}

    def test_delete_upload(self):
        result, (method, url, kw) = _run(
            "todoist.delete_upload", {"file_url": "https://files.todoist.com/x"}
        )
        assert (method, url) == ("DELETE", f"{API_URL}/uploads")
        assert kw["params"] == {"file_url": "https://files.todoist.com/x"}
        assert result == {"deleted_file_url": "https://files.todoist.com/x"}


class TestUploads:
    def test_upload_file_sends_multipart(self):
        payload = base64.b64encode(b"hello").decode()
        result, (method, url, kw) = _run(
            "todoist.upload_file",
            {
                "file": payload,
                "file_name": "notes.txt",
                "content_type": "text/plain",
                "project_id": "p1",
            },
            FakeResponse(
                200,
                json_body={
                    "file_url": "https://files.todoist.com/n",
                    "file_name": "notes.txt",
                    "resource_type": "file",
                },
            ),
        )
        assert (method, url) == ("POST", f"{API_URL}/uploads")
        assert kw["files"] == {
            "project_id": (None, "p1"),
            "file": ("notes.txt", b"hello", "text/plain"),
        }
        assert kw["headers"] == {"Authorization": "Bearer test-token"}
        assert "json" not in kw
        assert result["upload"]["file_url"] == "https://files.todoist.com/n"

    def test_upload_file_rejects_bad_base64(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.upload_file", {"file": "not base64!", "file_name": "a"})
        assert exc.value.code == BAD_REQUEST

    def test_upload_file_requires_name(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.upload_file", {"file": "aGk="})
        assert exc.value.code == BAD_REQUEST


class TestTemplates:
    def test_export_file_returns_csv_text(self):
        csv_text = "TYPE,CONTENT\ntask,Buy milk\n"
        result, (method, url, kw) = _run(
            "todoist.export_project_template_file",
            {"project_id": "p1"},
            FakeResponse(200, text=csv_text, headers={"Content-Type": "text/csv"}),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates/file")
        assert kw["params"] == {"project_id": "p1"}
        assert result == {"template_csv": csv_text}

    def test_import_file_into_project(self):
        result, (method, url, kw) = _run(
            "todoist.import_template_file_into_project",
            {"project_id": "p1", "template_csv": "TYPE,CONTENT\ntask,A\n"},
            FakeResponse(200, json_body={"status": "ok", "tasks": [{"id": "t1"}]}),
        )
        assert (method, url) == (
            "POST",
            f"{API_URL}/templates/import_into_project_from_file",
        )
        assert kw["files"] == {
            "project_id": (None, "p1"),
            "file": ("template.csv", b"TYPE,CONTENT\ntask,A\n", "text/csv"),
        }
        assert result["import"]["status"] == "ok"

    def test_create_project_from_file(self):
        result, (method, url, kw) = _run(
            "todoist.create_project_from_template_file",
            {"name": "Launch", "workspace_id": 5, "template_csv": "TYPE\n"},
            FakeResponse(200, json_body={"status": "ok", "project_id": "p9"}),
        )
        assert (method, url) == (
            "POST",
            f"{API_URL}/templates/create_project_from_file",
        )
        assert kw["files"]["name"] == (None, "Launch")
        assert kw["files"]["workspace_id"] == (None, "5")
        assert kw["files"]["file"][0] == "template.csv"
        assert result["import"]["project_id"] == "p9"

    def test_create_project_from_file_requires_csv(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.create_project_from_template_file", {"name": "Launch"})
        assert exc.value.code == BAD_REQUEST

    def test_export_url(self):
        result, (method, url, kw) = _run(
            "todoist.export_project_template_url",
            {"project_id": "p1", "use_relative_dates": True},
            FakeResponse(
                200, json_body={"file_name": "p.csv", "file_url": "https://x"}
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates/url")
        assert kw["params"] == {"project_id": "p1", "use_relative_dates": True}
        assert result["template"]["file_url"] == "https://x"

    def test_import_from_template_id(self):
        result, (method, url, kw) = _run(
            "todoist.import_template_into_project",
            {"project_id": "p1", "template_id": "tpl"},
            FakeResponse(200, json_body={"status": "ok", "tasks": []}),
        )
        assert method == "POST"
        assert url == f"{API_URL}/templates/import_into_project_from_template_id"
        assert kw["json"] == {"project_id": "p1", "template_id": "tpl"}
        assert result["import"]["status"] == "ok"


class TestFolders:
    def test_list(self):
        result, (_, url, kw) = _run(
            "todoist.list_folders",
            {"workspace_id": 5},
            FakeResponse(200, json_body={"results": [{"id": 1, "name": "F"}]}),
        )
        assert url == f"{API_URL}/folders"
        assert kw["params"] == {"workspace_id": 5, "limit": 200}
        assert result["folders"][0]["name"] == "F"

    def test_list_requires_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.list_folders", {})
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        result, (_, url, _) = _run(
            "todoist.get_folder",
            {"folder_id": 1},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert url == f"{API_URL}/folders/1"
        assert result == {"folder": {"id": 1}}

    def test_create(self):
        _, (method, url, kw) = _run(
            "todoist.create_folder",
            {"workspace_id": 5, "name": "F"},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert (method, url) == ("POST", f"{API_URL}/folders")
        assert kw["json"] == {"name": "F", "workspace_id": 5}

    def test_update(self):
        _, (method, url, kw) = _run(
            "todoist.update_folder",
            {"folder_id": 1, "workspace_id": 5, "name": "G"},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert (method, url) == ("POST", f"{API_URL}/folders/1")
        assert kw["json"] == {"name": "G"}

    def test_delete(self):
        result, (method, url, _) = _run("todoist.delete_folder", {"folder_id": 1})
        assert (method, url) == ("DELETE", f"{API_URL}/folders/1")
        assert result == {"deleted_folder_id": "1"}


class TestWorkspaceLogo:
    def test_upload_logo_scrubs_invite_code(self):
        result, (method, url, kw) = _run(
            "todoist.update_workspace_logo",
            {
                "workspace_id": 5,
                "file": base64.b64encode(b"PNG").decode(),
                "file_name": "logo.png",
                "content_type": "image/png",
            },
            FakeResponse(
                200,
                json_body={"id": 5, "logo_big": "https://x", "invite_code": "s"},
            ),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces/logo")
        assert kw["files"] == {
            "workspace_id": (None, "5"),
            "file": ("logo.png", b"PNG", "image/png"),
        }
        assert result == {"workspace": {"id": 5, "logo_big": "https://x"}}

    def test_delete_logo(self):
        _, (_, _, kw) = _run(
            "todoist.update_workspace_logo",
            {"workspace_id": 5, "delete": True},
            FakeResponse(200, json_body={"id": 5}),
        )
        assert kw["files"] == {
            "workspace_id": (None, "5"),
            "delete": (None, "true"),
        }

    @pytest.mark.parametrize(
        "params",
        [{"workspace_id": 5}, {"workspace_id": 5, "delete": True, "file": "aGk="}],
    )
    def test_logo_needs_file_or_delete(self, params):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.update_workspace_logo", params)
        assert exc.value.code == BAD_REQUEST


class TestWorkspaces:
    def test_list_scrubs_invite_code(self):
        result, (_, url, _) = _run(
            "todoist.list_workspaces",
            {},
            FakeResponse(
                200, json_body=[{"id": 5, "name": "Acme", "invite_code": "s"}]
            ),
        )
        assert url == f"{API_URL}/workspaces"
        assert result["workspaces"] == [{"id": 5, "name": "Acme"}]

    def test_get_scrubs_invite_code(self):
        result, (_, url, _) = _run(
            "todoist.get_workspace",
            {"workspace_id": 5},
            FakeResponse(200, json_body={"id": 5, "invite_code": "s"}),
        )
        assert url == f"{API_URL}/workspaces/5"
        assert result["workspace"] == {"id": 5}

    def test_create(self):
        _, (method, url, kw) = _run(
            "todoist.create_workspace",
            {"name": "Acme", "is_guest_allowed": False},
            FakeResponse(200, json_body={"id": 5}),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces")
        assert kw["json"] == {"name": "Acme", "is_guest_allowed": False}

    def test_update(self):
        _, (method, url, kw) = _run(
            "todoist.update_workspace",
            {"workspace_id": 5, "description": "d"},
            FakeResponse(200, json_body={"id": 5}),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces/5")
        assert kw["json"] == {"description": "d"}

    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.update_workspace", {"workspace_id": 5})
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        result, (method, url, _) = _run("todoist.delete_workspace", {"workspace_id": 5})
        assert (method, url) == ("DELETE", f"{API_URL}/workspaces/5")
        assert result == {"deleted_workspace_id": "5"}

    def test_plan_details(self):
        result, (_, url, kw) = _run(
            "todoist.get_workspace_plan_details",
            {"workspace_id": 5},
            FakeResponse(200, json_body={"current_plan": "Business"}),
        )
        assert url == f"{API_URL}/workspaces/plan_details"
        assert kw["params"] == {"workspace_id": 5}
        assert result["plan_details"]["current_plan"] == "Business"

    def test_list_users(self):
        result, (_, url, kw) = _run(
            "todoist.list_workspace_users",
            {"workspace_id": 5, "sort": "name"},
            FakeResponse(
                200,
                json_body={
                    "workspace_users": [{"user_id": "u1"}],
                    "has_more": True,
                    "next_cursor": "n",
                },
            ),
        )
        assert url == f"{API_URL}/workspaces/users"
        assert kw["params"] == {"workspace_id": 5, "sort": "name"}
        assert result == {"workspace_users": [{"user_id": "u1"}], "next_cursor": "n"}

    def test_update_user_role(self):
        _, (method, url, kw) = _run(
            "todoist.update_workspace_user_role",
            {"workspace_id": 5, "user_id": 9, "role": "ADMIN"},
            FakeResponse(200, json_body={"role": "ADMIN"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces/5/users/9")
        assert kw["json"] == {"role": "ADMIN"}

    def test_remove_user(self):
        result, (method, url, _) = _run(
            "todoist.remove_workspace_user", {"workspace_id": 5, "user_id": 9}
        )
        assert (method, url) == ("DELETE", f"{API_URL}/workspaces/5/users/9")
        assert result == {"workspace_id": "5", "removed_user_id": "9"}

    def test_list_projects_archived(self):
        result, (_, url, _) = _run(
            "todoist.list_workspace_projects",
            {"workspace_id": 5, "state": "archived"},
            FakeResponse(200, json_body={"workspace_projects": [{"id": "p"}]}),
        )
        assert url == f"{API_URL}/workspaces/5/projects/archived"
        assert result["projects"] == [{"id": "p"}]

    def test_list_projects_rejects_bad_state(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.list_workspace_projects", {"workspace_id": 5, "state": "x"})
        assert exc.value.code == BAD_REQUEST

    def test_list_invitations(self):
        result, (_, url, kw) = _run(
            "todoist.list_workspace_invitations",
            {"workspace_id": 5},
            FakeResponse(200, json_body=[{"user_email": "a@example.com"}]),
        )
        assert url == f"{API_URL}/workspaces/invitations/all"
        assert kw["params"] == {"workspace_id": 5}
        assert result["invitations"][0]["user_email"] == "a@example.com"

    def test_invite(self):
        result, (method, url, kw) = _run(
            "todoist.invite_workspace_users",
            {"workspace_id": 5, "email_list": ["a@example.com"], "role": "GUEST"},
            FakeResponse(200, json_body={"invited_emails": ["a@example.com"]}),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces/5/users/invite")
        assert kw["json"] == {"email_list": ["a@example.com"], "role": "GUEST"}
        assert result == {"invited_emails": ["a@example.com"]}

    def test_delete_invitation(self):
        _, (method, url, kw) = _run(
            "todoist.delete_workspace_invitation",
            {"workspace_id": 5, "user_email": "a@example.com"},
            FakeResponse(200, json_body={"id": "i1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces/invitations/delete")
        assert kw["json"] == {"workspace_id": 5, "user_email": "a@example.com"}

    def test_accept_and_reject_invitation(self):
        _, (method, url, _) = _run(
            "todoist.accept_workspace_invitation",
            {"invite_code": "abc"},
            FakeResponse(200, json_body={"id": "i1"}),
        )
        assert (method, url) == ("PUT", f"{API_URL}/workspaces/invitations/abc/accept")
        _, (method, url, _) = _run(
            "todoist.reject_workspace_invitation",
            {"invite_code": "abc"},
            FakeResponse(200, json_body={"id": "i1"}),
        )
        assert (method, url) == ("PUT", f"{API_URL}/workspaces/invitations/abc/reject")

    def test_join(self):
        result, (method, url, kw) = _run(
            "todoist.join_workspace",
            {"invite_code": "abc"},
            FakeResponse(200, json_body={"workspace_id": 5, "role": "MEMBER"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/workspaces/join")
        assert kw["json"] == {"invite_code": "abc"}
        assert result["workspace_user"]["role"] == "MEMBER"

    def test_join_requires_exactly_one(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.join_workspace", {})
        assert exc.value.code == BAD_REQUEST


class _SyncSession:
    """Answers sync writes with ok for the sent command uuid, reads with a body."""

    def __init__(self, read_body=None, status=None, temp_id=None):
        self.calls = []
        self.read_body = read_body or {}
        self.status = status
        self.temp_id = temp_id

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        form = kwargs.get("data") or {}
        if "commands" not in form:
            return FakeResponse(200, json_body=self.read_body)
        command = json.loads(form["commands"])[0]
        body = {"sync_status": {command["uuid"]: self.status or "ok"}}
        if "temp_id" in command:
            body["temp_id_mapping"] = {command["temp_id"]: self.temp_id}
        return FakeResponse(200, json_body=body)

    def commands(self):
        return [
            json.loads(kw["data"]["commands"])[0]
            for _, _, kw in self.calls
            if "commands" in (kw.get("data") or {})
        ]


def _sync(capability, params, **session_kwargs):
    session = _SyncSession(**session_kwargs)
    result = _adapter_with(session).execute(capability, params, CREDS)
    return result, session


def _only_command(session):
    commands = session.commands()
    assert len(commands) == 1
    return commands[0]


class TestSyncTransport:
    def test_read_posts_form_with_resource_types(self):
        result, session = _sync(
            "todoist.list_filters",
            {},
            read_body={
                "filters": [
                    {"id": "f1", "name": "Work"},
                    {"id": "f2", "name": "Old", "is_deleted": True},
                ]
            },
        )
        method, url, kw = session.calls[0]
        assert (method, url) == ("POST", f"{API_URL}/sync")
        assert kw["data"] == {"sync_token": "*", "resource_types": '["filters"]'}
        assert kw["headers"]["Authorization"] == "Bearer test-token"
        assert "Content-Type" not in kw["headers"]
        assert "json" not in kw
        assert result == {"filters": [{"id": "f1", "name": "Work"}]}

    def test_command_sends_uuid_and_args(self):
        result, session = _sync(
            "todoist.update_filter", {"filter_id": "f1", "name": "Deep work"}
        )
        command = _only_command(session)
        assert command["type"] == "filter_update"
        assert command["args"] == {"id": "f1", "name": "Deep work"}
        assert command["uuid"]
        assert "temp_id" not in command
        assert result == {"updated_filter_id": "f1"}

    def test_create_returns_real_id_from_temp_id_mapping(self):
        result, session = _sync(
            "todoist.create_filter",
            {"name": "Work", "query": "@work", "color": "red", "is_favorite": True},
            temp_id="6X7",
        )
        command = _only_command(session)
        assert command["type"] == "filter_add"
        assert command["temp_id"]
        assert command["args"] == {
            "name": "Work",
            "query": "@work",
            "color": "red",
            "is_favorite": True,
        }
        assert result == {"filter_id": "6X7"}

    @pytest.mark.parametrize(
        "http_code,code,retryable",
        [
            (400, BAD_REQUEST, False),
            (403, INVALID_TOKEN, False),
            (404, NOT_FOUND, False),
            (429, RATE_LIMITED, True),
            (500, UPSTREAM_ERROR, True),
        ],
    )
    def test_command_error_maps_http_code(self, http_code, code, retryable):
        status = {
            "error_tag": "INVALID_ARGUMENT_VALUE",
            "error_code": 20,
            "error": "Invalid argument value",
            "http_code": http_code,
            "error_extra": {"explanation": "query is empty"},
        }
        with pytest.raises(ExecutionError) as exc:
            _sync(
                "todoist.update_filter", {"filter_id": "f1", "name": "x"}, status=status
            )
        assert exc.value.code == code
        assert exc.value.retryable is retryable
        assert "INVALID_ARGUMENT_VALUE" in exc.value.message
        assert "query is empty" in exc.value.message

    def test_missing_status_is_upstream_error(self):
        session = fake_session([FakeResponse(200, json_body={"sync_status": {}})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "todoist.mark_all_notifications_read", {}, CREDS
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_http_error_on_sync_still_maps(self):
        session = fake_session([FakeResponse(401)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("todoist.list_filters", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestFilters:
    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _sync("todoist.update_filter", {"filter_id": "f1"})
        assert exc.value.code == BAD_REQUEST

    def test_update_filter_order_key(self):
        result, session = _sync(
            "todoist.update_filter", {"filter_id": "f1", "order_key": "a1V"}
        )
        command = _only_command(session)
        assert command["type"] == "filter_update"
        assert command["args"] == {"id": "f1", "order_key": "a1V"}

    def test_deprecated_reorder_commands_are_gone(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        for name in (
            "reorder_filters",
            "reorder_workspace_filters",
            "reorder_projects",
            "reorder_sections",
            "reorder_labels",
            "reorder_tasks",
        ):
            assert f"todoist.{name}" not in ids

    def test_list_workspace_filters_by_workspace(self):
        result, session = _sync(
            "todoist.list_workspace_filters",
            {"workspace_id": 5},
            read_body={
                "workspace_filters": [
                    {"id": "w1", "workspace_id": "5"},
                    {"id": "w2", "workspace_id": "6"},
                ]
            },
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["workspace_filters"]'
        assert result == {"workspace_filters": [{"id": "w1", "workspace_id": "5"}]}

    def test_create_workspace_filter(self):
        result, session = _sync(
            "todoist.create_workspace_filter",
            {"workspace_id": 5, "name": "Team", "query": "#Ops", "item_order": 3},
            temp_id="wf9",
        )
        command = _only_command(session)
        assert command["type"] == "workspace_filter_add"
        assert command["args"] == {
            "workspace_id": "5",
            "name": "Team",
            "query": "#Ops",
            "item_order": 3,
        }
        assert result == {"workspace_filter_id": "wf9"}

    def test_update_delete_workspace_filter(self):
        result, session = _sync(
            "todoist.update_workspace_filter",
            {"workspace_filter_id": "wf9", "query": "#Ops & p1", "order_key": "a2"},
        )
        command = _only_command(session)
        assert command["type"] == "workspace_filter_update"
        assert command["args"] == {"id": "wf9", "query": "#Ops & p1", "order_key": "a2"}
        assert result == {"updated_workspace_filter_id": "wf9"}

        result, session = _sync(
            "todoist.delete_workspace_filter", {"workspace_filter_id": "wf9"}
        )
        command = _only_command(session)
        assert (command["type"], command["args"]) == (
            "workspace_filter_delete",
            {"id": "wf9"},
        )
        assert result == {"deleted_workspace_filter_id": "wf9"}


class TestViewOptions:
    def test_list(self):
        result, session = _sync(
            "todoist.list_view_options",
            {},
            read_body={
                "view_options": [{"view_type": "today", "sorted_by": "priority"}]
            },
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["view_options"]'
        assert result["view_options"][0]["sorted_by"] == "priority"

    def test_set(self):
        result, session = _sync(
            "todoist.set_view_option",
            {
                "view_type": "project",
                "object_id": "p1",
                "view_mode": "board",
                "grouped_by": "assignee",
            },
        )
        command = _only_command(session)
        assert command["type"] == "view_options_set"
        assert command["args"] == {
            "view_type": "project",
            "object_id": "p1",
            "view_mode": "board",
            "grouped_by": "assignee",
        }
        assert result["view_option"]["view_mode"] == "board"

    def test_object_views_need_object_id(self):
        with pytest.raises(ExecutionError) as exc:
            _sync("todoist.set_view_option", {"view_type": "label"})
        assert exc.value.code == BAD_REQUEST

    def test_delete_drops_object_id_for_global_views(self):
        result, session = _sync(
            "todoist.delete_view_option", {"view_type": "today", "object_id": "x"}
        )
        command = _only_command(session)
        assert command["type"] == "view_options_delete"
        assert command["args"] == {"view_type": "today"}
        assert result == {"deleted_view_option": {"view_type": "today"}}

    def test_project_defaults(self):
        result, session = _sync(
            "todoist.list_project_view_defaults",
            {"project_id": "p1"},
            read_body={
                "project_view_options_defaults": [
                    {"project_id": "p1", "view_mode": "list"},
                    {"project_id": "p2", "view_mode": "board"},
                ]
            },
        )
        assert result == {
            "project_view_defaults": [{"project_id": "p1", "view_mode": "list"}]
        }

        result, session = _sync(
            "todoist.set_project_view_defaults",
            {"project_id": "p1", "sorted_by": "due_date", "sort_order": "asc"},
        )
        command = _only_command(session)
        assert command["type"] == "project_view_options_defaults_set"
        assert command["args"] == {
            "project_id": "p1",
            "sorted_by": "due_date",
            "sort_order": "asc",
        }

    def test_project_defaults_schema_uses_pvod_values(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "todoist.set_project_view_defaults"
        )
        props = cap["parameter_schema"]["properties"]
        assert "created_at" in props["grouped_by"]["enum"]
        assert "added_date" not in props["grouped_by"]["enum"]
        assert "task_order" in props["sorted_by"]["enum"]
        assert "manual" not in props["sorted_by"]["enum"]
        assert "JSON" in props["filtered_by"]["description"]

    def test_project_defaults_require_field(self):
        with pytest.raises(ExecutionError):
            _sync("todoist.set_project_view_defaults", {"project_id": "p1"})


class TestUserSettings:
    def test_get_settings_and_limits(self):
        result, session = _sync(
            "todoist.get_user_settings",
            {},
            read_body={"user_settings": {"reminder_push": True}, "sync_token": "s"},
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["user_settings"]'
        assert result == {"settings": {"reminder_push": True}}

        result, _ = _sync(
            "todoist.get_user_plan_limits",
            {},
            read_body={"user_plan_limits": {"current": {"max_projects": 5}}},
        )
        assert result == {"plan_limits": {"current": {"max_projects": 5}}}

    def test_update_settings(self):
        result, session = _sync(
            "todoist.update_user_settings", {"reminder_email": False}
        )
        command = _only_command(session)
        assert command["type"] == "user_settings_update"
        assert command["args"] == {"reminder_email": False}
        assert result == {"updated_settings": {"reminder_email": False}}

    def test_update_user_ignores_credential_fields(self):
        result, session = _sync(
            "todoist.update_user",
            {
                "timezone": "Europe/Lisbon",
                "start_day": 1,
                "password": "hunter22",
                "email": "x@example.com",
            },
        )
        command = _only_command(session)
        assert command["type"] == "user_update"
        assert command["args"] == {"timezone": "Europe/Lisbon", "start_day": 1}
        assert result == {"updated_user": command["args"]}

    def test_update_user_requires_field(self):
        with pytest.raises(ExecutionError):
            _sync("todoist.update_user", {"password": "x"})

    def test_karma_goals_send_flags_as_ints(self):
        _, session = _sync(
            "todoist.update_karma_goals",
            {"daily_goal": 5, "vacation_mode": True, "karma_disabled": False},
        )
        command = _only_command(session)
        assert command["type"] == "update_goals"
        assert command["args"] == {
            "daily_goal": 5,
            "vacation_mode": 1,
            "karma_disabled": 0,
        }

    def test_completed_info(self):
        result, _ = _sync(
            "todoist.list_completed_info",
            {},
            read_body={"completed_info": [{"project_id": "p1", "completed_items": 3}]},
        )
        assert result["completed_info"][0]["completed_items"] == 3


class TestLiveNotifications:
    NOTIFICATIONS = {
        "live_notifications": [
            {
                "id": "1",
                "notification_type": "share_invitation_sent",
                "invitation_id": "456",
                "invitation_secret": "abcdefghijklmno",
                "is_unread": True,
            },
            {"id": "2", "notification_type": "item_assigned", "is_unread": False},
        ],
        "live_notifications_last_read_id": "2",
    }

    def test_list_scrubs_invitation_secret(self):
        result, session = _sync(
            "todoist.list_live_notifications", {}, read_body=self.NOTIFICATIONS
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["live_notifications"]'
        assert "invitation_secret" not in result["notifications"][0]
        assert result["notifications"][0]["invitation_id"] == "456"
        assert result["last_read_id"] == "2"

    def test_list_unread_only(self):
        result, _ = _sync(
            "todoist.list_live_notifications",
            {"unread_only": True},
            read_body=self.NOTIFICATIONS,
        )
        assert [n["id"] for n in result["notifications"]] == ["1"]

    def test_mark_read_unread_all(self):
        result, session = _sync(
            "todoist.mark_notifications_read", {"notification_ids": ["1", 2]}
        )
        command = _only_command(session)
        assert command["type"] == "live_notifications_mark_read"
        assert command["args"] == {"ids": ["1", "2"]}
        assert result == {"read_notification_ids": ["1", "2"]}

        _, session = _sync(
            "todoist.mark_notifications_unread", {"notification_ids": ["1"]}
        )
        assert _only_command(session)["type"] == "live_notifications_mark_unread"

        result, session = _sync("todoist.mark_all_notifications_read", {})
        command = _only_command(session)
        assert (command["type"], command["args"]) == (
            "live_notifications_mark_read_all",
            {},
        )
        assert result == {"all_notifications_read": True}

    def test_mark_read_requires_ids(self):
        with pytest.raises(ExecutionError):
            _sync("todoist.mark_notifications_read", {"notification_ids": []})


class TestSharing:
    def test_collaborator_states(self):
        result, session = _sync(
            "todoist.list_collaborator_states",
            {"project_id": "p1"},
            read_body={
                "collaborators": [{"id": "u1", "email": "a@example.com"}],
                "collaborator_states": [
                    {"project_id": "p1", "user_id": "u1", "state": "invited"},
                    {"project_id": "p2", "user_id": "u1", "state": "active"},
                ],
            },
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["collaborators"]'
        assert result["collaborator_states"] == [
            {"project_id": "p1", "user_id": "u1", "state": "invited"}
        ]
        assert result["collaborators"][0]["id"] == "u1"

    def test_share_and_remove(self):
        result, session = _sync(
            "todoist.share_project",
            {"project_id": "p1", "email": "a@example.com", "role": "READ_WRITE"},
        )
        command = _only_command(session)
        assert command["type"] == "share_project"
        assert command["args"] == {
            "project_id": "p1",
            "email": "a@example.com",
            "role": "READ_WRITE",
        }
        assert result == {"shared_project_id": "p1", "email": "a@example.com"}

        result, session = _sync(
            "todoist.remove_project_collaborator",
            {"project_id": "p1", "email": "a@example.com"},
        )
        assert _only_command(session)["type"] == "delete_collaborator"
        assert result == {"project_id": "p1", "removed_email": "a@example.com"}

    def test_accept_invitation_looks_up_secret(self):
        result, session = _sync(
            "todoist.accept_project_invitation",
            {"notification_id": "1"},
            read_body=TestLiveNotifications.NOTIFICATIONS,
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["live_notifications"]'
        command = _only_command(session)
        assert command["type"] == "accept_invitation"
        assert command["args"] == {
            "invitation_id": "456",
            "invitation_secret": "abcdefghijklmno",
        }
        assert result == {"accepted_invitation_id": "456"}

    def test_reject_invitation(self):
        result, session = _sync(
            "todoist.reject_project_invitation",
            {"notification_id": "1"},
            read_body=TestLiveNotifications.NOTIFICATIONS,
        )
        assert _only_command(session)["type"] == "reject_invitation"
        assert result == {"rejected_invitation_id": "456"}

    def test_invitation_notification_errors(self):
        with pytest.raises(ExecutionError) as exc:
            _sync(
                "todoist.accept_project_invitation",
                {"notification_id": "99"},
                read_body=TestLiveNotifications.NOTIFICATIONS,
            )
        assert exc.value.code == NOT_FOUND
        with pytest.raises(ExecutionError) as exc:
            _sync(
                "todoist.accept_project_invitation",
                {"notification_id": "2"},
                read_body=TestLiveNotifications.NOTIFICATIONS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_invitation_and_change_role(self):
        result, session = _sync(
            "todoist.delete_project_invitation", {"invitation_id": "456"}
        )
        command = _only_command(session)
        assert command["args"] == {"invitation_id": "456"}
        assert result == {"deleted_invitation_id": "456"}

        result, session = _sync(
            "todoist.change_project_role",
            {"project_id": "p1", "user_id": "2671362", "role": "ADMIN"},
        )
        command = _only_command(session)
        assert command["type"] == "project_change_role"
        assert command["args"] == {"id": "p1", "user_id": 2671362, "role": "ADMIN"}
        assert result["role"] == "ADMIN"

    def test_change_role_rejects_bad_user_id(self):
        with pytest.raises(ExecutionError):
            _sync(
                "todoist.change_project_role",
                {"project_id": "p1", "user_id": "abc", "role": "ADMIN"},
            )


class TestProjectMovesAndOrdering:
    def test_move_project(self):
        result, session = _sync(
            "todoist.move_project", {"project_id": "p1", "parent_id": "p0"}
        )
        command = _only_command(session)
        assert command["type"] == "project_move"
        assert command["args"] == {"id": "p1", "parent_id": "p0"}
        assert result == {"moved_project_id": "p1", "parent_id": "p0"}

    def test_move_project_to_root(self):
        _, session = _sync("todoist.move_project", {"project_id": "p1"})
        assert _only_command(session)["args"] == {"id": "p1", "parent_id": None}

    def test_move_to_workspace_and_back(self):
        result, session = _sync(
            "todoist.move_project_to_workspace",
            {"project_id": "p1", "workspace_id": 5, "folder_id": 9},
        )
        command = _only_command(session)
        assert command["type"] == "project_move_to_workspace"
        assert command["args"] == {
            "project_id": "p1",
            "workspace_id": "5",
            "folder_id": "9",
        }
        assert result == {"moved_project_id": "p1", "workspace_id": "5"}

        _, session = _sync("todoist.move_project_to_personal", {"project_id": "p1"})
        command = _only_command(session)
        assert (command["type"], command["args"]) == (
            "project_move_to_personal",
            {"project_id": "p1"},
        )

    def test_leave_project(self):
        result, session = _sync("todoist.leave_project", {"project_id": "p1"})
        assert _only_command(session)["type"] == "project_leave"
        assert result == {"left_project_id": "p1"}

    def test_sections(self):
        result, session = _sync(
            "todoist.move_section", {"section_id": "s1", "project_id": "p2"}
        )
        command = _only_command(session)
        assert command["type"] == "section_move"
        assert command["args"] == {"id": "s1", "project_id": "p2"}
        assert result == {"moved_section_id": "s1", "project_id": "p2"}


class TestSyncTaskCommands:
    def test_complete_task_with_date_uses_sync(self):
        result, session = _sync(
            "todoist.complete_task",
            {"task_id": "t1", "date_completed": "2026-10-01T10:00:00Z"},
            read_body={
                "id": "t1",
                "due": {"date": "2026-10-01", "is_recurring": False},
            },
        )
        method, url, _ = session.calls[0]
        assert (method, url) == ("GET", f"{API_URL}/tasks/t1")
        command = _only_command(session)
        assert command["type"] == "item_complete"
        assert command["args"] == {"id": "t1", "date_completed": "2026-10-01T10:00:00Z"}
        assert result == {"completed_task_id": "t1"}

    def test_complete_task_with_date_rejects_recurring(self):
        session = _SyncSession(
            read_body={"id": "t1", "due": {"string": "every day", "is_recurring": True}}
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "todoist.complete_task",
                {"task_id": "t1", "date_completed": "2026-10-01T10:00:00Z"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "complete_recurring_task" in exc.value.message
        assert session.commands() == []

    def test_complete_recurring_task(self):
        result, session = _sync(
            "todoist.complete_recurring_task",
            {"task_id": "t1", "due_string": "every monday", "reset_subtasks": True},
        )
        command = _only_command(session)
        assert command["type"] == "item_update_date_complete"
        assert command["args"] == {
            "id": "t1",
            "is_forward": 1,
            "due": {"string": "every monday"},
            "reset_subtasks": 1,
        }
        assert result == {"completed_task_id": "t1"}

    def test_complete_recurring_rejects_both_due_forms(self):
        with pytest.raises(ExecutionError):
            _sync(
                "todoist.complete_recurring_task",
                {"task_id": "t1", "due_string": "x", "due_date": "2026-11-01"},
            )

    def test_user_item_orders(self):
        result, _ = _sync(
            "todoist.list_user_item_orders",
            {},
            read_body={"user_item_orders": [{"item_id": "t1", "order_key": "a0"}]},
        )
        assert result["user_item_orders"][0]["order_key"] == "a0"

        result, session = _sync(
            "todoist.update_user_item_order", {"task_id": "t1", "order_key": "a1"}
        )
        command = _only_command(session)
        assert command["type"] == "user_item_order_update"
        assert command["args"] == {"item_id": "t1", "scope": "day", "order_key": "a1"}
        assert result == {"task_id": "t1", "order_key": "a1"}

    def test_user_item_order_clear(self):
        result, session = _sync(
            "todoist.update_user_item_order", {"task_id": "t1", "clear": True}
        )
        command = _only_command(session)
        assert command["args"] == {"item_id": "t1", "scope": "day", "order_key": None}
        assert result == {"task_id": "t1", "order_key": None}

    @pytest.mark.parametrize(
        "params",
        [{"task_id": "t1"}, {"task_id": "t1", "order_key": "a1", "clear": True}],
    )
    def test_user_item_order_needs_key_or_clear(self, params):
        with pytest.raises(ExecutionError) as exc:
            _sync("todoist.update_user_item_order", params)
        assert exc.value.code == BAD_REQUEST


class TestSyncWorkspaceCommands:
    def test_leave_and_resend(self):
        result, session = _sync("todoist.leave_workspace", {"workspace_id": 5})
        command = _only_command(session)
        assert (command["type"], command["args"]) == ("workspace_leave", {"id": "5"})
        assert result == {"left_workspace_id": "5"}

        result, session = _sync(
            "todoist.resend_workspace_invitation",
            {"workspace_id": 5, "email": "a@example.com"},
        )
        command = _only_command(session)
        assert command["type"] == "workspace_resend_invite"
        assert command["args"] == {"id": "5", "email": "a@example.com"}

    def test_sidebar_preference(self):
        result, session = _sync(
            "todoist.update_workspace_sidebar_preference",
            {"workspace_id": 5, "sidebar_preference": "A_TO_Z"},
        )
        command = _only_command(session)
        assert command["type"] == "workspace_update_user_sidebar_preference"
        assert result == {"workspace_id": "5", "sidebar_preference": "A_TO_Z"}

    def test_default_order(self):
        result, session = _sync(
            "todoist.set_workspace_default_order",
            {"workspace_id": 5, "projects": [{"id": "p1", "default_order": 1}]},
        )
        command = _only_command(session)
        assert command["type"] == "workspace_set_default_project_ordering"
        assert command["args"] == {
            "workspace_id": "5",
            "projects": [{"id": "p1", "default_order": 1}],
            "folders": [],
        }
        assert result["reordered_project_ids"] == ["p1"]

    def test_default_order_needs_entries(self):
        with pytest.raises(ExecutionError):
            _sync("todoist.set_workspace_default_order", {"workspace_id": 5})


class TestLocations:
    def test_list_and_clear(self):
        result, session = _sync(
            "todoist.list_locations",
            {},
            read_body={"locations": [["Home", "38.7", "-9.1"]]},
        )
        assert session.calls[0][2]["data"]["resource_types"] == '["locations"]'
        assert result == {"locations": [["Home", "38.7", "-9.1"]]}

        result, session = _sync("todoist.clear_locations", {})
        command = _only_command(session)
        assert (command["type"], command["args"]) == ("clear_locations", {})
        assert result == {"cleared_locations": True}


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "todoist.get_user"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_URL}/user"

    def test_401_no_fallback(self):
        session = fake_session([FakeResponse(401)])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "todoist.get_user")
        assert not cap.get("destructive")


class TestCapabilityDeclarations:
    def test_every_capability_has_handler_and_scope(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        scoped = {c for o in _SCOPE_OPTIONS for c in o["capabilities"]}
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            assert cap["capability_id"] in scoped
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    def test_read_scoped_capabilities_are_read(self):
        from capabilities import CAPABILITIES

        reads_under_write_scope = {
            "todoist.download_backup",
            "todoist.generate_template_description",
        }
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            if cap["required_scopes"] in (["data:read"], ["backups:read"]):
                assert cap["effect"] == "read", cap_id
            elif cap_id in reads_under_write_scope:
                assert cap["effect"] == "read", cap_id
            else:
                assert cap["effect"] != "read", cap_id


class TestTemplateDiscovery:
    def test_list_templates(self):
        result, (method, url, kw) = _run(
            "todoist.list_templates",
            {
                "template_source": "all",
                "query": "work",
                "ids": ["bug-tracking", "UT_1"],
                "limit": 10,
            },
            FakeResponse(
                200, json_body={"results": [{"id": "bug-tracking"}], "next_cursor": "c"}
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates")
        assert kw["params"] == {
            "template_source": "all",
            "query": "work",
            "ids": "bug-tracking,UT_1",
            "limit": 10,
        }
        assert result == {"templates": [{"id": "bug-tracking"}], "next_cursor": "c"}

    def test_list_templates_ids_must_be_list(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.list_templates", {"ids": "a,b"})
        assert exc.value.code == BAD_REQUEST

    def test_get_template_escapes_id(self):
        result, (method, url, kw) = _run(
            "todoist.get_template",
            {"template_id": "a/b", "locale": "de"},
            FakeResponse(200, json_body={"id": "a/b", "name": "Plan"}),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates/a%2Fb")
        assert kw["params"] == {"locale": "de"}
        assert result == {"template": {"id": "a/b", "name": "Plan"}}

    def test_preview_template(self):
        result, (method, url, kw) = _run(
            "todoist.preview_template",
            {"template_id": "reading-list", "resolve_dates": False},
            FakeResponse(200, json_body={"projects": [{"id": "p"}]}),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates/reading-list/preview")
        assert kw["params"] == {"resolve_dates": False}
        assert result["preview"]["projects"] == [{"id": "p"}]

    def test_use_template_sends_string_destination(self):
        result, (method, url, kw) = _run(
            "todoist.use_template",
            {"template_id": "reading-list", "workspace_id": 5, "folder_id": 7},
            FakeResponse(200, json_body={"status": "ok", "project_ids": ["p1"]}),
        )
        assert (method, url) == ("POST", f"{API_URL}/templates/reading-list/use")
        assert kw["json"] == {"workspace_id": "5", "folder_id": "7"}
        assert result["import"]["project_ids"] == ["p1"]

    def test_use_template_folder_needs_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.use_template", {"template_id": "x", "folder_id": 7})
        assert exc.value.code == BAD_REQUEST

    def test_list_categories(self):
        result, (method, url, kw) = _run(
            "todoist.list_template_categories",
            {"template_type": "setup"},
            FakeResponse(200, json_body={"categories": [{"id": "work"}]}),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates/categories")
        assert kw["params"] == {"template_type": "setup"}
        assert result == {"categories": [{"id": "work"}]}

    def test_preview_project_as_template(self):
        result, (method, url, kw) = _run(
            "todoist.preview_project_as_template",
            {"project_id": "p1", "resolve_dates": False},
            FakeResponse(200, json_body={"items": []}),
        )
        assert (method, url) == ("GET", f"{API_URL}/templates/preview")
        assert kw["params"] == {"project_id": "p1", "resolve_dates": False}
        assert result == {"preview": {"items": []}}

    def test_generate_description(self):
        result, (method, url, kw) = _run(
            "todoist.generate_template_description",
            {"template_id": "UT_1", "locale": "en"},
            FakeResponse(200, json_body={"description": "A weekly plan"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/templates/generate_description")
        assert kw["json"] == {"template_id": "UT_1", "locale": "en"}
        assert result == {"description": "A weekly plan"}

    @pytest.mark.parametrize(
        "params", [{}, {"project_id": "p1", "template_id": "UT_1"}]
    )
    def test_generate_description_needs_one_source(self, params):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.generate_template_description", params)
        assert exc.value.code == BAD_REQUEST


class TestUserTemplates:
    def test_create(self):
        result, (method, url, kw) = _run(
            "todoist.create_user_template",
            {
                "project_id": 42,
                "name": "Weekly",
                "description": "Plan the week",
                "color": "charcoal",
                "for_workspace": True,
            },
            FakeResponse(200, json_body={"id": "UT_1"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/templates/user")
        assert kw["json"] == {
            "template_type": "project",
            "name": "Weekly",
            "description": "Plan the week",
            "project_id": "42",
            "color": "charcoal",
            "for_workspace": True,
        }
        assert result == {"template": {"id": "UT_1"}}

    def test_create_requires_color(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.create_user_template",
                {"project_id": "p", "name": "n", "description": "d"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        content = {"sections": [], "items": [{"id": "1", "content": "A"}]}
        result, (method, url, kw) = _run(
            "todoist.update_user_template",
            {
                "template_id": "UT_1",
                "name": "New",
                "workspace_id": 9,
                "content": content,
            },
            FakeResponse(200, json_body={"id": "UT_1", "name": "New"}),
        )
        assert (method, url) == ("PUT", f"{API_URL}/templates/user/UT_1")
        assert kw["json"] == {"name": "New", "content": content, "workspace_id": "9"}
        assert result["template"]["name"] == "New"

    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.update_user_template", {"template_id": "UT_1"})
        assert exc.value.code == BAD_REQUEST

    def test_update_rejects_project_and_content(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.update_user_template",
                {"template_id": "UT_1", "project_id": "p", "content": {"items": []}},
            )
        assert exc.value.code == BAD_REQUEST

    def test_preview_csv_is_multipart(self):
        result, (method, url, kw) = _run(
            "todoist.preview_template_csv",
            {
                "template_csv": "TYPE,CONTENT\ntask,A\n",
                "file_name": "Launch.csv",
                "resolve_dates": False,
            },
            FakeResponse(200, json_body={"uploaded_file_name": "123_launch.csv"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/templates/user/preview")
        assert kw["files"] == {
            "resolve_dates": (None, "false"),
            "file": ("Launch.csv", b"TYPE,CONTENT\ntask,A\n", "text/csv"),
        }
        assert "Content-Type" not in kw["headers"]
        assert result["preview"]["uploaded_file_name"] == "123_launch.csv"

    def test_import_from_csv(self):
        result, (method, url, kw) = _run(
            "todoist.import_user_template",
            {
                "name": "Weekly",
                "description": "d",
                "color": "red",
                "template_csv": "TYPE\n",
            },
            FakeResponse(200, json_body={"id": "UT_2"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/templates/user/import")
        assert kw["files"] == {
            "template_type": (None, "project"),
            "name": (None, "Weekly"),
            "description": (None, "d"),
            "color": (None, "red"),
            "file": ("template.csv", b"TYPE\n", "text/csv"),
        }
        assert result == {"template": {"id": "UT_2"}}

    def test_import_from_staged_file(self):
        _, (_, _, kw) = _run(
            "todoist.import_user_template",
            {
                "name": "Weekly",
                "description": "d",
                "color": "red",
                "uploaded_file_name": "123_launch.csv",
            },
            FakeResponse(200, json_body={"id": "UT_3"}),
        )
        assert kw["files"]["uploaded_file_name"] == (None, "123_launch.csv")
        assert "file" not in kw["files"]

    @pytest.mark.parametrize(
        "extra", [{}, {"template_csv": "TYPE\n", "uploaded_file_name": "f.csv"}]
    )
    def test_import_needs_one_source(self, extra):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.import_user_template",
                {"name": "n", "description": "d", "color": "red", **extra},
            )
        assert exc.value.code == BAD_REQUEST


class TestProjectImports:
    def test_create_from_template(self):
        result, (method, url, kw) = _run(
            "todoist.create_project_from_template",
            {"template_id": "reading-list", "name": "Books", "workspace_id": 5},
            FakeResponse(200, json_body={"project_id": "p9", "status": "ok"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/projects/from_template")
        assert kw["json"] == {
            "template_id": "reading-list",
            "name": "Books",
            "workspace_id": "5",
        }
        assert result["import"]["project_id"] == "p9"

    def test_create_from_csv(self):
        result, (method, url, kw) = _run(
            "todoist.create_project_from_csv",
            {"name": "Launch", "workspace_id": 5, "template_csv": "TYPE\n"},
            FakeResponse(200, json_body={"status": "ok", "project_id": "p9"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/projects/import")
        assert kw["files"] == {
            "name": (None, "Launch"),
            "workspace_id": (None, "5"),
            "file": ("template.csv", b"TYPE\n", "text/csv"),
        }
        assert result["import"]["project_id"] == "p9"

    def test_create_from_csv_requires_csv(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.create_project_from_csv", {"name": "Launch"})
        assert exc.value.code == BAD_REQUEST

    def test_apply_template(self):
        result, (method, url, kw) = _run(
            "todoist.apply_template_to_project",
            {"project_id": "p1", "template_id": "UT_1", "locale": "en"},
            FakeResponse(200, json_body={"status": "ok", "tasks": [{"id": "t1"}]}),
        )
        assert (method, url) == ("POST", f"{API_URL}/projects/p1/import_template")
        assert kw["json"] == {"template_id": "UT_1", "locale": "en"}
        assert result["import"]["tasks"] == [{"id": "t1"}]

    def test_import_csv_into_project(self):
        result, (method, url, kw) = _run(
            "todoist.import_csv_into_project",
            {"project_id": "p1", "template_csv": "TYPE,CONTENT\ntask,A\n"},
            FakeResponse(200, json_body={"status": "ok"}),
        )
        assert (method, url) == ("POST", f"{API_URL}/projects/p1/import")
        assert kw["files"] == {
            "file": ("template.csv", b"TYPE,CONTENT\ntask,A\n", "text/csv")
        }
        assert result == {"import": {"status": "ok"}}


class TestBackupDownload:
    def test_returns_base64_content(self):
        result, (method, url, kw) = _run(
            "todoist.download_backup",
            {"file": "abc.zip"},
            FakeResponse(
                200,
                content=b"PK\x03\x04",
                headers={"Content-Type": "application/zip", "Content-Length": "4"},
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/backups/download")
        assert kw["params"] == {"file": "abc.zip"}
        assert kw["stream"] is True
        assert kw["headers"] == {"Authorization": "Bearer test-token"}
        assert result == {
            "file": "abc.zip",
            "content_type": "application/zip",
            "size": 4,
            "content_base64": base64.b64encode(b"PK\x03\x04").decode(),
        }

    def test_refuses_large_declared_size(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.download_backup",
                {"file": "abc.zip"},
                FakeResponse(200, content=b"", headers={"Content-Length": "999999999"}),
            )
        assert exc.value.code == BAD_REQUEST

    def test_refuses_large_body(self, monkeypatch):
        import adapter

        monkeypatch.setattr(adapter, "_MAX_DOWNLOAD_BYTES", 3)
        with pytest.raises(ExecutionError) as exc:
            _run(
                "todoist.download_backup",
                {"file": "abc.zip"},
                FakeResponse(200, content=b"PK\x03\x04"),
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_file(self):
        with pytest.raises(ExecutionError) as exc:
            _run("todoist.download_backup", {})
        assert exc.value.code == BAD_REQUEST


class TestWorkspaceInvitedEmails:
    def test_lists_emails(self):
        result, (method, url, kw) = _run(
            "todoist.list_workspace_invited_emails",
            {"workspace_id": 5},
            FakeResponse(200, json_body=["a@example.com"]),
        )
        assert (method, url) == ("GET", f"{API_URL}/workspaces/invitations")
        assert kw["params"] == {"workspace_id": 5}
        assert result == {"emails": ["a@example.com"]}


class TestBilling:
    def test_state(self):
        result, (method, url, kw) = _run(
            "todoist.get_usage_billing_state",
            {},
            FakeResponse(200, json_body={"available_units": 0, "usage_allowed": False}),
        )
        assert (method, url) == ("GET", f"{API_URL}/usage_billing/state")
        assert kw["params"] is None
        assert result["state"]["usage_allowed"] is False

    def test_summary(self):
        result, (method, url, kw) = _run(
            "todoist.get_usage_billing_summary",
            {
                "category": "automation_run",
                "since": "2026-07-15T00:00:00Z",
                "group_by": "automation",
            },
            FakeResponse(200, json_body={"usage_count": 3, "groups": []}),
        )
        assert (method, url) == ("GET", f"{API_URL}/usage_billing/usage_summary")
        assert kw["params"] == {
            "category": "automation_run",
            "since": "2026-07-15T00:00:00Z",
            "group_by": "automation",
        }
        assert result["summary"]["usage_count"] == 3

    def test_history(self):
        result, (method, url, kw) = _run(
            "todoist.list_usage_billing_history",
            {"types": ["top_up", "usage_settled"], "limit": 20},
            FakeResponse(
                200,
                json_body={
                    "currency": "USD",
                    "entries": [{"type": "top_up"}],
                    "has_more": False,
                    "next_cursor": None,
                },
            ),
        )
        assert (method, url) == ("GET", f"{API_URL}/usage_billing/history")
        assert kw["params"] == {"types": "top_up,usage_settled", "limit": 20}
        assert result == {"entries": [{"type": "top_up"}], "next_cursor": None}

    def test_subscription_info_drops_portal_urls(self):
        result, (method, url, _) = _run(
            "todoist.get_subscription_info",
            {},
            FakeResponse(
                200,
                json_body={
                    "status": "autorenew",
                    "plan": "pro",
                    "billing_portal_url": "https://billing.stripe.com/p/session/x",
                    "billing_portal_switch_to_annual_url": "https://billing.stripe.com/y",
                    "has_billing_portal": True,
                },
            ),
        )
        assert (method, url) == ("POST", f"{API_URL}/payments/get_subscription_info")
        assert result == {
            "subscription": {
                "status": "autorenew",
                "plan": "pro",
                "has_billing_portal": True,
            }
        }

    def test_billing_reads_are_not_destructive(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"]: c for c in CAPABILITIES}
        for name in (
            "get_usage_billing_state",
            "get_usage_billing_summary",
            "list_usage_billing_history",
            "get_subscription_info",
        ):
            assert not ids[f"todoist.{name}"].get("destructive")


class TestNotificationsLastRead:
    def test_sends_set_last_read(self):
        result, session = _sync(
            "todoist.set_notifications_last_read", {"notification_id": 1234}
        )
        command = _only_command(session)
        assert command["type"] == "live_notifications_set_last_read"
        assert command["args"] == {"id": "1234"}
        assert result == {"last_read_id": "1234"}

    def test_requires_id(self):
        with pytest.raises(ExecutionError):
            _sync("todoist.set_notifications_last_read", {})
